#!/usr/bin/env python3
"""Generate GSDongle project-local library (symbols + footprints).

- GSDongle:E220-900T22S_JP  : WOBC RF_Module_additional:E220-900T22S(JP) を基に、データシート(DS240911JA Rev2.1.1)
  通りの全22ピンに修正（ANT=passive, pin10=VCC, pin15=VDD(LDO出力), SWD/NC追加）。WOBC本体ライブラリは変更しない。
- GSDongle.pretty/USB_A_Plug_ChangEnn_USB-4AM103AS : 秋月102236 データシート図面から作成（要実物照合）。
"""
import os

import kicadlib as K
from kicadlib import Sym as S

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_SYM = os.path.join(HERE, '..', 'GSDongle.kicad_sym')
OUT_FP = os.path.join(HERE, '..', 'GSDongle.pretty')


def pin(ptype, num, name, x, y, ang, length=2.54, hide=False):
    p = [S('pin'), S(ptype), S('line'), [S('at'), x, y, ang], [S('length'), length]]
    if hide:
        p.append([S('hide'), S('yes')])
    p += [[S('name'), name, [S('effects'), [S('font'), [S('size'), 1.27, 1.27]]]],
          [S('number'), num, [S('effects'), [S('font'), [S('size'), 1.27, 1.27]]]]]
    return p


def prop(name, val, x, y, hide=False):
    e = [S('effects'), [S('font'), [S('size'), 1.27, 1.27]]]
    if hide:
        e.append([S('hide'), S('yes')])
    return [S('property'), name, val, [S('at'), x, y, 0], e]


def e220_symbol():
    name = 'E220-900T22S_JP'
    gnd = [('1', 'AGND'), ('2', 'AGND'), ('3', 'AGND'), ('4', 'GND'), ('11', 'GND'), ('13', 'SWGND'),
           ('19', 'GND'), ('20', 'AGND'), ('22', 'AGND')]
    pins = [pin('power_in', '10', 'VCC', 0, 15.24, 270),
            pin('passive', '15', 'VDD_LDO', 5.08, 15.24, 270),
            pin('passive', '21', 'ANT', -15.24, -2.54, 0),
            pin('input', '5', 'M0', 15.24, -5.08, 180),
            pin('input', '6', 'M1', 15.24, -2.54, 180),
            pin('input', '7', 'RXD', 15.24, 0, 180),
            pin('output', '8', 'TXD', 15.24, 2.54, 180),
            pin('output', '9', 'AUX', 15.24, 5.08, 180),
            pin('bidirectional', '12', 'SWDIO', -15.24, 7.62, 0),
            pin('input', '14', 'SWCLK', -15.24, 5.08, 0),
            pin('no_connect', '16', 'NC', -15.24, -7.62, 0),
            pin('no_connect', '17', 'NC', -15.24, -10.16, 0),
            pin('no_connect', '18', 'NC', -15.24, -12.7, 0)]
    first = True
    for num, nm in gnd:
        pins.append(pin('power_in' if first else 'passive', num, nm, 0, -17.78, 90, hide=not first))
        first = False
    body = [S('symbol'), name + '_0_1',
            [S('rectangle'), [S('start'), -12.7, 12.7], [S('end'), 12.7, -15.24],
             [S('stroke'), [S('width'), 0.254], [S('type'), S('default')]], [S('fill'), [S('type'), S('background')]]]]
    unit = [S('symbol'), name + '_1_1'] + pins
    sym = [S('symbol'), name, [S('exclude_from_sim'), S('no')], [S('in_bom'), S('yes')], [S('on_board'), S('yes')],
           prop('Reference', 'U', -10.16, 13.97), prop('Value', name, 2.54, 13.97),
           prop('Footprint', 'WOBCLibrary:E220-900T22S(JP)', 0, 0, True),
           prop('Datasheet', 'https://dragon-torch.tech/wp-content/uploads/2024/09/DS240911JA_E220-900T22Sv1_Rev2.1.1.pdf', 0, 0, True),
           prop('Description', '920MHz LoRa module (ARIB STD-T108, 13dBm). Pin types per Clealink datasheet. Derived from WOBC RF_Module_additional:E220-900T22S(JP)', 0, 0, True),
           prop('ki_keywords', 'LoRa 920MHz E220', 0, 0, True), body, unit]
    return sym


def write_symlib():
    root = [S('kicad_symbol_lib'), [S('version'), 20241209], [S('generator'), 'gsdongle_make_lib'],
            [S('generator_version'), '9.0'], e220_symbol()]
    with open(OUT_SYM, 'w', encoding='utf-8', newline='\n') as f:
        f.write(K.dump(root) + '\n')


def fp_usb_plug():
    """Chang Enn USB-4AM103AS (Akizuki 102236). Plug front points to -X; board edge at x=-4.6.

    Drawing (component-side PCB layout, front up): pins phi0.93, 7.00 outer span, 2.00 inner (2.5/2.0/2.5), pin1 left;
    stand-offs phi1.0 at 4.50 spacing 2.5 mm toward front; shell feet 11.70 apart.
    """
    name = 'USB_A_Plug_ChangEnn_USB-4AM103AS'
    L = []
    L.append(f'(footprint "{name}"\n\t(version 20241229)\n\t(generator "gsdongle_make_lib")\n\t(layer "F.Cu")')
    L.append('\t(descr "USB 2.0 Type-A plug, right angle THT, Chang Enn USB-4AM103AS (Akizuki 102236). '
             'Dimensions from vendor drawing; verify with real part before ordering. Board edge must be at x=-4.6")')
    L.append('\t(tags "USB A plug male dongle")')
    L.append('\t(property "Reference" "REF**" (at 2.5 -7.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))')
    L.append(f'\t(property "Value" "{name}" (at -10 0 90) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))')
    L.append('\t(attr through_hole)')
    # body outline (Fab): front at x=-19.0, rear ~x=+0.2
    for a, b in [((-19.0, -6.0), (0.2, -6.0)), ((0.2, -6.0), (0.2, 6.0)), ((0.2, 6.0), (-19.0, 6.0)),
                 ((-19.0, 6.0), (-19.0, -6.0))]:
        L.append(f'\t(fp_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width 0.1) (type solid)) (layer "F.Fab"))')
    L.append('\t(fp_line (start -4.6 -7.5) (end -4.6 7.5) (stroke (width 0.1) (type dash)) (layer "Dwgs.User"))')
    L.append('\t(fp_text user "BOARD EDGE" (at -5.3 0 90) (layer "Dwgs.User") (effects (font (size 0.6 0.6) (thickness 0.08))))')
    # courtyard (on-board portion only, plug overhang is outside board)
    L.append('\t(fp_rect (start -4.6 -7.0) (end 0.9 7.0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))')
    # silk: pin1 marker
    L.append('\t(fp_circle (center 1.6 3.5) (end 1.85 3.5) (stroke (width 0.15) (type solid)) (fill yes) (layer "F.SilkS"))')
    # pins: pin1 VBUS at +Y
    for i, y in enumerate([3.5, 1.0, -1.0, -3.5], start=1):  # 2.5/2.0/2.5 pitch (7.00 outer, 2.00 inner)
        shape = 'rect' if i == 1 else 'circle'
        L.append(f'\t(pad "{i}" thru_hole {shape} (at 0 {y}) (size 1.6 1.6) (drill 1.0) (layers "*.Cu" "*.Mask") (remove_unused_layers no))')
    # stand-offs (NPTH)
    for y in (2.25, -2.25):
        L.append(f'\t(pad "" np_thru_hole circle (at -2.5 {y}) (size 1.4 1.4) (drill 1.4) (layers "*.Cu" "*.Mask"))')
    # shell feet: plated slots (pad 5 = shield)
    for y in (5.85, -5.85):
        L.append(f'\t(pad "5" thru_hole oval (at -2.5 {y}) (size 3.4 2.0) (drill oval 2.6 1.2) (layers "*.Cu" "*.Mask") (remove_unused_layers no))')
    L.append(')')
    return name, '\n'.join(L) + '\n'


def fp_esp32_hs():
    """KiCad RF_Module:ESP32-C3-WROOM-02 を手はんだ用に改変。
    - 側面パッドを外側へ0.7mm延長（はんだごて先が当たる）
    - 巨大なアンテナ用courtyardをモジュール外形+0.25に縮小（アンテナ禁止域は基板側のルールエリアで管理）
    - EPAD(19)は銅箔・サーマルビアを維持、ペースト無し（はんだ付け任意: データシート記載）
    """
    src = os.path.join(K.KICAD_SHARE, 'footprints', 'RF_Module.pretty', 'ESP32-C3-WROOM-02.kicad_mod')
    root = K.parse(open(src, encoding='utf-8').read())[0]
    name = 'ESP32-C3-WROOM-02_HandSolder'
    root[1] = name
    out = []
    for it in root:
        if isinstance(it, list) and it[0] in ('fp_line', 'fp_rect', 'fp_poly'):
            lay = K.first(it, 'layer')
            if lay and lay[1] == 'F.CrtYd':
                continue
            if lay and lay[1] == 'F.SilkS' and it[0] == 'fp_line':
                # module antenna end sits on the board edge: drop/clip silk beyond it
                st, en = K.first(it, 'start'), K.first(it, 'end')
                if float(st[2]) < -12.5 and float(en[2]) < -12.5:
                    continue
                for pt in (st, en):
                    if float(pt[2]) < -12.5:
                        pt[2] = -12.5
        if isinstance(it, list) and it[0] == 'pad' and it[1] in [str(i) for i in range(1, 19)]:
            at = K.first(it, 'at')
            size = K.first(it, 'size')
            x = float(at[1])
            sgn = 1 if x > 0 else -1
            at[1] = round(x + sgn * 0.35, 3)
            size[1] = 2.2
        if isinstance(it, list) and it[0] == 'descr':
            it[1] = 'ESP32-C3-WROOM-02 hand-solder variant (pads +0.7mm outward, body courtyard). Derived from KiCad RF_Module:ESP32-C3-WROOM-02'
        out.append(it)
    out.append([S('fp_rect'), [S('start'), -10.45, -13.1], [S('end'), 10.45, 7.4],
                [S('stroke'), [S('width'), 0.05], [S('type'), S('solid')]], [S('fill'), S('no')], [S('layer'), 'F.CrtYd']])
    return name, K.dump(out) + '\n'


def write_fplib():
    os.makedirs(OUT_FP, exist_ok=True)
    for name, txt in [fp_usb_plug(), fp_esp32_hs()]:
        with open(os.path.join(OUT_FP, name + '.kicad_mod'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(txt)


if __name__ == '__main__':
    write_symlib()
    write_fplib()
    print('lib ok')
