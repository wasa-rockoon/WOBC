# GSDongle 初回通電・機能試験手順書

**無線送信は初期状態で無効**（ファーム既定 `GSD_LORA_TX_DEFAULT=0`）。送信試験は技適認証アンテナを接続し、
電波法・周辺への影響を確認したうえで、責任者の許可を得て実施すること。アンテナ無しで送信しないこと。

## 0. 準備
- USB 電流計付きハブ / USB 電流チェッカー（推奨: 電流制限付き電源 5.0V/0.3A）。
- PC: PlatformIO（WOBC リポジトリ）, Python 3 + pyserial（`src/library/wcpp/python/util.py` 用）。

## 1. 初回通電（ファーム無し）
1. 電流制限 5.0V / 100mA の電源（または USB 電流チェッカー）から J1 に給電。
2. 確認項目:
   | 項目 | 期待値 | NG時 |
   |---|---|---|
   | 突入後の定常電流 | 20–60 mA（ESP32 ROM/未書込, E220 モード3） | 100mA超は即停止→短絡確認 |
   | VBUS（C1） | 4.75–5.25 V | F1 |
   | VDD（C2/TP） | 3.30 V ±3% | U3 向き/はんだ |
   | PWR LED(D1) | 点灯 | D1 向き |
   | RESET LED(D4) | 一瞬点灯後消灯（TPS3820 25ms） | U4 |
   | U3 AZ1117C 温度 | 手で触れて熱くない | — |
3. E220 M0/M1（U1 IO4/IO0 = テスターで E220 pin5/6）: **3.3V（モード3=送信しない）** であること。

## 2. USB 認識
1. PC に接続。デバイスマネージャ（Windows）で「USB シリアル デバイス (COMx)」「USB JTAG/serial debug unit」が出ること。
   （ESP32-C3 内蔵 USB Serial/JTAG, VID 303A PID 1001）
2. 出ない場合: BOOT(SW2) を押しながら RESET(SW1) → BOOT 離す（ダウンロードモード）で再確認。D+/D- の向き・USBLC6 を確認。

## 3. ファーム書込み
```
pio run -e GSDongle -t upload
```
- USB Serial/JTAG で自動リセット書込み。失敗時は手動ダウンロードモード（上記）。
- 書込後 STAT LED(D2) がパケットごとに点滅、ERROR LED(D3) は起動中点灯→消灯。

## 4. WOBC 互換性（SerialBus / util.py）
```
python src/library/wcpp/python/util.py -p COMx -b 115200
```
1. ユニット 0x64 から `main` の log パケット（`#`）が 10 秒毎に表示される。
2. LoRa コンポーネント 0x10 の status テレメトリ `S`（Ch, Sf, Bw, Te=0, Rx, Tx, Ce, Ok=1, Bd=115200）が 5 秒毎に表示される。
   - コマンドはホスト（USB 側, ローカルパケット）からのみ受理。LoRa 経由で届いたコマンドは無視される（遠隔からの送信許可を防止）。
   - `Ok=0` の場合: E220 UART 結線（IO2→E220 RXD, IO1←E220 TXD）, AUX, M0/M1 を確認。
3. 既存 GS と同様にパケットツリーが表示されること（チェックサム付き SerialBus フレーム互換）。

## 5. LoRa 受信試験（送信不要）
1. 既存の WOBC LoRa ノード（Tracker / LoRa モジュール, Ch=3, SF9/125kHz）を送信状態にする。
2. GSDongle 側 util.py に相手ユニットのパケットが **`Ss`（RSSI, dBm）付き** で表示されること。
3. 相手ノードとの距離・減衰器で RSSI が変化すること。`Ce`（チェックサムエラー）が増えないこと。
4. 誤パケット試験: 異なるチャネル設定の送信 → 受信されないこと。

## 6. LoRa 設定変更
util.py REPL（`-r`）でコマンド送信:
```python
p = Packet.command(ord('c'), 0x10)          # ローカルコマンド (origin=dest=0), LoRa component 0x10
p.entries.append(Entry('Ch').set_int(5))
send(p)
# 送信許可: Packet.command(ord('e'), 0x10) + Entry('En').set_int(1)
```
（`util.py -r` は `.command` ファイル経由で、別ウィンドウで動作中の util.py が COM ポートへ送出する）
- status `S` の Ch が 5 に変わること。元に戻す（Ch=3）。

## 7. LoRa 送信試験（許可を得てから）
1. 技適認証アンテナ（≤3dBi, SMA-J）を J2 に接続。
2. `e` コマンド（En=1）で送信許可 → status `Te=1`。
3. `s` コマンド（Pa=送信パケット）→ 相手ノードで受信、status `Tx` 増加。
4. 試験後 `e` (En=0) または再起動で送信無効に戻ることを確認。

## 8. 異常系
- TX 無効状態で `s` → error パケット `lrTX`、ERROR LED 点滅、送信されない（相手側で受信なし）。
- E220 未実装/断線 → 起動時 `lrCF` error, `Ok=0`。
- RESET(SW1) → RESET LED 点灯、再起動。BOOT+RESET → ダウンロードモード。
