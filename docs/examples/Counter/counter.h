#pragma once

#include <library/wobc.h>

namespace component {

// Tutorial-only ID. Check for collisions before integrating into a unit.
class Counter : public process::Component {
public:
  static constexpr uint8_t id = 0xF0;
  static constexpr uint8_t telemetry_id = 'N';
  static constexpr uint8_t reset_command_id = 'R';

  Counter() : process::Component("Counter", id) {}

protected:
  void setup() override { last_ms_ = millis(); }

  void loop() override {
    const unsigned long now = millis();
    if (now - last_ms_ >= 1000UL) {
      last_ms_ = now;
      wcpp::Packet packet = newPacket(32);
      if (!packet.isNull()) {
        packet.telemetry(telemetry_id, component_id());
        packet.append("Ct").setInt(++count_);
        sendPacket(packet);
      }
    }
    delay(10);
  }

  void onCommand(const wcpp::Packet& command) override {
    // This exercise accepts local commands only.
    if (!command.isLocal()) return;
    if (command.packet_id() == reset_command_id) count_ = 0;
  }

private:
  unsigned long last_ms_ = 0;
  unsigned count_ = 0;
};

}  // namespace component
