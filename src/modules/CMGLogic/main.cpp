#include <Arduino.h>
#include <Wire.h>
#include <SPI.h>
#include <library/wobc.h>
#include <components/Logger/logger.h>
#include <components/IMU/IMU.h>
#include <components/Pressure/pressure.h>
#include <components/LiPoPower/lipo_power.h>
#include <components/FlightPin/FlightPin.h>

#define I2C_SCL_PIN 16
#define I2C_SDA_PIN 17
#define I2C_freq 400000

#define SPI0_SCK_PIN 12
#define SPI0_MOSI_PIN 11
#define SPI0_MISO_PIN 13
#define SPI0_CS_PIN 10

#define SD_INSERTED_PIN 9
#define SDCARD_MOSI_PIN SPI0_MOSI_PIN
#define SDCARD_MISO_PIN SPI0_MISO_PIN
#define SDCARD_SS_PIN SPI0_CS_PIN
#define SDCARD_SCK_PIN SPI0_SCK_PIN

#define ST 4
#define PG 5
#define STAT1 7
#define STAT2 6
#define HEAT 48
#define CHARGELED 18
#define TEMP 47

core::SerialBus serial_bus(Serial); 
core::CANBus can_bus(44, 43); // CAN RX, CAN TX

constexpr uint8_t module_id = 0x45;
constexpr uint8_t unit_id = 0x66;

component::Logger logger(SPI, SPI0_CS_PIN, -1, 10.0);
component::IMU9 imu(Wire, unit_id, 100, IMU_DATA_WITH_KALMAN_6, IMU_ICM_MMC);
component::Pressure pressure(Wire, unit_id, 1);
component::FlightPin flight_pin(unit_id, 14);
component::LiPoPower power(Wire, ST, PG, STAT1, STAT2, HEAT, CHARGELED, TEMP, unit_id, 1);

interface::WatchIndicator<unsigned> status_indicator(42, kernel::packetCount());
interface::WatchIndicator<unsigned> error_indicator(41, kernel::errorCount());

class Main : public process::Component {
public:
    Main() : process::Component("Main", 0x00) {}
    kernel::Listener my_listener_;
    kernel::Listener imu_listener_;
    kernel::Listener heartbeat_;
  
    void setup() override {
        LOG("CMG Task: Setup started"); 
        my_listener_.component(0x25); 
        listen(my_listener_, 128);
        imu_listener_.component(component::IMU9::component_id);
        listen(imu_listener_, 16, true);
        heartbeat_.component(0x4D);
        listen(heartbeat_,1);
        LOG("CMG Task: loop starts"); 
    }

    void loop() override {
        uint8_t isMotorOn = 0;
        uint8_t highAltitude = 0;
        static uint32_t start_time = millis();
        if (millis() - start_time > 1200000 && isMotorOn == 0) {
            logger.requestFileSplit();
            start_time = millis();
        }

        delay(100);

        float roll = 0.0f;
        float pitch = 0.0f;
        float yaw = 0.0f;
        float gyro_x = 0.0f;
        float gyro_y = 0.0f;
        float gyro_z = 0.0f;
        float accel_x = 0.0f;
        float accel_y = 0.0f;
        float accel_z = 0.0f;
        float RxTs = 0.0f;

        if (millis() - start_time > 8000) {
        while (imu_listener_) {
            const wcpp::Packet imu_packet = imu_listener_.pop();

            auto Ro = imu_packet.find("Ro");
            auto Pi = imu_packet.find("Pi");
            auto Ya = imu_packet.find("Ya");
            auto Gx = imu_packet.find("Gx");
            auto Gy = imu_packet.find("Gy");
            auto Gz = imu_packet.find("Gz");
            auto Ax = imu_packet.find("Ax");
            auto Ay = imu_packet.find("Ay");
            auto Az = imu_packet.find("Az");
            auto Ts = imu_packet.find("Ts");

            if (!Ro || !Pi || !Ya || !Gx || !Gy || !Gz ||
                !Ax || !Ay || !Az || !Ts) {
                continue;
            }

            roll = (*Ro).getFloat16();
            pitch = (*Pi).getFloat16();
            yaw = (*Ya).getFloat16();
            gyro_x = (*Gx).getFloat16();
            gyro_y = (*Gy).getFloat16();
            gyro_z = (*Gz).getFloat16();
            accel_x = (*Ax).getFloat16();
            accel_y = (*Ay).getFloat16();
            accel_z = (*Az).getFloat16();
            RxTs = (*Ts).getFloat32();
        }
        wcpp::Packet compact_packet = newPacket(48);
        compact_packet.telemetry('A', component::IMU9::component_id, unit_id, 0xFF, 1234);
        compact_packet.append("Ro").setInt((int)(roll * 100));
        compact_packet.append("Pi").setInt((int)(pitch * 100));
        compact_packet.append("Ya").setInt((int)(yaw * 100));
        compact_packet.append("Gx").setInt((int)(gyro_x * 100));
        compact_packet.append("Gy").setInt((int)(gyro_y * 100));
        compact_packet.append("Gz").setInt((int)(gyro_z * 100));
        compact_packet.append("Ax").setInt((int)(accel_x * 100));
        compact_packet.append("Ay").setInt((int)(accel_y * 100));
        compact_packet.append("Az").setInt((int)(accel_z *  100));
        compact_packet.append("Rt").setInt((int)RxTs);
        compact_packet.append("Ts").setInt((int)millis());
        sendPacket(compact_packet);
        }

        /*if (isMotorOn == 1) {
            static uint32_t motorStartTime = millis();
            logger.requestFileSplit();
            LOG("Motor activated due to high altitude detection.");
        }
*/
        if (my_listener_) { //main向けのログがあれば実行
            wcpp::Packet packet = my_listener_.pop();
            auto e = packet.find("PA");
            if (e) {
                int pa = (*e).getInt();
                if (pa > 17000) { // 例: 高高度の判定条件
                    highAltitude++;
                }
            }
        
        if (highAltitude > 20) {
            // 高高度が20回以上検出された場合の処理
            LOG("High altitude detected 20 times.");
            isMotorOn = 1; 
            highAltitude = 0; // カウンタをリセット
        }

        }
        
        }
} main_;

void setup() {
    Serial.begin(115200);
    kernel::setUnitId(unit_id);
    if (!kernel::begin(module_id, false)) return;

    wobc::beginSPI(SPI, SDCARD_SCK_PIN, SDCARD_MISO_PIN, SDCARD_MOSI_PIN, SDCARD_SS_PIN);
    wobc::beginI2C(Wire, I2C_SDA_PIN, I2C_SCL_PIN, I2C_freq);
    serial_bus.begin(); 
    can_bus.begin();

    status_indicator.begin();
    status_indicator.blink_on_change();

    error_indicator.begin();
    error_indicator.set(true);
    
    logger.begin();
    imu.begin(); 
    pressure.begin();
    flight_pin.begin();
    main_.begin();
    power.begin();

    error_indicator.set(false);
    error_indicator.blink_on_change(100);
}

void loop() {
    status_indicator.update();
    error_indicator.update();
}