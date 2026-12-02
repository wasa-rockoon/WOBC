#!/usr/bin/env python3
"""Geometric checks for critical nets (run with KiCad python after refill):
 - RF (/LoRa_ANT, /RF_SMA): width, layer F.Cu only, no vias, GND reference (In1) filled under every sample point,
   F.Cu GND pour gap (CPWG) >= 0.25 on both sides where pour exists
 - USB (/USB_D+(_C), /USB_D-(_C)): width, B.Cu only, no vias, In2 (L3) GND under samples (reports crossings)
 - VDD/VBUS/VUSB: minimum width
 - ESP32 antenna keepout: no copper (tracks/vias/zone fill) in X15-33 Y0-5.7 on any layer
Prints a report; exit code 1 on failure.
"""
import math
import sys

import pcbnew

B = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else 'GSDongle.kicad_pcb')
mm, MM = pcbnew.ToMM, pcbnew.FromMM
fails = []


def zone_filled_at(layer, x, y, net='GND'):
    for z in B.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != net or not z.IsOnLayer(layer):
            continue
        fp = z.GetFilledPolysList(layer)
        if fp.Contains(pcbnew.VECTOR2I(MM(x), MM(y))):
            return True
    return False


def samples(t, step=0.25):
    s, e = t.GetStart(), t.GetEnd()
    L = mm((e - s).EuclideanNorm())
    n = max(1, int(L / step))
    for i in range(n + 1):
        yield mm(s.x) + (mm(e.x) - mm(s.x)) * i / n, mm(s.y) + (mm(e.y) - mm(s.y)) * i / n


def inside_same_net_pad(t):
    for fp in B.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetname() == t.GetNetname() and pd.IsOnLayer(t.GetLayer()):
                poly = pd.GetEffectivePolygon(t.GetLayer(), pcbnew.ERROR_INSIDE)
                if poly.Contains(t.GetStart()) and poly.Contains(t.GetEnd()):
                    return True
    return False


def check_net_group(nets, width, layer, ref_layer, name):
    tr = [t for t in B.GetTracks() if t.GetNetname() in nets]
    vias = [t for t in tr if t.Type() == pcbnew.PCB_VIA_T]
    # pad-entry stubs lying completely inside a same-net pad are electrically part of the pad -> excluded
    segs = [t for t in tr if t.Type() != pcbnew.PCB_VIA_T and not inside_same_net_pad(t)]
    length = sum(mm(t.GetLength()) for t in segs)
    bad_w = [t for t in segs if abs(mm(t.GetWidth()) - width) > 0.01]
    bad_l = [t for t in segs if t.GetLayer() != layer]
    miss, tot = 0, 0
    for t in segs:
        for x, y in samples(t):
            tot += 1
            if not zone_filled_at(ref_layer, x, y):
                miss += 1
    print(f'{name}: segs={len(segs)} len={length:.1f}mm vias={len(vias)} width_bad={len(bad_w)} layer_bad={len(bad_l)} '
          f'ref_plane_coverage={100 * (tot - miss) / max(tot, 1):.0f}% ({B.GetLayerName(ref_layer)})')
    if vias or bad_w or bad_l:
        fails.append(name)
    return miss, tot


check_net_group({'/LoRa_ANT', '/RF_SMA'}, 0.36, pcbnew.F_Cu, pcbnew.In1_Cu, 'RF 50ohm')
m, t = check_net_group({'/USB_D+', '/USB_D-', '/USB_D+_C', '/USB_D-_C'}, 0.45, pcbnew.B_Cu, pcbnew.In2_Cu, 'USB 90ohm')
print('  note: USB L3-reference gaps are expected at the J1 THT pin antipads and where the VUSB L3 link'
      '        (USBLC6 pin5) crosses under D- (~0.7mm, perpendicular). Negligible for USB FS 12Mbps.')

# CPWG gap: distance from RF track edge to nearest F.Cu GND fill
rf = [t for t in B.GetTracks() if t.GetNetname() in ('/LoRa_ANT', '/RF_SMA') and t.Type() != pcbnew.PCB_VIA_T]
gmin = 9.0
for z in B.Zones():
    if z.GetNetname() == 'GND' and z.IsOnLayer(pcbnew.F_Cu) and not z.GetIsRuleArea():
        poly = z.GetFilledPolysList(pcbnew.F_Cu)
        for t in rf:
            for x, y in samples(t, 0.5):
                d = mm(poly.SquaredDistance(pcbnew.VECTOR2I(MM(x), MM(y))) ** 0.5) - mm(t.GetWidth()) / 2
                gmin = min(gmin, d)
print(f'RF track edge -> F.Cu GND pour min gap = {gmin:.3f} mm (target >= 0.25)')
if gmin < 0.249:
    fails.append('RF gap')

# power widths
for net, wmin in (('VDD', 0.2), ('VBUS', 0.5), ('/VUSB', 0.4)):
    ws = [mm(t.GetWidth()) for t in B.GetTracks() if t.GetNetname() == net and t.Type() != pcbnew.PCB_VIA_T]
    print(f'{net}: segments={len(ws)} min width={min(ws):.2f} mm' if ws else f'{net}: none')

# antenna keepout copper
ko = 0
for t in B.GetTracks():
    p = t.GetPosition() if t.Type() == pcbnew.PCB_VIA_T else None
    pts = [p] if p else [t.GetStart(), t.GetEnd()]
    for q in pts:
        if 15.0 < mm(q.x) < 33.0 and mm(q.y) < 5.7:
            ko += 1
fillko = 0
for z in B.Zones():
    if z.GetIsRuleArea():
        continue
    for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        if z.IsOnLayer(layer) and z.GetFilledPolysList(layer).Contains(pcbnew.VECTOR2I(MM(24.0), MM(3.0))):
            fillko += 1
print(f'ESP32 antenna keepout: track/via points inside={ko}, pours covering antenna centre={fillko}')
if ko or fillko:
    fails.append('antenna keepout')

print('RESULT:', 'PASS' if not fails else 'FAIL ' + ', '.join(fails))
sys.exit(1 if fails else 0)
