#!/usr/bin/env python3
"""Hand-defined critical routing + Freerouting wrapper + copper pours for GSDongle (KiCad python).

Critical nets are routed here and LOCKED so Freerouting cannot change them:
  RF  : E220 ANT(pin21) -> C9 -> (D5 shunt) -> SMA center, L1, CPWG w=0.36 / gap 0.25 to GND pour (~50 ohm)
  USB : J1 -> USBLC6 -> 22R -> ESP32 IO18/19, L4 over L3 GND, w=0.45 uncoupled (Z0~45 -> Zdiff~90 ohm)
  PWR : VUSB (J1->F1, USBLC6 VBUS), VBUS (F1->C1->U3), VDD trunks on L3 to ESP32 side and E220 side
  M0  : top-layer escape between E220 pad row and the ESP32 antenna keepout
GND is not autorouted: it is provided by pours on all 4 layers + stitching vias.
"""
import glob
import os
import re
import subprocess

import pcbnew

from gen_pcb import P, mm

RF_W, RF_GAP = 0.36, 0.25
USB_W = 0.45
PWR_W = 0.5

TOOLS = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'GSDongleTools')


def _lock_all(b):
    for t in b.b.GetTracks():
        t.SetLocked(True)


def body_keepouts(b):
    """No foreign tracks/vias around the ESP32 EPAD (bottom) — module underside solder risk if EPAD is soldered.
    Tracks under the rest of the module bodies are allowed (module undersides are solder-masked)."""
    b.keepout([(21.4, 9.6), (26.9, 9.6), (26.9, 16.4), (21.4, 16.4)], layers=('B',), tracks=True, vias=True,
              pour=False, name='NO_TRACK_NEAR_ESP32_EPAD')


def apply(b):
    pp = b.pad_pos
    body_keepouts(b)
    # ---------------- RF (L1)
    a21 = pp('U2', '21')
    c9_ant, c9_rf = pp('C9', '2'), pp('C9', '1')
    d5_rf, d5_g = pp('D5', '2'), pp('D5', '1')
    j2 = pp('J2', '1')
    y_rf = 26.75
    b.track([(a21[0], a21[1] + 0.9), (a21[0], y_rf), (c9_ant[0] - 0.65, y_rf), (c9_ant[0], y_rf - 0.65), c9_ant],
            'LoRa_ANT', RF_W, 'F')
    b.track([a21, (a21[0], a21[1] + 0.9)], 'LoRa_ANT', RF_W, 'F')
    b.track([c9_rf, (c9_rf[0], j2[1]), (j2[0] - 1.5, j2[1])], 'RF_SMA', RF_W, 'F')
    b.track([d5_rf, (d5_rf[0], j2[1])], 'RF_SMA', RF_W, 'F')

    # ---------------- USB (L4)
    dp_c, dn_c = pp('J1', '3'), pp('J1', '2')
    b.track([dp_c, pp('U5', '3'), pp('U5', '4'), pp('R1', '1')], 'USB_D+_C', USB_W, 'B')
    b.track([dn_c, pp('U5', '1'), pp('U5', '6'), pp('R2', '1')], 'USB_D-_C', USB_W, 'B')
    r1, r2 = pp('R1', '2'), pp('R2', '2')
    u14, u13 = pp('U1', '14'), pp('U1', '13')
    b.track([r1, (r1[0] + 0.8, u14[1]), (u14[0] - 0.6, u14[1])], 'USB_D+', USB_W, 'B')
    b.track([r2, (r2[0] + 0.8, u13[1]), (u13[0] - 0.6, u13[1])], 'USB_D-', USB_W, 'B')
    # USBLC6 GND / VBUS(VUSB) escapes
    v5 = pp('U5', '5')
    vusb_x = 10.45  # via just outside the hand-solder pad 5 (no via-in-pad)
    b.track([v5, (vusb_x, v5[1])], 'VUSB', 0.4, 'B')
    b.via((vusb_x, v5[1]), 'VUSB')

    # ---------------- VUSB / VBUS (bottom), VUSB link on L3
    j1v = pp('J1', '1')
    f1a, f1b = pp('F1', '1'), pp('F1', '2')
    b.track([j1v, (f1a[0] - 1.0, f1a[1]), f1a], 'VUSB', 0.6, 'B')
    b.track([(vusb_x, v5[1]), (vusb_x, 15.7), (j1v[0] + 0.9, j1v[1]), j1v], 'VUSB', 0.4, 'In2')
    u3vi = pp('U3', '3')
    c1v = pp('C1', '1')
    b.track([f1b, (10.6, 18.4), (10.6, 20.6), (c1v[0], 20.6), (16.9, 20.6), (u3vi[0], 21.0), u3vi], 'VBUS', PWR_W, 'B')
    b.track([(c1v[0], 20.6), c1v], 'VBUS', PWR_W, 'B')

    # ---------------- VDD: LDO -> C2/C3 -> via -> L3 trunks
    vo, tab = pp('U3', '2'), (24.15, 24.0)
    b.track([vo, tab], 'VDD', 0.6, 'B')
    c2v, c3v = pp('C2', '1'), pp('C3', '1')
    b.track([(25.0, c3v[1]), c3v, c2v], 'VDD', PWR_W, 'B')
    vdd_hub = (25.85, c2v[1])
    b.track([c2v, vdd_hub], 'VDD', PWR_W, 'B')
    b.via(vdd_hub, 'VDD')
    # trunk A (L3) -> ESP32 3V3 side
    vdd_a = (35.1, 9.25)  # top: between D1/D2 pads; bottom: clear of U4 pin4, leaves the M0 lane to U1 pin3
    b.track([vdd_hub, (34.0, vdd_hub[1]), (34.0, 9.85), vdd_a], 'VDD', PWR_W, 'In2')
    b.via(vdd_a, 'VDD')
    # trunk B (L3) -> E220 VCC + C7/C8
    vdd_b = (9.34, 6.15)
    b.track([vdd_hub, (19.0, vdd_hub[1]), (19.0, 7.0), (10.3, 7.0), vdd_b], 'VDD', PWR_W, 'In2')
    b.via(vdd_b, 'VDD')
    vcc = pp('U2', '10')
    b.track([vdd_b, (vcc[0], vcc[1] - 1.0), vcc], 'VDD', 0.4, 'F')
    c7, c8 = pp('C7', '1'), pp('C8', '1')
    # run at y=5.3 (clear of C8 GND pad) so the GND pour keeps a path to E220 pin 11 thermal spokes
    b.track([vdd_b, (vdd_b[0], 5.3), (c8[0], 5.3), c8, c7], 'VDD', 0.4, 'F')

    # ---------------- M1: E220 pin6 (top) sits right above ESP32 pin18/IO0 (bottom) -> one via
    m1, io0 = pp('U2', '6'), pp('U1', '18')
    b.track([m1, (m1[0], 6.15)], 'LoRa_M1', 0.25, 'F')
    b.via((m1[0], 6.15), 'LoRa_M1')
    b.track([(m1[0], 6.15), io0], 'LoRa_M1', 0.25, 'B')

    # ---------------- LED anode: LED pad2 -> 470R pad2 (R rotated 180 so they face each other)
    for d, r in (('D1', 'R6'), ('D2', 'R7'), ('D3', 'R8'), ('D4', 'R9')):
        b.track([pp(d, '2'), pp(r, '2')], b.fps[d].FindPadByNumber('2').GetNetname().lstrip('/'), 0.3, 'F')

    # ---------------- M0 escape (top) between E220 pads and antenna keepout
    m0 = pp('U2', '5')
    y_m0 = 6.45
    b.track([m0, (m0[0], y_m0), (34.95, y_m0)], 'LoRa_M0', 0.2, 'F')
    b.via((34.95, y_m0), 'LoRa_M0')

    # ---------------- IO8 strap: U1 pin7 -> R4 pin2 (R4/R5 rotated 180: pull-up ends face U1, VDD ends aligned)
    s7, r4b = pp('U1', '7'), pp('R4', '2')
    b.track([s7, (s7[0] + 1.2, s7[1]), r4b], 'STRAP_IO8', 0.25, 'B')
    b.track([pp('R4', '1'), pp('R5', '1')], 'VDD', 0.3, 'B')

    # ---------------- AUX: E220 pin9 (top) -> via inside the E220 outline -> ESP32 pin15/IO3 (bottom)
    a9, u15 = pp('U2', '9'), pp('U1', '15')
    va = (a9[0], u15[1] - 0.5)
    b.track([a9, va], 'LoRa_AUX', 0.25, 'F')
    b.via(va, 'LoRa_AUX')
    b.track([va, (va[0] + 0.5, u15[1]), u15], 'LoRa_AUX', 0.25, 'B')

    # ---------------- LED_ERROR: R8 pin1 (top, board edge side) -> via between the R8/R9 rows -> ESP32 pin6/IO7
    r8a, io7 = pp('R8', '1'), pp('U1', '6')
    ve = (r8a[0], (r8a[1] + pp('R9', '1')[1]) / 2)
    b.track([r8a, ve], 'LED_ERROR', 0.25, 'F')
    b.via(ve, 'LED_ERROR')
    b.track([ve, (io7[0] + 1.2, ve[1]), io7], 'LED_ERROR', 0.25, 'B')

    # ---------------- U4 GND (pin2) is boxed in by its own pins: GND via under the package body (reserved)
    u4g = pp('U4', '2')
    u4v = (u4g[0], (u4g[1] + pp('U4', '5')[1]) / 2)
    RESERVED.append((u4g, u4v, 'B'))
    _reserve(b, u4g, u4v, 'B', r=0.3)
    _lock_all(b)


def gnd_hand(b):
    """GND items of the hand routing (re-added after SES import, which drops non-routed nets)."""
    pp = b.pad_pos
    d5_g = pp('D5', '1')
    b.track([d5_g, (34.9, d5_g[1] - 0.4)], 'GND', 0.4, 'F')
    # (U5 GND pin via comes from the reserved per-pad GND vias)
    # E220 pins 1-3 (AGND) are boxed in by the M0 escape + keepout: tie them together on L1
    b.track([pp('U2', '1'), pp('U2', '2'), pp('U2', '3')], 'GND', 0.3, 'F')


RESERVED = []  # [(pad_center, via_xy, layer)] GND via sites reserved before autorouting


def _reserve(b, a, c, lay, r=0.4):
    """Keepout (tracks+vias) over the planned GND via site and its stub, so the autorouter leaves room."""
    for poly, layers in _res_polys(a, c, lay, r):
        b.keepout(poly, layers=layers, tracks=True, vias=True, pour=False, name='GNDRES')


def _res_polys(a, c, lay, r=0.4):
    """Octagon (radius r) around the via site + 0.6mm-wide stub corridor on the pad layer.
    Pads of other nets must never be covered: a pad inside a keepout makes Freerouting silently drop the net."""
    import math
    x, y = c
    octa = [(x + r * math.cos(math.radians(22.5 + 45 * i)), y + r * math.sin(math.radians(22.5 + 45 * i)))
            for i in range(8)]
    dx, dy = c[0] - a[0], c[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * 0.3, dx / L * 0.3
    corr = [(a[0] + nx, a[1] + ny), (c[0] + nx, c[1] + ny), (c[0] - nx, c[1] - ny), (a[0] - nx, a[1] - ny)]
    return [(octa, ('F', 'In1', 'In2', 'B')), (corr, (lay,))]


def _res_ok(b, a, c, lay, own_pad):
    """True if the reservation polygons keep >=0.25mm (> routing clearance) from every non-GND pad.
    Closer keepouts make Freerouting silently drop the pad's net."""
    for poly, layers in _res_polys(a, c, lay):
        ps = pcbnew.SHAPE_POLY_SET()
        ps.NewOutline()
        for x, y in poly:
            ps.Append(mm(x), mm(y))
        for fp in b.b.GetFootprints():
            for pd in fp.Pads():
                if pd.GetNetname() == 'GND' or pd.m_Uuid.AsString() == own_pad.m_Uuid.AsString():
                    continue
                for L in layers:
                    lid = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu, 'In1': pcbnew.In1_Cu, 'In2': pcbnew.In2_Cu}[L]
                    if pd.IsOnLayer(lid) and pd.GetEffectivePolygon(lid, pcbnew.ERROR_INSIDE).Collide(ps, mm(0.25)):
                        return False
    return True


def realize_reserved(b):
    """Remove reservation keepouts and place the GND vias + stubs."""
    for z in list(b.b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() == 'GNDRES':
            b.b.Remove(z)
    for a, c, lay in RESERVED:
        b.via(c, 'GND')
        b.track([a, c], 'GND', 0.35, lay)
    return len(RESERVED)


def gnd_vias_near_pads(b):
    """For every SMD GND pad without a nearby GND via, add one at the closest collision-free spot
    (candidates on rays from the pad edge, 0.5-1.7mm), connected with a short track on the pad's layer."""
    import math
    n = 0
    for fp in b.b.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() != 'GND' or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            if fp.GetReference() == 'U1' and pad.GetNumber() == '19':
                continue  # EPAD already has thermal vias
            lay = 'F' if pad.IsOnLayer(pcbnew.F_Cu) else 'B'
            c = pad.GetPosition()
            bb = pad.GetBoundingBox()
            hx, hy = pcbnew.ToMM(bb.GetWidth()) / 2, pcbnew.ToMM(bb.GetHeight()) / 2
            cx, cy = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
            if any(abs(r[0][0] - cx) < 1e-3 and abs(r[0][1] - cy) < 1e-3 for r in RESERVED):
                continue  # hand-reserved in apply()
            near = [t for t in b.b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND'
                    and pcbnew.ToMM((t.GetPosition() - c).EuclideanNorm()) < max(hx, hy) + 0.9]
            # (every GND pad gets its own via + stub; a nearby via may sit beyond a pad/trace barrier)
            cands = []
            for d in (0.5, 0.8, 1.1, 1.4, 1.7):
                for ang in range(0, 360, 30):
                    a = math.radians(ang)
                    ex = cx + math.cos(a) * (hx + d)
                    ey = cy + math.sin(a) * (hy + d)
                    cands.append((ex, ey))
            for (x, y) in cands:
                if _free(b, x, y, 0.5, ignore_pad=pad) and _seg_free(b, (cx, cy), (x, y), 0.35, pad) \
                        and _res_ok(b, (cx, cy), (x, y), lay, pad):
                    RESERVED.append(((cx, cy), (x, y), lay))
                    _reserve(b, (cx, cy), (x, y), lay)
                    n += 1
                    break
    return n


def _seg_free(b, a, c, w, pad):
    """Check a short GND stub against other copper on the pad's layer (sampled)."""
    layer = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
    L = ((c[0] - a[0]) ** 2 + (c[1] - a[1]) ** 2) ** 0.5
    steps = max(2, int(L / 0.15))
    for i in range(steps + 1):
        x = a[0] + (c[0] - a[0]) * i / steps
        y = a[1] + (c[1] - a[1]) * i / steps
        pt = P(x, y)
        rr = mm(w / 2 + 0.2)
        if pad.GetEffectivePolygon(layer, pcbnew.ERROR_INSIDE).Collide(pt, 0):
            continue
        for fp in b.b.GetFootprints():
            for pd in fp.Pads():
                if pd.m_Uuid.AsString() == pad.m_Uuid.AsString() or pd.GetNetname() == 'GND' or not pd.IsOnLayer(layer):
                    continue
                if pd.GetEffectivePolygon(layer, pcbnew.ERROR_INSIDE).Collide(pt, rr):
                    return False
        for t in b.b.GetTracks():
            if t.GetNetname() == 'GND' or not t.IsOnLayer(layer):
                continue
            if t.Type() == pcbnew.PCB_VIA_T:
                if (t.GetPosition() - pt).EuclideanNorm() < rr + t.GetWidth(layer) / 2:
                    return False
            elif pcbnew.SEG(t.GetStart(), t.GetEnd()).Distance(pt) < rr + t.GetWidth() / 2:
                return False
    return True


# ------------------------------------------------------------------ Freerouting
def _java():
    c = glob.glob(os.path.join(TOOLS, 'jre', '*', 'bin', 'java.exe'))
    return c[0] if c else None


def _patch_dsn(path):
    s = open(path, encoding='utf-8').read()
    # L2 (In1.Cu) is the solid GND reference plane -> not available for routing
    s = re.sub(r'(\(layer In1\.Cu\s*\(type )signal', r'\1power', s)
    # GND is provided by pours/stitching -> remove it from the autorouter network (via sites are reserved by
    # keepouts before routing, see gnd_vias_near_pads/realize_reserved)
    s = re.sub(r'\n\s*\(net GND\s*\(pins[^)]*\)\s*\)', '\n', s)
    s = re.sub(r'(\(class kicad_default[^(]*?)\sGND(\s)', r'\1\2', s)
    # power nets: wider default width
    s = re.sub(r'(\(class kicad_default[^(]*?)\sVBUS\sVDD', r'\1', s)
    gnd = ('    (class GND GND\n      (circuit\n        (use_via "Via[0-3]_500:300_um")\n      )\n'
           '      (rule\n        (width 350)\n        (clearance 150)\n      )\n    )\n')
    pwr = ('    (class PWR VBUS VDD /VUSB\n      (circuit\n        (use_via "Via[0-3]_500:300_um")\n      )\n'
           '      (rule\n        (width 400)\n        (clearance 150)\n      )\n    )\n')
    s = s.replace('  (wiring', pwr + '  (wiring', 1) if '(class PWR' not in s else s
    open(path, 'w', encoding='utf-8').write(s)


def autoroute(b, pcb_path, passes=30):
    out = os.path.join(os.path.dirname(pcb_path), 'out')
    dsn = os.path.join(out, 'GSDongle.dsn')
    ses = os.path.join(out, 'GSDongle.ses')
    if not pcbnew.ExportSpecctraDSN(b.b, dsn):
        raise RuntimeError('DSN export failed')
    _patch_dsn(dsn)
    java = _java()
    if not java:
        print('!! Java/Freerouting not found; skipping autoroute')
        return
    import sys as _sys
    if os.path.exists(ses) and '--reroute' not in _sys.argv:
        print('reusing', ses)
        if not pcbnew.ImportSpecctraSES(b.b, ses):
            raise RuntimeError('SES import failed')
        return
    if os.path.exists(ses):
        os.remove(ses)
    cmd = [java, '-jar', os.path.join(TOOLS, 'freerouting.jar'), '-de', dsn, '-do', ses, '-mp', str(passes),
           '-da', '--gui.enabled=false', '--router.max_passes=20']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    log = os.path.join(out, 'freerouting.log')
    open(log, 'w', encoding='utf-8').write(r.stdout + r.stderr)
    if not os.path.exists(ses):
        raise RuntimeError('Freerouting produced no SES; see ' + log)
    if not pcbnew.ImportSpecctraSES(b.b, ses):
        raise RuntimeError('SES import failed')


# ------------------------------------------------------------------ pours + stitching
def zones(b):
    W, H = 40.0, 28.0
    outline = [(0.2, 0.2), (W - 0.2, 0.2), (W - 0.2, H - 0.2), (0.2, H - 0.2)]
    for layer in ('F', 'In1', 'In2', 'B'):
        z = b.zone('GND', layer, outline, clearance=0.25, min_w=0.2, prio=0)
        z.SetZoneName('GND_' + layer)
    # RF net: wider gap to pour for CPWG geometry
    nc = b.b.GetDesignSettings()
    for name in ('/LoRa_ANT', '/RF_SMA'):
        n = b.nets.get(name)
        if n:
            pass  # per-net clearance applied through custom rules (GSDongle.kicad_dru)


def stitch(b, pitch=2.0, extra=()):
    """Place GND vias on a grid wherever they do not collide with anything (checked via board collision)."""
    placed = 0
    cands = list(extra)
    x = 1.2
    while x < 39.0:
        y = 1.2
        while y < 27.0:
            cands.append((x, y))
            y += pitch
        x += pitch
    for (x, y) in cands:
        if _free(b, x, y, 0.25 + 0.2):
            b.via((x, y), 'GND')
            placed += 1
    return placed


def _free(b, x, y, r, ignore_pad=None):
    pt = P(x, y)
    rr = mm(r)
    # keepouts
    for z in list(b.b.Zones()):
        if z.GetIsRuleArea() and z.GetDoNotAllowVias() and z.Outline().Collide(pt, rr):
            return False
    for fp in b.b.GetFootprints():
        for z in fp.Zones():
            if z.GetIsRuleArea() and z.GetDoNotAllowVias() and z.Outline().Collide(pt, rr):
                return False
        for pad in fp.Pads():
            if ignore_pad is not None and pad.m_Uuid.AsString() == ignore_pad.m_Uuid.AsString():
                continue
            sh = pad.GetEffectivePolygon(pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu, pcbnew.ERROR_INSIDE)
            if sh.Collide(pt, rr):
                return False
            if pad.HasHole() and (pad.GetPosition() - pt).EuclideanNorm() < rr + pad.GetDrillSize().x / 2 + mm(0.2):
                return False
        # courtyard of modules sitting on the board (no vias under E220/ESP32 bodies except thermal pad)
        for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            cy = fp.GetCourtyard(layer)
            if fp.GetReference() in ('U1', 'U2', 'J1') and cy.OutlineCount() and cy.Collide(pt, 0)                     and ignore_pad is None:
                return False
    for t in b.b.GetTracks():
        if t.GetNetname() == 'GND':
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if (t.GetPosition() - pt).EuclideanNorm() < rr + mm(0.25):
                return False
        else:
            seg = pcbnew.SEG(t.GetStart(), t.GetEnd())
            if seg.Distance(pt) < rr + t.GetWidth() / 2:
                return False
    for t in b.b.GetTracks():
        if t.GetNetname() == 'GND' and t.Type() == pcbnew.PCB_VIA_T and (t.GetPosition() - pt).EuclideanNorm() < mm(1.0):
            return False
    if x < 0.7 or y < 0.7 or x > 39.3 or y > 27.3:
        return False
    return True

# ------------------------------------------------------------------ post-routing fixes (deterministic)
def postfix(b, drc_json=None):
    """Fix residual connections after autorouting:
    - R6 VDD (top) has C5 VDD pad directly below on the bottom -> via + stub
    - GND pads reported isolated in the previous DRC run get an extra via with a wider search
    """
    import json
    import math
    n = 0
    r6 = b.pad_pos('R6', '1')
    c5 = b.pad_pos('C5', '1')
    v = (r6[0], c5[1] - 0.5)
    if _free(b, v[0], v[1], 0.4):
        b.track([r6, v], 'VDD', 0.3, 'F')
        b.via(v, 'VDD')
        b.track([v, c5], 'VDD', 0.3, 'B')
        n += 1
    # known boxed-in GND pads (deterministic), plus whatever the previous DRC reported (safety net)
    targets = {('U4', '2')}
    d = json.load(open(drc_json, encoding='utf-8')) if drc_json and os.path.exists(drc_json) else {}
    for u in d.get('unconnected_items', []):
        for it in u['items']:
            desc = it['description']
            if '[GND]' in desc and ' - ' in desc and desc.startswith(('パッド', 'Pad')):
                num = desc.split()[1]
                ref = desc.split(' - ')[1].split()[0]
                targets.add((ref, num))
    for ref, num in sorted(targets):
        fp = b.fps.get(ref)
        if not fp:
            continue
        for pad in fp.Pads():
            if pad.GetNumber() != num or pad.GetNetname() != 'GND':
                continue
            lay = 'F' if pad.IsOnLayer(pcbnew.F_Cu) else 'B'
            c = pad.GetPosition()
            cx, cy = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
            done = False
            for dist in (0.9, 1.2, 1.5, 1.8, 2.1, 2.4):
                for ang in range(0, 360, 15):
                    x = cx + math.cos(math.radians(ang)) * dist
                    y = cy + math.sin(math.radians(ang)) * dist
                    if _free(b, x, y, 0.4, ignore_pad=pad) and _seg_free(b, (cx, cy), (x, y), 0.3, pad):
                        b.via((x, y), 'GND')
                        b.track([(cx, cy), (x, y)], 'GND', 0.3, lay)
                        n += 1
                        done = True
                        break
                if done:
                    break
            if not done:
                print('postfix: no GND via site for', ref, num)
    return n



def cleanup(b, rounds=4):
    """Remove dangling track stubs (SES import leftovers) and trim footprint silk outside the board."""
    removed = 0
    for _ in range(rounds):
        b.b.BuildConnectivity()
        conn = b.b.GetConnectivity()
        dead = []
        for t in b.b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T or t.GetNetname() == 'GND':
                continue
            if conn.TestTrackEndpointDangling(t, False):
                dead.append(t)
        if not dead:
            break
        for t in dead:
            b.b.Remove(t)
            removed += 1
    silk = 0
    W, H = 40.0, 28.0
    for fp in b.b.GetFootprints():
        for g in list(fp.GraphicalItems()):
            if g.GetLayer() not in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                continue
            bb = g.GetBoundingBox()
            x0, y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
            x1, y1 = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
            if x0 < 0.15 or y0 < 0.15 or x1 > W - 0.15 or y1 > H - 0.15:
                fp.Remove(g)
                silk += 1
    return removed, silk
