#!/usr/bin/env python3
"""GSDongle — single source of truth: parts, nets, schematic placement, PCB placement.

Net naming follows WOBC conventions (VDD=3.3V, VBUS, GND, VUSB=connector side, /LoRa_TRX = MCU TX -> E220 RXD,
/LoRa_RTX = E220 TXD -> MCU RX, RESET = EN). Reference designators start at 1 (module level).
Board coordinates: mm, origin top-left, X to SMA end, Y down. Board 40 x 28 (see DECISIONS D3).
"""

PROJECT = 'GSDongle'
BOARD_W, BOARD_H = 40.0, 28.0

R0603 = 'Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder'
C0603 = 'Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder'
LED0805 = 'LED_SMD:LED_0805_2012Metric'  # standard 0805 pads (hand-solder pads would push the P/S/E/R legend under the E220)


R0603_STD = 'Resistor_SMD:R_0603_1608Metric'  # standard pads where hand-solder pads do not fit (still 0603)


def R(ref, val, pos, nets, pcb, rot=0, fields=None, fp=R0603, **kw):
    return dict(ref=ref, lib='Device:R', value=val, fp=fp, pos=pos, rot=rot, nets=nets, pcb=pcb,
                fields=fields or {}, **kw)


def C(ref, val, pos, nets, pcb, rot=0, fields=None, **kw):
    return dict(ref=ref, lib='Device:C', value=val, fp=C0603, pos=pos, rot=rot, nets=nets, pcb=pcb,
                fields=fields or {}, **kw)


def F(mpn, supplier, spn='', note=''):
    """Procurement fields. supplier: 秋月 / DigiKey / マルツ; spn: 秋月販売コード / DigiKey品番 / マルツコード."""
    d = {'MPN': mpn, 'Supplier': supplier}
    if spn:
        d['SupplierPN'] = spn
    if note:
        d['Note'] = note
    return d


# ---------------------------------------------------------------- parts
PARTS = [
    # ===== USB / power (schematic block A)
    dict(ref='J1', ref_at=(27.94, 66.04), val_at=(22.86, 99.06), lib='Connector:USB_A', value='USB_A_Plug', fp='GSDongle:USB_A_Plug_ChangEnn_USB-4AM103AS',
         pos=(38.1, 76.2), nets={'1': 'VUSB', '2': 'USB_D-_C', '3': 'USB_D+_C', '4': 'GND', '5': 'GND'},
         fields=F('Chang Enn USB-4AM103AS', '秋月', '102236'), pcb=dict(pos=(4.6, 13.6), rot=0, side='F')),
    dict(ref='F1', lib='Device:Polyfuse', value='0.5A', fp='Fuse:Fuse_1206_3216Metric_Pad1.42x1.75mm_HandSolder', pos=(66.04, 58.42), rot=90,
         nets={'1': 'VUSB', '2': 'VBUS'}, fields=F('Bourns MF-NSMF050-2', 'DigiKey', 'MF-NSMF050-2CT-ND', 'hold 0.5A / trip 1.0A / 13.2V'),
         pcb=dict(pos=(8.4, 17.6), rot=0, side='B')),
    dict(ref='U5', ref_at=(63.5, 81.28), val_at=(78.74, 101.6), lib='Power_Protection:USBLC6-2SC6', value='USBLC6-2SC6', fp='Package_TO_SOT_SMD:SOT-23-6_Handsoldering',
         pos=(73.66, 88.9), nets={'1': 'USB_D-_C', '6': 'USB_D-_C', '3': 'USB_D+_C', '4': 'USB_D+_C', '5': 'VUSB', '2': 'GND'},
         fields=F('ST USBLC6-2SC6', 'DigiKey', '497-5235-1-ND'), pcb=dict(pos=(7.9, 13.6), rot=0, side='B')),
    R('R1', '22', (99.06, 86.36), {'1': 'USB_D+_C', '2': 'USB_D+'}, dict(pos=(11.7, 12.65), rot=0, side='B'), rot=90, fp=R0603_STD,
      fields=F('KOA RK73B1JTTD220J 22R', '秋月', '130343')),
    R('R2', '22', (99.06, 96.52), {'1': 'USB_D-_C', '2': 'USB_D-'}, dict(pos=(11.7, 14.55), rot=0, side='B'), rot=90, fp=R0603_STD,
      fields=F('KOA RK73B1JTTD220J 22R', '秋月', '130343')),
    C('C1', '10u', (81.28, 66.04), {'1': 'VBUS', '2': 'GND'}, dict(pos=(6.6, 21.8), rot=90, side='B'),
      fields=F('Murata GRM188R6YA106MA73 10uF 35V X5R', '秋月', '113161')),
    dict(ref='U3', ref_at=(95.25, 50.8), val_at=(95.25, 68.58), lib='Regulator_Linear:AMS1117-3.3', value='AZ1117CH-3.3', fp='Package_TO_SOT_SMD:SOT-223-3_TabPin2',
         pos=(101.6, 58.42), nets={'3': 'VBUS', '2': 'VDD', '1': 'GND'}, fields=F('Diodes AZ1117CH-3.3TRG1', '秋月', '116155', 'AMS1117-3.3とピン互換(1 GND/2 OUT=tab/3 IN), MLCC安定(DS36676 Note4)'),
         pcb=dict(pos=(15.5, 23.0), rot=90, side='B')),
    C('C2', '10u', (121.92, 66.04), {'1': 'VDD', '2': 'GND'}, dict(pos=(14.4, 22.2), rot=90, side='B'),
      fields=F('Murata GRM188R6YA106MA73 10uF 35V X5R', '秋月', '113161')),
    C('C3', '100n', (132.08, 66.04), {'1': 'VDD', '2': 'GND'}, dict(pos=(14.4, 24.8), rot=90, side='B'),
      fields=F('Murata GCM188L81H104KA57 0.1uF 50V X8L', '秋月', '116143')),

    # ===== MCU (block B)
    dict(ref='U1', ref_at=(213.36, 76.2), val_at=(213.36, 128.27), lib='RF_Module:ESP32-C3-WROOM-02', value='ESP32-C3-WROOM-02-N4',
         fp='GSDongle:ESP32-C3-WROOM-02_HandSolder', pos=(205.74, 101.6),
         nets={'1': 'VDD', '2': 'RESET', '18': 'LoRa_M1', '17': 'LoRa_RTX', '16': 'LoRa_TRX', '15': 'LoRa_AUX',
               '3': 'LoRa_M0', '4': 'NC', '5': 'LED_STAT', '6': 'LED_ERROR', '7': 'STRAP_IO8', '8': 'BOOT',
               '10': 'NC', '13': 'USB_D-', '14': 'USB_D+', '11': 'U0RXD', '12': 'U0TXD', '9': 'GND', '19': 'GND'},
         fields=F('Espressif ESP32-C3-WROOM-02-N4', '秋月', '117493'), pcb=dict(pos=(27.0, 24.6), rot=90, side='B')),
    C('C4', '10u', (190.5, 63.5), {'1': 'VDD', '2': 'GND'}, dict(pos=(36.4, 6.9), rot=90, side='B'),
      fields=F('Murata GRM188R6YA106MA73 10uF 35V X5R', '秋月', '113161')),
    C('C5', '100n', (200.66, 63.5), {'1': 'VDD', '2': 'GND'}, dict(pos=(38.0, 6.9), rot=90, side='B'),
      fields=F('Murata GCM188L81H104KA57 0.1uF 50V X8L', '秋月', '116143')),
    R('R3', '10k', (154.94, 106.68), {'1': 'VDD', '2': 'LoRa_TRX'}, dict(pos=(7.4, 7.2), rot=90, side='B'),
      fields=F('KOA RK73B1JTTD103J 10k', '秋月', '130355')),
    R('R4', '10k', (165.1, 106.68), {'1': 'VDD', '2': 'STRAP_IO8'}, dict(pos=(36.6, 14.6), rot=0, side='B'),
      fields=F('KOA RK73B1JTTD103J 10k', '秋月', '130355')),
    R('R5', '10k', (175.26, 106.68), {'1': 'VDD', '2': 'BOOT'}, dict(pos=(36.6, 16.4), rot=0, side='B'),
      fields=F('KOA RK73B1JTTD103J 10k', '秋月', '130355')),
    dict(ref='U4', ref_at=(149.86, 142.24), val_at=(149.86, 165.1), lib='WOBCLibrary:TPS3820', value='TPS3820-33DBVR', fp='Package_TO_SOT_SMD:SOT-23-5',
         pos=(157.48, 152.4), nets={'5': 'VDD', '2': 'GND', '1': 'RESET', '3': 'RESET_SW', '4': 'NC'},
         fields=F('TI TPS3820-33DBVR', 'DigiKey', '296-26947-1-ND'), pcb=dict(pos=(36.5, 11.4), rot=90, side='B')),
    C('C6', '100n', (137.16, 152.4), {'1': 'VDD', '2': 'GND'}, dict(pos=(39.25, 11.4), rot=90, side='B'),
      fields=F('Murata GCM188L81H104KA57 0.1uF 50V X8L', '秋月', '116143')),
    dict(ref='SW1', lib='Switch:SW_Push', value='RESET', fp='WOBCLibrary:TVAF06-A020B-R', pos=(185.42, 165.1),
         nets={'1': 'RESET_SW', '2': 'GND'}, fields=F('TVAF06-A020B-R', '秋月', '114888', 'WOBC既存部品'),
         pcb=dict(pos=(39.1, 11.4), rot=90, side='B')),
    dict(ref='SW2', lib='Switch:SW_Push', value='BOOT', fp='WOBCLibrary:TVAF06-A020B-R', pos=(185.42, 180.34),
         nets={'1': 'BOOT', '2': 'GND'}, fields=F('TVAF06-A020B-R', '秋月', '114888', 'WOBC既存部品'),
         pcb=dict(pos=(2.8, 24.4), rot=0, side='F')),
    dict(ref='TP1', lib='Connector:TestPoint', value='U0TXD', fp='TestPoint:TestPoint_Pad_D1.0mm', pos=(241.3, 91.44),
         nets={'1': 'U0TXD'}, in_bom=False, pcb=dict(pos=(29.4, 21.6), rot=0, side='B')),
    dict(ref='TP2', lib='Connector:TestPoint', value='U0RXD', fp='TestPoint:TestPoint_Pad_D1.0mm', pos=(251.46, 91.44),
         nets={'1': 'U0RXD'}, in_bom=False, pcb=dict(pos=(31.3, 21.6), rot=0, side='B')),

    # ===== LoRa / RF (block C)
    dict(ref='U2', ref_at=(345.44, 81.28), val_at=(345.44, 124.46), lib='GSDongle:E220-900T22S_JP', value='E220-900T22S(JP)', fp='WOBCLibrary:E220-900T22S(JP)',
         pos=(340.36, 101.6),
         nets={'10': 'VDD', '15': 'NC', '21': 'LoRa_ANT', '5': 'LoRa_M0', '6': 'LoRa_M1', '7': 'LoRa_TRX',
               '8': 'LoRa_RTX', '9': 'LoRa_AUX', '12': 'NC', '14': 'NC', '16': 'NC', '17': 'NC', '18': 'NC',
               '1': 'GND', '2': 'GND', '3': 'GND', '4': 'GND', '11': 'GND', '13': 'GND', '19': 'GND', '20': 'GND',
               '22': 'GND'},
         fields=F('Clealink E220-900T22S(JP) R2', 'マルツ', 'M0366-1835', '秋月/DigiKeyは単体の取扱なし。通販即納0・秋葉原3/浜松2(2026-12-02)。取寄品 M0365-6198 ¥2,040 も可'),
         pcb=dict(pos=(30.7, 16.5), rot=90, side='F')),
    C('C7', '10u', (325.12, 68.58), {'1': 'VDD', '2': 'GND'}, dict(pos=(7.2, 4.6), rot=0, side='F'),
      fields=F('Murata GRM188R6YA106MA73 10uF 35V X5R', '秋月', '113161')),
    C('C8', '100n', (335.28, 68.58), {'1': 'VDD', '2': 'GND'}, dict(pos=(7.2, 2.6), rot=0, side='F'),
      fields=F('Murata GCM188L81H104KA57 0.1uF 50V X8L', '秋月', '116143')),
    C('C9', '100p', (307.34, 137.16), {'1': 'RF_SMA', '2': 'LoRa_ANT'}, dict(pos=(33.55, 24.6), rot=90, side='F'),
      rot=90, fields=F('Murata GRM1885C1H101JA01D 100pF C0G', 'DigiKey', '490-1427-1-ND')),
    dict(ref='D5', lib='Device:D_TVS', value='PGB1010603', fp=C0603, pos=(289.56, 147.32),
         rot=90, nets={'1': 'GND', '2': 'RF_SMA'},
         fields=F('Littelfuse PGB1010603MR', 'DigiKey', 'F2594CT-ND', 'RF ESD 0.06pF'),
         pcb=dict(pos=(8.4, 2.6), rot=0, side='F')),
    dict(ref='J2', ref_at=(266.7, 129.54), val_at=(266.7, 146.05), lib='Connector:Conn_Coaxial', value='SMA', fp='WOBCLibrary:SMA_aki', pos=(271.78, 137.16),
         nets={'1': 'RF_SMA', '2': 'GND'}, fields=F('COSMTEC S-063-49', '秋月', '113195'),
         pcb=dict(pos=(40.74, 22.6), rot=180, side='F')),

    # ===== Indicators (block D) — WOBC pattern: GPIO -> 470R -> LED -> GND
    R('R6', '470', (45.72, 187.96), {'1': 'VDD', '2': 'LED_PWR_A'}, dict(pos=(38.45, 8.6), rot=0, side='F'), fp=R0603_STD,
      fields=F('KOA RK73B1JTTD471J 470R', '秋月', '130349')),
    dict(ref='D1', lib='Device:LED', value='PWR(YG)', fp=LED0805, pos=(45.72, 195.58), rot=90,
         nets={'2': 'LED_PWR_A', '1': 'GND'}, fields=F('OptoSupply OSG80805C1C 黄緑 570nm', '秋月', '106421', 'AlGaInP Vf~2V (InGaN緑は3.3V/470Rで暗い)'),
         pcb=dict(pos=(35.2, 8.6), rot=0, side='F')),
    R('R7', '470', (71.12, 187.96), {'1': 'LED_STAT', '2': 'LED_STAT_A'}, dict(pos=(38.45, 10.8), rot=0, side='F'), fp=R0603_STD,
      fields=F('KOA RK73B1JTTD471J 470R', '秋月', '130349')),
    dict(ref='D2', lib='Device:LED', value='STAT(Y)', fp=LED0805, pos=(71.12, 195.58), rot=90,
         nets={'2': 'LED_STAT_A', '1': 'GND'}, fields=F('OptoSupply OSY50805C1C 黄 590nm', '秋月', '106420'),
         pcb=dict(pos=(35.2, 10.8), rot=0, side='F')),
    R('R8', '470', (96.52, 187.96), {'1': 'LED_ERROR', '2': 'LED_ERROR_A'}, dict(pos=(38.45, 13.0), rot=0, side='F'), fp=R0603_STD,
      fields=F('KOA RK73B1JTTD471J 470R', '秋月', '130349')),
    dict(ref='D3', lib='Device:LED', value='ERROR(R)', fp=LED0805, pos=(96.52, 195.58), rot=90,
         nets={'2': 'LED_ERROR_A', '1': 'GND'}, fields=F('OptoSupply OSR50805C1C 赤 625nm', '秋月', '106419'),
         pcb=dict(pos=(35.2, 13.0), rot=0, side='F')),
    R('R9', '470', (121.92, 187.96), {'1': 'VDD', '2': 'LED_RESET_A'}, dict(pos=(38.45, 15.2), rot=0, side='F'), fp=R0603_STD,
      fields=F('KOA RK73B1JTTD471J 470R', '秋月', '130349')),
    dict(ref='D4', lib='Device:LED', value='RESET(O)', fp=LED0805, pos=(121.92, 195.58), rot=90,
         nets={'2': 'LED_RESET_A', '1': 'RESET'}, fields=F('OptoSupply OSO50805C1C 橙 605nm', '秋月', '106422'),
         pcb=dict(pos=(35.2, 15.2), rot=0, side='F')),
]

PWR_FLAGS = [('VUSB', (25.4, 43.18)), ('VBUS', (45.72, 43.18)), ('GND', (66.04, 43.18))]

# schematic block frames / titles: (title, x0, y0, x1, y1)
BLOCKS = [
    ('USB / 電源 (USB-A -> PTC -> AZ1117C(AMS1117互換) 3.3V, USBLC6 ESD)', 15, 30, 145, 110),
    ('MCU: ESP32-C3-WROOM-02 (USB Serial/JTAG, TPS3820 リセット監視 [WOBC ESP32Core 準拠])', 130, 35, 265, 190),
    ('LoRa: E220-900T22S(JP) + SMA [WOBC LoRa コンポーネント準拠, RFスイッチ省略]', 265, 35, 410, 165),
    ('表示LED (WOBC: GPIO-470R-LED)', 15, 170, 145, 220),
]

NOTES = [
    ((270.0, 172.0), 'E220: M0/M1は内部プルアップ。MCU起動前は M1=M0=1 (モード3: 設定/スリープ) で送信しない。'),
    ((270.0, 177.0), 'E220 VCC(10)=3.3V (WOBC準拠)。pin15(VDD_LDO)は未接続。技適: 認証アンテナ(<=3dBi)のみ使用可。'),
    ((270.0, 182.0), 'ESP32-C3: GPIO2(LoRa_TRX)/GPIO8 10kプルアップ, GPIO9=BOOT(10kプルアップ+SW)。EPAD(19)はんだ付け任意。'),
    ((270.0, 187.0), 'TPS3820: WDI未接続でウォッチドッグ無効 (TI SLVS165)。RESET LEDはEN Low時点灯 (WOBC ESP32Core準拠)。'),
    ((270.0, 192.0), 'USB D+/D-: 90Ω差動 L4/L3基準, 22Ω直列 (Espressif推奨)。RF: 50Ω CPWG L1/L2基準。'),
]

POWER_NETS = {'GND', 'VDD', 'VBUS'}


def all_nets():
    nets = {}
    for p in PARTS:
        for pin, n in p['nets'].items():
            if n != 'NC':
                nets.setdefault(n, []).append((p['ref'], pin))
    return nets


# ---------------------------------------------------------------- PCB placement (authoritative; overrides part['pcb'])
# ref: (x, y, rot, side)   board mm, origin top-left
PLACE = {
    # top (L1): USB plug, E220, SMA, RF parts, LEDs, buttons, E220 decoupling
    'J1': (4.6, 13.6, 0, 'F'), 'U2': (30.7, 16.5, 90, 'F'), 'J2': (40.74, 22.6, 180, 'F'),
    'C9': (33.55, 24.6, 270, 'F'), 'D5': (33.55, 20.9, 270, 'F'),
    'C7': (8.2, 2.6, 0, 'F'), 'C8': (8.2, 4.4, 0, 'F'),
    'SW1': (3.55, 3.0, 90, 'F'), 'SW2': (2.8, 24.4, 0, 'F'),
    'D1': (35.2, 8.0, 0, 'F'), 'R6': (38.45, 8.0, 180, 'F'),
    'D2': (35.2, 10.5, 0, 'F'), 'R7': (38.45, 10.5, 180, 'F'),
    'D3': (35.2, 13.0, 0, 'F'), 'R8': (38.45, 13.0, 180, 'F'),
    'D4': (35.2, 15.5, 0, 'F'), 'R9': (38.45, 15.5, 180, 'F'),
    # bottom (L4): ESP32, USB ESD/series R, power, reset, pull-ups
    'U1': (24.0, 12.83, 180, 'B'),
    'U5': (7.9, 13.6, 0, 'B'), 'R1': (11.93, 12.65, 0, 'B'), 'R2': (11.93, 14.55, 0, 'B'),
    'F1': (8.4, 17.6, 0, 'B'), 'R3': (7.4, 7.2, 90, 'B'),
    'U3': (21.0, 24.0, 0, 'B'), 'C1': (15.5, 23.0, 270, 'B'), 'C2': (27.6, 21.2, 0, 'B'), 'C3': (27.6, 22.9, 0, 'B'),
    'TP1': (30.3, 21.6, 0, 'B'), 'TP2': (30.3, 23.8, 0, 'B'),
    'C4': (36.4, 7.45, 90, 'B'), 'C5': (38.0, 7.45, 90, 'B'),
    'U4': (36.5, 11.6, 90, 'B'), 'C6': (39.15, 11.6, 90, 'B'),
    'R4': (36.6, 15.2, 180, 'B'), 'R5': (36.6, 17.0, 180, 'B'),
}

for _p in PARTS:
    _x, _y, _r, _s = PLACE[_p['ref']]
    _p['pcb'] = dict(pos=(_x, _y), rot=_r, side=_s)

# ---------------------------------------------------------------- procurement (hand assembly, no PCBA)
# SupplierPN -> (pack qty, pack price, currency, url). Prices checked 2026-12-02 (秋月: 税込, DigiKey: qty1 USD).
PROCURE = {
    '117493': (1, 440, 'JPY', 'https://akizukidenshi.com/catalog/g/g117493/'),
    '116155': (1, 30, 'JPY', 'https://akizukidenshi.com/catalog/g/g116155/'),
    '114888': (5, 110, 'JPY', 'https://akizukidenshi.com/catalog/g/g114888/'),
    '130343': (100, 150, 'JPY', 'https://akizukidenshi.com/catalog/g/g130343/'),
    '130349': (100, 150, 'JPY', 'https://akizukidenshi.com/catalog/g/g130349/'),
    '130355': (100, 150, 'JPY', 'https://akizukidenshi.com/catalog/g/g130355/'),
    '113161': (10, 150, 'JPY', 'https://akizukidenshi.com/catalog/g/g113161/'),
    '116143': (40, 110, 'JPY', 'https://akizukidenshi.com/catalog/g/g116143/'),
    '106421': (10, 100, 'JPY', 'https://akizukidenshi.com/catalog/g/g106421/'),
    '106420': (10, 100, 'JPY', 'https://akizukidenshi.com/catalog/g/g106420/'),
    '106419': (10, 150, 'JPY', 'https://akizukidenshi.com/catalog/g/g106419/'),
    '106422': (10, 100, 'JPY', 'https://akizukidenshi.com/catalog/g/g106422/'),
    '102236': (1, 50, 'JPY', 'https://akizukidenshi.com/catalog/g/g102236/'),
    '113195': (1, 180, 'JPY', 'https://akizukidenshi.com/catalog/g/g113195/'),
    'M0366-1835': (1, 1793, 'JPY', 'https://www.marutsu.co.jp/pc/i/3661835/'),
    '296-26947-1-ND': (1, 1.518, 'USD', 'https://www.digikey.jp/ja/products/detail/texas-instruments/TPS3820-33DBVR/1671585'),
    '497-5235-1-ND': (1, 0.594, 'USD', 'https://www.digikey.jp/ja/products/detail/stmicroelectronics/USBLC6-2SC6/1040559'),
    'F2594CT-ND': (1, 1.309, 'USD', 'https://www.digikey.jp/ja/products/detail/littelfuse-inc/PGB1010603MR/715755'),
    '490-1427-1-ND': (1, 0.121, 'USD', 'https://www.digikey.jp/ja/products/detail/murata-electronics/GRM1885C1H101JA01D/586921'),
    'MF-NSMF050-2CT-ND': (1, 0.44, 'USD', 'https://www.digikey.jp/ja/products/detail/bourns-inc/MF-NSMF050-2/662808'),
}
USD_JPY = 150  # assumption for estimates (DigiKey JP bills in JPY at checkout)
OPTIONAL = [  # not on the board; listed in the BOM for convenience
    ('アンテナ 920MHz 3dBi SMA-P (DragonTorch DTA-L9101-C / TX915-JKS-20)', 1, '秋月', '117618', 715,
     'https://akizukidenshi.com/catalog/g/g117618/', 'E220の認証アンテナ一覧に含まれるか要確認（R2）'),
]
