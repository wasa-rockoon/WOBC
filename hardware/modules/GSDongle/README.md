# GSDongle — WOBC USB LoRa 簡易地上局ドングル

ESP32-C3-WROOM-02 + E220-900T22S(JP) を USB-A オス一体の 40×28mm 4層基板に載せた、WOBC 互換の小型地上局。
PC から USB Serial/JTAG 経由で WOBC SerialBus（util.py 互換）として見え、LoRa で受信した WCPP パケットに RSSI(`Ss`) を付けて流す。
**AI（Claude Code）がスクリプトで回路図・PCB・製造データを生成**した設計。人手で KiCad を編集せず、`tools/design.py` を直して再生成する。

![top](out/render_3d_iso.png)

| 項目 | 内容 |
|---|---|
| MCU | ESP32-C3-WROOM-02-N4（下面, PCBアンテナ, USB Serial/JTAG） |
| LoRa | E220-900T22S(JP) R2（上面, 920MHz, 13dBm, 技適 001-P01730） |
| 電源 | USB バスパワー 5V → PTC 0.5A → AZ1117CH-3.3（WOBC LoRa の AMS1117-3.3 とピン互換, MLCC 安定品） |
| リセット | TPS3820-33 + RESET SW + RESET LED（WOBC ESP32Core 準拠）, BOOT SW(GPIO9) |
| 表示 | PWR(黄緑) / STAT(黄, パケット) / ERROR(赤) / RESET(橙) |
| コネクタ | USB-A オス（秋月 102236）, SMA メス基板端（秋月 113195） |
| 基板 | r0.2: 40×28mm, 4層 1.6mm 1oz, 両面実装, **PCBA なし・全部品手はんだ**（手はんだ用パッド, R/C 0603 以上, 底面端子部品なし） |
| 調達 | 秋月電子（店舗/通販）中心 + DigiKey + E220 のみマルツ → `docs/BOM.md` |
| ファーム | `src/modules/GSDongle`, `pio run -e GSDongle`（**LoRa 送信は起動時無効**） |

## ディレクトリ
| パス | 内容 |
|---|---|
| `GSDongle.kicad_pro/_sch/_pcb` | KiCad 9 プロジェクト（生成物） |
| `tools/` | 生成・検証スクリプト（下記） |
| `fab/` | 製造データ: `GSDongle_gerber.zip`（Gerber+Excellon, JLCPCB に基板のみ発注）, `GSDongle_bom.csv`（手はんだ用 BOM） |
| `out/` | 回路図PDF, 組立図 `assembly_top/bottom.svg`, 層別PDF(`pcb_layers/`), ERC/DRCレポート, レンダ画像, STEP, `check_si.txt` |
| `docs/` | 部品表 `BOM.md`, 部品データ要点, 設計計算, 調達・費用, はんだ付け手順, 初回通電・互換試験 |
| `SPEC.md / DECISIONS.md / STATE.md / TODO.md / DESIGN_LOG.md` | 要求仕様 / 設計判断と根拠 / 進捗 / 残作業 / 設計記録 |

## 再生成手順
```
python tools/make_lib.py          # ローカルライブラリ（E220シンボル, USB-A / ESP32手はんだfp）
python tools/make_3d.py           # 簡易3Dモデル
python tools/build_sch.py         # 回路図 + ERC + ネットリスト照合（design.py と機械比較）
bash tools/pcbcheck.sh            # PCB 生成（out/GSDongle.ses を再利用）+ ゾーン塗り + DRC 要約
bash tools/pcbcheck.sh --reroute  # Freerouting で自動配線をやり直す場合（結果は実行毎に変わる）
"C:/Program Files/KiCad/9.0/bin/python.exe" tools/check_si.py   # RF/USB/電源/アンテナ禁止域の幾何検証
python tools/make_outputs.py      # Gerber/BOM(docs/BOM.md)/組立図/レポート/PDF/画像/STEP
```
必要環境: KiCad 9.0.x, Python 3, (自動配線時) Java 21 + Freerouting 2.1（`%LOCALAPPDATA%/GSDongleTools`）。

## 検証状況（2026-12-02, r0.2 手はんだ版）
- ERC: 0 / DRC: 0 エラー 0 警告 / 未配線 0 / 回路図-PCB 整合 0（`out/erc.rpt`, `out/drc.rpt`）
- ネットリスト: design.py の全ネット・全フットプリントと一致
- RF 50Ω CPWG・USB 90Ω・アンテナ禁止域: `out/check_si.txt` PASS
- ファーム: ESP32-C3 ビルド成功（Flash 23%, RAM 9.9%）
- **実機未検証**。発注前確認事項と残存リスクは `TODO.md` / `DECISIONS.md` を参照。
