# STATE（再開用）

更新: 2026-12-02

## 完了
- Phase0: ツールチェーン検証（DECISIONS D0）。`phase0/` 試験基板。Freerouting 2.1.0 + JRE21 ポータブル導入済（%LOCALAPPDATA%/GSDongleTools）
- Phase1: 既存資産調査（D1）。部品データ `docs/parts_facts.md`
- Phase2: 部品選定・GPIO割当（D2）、設計計算 `docs/design_calc.md`
- Phase3: 回路図 ERC 0・ネットリスト照合 OK・可読性改善（`python tools/build_sch.py`）
- Phase4: 配置確定（design.py PLACE 表）。DRC 配置エラー 0。重要配線（RF/USB/電源）手配線＋ロック → Freerouting
- ファーム: `src/modules/GSDongle/`（main.cpp + gsd_lora.h）、`pio run -e GSDongle` ビルド成功（Flash 23%, RAM 9.9%）
- 手順書: `docs/assembly.md`, `docs/bringup_test.md`

- Phase4 完了: DRC 0エラー/0警告, 未配線0, 整合0, check_si PASS（commit 008a32b）
- Phase6 成果物生成済（fab/, out/, README, DESIGN_LOG）（commit 513b309）

## 進行中 / 次
- PCB: `bash tools/pcbcheck.sh [--reroute]`（build_pcb → refill → DRC要約）。
  `--reroute` で Freerouting 再実行、無しなら out/GSDongle.ses を再利用（決定論的）。
  GND は DSN から除外し、GNDビア位置を自動配線前に予約キープアウト→配線後にビア化。ESP32 EPAD 周辺は下面配線禁止。
- 独立レビュー反映済（D5）。
- **r0.2（D6）完了**: PCBA なし・手はんだ・秋月/DigiKey 調達。BOM は `docs/BOM.md` / `fab/GSDongle_bom.csv`（design.py の PROCURE 表から生成）。DRC 0/0, 未配線 0, check_si PASS。
- 残りは人間による発注前確認（TODO.md 末尾）と実機試験（docs/bringup_test.md）

## 環境メモ
- KiCad python: "C:/Program Files/KiCad/9.0/bin/python.exe"、CLI: kicad-cli.exe（9.0.3: `--refill-zones` 無し→ tools/refill.py）
- kicad-cli DRC は `--severity-all`（`--severity error` は無効オプション）
- 通常python 3.14 で gen_sch、KiCad python で gen_pcb。PIL なし（画像切出しは pdftoppm -x -y -W -H）
- pio: ~/.platformio/penv/Scripts/pio.exe
- Python ヒアドキュメント内で `\n` を含む文字列置換は崩れやすい → scratchpad に .py を書いて実行
- Git Bash は `/` で始まる引数を Windows パスに変換する（ネット名 `/LoRa_AUX` 等）→ `MSYS_NO_PATHCONV=1`
- pcbnew: `PCB_VIA.GetWidth()` を層指定なしで呼ぶとアサートでハングする → `GetWidth(pcbnew.F_Cu)`
- 秋月の検索結果は JS 描画。Chrome 上で `fetch('/catalog/goods/search.aspx?search=x&keyword=..&search=search')` と商品ページ `/catalog/g/gXXXXXX/` の HTML 解析で取得可
- Windows はファイル名の大小文字を区別しない（`GSDongle_BOM.csv` と `GSDongle_bom.csv` は同一）
