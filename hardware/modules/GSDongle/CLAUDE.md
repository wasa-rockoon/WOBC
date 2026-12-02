# GSDongle — AI設計プロジェクト 恒久指示

- 最優先方針: **既存WOBCの設計（回路パターン・ライブラリ・命名・ファーム構造）を維持する**。逸脱は DECISIONS.md に根拠を書く。
- 再開時はまず `STATE.md` → `TODO.md` を読む。仕様は `SPEC.md`、設計判断は `DECISIONS.md`。
- KiCad成果物はスクリプトで生成する（`tools/`）。手編集せず、`tools/design.py`（部品・ネット定義の単一ソース）を直して再生成。
- 巨大な .kicad_* を全文読まない。`tools/netsum.py`, `tools/report.py` 等で必要部分だけ抽出。
- KiCad Python: `"C:/Program Files/KiCad/9.0/bin/python.exe"`、CLI: `kicad-cli.exe`（同ディレクトリ）。
- 既存モジュール/共有コンポーネントのソースは変更しない。ファームは `src/modules/GSDongle/` 内（ヘッダオンリー）に置く。
- 無線送信はデフォルト無効。push/merge/発注は人間の承認が必要。
