# 部品データシート要点（2026-12-01 調査, 出典URL付き）

## ESP32-C3-WROOM-02-N4  [確認済: Datasheet v1.7]
https://documentation.espressif.com/esp32-c3-wroom-02_datasheet_en.pdf
- 18.0×20.0×3.2mm, 19pin castellated 1.5mm pitch, pin19=EPAD(GND, 半田付けは任意・放熱向上)
- 3.0–3.6V, 外部電源は ≥0.5A 推奨。TXピーク 345mA(11b 20.5dBm), RX ~84mA
- ピン: 1 3V3, 2 EN, 3 IO4, 4 IO5, 5 IO6, 6 IO7, 7 IO8, 8 IO9, 9 GND, 10 IO10, 11 RXD(IO20), 12 TXD(IO21), 13 IO18(USB D-), 14 IO19(USB D+), 15 IO3, 16 IO2, 17 IO1, 18 IO0, 19 EPAD
- アンテナ: pin1–9側ではない端（モジュール端, 約6mm×18mm 幅）。周囲銅箔禁止。[距離は未確認]
- ストラップ: GPIO9 内部PU（SPI boot=1, Download=0）、GPIO8 外部PU必須（Download時=1）、GPIO2 PU推奨。保持≥3ms。GPIO9に大容量C禁止
- EN: 10k + 1µF RC 推奨。電源立上りが遅い場合は ~3.0V 監視IC推奨 → TPS3820-33 採用の根拠
- USB: D+/D-直列抵抗(22–33Ω)を予約推奨, GNDへのC予約(未実装可)
- 価格: LCSC C2934560 ~$3.6 [未確認], DigiKey ~$2–5

## TPS3820-33DBVR [確認済: TI SLVS165O]
https://www.ti.com/lit/ds/symlink/tps3820.pdf
- SOT-23-5: 1 RESET(push-pull, Low active), 2 GND, 3 MR(内部PU ~90k), 4 WDI, 5 VDD
- VIT- 2.93V typ, td 25ms typ, WDタイムアウト 200ms typ
- **WDI浮きで内部パルス生成→ウォッチドッグ無効**（WOBC ESP32Coreの未駆動WDIと同じ動作）
- VDDに0.1µF

## E220-900T22S(JP) [確認済: Clealink DS v1.x/v2.0]
https://dragon-torch.tech/wp-content/uploads/2024/09/DS240911JA_E220-900T22Sv1_Rev2.1.1.pdf
- 16×26×3mm, 1.27mm pitch 半田端子(手はんだ可)
- 1,2,3 AGND / 4 GND / 5 M0 / 6 M1 / 7 RXD / 8 TXD / 9 AUX / 10 VCC / 11 GND / 12 SWDIO / 13 SWGND / 14 SWCLK / 15 VDD(内部LDO出力) / 16–18 NC / 19 GND / 20 AGND / 21 ANT / 22 AGND
- VCC 3.1–5.5V(v1), TX ~43mA@13dBm, 最大電流 ~300mA(定格欄), RX 8.2mA
- 送信電力最大13dBm(ARIB STD-T108)。UART 3.3V TTL（5V不可）
- M0/M1 内部弱PU（浮き=High=モード3 設定/DeepSleep → 送信しない）
- 既定: addr 0x0000, 9600 8N1, 13dBm
- 技適: 工事設計認証 001-P01730。**認証されたアンテナのみ使用可**、EIRP≤16dBm→利得≤3dBi。DragonTorch DTA-L91xx系(SMA-J, 2–3dBi)。正式な認証アンテナ一覧は販売元で要確認 [未確認]
- 価格: R2版 1,793円（マルツ M0366-1835 / スイッチサイエンス 10453, 2026-12-02）

## USBLC6-2SC6 [確認済: ST DS4260]
- SOT-23-6: 1 I/O1, 2 GND, 3 I/O2, 4 I/O2, 5 VBUS, 6 I/O1 / 3.5pF max / 15kV air

## AZ1117CH-3.3TRG1（r0.2 採用, 秋月 116155） [確認済: Diodes DS36676 Rev.5-2]
- SOT223(H): 1 ADJ/GND, 2 OUTPUT(タブ), 3 INPUT → **AMS1117-3.3 と同一ピン配置**
- Note 4: 低ESRセラミックコンデンサ対応、出力C ESR <20Ω・**最小10µF**（本設計 VDD 側 10µF×3 + 0.1µF×4）
- ドロップアウト 1.2V（秋月表記）, 出力1.35A, 入力最大15V（秋月表記）, Iq 4mA, 精度±1%

## AMS1117-3.3 SOT-223 [一部確認]（r0.1。WOBC LoRa の採用品）
- ドロップアウト 1.3V typ @1A（0.5Aで~1.05V [未確認]）、電流制限 ≥1A、Iq ~3mA
- 出力C: タンタル10µF以上 or ESR≤0.5Ω が安定条件。**MLCC単体は非推奨**→ 22µF MLCC + 直列抵抗 or タンタル採用を検討
- θJA SOT-223 ~ 90–225°C/W(実装依存)

## SMAメス 基板端 (秋月 113195, S-063-49) [確認済]
https://akizukidenshi.com/catalog/g/g113195/ 180円, 1.6mm基板用, 4脚で基板を挟む, 6.35mm角

## USB-A オス (秋月 102236, Chang Enn USB-4AM103AS) [寸法要再確認]
https://akizukidenshi.com/goodsaffix/USB-4AM103.pdf 50円, 直角THT, 4ピン φ0.93穴, ピン間 2.5/2.0/2.5mm（外側7.00mm, 内側2.00mm）, シェル脚2

## PGB1010603 (0603 ESDサプレッサ) [未確認: 0.06pF typ, trigger 500V]
