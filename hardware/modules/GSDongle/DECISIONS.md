# DECISIONS — 設計判断と根拠

凡例: [確認済]=データシート等で確認 / [未確認]=要実機・要資料確認

## D0 ツール選定 (Phase0)
- KiCad 9.0.3 (既存インストール) の `kicad-cli` と同梱 python の `pcbnew` API を採用。回路図は自作ジェネレータ `tools/gen_sch.py`（S式直接生成、ラベル接続）、PCBは `tools/gen_pcb.py`。
  - 理由: 追加インストール不要・管理者権限不要・依存ゼロ。生成物を決定論的UUIDで回路図↔PCBリンクし、`kicad-cli pcb drc --schematic-parity` で整合性を機械検証できる。
- KiCad IPC API(kipy): GUI起動が前提のため不採用。kicad-sch-api: 依存追加と仕様追従リスクに対し利点小 → 不採用。
- Freerouting: Java未導入。ネット数が少なく（約25）重要配線は手動指定が必須のため、スクリプトによる座標指定配線で十分 → 不採用（必要時にポータブルJRE導入を再検討）。
- kicad-happy / specs-to-pcb / KiCad-Buddy: 本規模ではトークン・保守コストに見合わず未導入。独立レビューはサブエージェント＋自作チェックスクリプトで実施。
- Phase0試験（`phase0/`）: 回路図生成, ERC 0, PCB生成・配置・配線・GNDゾーン, DRC 0 (parity含む), Gerber/ドリル, 3Dレンダ, 回路図PDF すべて成功。

## D1 既存資産の調査結果（Phase1）
| 資産 | 内容 | GSDongleでの扱い |
|---|---|---|
| ESP32Core (components) | ESP32-S3-WROOM-1, USB-C, TPS3820(EN監視+RESET SW→MR), RESET LED(EN), STAT/ERROR LED 470Ω 0805, ESD9B5.0ST5G×3, CAN | MCUのみC3に置換。TPS3820/LED/抵抗値/ネット名パターンを継承 |
| LoRa (components/modules) | E220-900T22S(JP), VCC=VDD(3.3V, AMS1117), M0/M1/AUX/TX/RX直結, 100pF DCカット, ESD9B5, XA17 RFスイッチ, SMA_aki | 1アンテナ構成としてRFスイッチのみ削除。直結・100pF・ESD・SMA_akiを継承 |
| GS module | ESP32-S3, SerialBus over USB CDC, WatchIndicator(STAT=packetCount, ERROR=errorCount), Telemeter(WiFi) | ファーム構成を継承 |
| ライブラリ | WOBCLibrary(E220 fp, SMA_aki, TVAF06スイッチ, TPS3820 sym), RF_Module_additional(E220 sym) | 再利用 |
| 命名規約 | 電源 VDD(3.3V)/VBUS/GND、部品番号100番台、LCSCフィールド | 踏襲 |

既存資産の問題点（変更せず記録のみ）:
- `E220::BW::BW500kHz = 0x10`（0b10の誤記と思われる）。
- `E220::setSerialBaudRate` の 57600 が 0b100（正しくは 0b110）。
- ESP32版 `lora.cpp` は送信のみ・受信処理なし。RP2040版 `rplora.cpp` は受信＋チェックサム＋Ss付与のみで送信なし。
- WOBCシンボル E220 の ANT ピン属性が power_in（RFピンとして不適切）。
- E220 データシート上 pin15=VDD(内部LDO出力), pin10=VCC。WOBCはVCC(10)に3.3V供給（v1.x下限3.1V以内で可）。
- 既存 env:GS は IMU ライブラリ欠如でビルド失敗（既存問題）。
- Telemeter.cpp にWi-Fi資格情報がハードコードされている（既存。GSDongleでは使用しない）。

## D2 主要部品選定（Phase2）
| 機能 | 選定 | 根拠 / WOBC準拠 |
|---|---|---|
| MCU | ESP32-C3-WROOM-02-N4 | 要求の第一候補。キャスタレーション端子で手はんだ可（C3-MINI-1はLGAのため不可）。PCBアンテナで将来Wi-Fi可。EPADは任意はんだ（DS v1.7）→ 未はんだ前提、銅箔＋サーマルビアは残す |
| LoRa | E220-900T22S(JP) R2 | 要求指定・WOBC LoRaと同一。VCC(10)=VDD 3.3V（WOBC準拠） |
| LDO | AMS1117-3.3 SOT-223 | **WOBC LoRaモジュールと同一**。入出力10µF MLCC（WOBC準拠）。※DSはタンタル推奨→残存リスクR3 |
| リセット | TPS3820-33DBVR + RESET SW(MR) + RESET LED | **WOBC ESP32Core と同一構成**。WDI未接続でWD無効（TI DS確認済） |
| USB ESD | USBLC6-2SC6 (SOT-23-6) | WOBCのESD9B5.0ST5G(SOD-882)は底面端子のため手はんだ不可→置換 |
| 過電流 | 1206 PTC 0.5A | WOBC GSのPolyfuse 1206踏襲 |
| USB-A | Chang Enn USB-4AM103AS（秋月102236, 50円） | 直角THT 4ピン＋シェル脚2（はんだ固定）で機械強度確保 |
| SMA | S-063-49（秋月113195）+ WOBC SMA_aki fp | WOBCのSMA_aki footprintと寸法整合（1.6mm基板用4脚） |
| RF保護 | 100pF直列(C0G) + PGB1010603 シャント | WOBC LoRaのトポロジ（100p＋ESD）を維持。ESD9B5→0603ポリマーESDに置換（手はんだ可, 低容量）[PGB仕様は未確認] |
| ボタン | TVAF06-A020B-R ×2 | WOBCLibrary既存 |
| LED | 0805, 470Ω, GPIO→R→LED→GND | WOBC ESP32Core準拠。PWR/STAT/ERROR/RESET |
| USB直列R | 22Ω 0603 | Espressif HWガイドライン「22–33Ω予約」 |

### GPIO割当（配線トポロジから決定）
IO0=LoRa_M1, IO1=LoRa_RTX(E220 TXD→MCU RX), IO2=LoRa_TRX(MCU TX→E220 RXD, 10kPU), IO3=LoRa_AUX, IO4=LoRa_M0,
IO5=NC, IO6=LED_STAT, IO7=LED_ERROR, IO8=10kPU, IO9=BOOT(10kPU+SW), IO10=NC, IO18/19=USB D-/D+, IO20/21=TP(U0RXD/U0TXD)
- IO2(ストラップ, 起動時High必須)にはE220の**入力**(RXD)を接続しPUでHighを保証。E220出力(TXD/AUX)はストラップに接続しない。
- IO21(U0TXD, ROMログ出力)はE220に接続しない（ログがE220へ流入し設定破壊・誤送信の恐れ）。
- 起動時 IO0/IO4 はハイインピーダンス→E220内部PUで M0=M1=1（モード3）→**電源投入〜ファーム初期化まで無線送信なし**。

## D3 基板寸法とレイヤ配置（Phase4方針）
- **40×28mm**（目標40×24から幅+4mm）。理由: E220(端子込み幅19mm)と ESP32アンテナ部(約6mm)を重ねず、
  かつE220 ANTパッドからの50Ω引出し・DCカット・ESD用に2mmの帯が必要。24mmではアンテナ禁止域にE220パッドが侵入する。
- 上面(L1): USB-A, E220, SMA, LED, RESET/BOOT ボタン（USB 側の空き領域）。下面(L4): ESP32-C3, 電源, リセットIC, プルアップ。RFはL1/L2基準（要求通り）。
  USB差動はESP32が下面のためL4/L3基準（L3はGNDベタ＋電源配線）。
- ESP32アンテナ: 基板長辺端(Y=0)に密着、X15–33×Y0–6を全層キープアウト。E220パッドとの間1mmにM0配線1本のみ通す。


## D4 自動配線方式（Phase4）
- 重要配線（RF/USB/電源幹線/M0/M1）は手配線しロック。残りを Freerouting。GND は DSN から除外し、各 GND パッドのビア位置を
  配線前に八角形キープアウトで予約 → 配線後にビア化。予約がパッドに掛かると Freerouting がそのネットを黙って無視するため干渉検査を実施。
- Freerouting の結果は非決定的 → `out/GSDongle.ses` を保存し再利用。残差は `routes.postfix` で決定論的に修正。

## D5 独立レビュー（サブエージェント, 2026-12-02）と対応
| # | 重要度 | 指摘 | 対応 |
|---|---|---|---|
| 1 | CRITICAL | USB-A フットプリントの信号ピンピッチ誤り（図面: 外側7.00/内側2.00 → 2.5/2.0/2.5、実装は2.0等ピッチ） | **修正**（パッド1/4を±3.5mm）。図面を自分で再確認。DRC/整合 0 再確認 |
| 2 | MAJOR | `E220::begin()` が設定前に NORMAL モードへ遷移 → UART 起動時のグリッチで TX ゲートを迂回し得る | **修正**: M0/M1 を先に High（モード3）、UART 起動、設定後に NORMAL。ボーレート変更は必ずモード3で |
| 3 | MAJOR | 実行時再設定で RX 残留→比較失敗→ボーレート不整合で通信断 | **修正**: RX 排出・3回リトライ・REG0 読戻しで実ボーレートに追従・busy 待ちにタイムアウト |
| 4 | MINOR | LoRa 受信したコマンドが自身の onCommand に届く（遠隔から TX 有効化可能） | **修正**: ホスト（local / 自ユニット発）からのコマンドのみ受理 |
| 5 | MINOR | 送信長チェック off-by-one（長さバイト分） | **修正**: size+2 ≤ 200 |
| 6 | MINOR | Ch/SF/BW 未検証 | **修正**: DS(REG0/REG2) の組合せで検証（BW125: SF5-9/CH0-37, 250: SF5-10/CH0-36, 500: SF5-11/CH0-30） |
| 7 | MINOR | タスクスタック 4KB が窮屈 | **修正**: 6KB |
| 8 | MINOR | 将来 Wi-Fi: E220 がアンテナ端から約2mm（Espressif 推奨5mm）、C4/C5 がアンテナ角付近 | 残存リスク R5（Wi-Fi は現行未使用） |
| 9 | MINOR | AMS1117 出力 MLCC のみ | 残存リスク R3（WOBC 準拠、通電試験で発振確認） |
| 10 | MINOR | 突入: LDO 後段 ~30µF を電流制限で充電（USB 規格の 10µF/50µC 相当を超える計算） | 残存リスク R4 |
| 11 | MINOR | USBLC6 VBUS ピンに 100nF なし | 未対応（ピンが差動ペア間で配置不可）。R6 として記録 |
| 12 | MINOR | E220 デカップリングが約4mm | C8(100nF) をパッド側に入替 |
| 13 | MINOR | ドキュメント不整合（D3 ボタン面、USB ピッチ） | 修正 |
| 14 | MINOR | EPAD サーマルビア 0.2mm 径、EPAD は後からはんだ付け不可 | R7 として記録（JLCPCB 4層の最小穴径内, 追加費用要確認） |

## D6 手はんだ組立・秋月/DigiKey 調達への変更（r0.2, 2026-12-02 ユーザー指示）
指示: JLCPCB は基板のみ（PCBA なし）、全部品を手はんだ、部品はなるべく秋月（実店舗）か DigiKey。BOM を出す。
| 項目 | r0.1 | r0.2 | 理由 / WOBC との関係 |
|---|---|---|---|
| 受動部品フットプリント | KiCad 標準 0603/1206 | `*_HandSolder`（パッド延長） | こて先を当てやすくする。R1/R2・R6–R9・LED・U4 は隣接部品とのすき間が取れず標準パッド（いずれも 0603/0805/SOT-23 で手はんだ可） |
| USBLC6 | SOT-23-6 | SOT-23-6_Handsoldering | 同上 |
| LDO | AMS1117-3.3（LCSC） | **AZ1117CH-3.3TRG1（秋月 116155）** | AMS1117 は秋月に無い。同一ピン配置(1 GND/2 OUT タブ/3 IN)で、DS36676 Note4 が低ESR MLCC 対応・出力10µF以上を明記 → R3 を軽減。回路は WOBC と同一 |
| タクトスイッチ | TVAF06（入手先未定） | **TVAF06-A020B-R 秋月 114888** | WOBC 既存部品のまま入手先確定（R9 解消） |
| LED | LCSC KENTO/LiteOn | 秋月 OptoSupply 2012（黄緑/黄/赤/橙） | 緑は InGaN(Vf≈3V)だと 3.3V・470Ω でほぼ点かないため **黄緑(AlGaInP)** を採用 |
| R/C | LCSC | 秋月 KOA RK73B / Murata GRM・GCM | 10µF は 35V X5R（VBUS 側の DC バイアス低下を抑える）、0.1µF は X8L（F特性品は不採用） |
| 100pF C0G, TPS3820, USBLC6, PGB1010603, ポリスイッチ | LCSC/DigiKey | **DigiKey** | 秋月に該当品なし。ポリスイッチは Bourns MF-NSMF050-2（1206, 0.5A hold） |
| E220 | スイッチサイエンス | **マルツ M0366-1835**（ユーザー指定） | 秋月は評価ボードのみ・DigiKey 取扱なし。同価格 1,793円。通販即納0のため秋葉原/浜松営業所在庫か取寄品 M0365-6198（2,040円） |
| 配置・配線 | — | LED 抵抗を 180° 回転しアノード直結、R4/R5 を 180° 回転、U4 GND・AUX・LED_ERROR・IO8 を手配線、VUSB ビアを USBLC6 パッド外へ | パッド拡大に伴う干渉解消。Freerouting はキープアウトがパッドから 0.25mm 未満だとネットを黙って捨てる → 予約領域の判定を 0.1→0.25mm に |
| 製造出力 | Gerber + pos + BOM(LCSC) | Gerber（ペースト層なし）+ 手はんだ BOM + 組立図 SVG | PCBA・ステンシル不要 |
- 費用: 部品 3,396 円/台（5台）+ 基板 → 約 3,600–3,800 円/台で目標 3,500 円を超過（`docs/procurement_cost.md` に削減案）。
- E220 本体端: WOBC fp の Fab 外形（x=32.15）と簡易3Dモデル（x=32.65）が 0.5mm 食い違う。どちらでも LED 表示(P/S/E/R)が隠れない位置に置いた。

## 残存リスク（実機で要確認）
- R1 USB-A プラグ寸法・向きは図面読取（実物照合必須、VBUS/GND 逆接は致命的）
- R2 E220 技適: 認証アンテナ一覧未入手。基板・モジュールは無改造
- R3 LDO + MLCC の安定性 → r0.2 で AZ1117C（MLCC 対応を明記）に変更し軽減。通電時に出力波形は確認する
- R4 突入電流（PC ポートの過電流保護が働かないか確認）
- R5 ESP32 Wi-Fi 性能（E220/SMA/C4/C5 が近接、将来機能）
- R6 USBLC6 VBUS 100nF 省略
- R7 ESP32 EPAD 未はんだ（GND は pin9 のみ, DS 上は任意）
- R8 インピーダンスは近似式（JLCPCB 計算機で最終確認）、USB の L3 基準面は VUSB 横断部 0.7mm 欠け
- R9 TVAF06-A020B-R の入手性 → **解消**（秋月 114888, 2026-12-02 在庫あり）
- R10 ファームは実機未試験（E220 設定シーケンス, USB CDC, SerialBus 互換は試験手順書で確認）
- R11 製作費が目標 3,500 円/台を 100–300 円超過（5台, 送料別）。削減案は procurement_cost.md
- R12 LED（OptoSupply 2012）のカソード表示の向きは実物/データシートで確認してから実装
