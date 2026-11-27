#include <Arduino.h>
#include <library/wobc.h>
#include <components/Counter/counter.h>

component::Counter counter;

class Observer : public process::Component {
public:
  Observer() : process::Component("Observer", 0x00) {}

protected:
  void setup() override {
    listener_.telemetry()
        .component(component::Counter::id)
        .packet(component::Counter::telemetry_id);
    listen(listener_, 8);
    Serial.println("Observer ready");
  }

  void loop() override {
    while (listener_.available()) {
      const wcpp::Packet packet = listener_.pop();
      const auto entry = packet.find("Ct");
      if (!entry) continue;
      const int count = (*entry).getInt();
      Serial.printf("Counter: %d\n", count);

      if (count >= 5 && !reset_sent_) {
        wcpp::Packet command = newPacket(16);
        if (!command.isNull()) {
          command.command(component::Counter::reset_command_id,
                          component::Counter::id);
          sendPacket(command);
          reset_sent_ = true;
          Serial.println("Reset command sent");
        }
      }
    }
    delay(10);
  }

private:
  Listener listener_;
  bool reset_sent_ = false;
};

Observer observer;

void setup() {
  Serial.begin(115200);
  // Time for the USB serial port to become available; no indefinite wait.
  delay(2000);
  Serial.println("WOBC Training boot");
  if (!kernel::begin(0xFD, true)) {
    Serial.println("Kernel begin failed");
    return;
  }
  if (!observer.begin()) {
    Serial.println("Observer begin failed");
    return;
  }
  // Let Observer register its listener before Counter sends any packets.
  delay(100);
  if (!counter.begin()) Serial.println("Counter begin failed");
}

void loop() {
  delay(100);
}
