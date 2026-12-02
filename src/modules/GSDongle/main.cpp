// GSDongle: WOBC USB LoRa ground-station dongle (ESP32-C3-WROOM-02 + E220-900T22S(JP))
// Structure follows src/modules/GS (kernel + SerialBus over USB + WatchIndicator LEDs) and
// src/modules/LoRa (E220 LoRa component). Hardware: hardware/modules/GSDongle.
//
// SAFETY: LoRa radio transmission is DISABLED at boot (GSD_LORA_TX_DEFAULT=0).
//         Enable at runtime with command 'e' (En=1) to component 0x10, or build with -DGSD_LORA_TX_DEFAULT=1.

#include <Arduino.h>
#include <library/wobc.h>
#include "gsd_lora.h"

// ---- pin map (hardware/modules/GSDongle/DECISIONS.md D2)
#define LORA_CHANNEL 3          // same default as src/modules/LoRa
#define LORA_TX_PIN 2           // MCU TX -> E220 RXD (LoRa_TRX), strap pin with 10k pull-up
#define LORA_RX_PIN 1           // E220 TXD -> MCU RX (LoRa_RTX)
#define LORA_AUX_PIN 3
#define LORA_M0_PIN 4
#define LORA_M1_PIN 0
#define LED_STAT_PIN 6
#define LED_ERROR_PIN 7

constexpr uint8_t module_id = 0x44;  // 'D' (GS=0x47 'G', LoRa=0x4C 'L')
constexpr uint8_t unit_id = 0x64;    // 書き込むユニットごとに変える (same convention as GS)

core::SerialBus serial_bus(Serial);  // Serial = USB Serial/JTAG (ARDUINO_USB_CDC_ON_BOOT=1)
gsdongle::LoRa lora(LORA_AUX_PIN, LORA_M0_PIN, LORA_M1_PIN, LORA_TX_PIN, LORA_RX_PIN, LORA_CHANNEL);

interface::WatchIndicator<unsigned> status_indicator(LED_STAT_PIN, kernel::packetCount());
interface::WatchIndicator<unsigned> error_indicator(LED_ERROR_PIN, kernel::errorCount());

class Main : public process::Component {
public:
  Main() : process::Component("main", 0x00) {}

protected:
  void loop() override {
    delay(10000);
    LOG("GSDongle working (LoRa TX %s)", lora.txEnabled() ? "ON" : "OFF");
  }
} main_;

void setup() {
  Serial.begin(115200);

  kernel::setUnitId(unit_id);
  if (!kernel::begin(module_id, true)) return;

  status_indicator.begin();
  status_indicator.blink_on_change();
  error_indicator.begin();
  error_indicator.set(true);

  delay(500);

  serial_bus.begin();
  main_.begin();
  lora.begin();

  error_indicator.set(false);
  error_indicator.blink_on_change(100);
}

void loop() {
  status_indicator.update();
  error_indicator.update();
}
