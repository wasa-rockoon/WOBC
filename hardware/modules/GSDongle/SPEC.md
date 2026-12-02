# GSDongle 要求仕様（2026-12-01 受領, 要約）

WOBC (wasa-rockoon/WOBC) 対応の小型USBドングル型簡易地上局。既存GS/LoRa資産・WOBCライブラリ・WCPP・util.pyを最大限再利用。
**最優先: 現存するWOBCの設計を維持する（ユーザー強調）。**

## HW
- MCU: ESP32-C3（第一候補）/ LoRa: E220-900T22S(JP)
- USB Type-A オス、SMA メス、USBバスパワー、USB Serial/JTAG使用（USB-UART IC省略）
- LoRa M0/M1/AUX をMCU制御、BOOT/RESET操作可、電源・通信状態LED
- 基板 40×24mm 以下目標、可能な限り小型化
- 4層 / 1oz / 1.6mm、両面実装可、PCBAなし、全部品はんだごて実装可
- R/C 原則0603以上、QFN/BGA等底面端子のみ部品は原則不採用、露出GNDパッドの実装性確認
- 製作費 ≤3,500円/台（アンテナ・送料除く）、秋月/LCSC/DigiKey優先
  - 2026-12-02 ユーザー指示: **JLCPCB は基板のみ（PCBA なし）・全部品を自分で手はんだ**。部品は**なるべく秋月（実店舗）か DigiKey** で買えるものにする。BOM を出す（→ `docs/BOM.md`）
- L1:部品/信号/RF, L2:GND, L3:電源/信号, L4:部品/信号
- USB差動90Ω、RF 50Ω、スタックアップに基づく寸法

## SW
- WOBC/WCPP互換、util.py互換、WOBC Kernel、SerialBus
- LoRa送受信、チェックサム検証、RSSI(Ss)付与、LoRa設定変更、パケット/エラーLED
- 将来: Wi-Fi Telemeter / ブラウザ地上局
- 省略: CAN, GNSS, microSD, LiPo
- ESP32版とRP2040版LoRa実装差異を調査
- ESP32-C3 PlatformIO環境追加・コンパイル試験。**無線送信は初期無効**

## 成果物
KiCadプロジェクト, 回路図PDF, PCB, BOM, Gerber, ドリル, ERC/DRCレポート, PCB表裏画像, 3D, 調達先一覧, 費用見積, 設計根拠, はんだ付け手順, 初回通電試験, USB/LoRa/WOBC互換試験手順, ファーム, 生成スクリプト, 設計記録

## 運用
- ブランチ feature/GSDongle、フェーズ毎コミット、push/merge/発注/課金/管理者権限は承認必須
- hardware/modules/GSDongle/, src/modules/GSDongle/
- ERC/DRC/未配線 0件目標、残存リスク明示
