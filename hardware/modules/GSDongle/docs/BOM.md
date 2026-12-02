# GSDongle 部品表（手はんだ組立・PCBA なし）

`tools/make_outputs.py` が `tools/design.py` から自動生成（手編集しない）。価格は 2026-12-02 確認（秋月=税込, DigiKey=1個単価 USD を 1 USD=150 円で換算）。在庫・価格は発注時に要再確認。

## 秋月

| 品番 | 型番 | 値 | 部品番号 | 数/台 | 入数 | パック価格 | 5台分 パック数 | 5台分 小計(円) |
|---|---|---|---|---|---|---|---|---|
| [113161](https://akizukidenshi.com/catalog/g/g113161/) | Murata GRM188R6YA106MA73 10uF 35V X5R | 10u | C1 C2 C4 C7 | 4 | 10 | ¥150 | 2 | 300 |
| [116143](https://akizukidenshi.com/catalog/g/g116143/) | Murata GCM188L81H104KA57 0.1uF 50V X8L | 100n | C3 C5 C6 C8 | 4 | 40 | ¥110 | 1 | 110 |
| [106421](https://akizukidenshi.com/catalog/g/g106421/) | OptoSupply OSG80805C1C 黄緑 570nm | PWR(YG) | D1 | 1 | 10 | ¥100 | 1 | 100 |
| [106420](https://akizukidenshi.com/catalog/g/g106420/) | OptoSupply OSY50805C1C 黄 590nm | STAT(Y) | D2 | 1 | 10 | ¥100 | 1 | 100 |
| [106419](https://akizukidenshi.com/catalog/g/g106419/) | OptoSupply OSR50805C1C 赤 625nm | ERROR(R) | D3 | 1 | 10 | ¥150 | 1 | 150 |
| [106422](https://akizukidenshi.com/catalog/g/g106422/) | OptoSupply OSO50805C1C 橙 605nm | RESET(O) | D4 | 1 | 10 | ¥100 | 1 | 100 |
| [102236](https://akizukidenshi.com/catalog/g/g102236/) | Chang Enn USB-4AM103AS | USB_A_Plug | J1 | 1 | 1 | ¥50 | 5 | 250 |
| [113195](https://akizukidenshi.com/catalog/g/g113195/) | COSMTEC S-063-49 | SMA | J2 | 1 | 1 | ¥180 | 5 | 900 |
| [130343](https://akizukidenshi.com/catalog/g/g130343/) | KOA RK73B1JTTD220J 22R | 22 | R1 R2 | 2 | 100 | ¥150 | 1 | 150 |
| [130355](https://akizukidenshi.com/catalog/g/g130355/) | KOA RK73B1JTTD103J 10k | 10k | R3 R4 R5 | 3 | 100 | ¥150 | 1 | 150 |
| [130349](https://akizukidenshi.com/catalog/g/g130349/) | KOA RK73B1JTTD471J 470R | 470 | R6 R7 R8 R9 | 4 | 100 | ¥150 | 1 | 150 |
| [114888](https://akizukidenshi.com/catalog/g/g114888/) | TVAF06-A020B-R | RESET/BOOT | SW1 SW2 | 2 | 5 | ¥110 | 2 | 220 |
| [117493](https://akizukidenshi.com/catalog/g/g117493/) | Espressif ESP32-C3-WROOM-02-N4 | ESP32-C3-WROOM-02-N4 | U1 | 1 | 1 | ¥440 | 5 | 2,200 |
| [116155](https://akizukidenshi.com/catalog/g/g116155/) | Diodes AZ1117CH-3.3TRG1 | AZ1117CH-3.3 | U3 | 1 | 1 | ¥30 | 5 | 150 |

小計: 1台分 1,970 円 / 5台分 5,030 円

## DigiKey

| 品番 | 型番 | 値 | 部品番号 | 数/台 | 入数 | パック価格 | 5台分 パック数 | 5台分 小計(円) |
|---|---|---|---|---|---|---|---|---|
| [490-1427-1-ND](https://www.digikey.jp/ja/products/detail/murata-electronics/GRM1885C1H101JA01D/586921) | Murata GRM1885C1H101JA01D 100pF C0G | 100p | C9 | 1 | 1 | $0.121 | 5 | 91 |
| [F2594CT-ND](https://www.digikey.jp/ja/products/detail/littelfuse-inc/PGB1010603MR/715755) | Littelfuse PGB1010603MR | PGB1010603 | D5 | 1 | 1 | $1.309 | 5 | 982 |
| [MF-NSMF050-2CT-ND](https://www.digikey.jp/ja/products/detail/bourns-inc/MF-NSMF050-2/662808) | Bourns MF-NSMF050-2 | 0.5A | F1 | 1 | 1 | $0.440 | 5 | 330 |
| [296-26947-1-ND](https://www.digikey.jp/ja/products/detail/texas-instruments/TPS3820-33DBVR/1671585) | TI TPS3820-33DBVR | TPS3820-33DBVR | U4 | 1 | 1 | $1.518 | 5 | 1,138 |
| [497-5235-1-ND](https://www.digikey.jp/ja/products/detail/stmicroelectronics/USBLC6-2SC6/1040559) | ST USBLC6-2SC6 | USBLC6-2SC6 | U5 | 1 | 1 | $0.594 | 5 | 446 |

小計: 1台分 597 円 / 5台分 2,987 円

## マルツ

| 品番 | 型番 | 値 | 部品番号 | 数/台 | 入数 | パック価格 | 5台分 パック数 | 5台分 小計(円) |
|---|---|---|---|---|---|---|---|---|
| [M0366-1835](https://www.marutsu.co.jp/pc/i/3661835/) | Clealink E220-900T22S(JP) R2 | E220-900T22S(JP) | U2 | 1 | 1 | ¥1,793 | 5 | 8,965 |

小計: 1台分 1,793 円 / 5台分 8,965 円

## 任意（基板外）

| 購入先 | 品番 | 品名 | 価格 | 備考 |
|---|---|---|---|---|
| 秋月 | [117618](https://akizukidenshi.com/catalog/g/g117618/) | アンテナ 920MHz 3dBi SMA-P (DragonTorch DTA-L9101-C / TX915-JKS-20) | ¥715 | E220の認証アンテナ一覧に含まれるか要確認（R2） |

## 合計（部品のみ, 送料・基板代別）

| | 1台分 | 5台分 | 5台分の1台あたり |
|---|---|---|---|
| 秋月 | 1,970 | 5,030 | 1,006 |
| DigiKey | 597 | 2,987 | 597 |
| マルツ | 1,793 | 8,965 | 1,793 |
| **部品合計** | **4,360** | **16,982** | **3,396** |

- 1台分は最小パック単位で購入した場合（抵抗100個入など）の金額。
- 基板（JLCPCB 4層, PCBA なし）と各社送料は `docs/procurement_cost.md` を参照。
