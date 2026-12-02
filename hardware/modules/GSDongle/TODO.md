# TODO（優先順）

## Phase4 PCB
- [x] 配置 DRC 0（PLACE 表）
- [x] 重要配線（routes.py apply: RF CPWG / USB / VUSB / VBUS / VDD L3 幹線 / M0 エスケープ）
- [x] Freerouting（GND 障害物扱い, モジュール下禁止）結果の DRC/未配線 0 化
- [x] シルク整理（silk_over_copper / silk_overlap 警告、LED名・RST/BOOT・極性・ロゴ）
- [x] 3D: 簡易モデル(GSDongle.3dshapes)割当済 → レンダ確認

## Phase5 検証
- [x] ERC/DRC/parity/ネットリスト照合（スクリプト）
- [x] RF/USB 配線の幾何チェック（幅・ギャップ・基準面連続性・ビア数）
- [x] 干渉（モジュール下面の部品/ビア, SMA・USB 機械）、手はんだアクセス（design_calc.md §9）
- [x] 独立レビュー（サブエージェント1回）→ 指摘修正（DECISIONS D5, commit 22ee5bd）

## Phase6 成果物
- [x] `python tools/make_outputs.py` → fab/(gerber zip, drill, BOM, pos), out/(rpt, pdf, png, step)
- [x] 調達先一覧・費用見積（BOM 品番検証サブエージェント結果を反映）
- [x] はんだ付け手順 / 初回通電・互換試験手順（docs/）
- [x] 設計記録（DESIGN_LOG）・README

## r0.2 手はんだ版（D6）
- [x] 部品を秋月/DigiKey に置換（E220 のみマルツ）、価格・在庫確認（2026-12-02）
- [x] 手はんだ用パッド化 → 配置・配線修正、DRC 0/0、check_si PASS
- [x] BOM（docs/BOM.md, fab/GSDongle_bom.csv）、組立図 SVG、PCBA 用ファイル（pos, paste）廃止

## 要人間確認（発注前）— 残存リスク R1–R12 は DECISIONS.md 末尾
- 製作費が目標超過（約3,600–3,800円/台）→ 削減案の採否（docs/procurement_cost.md）
- LED カソード表示の向き（OptoSupply 2012）
- USB-A プラグ footprint 寸法・ピン向き（図面読取, 実物照合必須）
- LDO 出力の発振確認（r0.2 は MLCC 対応の AZ1117C）
- E220 技適認証アンテナ一覧
- 基板サイズ 40×28（目標 40×24 超過, D3）
- JLCPCB インピーダンス計算機での最終確認（stackup JLC04161H-7628 想定）
