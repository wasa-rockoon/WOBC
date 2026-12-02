// GSDongle LoRa component (header-only; included only by src/modules/GSDongle/main.cpp)
//
// Merges the two existing WOBC LoRa components without modifying them:
//   - components/LoRa/lora.cpp   (ESP32): E220 setup @115200, 's' command -> sendTransparent(packet + checksum)
//   - components/LoRa/rplora.cpp (RP2040): receive, checksum verify, append "Ss" (RSSI), sendPacket
// and adds: TX enable gate (default OFF), runtime LoRa settings ('c'), periodic status telemetry.
//
// Air-side format is unchanged (compatible with existing WOBC LoRa nodes):
//   E220 transparent payload = [len][packet bytes (wcpp, size = byte 0)][wcpp checksum]
//
// Commands (to component id 0x10, same as WOBC component::LoRa). Accepted ONLY from the local host
// (USB SerialBus: origin unit = local or this unit) — commands received over the air are ignored, so a remote
// node can never enable TX or reconfigure this dongle.
//   's' : send.  "Pa" = packet to send. Rejected (error "lrTX") unless TX is enabled.
//   'e' : TX enable. "En" = 1/0.
//   'c' : config. optional "Ch" channel, "Sf" spreading factor, "Bw" kHz (125/250/500).
//         Valid per E220-900T22S(JP) datasheet (REG0/REG2): BW125: SF5-9, CH0-37 / BW250: SF5-10, CH0-36 /
//         BW500: SF5-11, CH0-30. Invalid requests are rejected (error "lrCV").
// Telemetry: 'S' status every GSD_LORA_STATUS_MS: Ch, Sf, Bw, Te(tx enabled), Rx, Tx, Ce(checksum errors), Ok, Bd(baud)
//
// RF safety: the E220 transmits whatever arrives on RXD while in NORMAL mode (transparent). Therefore
//   - M0/M1 are driven HIGH (mode 3 = config/sleep, no RF) BEFORE the UART is started, and the module is only put
//     into NORMAL mode after configuration, with the UART idle;
//   - before any MCU baud-rate change the module is first put into mode 3.
#pragma once

#include <library/wobc.h>
#include <components/LoRa/e220.h>

#ifndef GSD_LORA_TX_DEFAULT
#define GSD_LORA_TX_DEFAULT 0  // radio transmission disabled at boot (safety; see SPEC)
#endif
#ifndef GSD_LORA_STATUS_MS
#define GSD_LORA_STATUS_MS 5000
#endif
#ifndef GSD_LORA_STACK
#define GSD_LORA_STACK 6144
#endif

namespace gsdongle {

class LoRa : public process::Component {
public:
  static const uint8_t component_id_base = 0x10;  // same as WOBC component::LoRa
  static const uint8_t send_command_id = 's';
  static const uint8_t enable_command_id = 'e';
  static const uint8_t config_command_id = 'c';
  static const uint8_t status_telemetry_id = 'S';
  static const unsigned config_baud = 9600;   // E220 mode 3 UART is fixed 9600 8N1
  static const unsigned normal_baud = 115200; // as ESP32 lora.cpp
  static const unsigned max_payload = 200;    // E220 default sub-packet length (REG0)

  LoRa(pin_t aux, pin_t m0, pin_t m1, pin_t tx, pin_t rx, uint8_t channel, unsigned number = 0)
      : process::Component("LoRa", component_id_base + number, 5, GSD_LORA_STACK),
        serial_(1),
        e220_(serial_, aux, m0, m1),
        aux_pin_(aux), m0_pin_(m0), m1_pin_(m1), tx_pin_(tx), rx_pin_(rx), channel_(channel) {}

  bool txEnabled() const { return tx_enabled_; }

protected:
  HardwareSerial serial_;
  E220 e220_;
  pin_t aux_pin_, m0_pin_, m1_pin_, tx_pin_, rx_pin_;
  uint8_t channel_;
  E220::SF sf_ = E220::SF::SF9;        // WOBC default (lora.cpp / rplora.cpp)
  uint8_t bw_bits_ = 0b00;             // 00=125k 01=250k 10=500k (raw REG0 bits; shared enum has a 0x10 typo)
  bool tx_enabled_ = GSD_LORA_TX_DEFAULT;
  bool config_ok_ = false;
  unsigned mcu_baud_ = config_baud;
  unsigned rx_count_ = 0, tx_count_ = 0, checksum_errors_ = 0;
  unsigned long last_status_ms_ = 0;

  static unsigned bwKHz(uint8_t bits) { return bits == 0b00 ? 125 : bits == 0b01 ? 250 : 500; }
  static int maxSF(uint8_t bits) { return bits == 0b00 ? 9 : bits == 0b01 ? 10 : 11; }
  static int maxCh(uint8_t bits) { return bits == 0b00 ? 37 : bits == 0b01 ? 36 : 30; }

  bool waitIdle(unsigned timeout_ms) {
    unsigned long t0 = millis();
    while (e220_.isBusy()) {
      if (millis() - t0 > timeout_ms) return false;
      delay(1);
    }
    return true;
  }

  void drainRx() {
    delay(5);
    while (serial_.available()) serial_.read();
  }

  // Enter mode 3 (no RF) *before* touching the UART baud rate.
  bool enterConfig() {
    bool ok = e220_.setMode(E220::Mode::CONFIG_DS);  // waits AUX, sets M0=M1=1
    serial_.flush();
    if (mcu_baud_ != config_baud) {
      serial_.updateBaudRate(config_baud);
      mcu_baud_ = config_baud;
    }
    drainRx();
    return ok;
  }

  bool writeConfigOnce() {
    bool ok = enterConfig();
    ok &= e220_.setParametersToDefault();
    drainRx();
    ok &= e220_.setSerialBaudRate(normal_baud);
    ok &= e220_.writeRegisterWithMask(E220::ADDR::REG0, 0b00011111, (static_cast<uint8_t>(sf_) << 2) | bw_bits_);
    ok &= e220_.setEnvRSSIEnable(true);
    ok &= e220_.setSendMode(E220::SendMode::TRANSPARENT);
    ok &= e220_.setModuleAddr(E220::BROADCAST);
    ok &= e220_.setChannel(channel_);
    ok &= e220_.setRSSIEnable(true);
    return ok;
  }

  // Read back REG0 baud bits to know what the module really uses (robust against partial failures).
  unsigned moduleBaud() {
    uint8_t reg0 = 0;
    drainRx();
    if (!e220_.readRegister(E220::ADDR::REG0, &reg0)) return 0;
    switch (reg0 >> 5) {
      case 0b011: return 9600;
      case 0b111: return 115200;
      case 0b000: return 1200;
      case 0b001: return 2400;
      case 0b010: return 4800;
      case 0b100: return 19200;
      case 0b101: return 38400;
      case 0b110: return 57600;
    }
    return 0;
  }

  // Configure (retry up to 3x) and return to NORMAL mode at the baud rate the module actually has.
  bool configure() {
    bool ok = false;
    for (int i = 0; i < 3 && !ok; i++) {
      ok = writeConfigOnce();
      if (!ok) delay(50);
    }
    unsigned baud = moduleBaud();
    if (baud == 0) baud = ok ? normal_baud : config_baud;
    e220_.setMode(E220::Mode::NORMAL);  // UART is idle (high) here: nothing is transmitted
    serial_.flush();
    if (baud != mcu_baud_) {
      serial_.updateBaudRate(baud);
      mcu_baud_ = baud;
    }
    drainRx();
    config_ok_ = ok && baud == normal_baud;
    if (!config_ok_) error("lrCF", "LoRa config failed (baud %u)", baud);
    return config_ok_;
  }

  void setup() override {
    // Keep the module in mode 3 (no RF) while the UART starts: drive M0/M1 HIGH first.
    // (E220::begin() is not used because it switches to NORMAL mode before configuration.)
    pinMode(aux_pin_, INPUT);
    digitalWrite(m0_pin_, HIGH);
    digitalWrite(m1_pin_, HIGH);
    pinMode(m0_pin_, OUTPUT);
    pinMode(m1_pin_, OUTPUT);
    serial_.begin(config_baud, SERIAL_8N1, rx_pin_, tx_pin_);
    mcu_baud_ = config_baud;
    delay(1000);
    waitIdle(5000);
    configure();
    LOG("LoRa ready ch=%d sf=%d bw=%u tx=%s", channel_, 5 + static_cast<int>(sf_), bwKHz(bw_bits_),
        tx_enabled_ ? "ON" : "OFF");
  }

  void loop() override {
    // ---- receive (from rplora.cpp)
    uint8_t data[256];
    unsigned len = e220_.receive(data, 255);
    if (len > 0) {
      rx_count_++;
      unsigned data_size = len - 1;
      uint8_t received_checksum = data[data_size];
      if (data_size < 4 || data[0] != data_size) {
        checksum_errors_++;
        error("lrSZ", "LoRa rx size mismatch %d", len);
      } else if (wcpp::Packet::checksum(data, data_size) != received_checksum) {
        checksum_errors_++;
        error("lrCS", "LoRa rx checksum error");
      } else {
        wcpp::Packet received = decodePacket(data);
        wcpp::Packet packet = newPacket(received.size() + 10);
        if (packet) {
          packet.copy(received);
          packet.append("Ss").setInt(e220_.getRSSI());
          sendPacket(packet);
        }
      }
    }
    // ---- status telemetry
    unsigned long now = millis();
    if (now - last_status_ms_ >= GSD_LORA_STATUS_MS) {
      last_status_ms_ = now;
      wcpp::Packet s = newPacket(64);
      if (s) {
        s.telemetry(status_telemetry_id, component_id());
        s.append("Ch").setInt(channel_);
        s.append("Sf").setInt(5 + static_cast<int>(sf_));
        s.append("Bw").setInt(bwKHz(bw_bits_));
        s.append("Te").setInt(tx_enabled_ ? 1 : 0);
        s.append("Rx").setInt(rx_count_);
        s.append("Tx").setInt(tx_count_);
        s.append("Ce").setInt(checksum_errors_);
        s.append("Ok").setInt(config_ok_ ? 1 : 0);
        s.append("Bd").setInt(mcu_baud_);
        sendPacket(s);
      }
    }
  }

  // Only commands from the local host (USB SerialBus) are honoured. Packets received over LoRa keep the
  // remote node's origin unit id and are re-published into the kernel, so they would otherwise reach here.
  static bool fromHost(const wcpp::Packet& p) {
    return p.isLocal() || p.origin_unit_id() == kernel::unit_id();
  }

  void onCommand(const wcpp::Packet& packet) override {
    if (!fromHost(packet)) return;
    switch (packet.packet_id()) {
      case send_command_id: send(packet); break;
      case enable_command_id: {
        auto e = packet.find("En");
        if (e) tx_enabled_ = (*e).getInt() != 0;
        LOG("LoRa TX %s", tx_enabled_ ? "ENABLED" : "disabled");
        break;
      }
      case config_command_id: reconfigure(packet); break;
      default: break;
    }
  }

  void reconfigure(const wcpp::Packet& packet) {
    int ch = channel_, sf = 5 + static_cast<int>(sf_);
    uint8_t bw = bw_bits_;
    auto w = packet.find("Bw");
    if (w) {
      int k = (*w).getInt();
      if (k == 125) bw = 0b00;
      else if (k == 250) bw = 0b01;
      else if (k == 500) bw = 0b10;
      else { error("lrCV", "LoRa invalid Bw %d", k); return; }
    }
    auto f = packet.find("Sf");
    if (f) sf = (*f).getInt();
    auto c = packet.find("Ch");
    if (c) ch = (*c).getInt();
    if (sf < 5 || sf > maxSF(bw) || ch < 0 || ch > maxCh(bw)) {
      error("lrCV", "LoRa invalid Sf %d / Ch %d for Bw %u", sf, ch, bwKHz(bw));
      return;
    }
    if (!waitIdle(2000)) { error("lrBZ", "LoRa busy"); return; }
    channel_ = ch;
    sf_ = static_cast<E220::SF>(sf - 5);
    bw_bits_ = bw;
    configure();
    last_status_ms_ = 0;  // report immediately
  }

  void send(const wcpp::Packet& packet) {
    if (!tx_enabled_) {
      error("lrTX", "LoRa TX disabled (send 'e' En=1 to enable)");
      return;
    }
    if (!config_ok_) { error("lrCF", "LoRa not configured"); return; }
    auto p = packet.find("Pa");
    if (!p) return;
    wcpp::Packet to_send = (*p).getPacket();
    if (!to_send) return;
    unsigned size = to_send.size();
    if (size + 2 > max_payload) {  // [len] + packet + [checksum] must fit one E220 sub-packet
      error("lrLN", "LoRa packet too long %d", size);
      return;
    }
    const uint8_t* buf = to_send.encode();
    uint8_t out[256];
    memcpy(out, buf, size);
    out[size] = wcpp::Packet::checksum(buf, size);
    if (!waitIdle(1000)) { error("lrBZ", "LoRa busy"); return; }
    if (e220_.sendTransparent(out, size + 1)) tx_count_++;
  }
};

}  // namespace gsdongle
