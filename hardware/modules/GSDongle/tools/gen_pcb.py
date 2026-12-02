#!/usr/bin/env python3
"""Script-driven PCB builder on top of KiCad pcbnew SWIG API (KiCad 9).

Run with KiCad's bundled python. Footprints are linked to schematic symbols through the same
deterministic UUIDs used by gen_sch.py, so `kicad-cli pcb drc --schematic-parity` works.
"""
import math
import os
import uuid

import pcbnew

NS = uuid.UUID('6f1c1f3e-9a52-4b8e-9d55-8a0f4a1d0001')
KICAD_FP = 'C:/Program Files/KiCad/9.0/share/kicad/footprints'
WOBC_LIB = os.path.normpath(os.path.join(os.path.dirname(__file__), '../../../library'))
LOCAL_FP = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'GSDongle.pretty'))


def uid(*parts):
    return str(uuid.uuid5(NS, '/'.join(str(p) for p in parts)))


def mm(v):
    return pcbnew.FromMM(v)


def P(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def fp_lib_path(lib):
    if lib == 'WOBCLibrary':
        return os.path.join(WOBC_LIB, 'WOBCLibrary.pretty')
    if lib == 'GSDongle':
        return LOCAL_FP
    return os.path.join(KICAD_FP, lib + '.pretty')


GLOBAL_NETS = {'GND', 'VDD', 'VBUS'}

# footprint name -> GSDongle.3dshapes model (see tools/make_3d.py)
MODEL_SUBST = {'E220-900T22S(JP)': 'E220-900T22S_JP', 'USB_A_Plug_ChangEnn_USB-4AM103AS': 'USB_A_Plug_ChangEnn',
               'SMA_aki': 'SMA_edge_S-063-49', 'TVAF06-A020B-R': 'TVAF06-A020B-R'}

LAYER = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu, 'In1': pcbnew.In1_Cu, 'In2': pcbnew.In2_Cu}


class Board:
    def __init__(self, project, sch_root_uuid, layers=4):
        self.project = project
        self.root = sch_root_uuid
        self.b = pcbnew.NewBoard(project + '.kicad_pcb') if hasattr(pcbnew, 'NewBoard') else pcbnew.BOARD()
        self.b.SetCopperLayerCount(layers)
        self.nets = {}
        self.fps = {}

    # ---------- nets / parts
    def net(self, name):
        if name in (None, '', 'NC'):
            return None
        if name not in GLOBAL_NETS and not name.startswith('/') and not name.startswith('unconnected-'):
            name = '/' + name  # schematic local labels -> '/NAME'
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(n)
            self.nets[name] = n
        return self.nets[name]

    def add_part(self, p, sch_file):
        lib, name = p['fp'].split(':', 1)
        fp = pcbnew.FootprintLoad(fp_lib_path(lib), name)
        if fp is None:
            raise RuntimeError('footprint not found ' + p['fp'])
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(p['ref'])
        fp.SetValue(p['value'])
        fp.SetPath(pcbnew.KIID_PATH('/' + p['uuid']))
        try:
            fp.SetSheetname('/')
            fp.SetSheetfile(os.path.basename(sch_file))
        except AttributeError:
            pass
        for k, v in (p.get('fields') or {}).items():
            fp.SetField(k, v)
            f = fp.GetFieldByName(k)
            if f:
                f.SetVisible(False)
        if p.get('dnp'):
            fp.SetDNP(True) if hasattr(fp, 'SetDNP') else None
        self.b.Add(fp)
        pcb = p.get('pcb', {})
        x, y = pcb.get('pos', (0, 0))
        side = pcb.get('side', 'F')
        if side == 'B':
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT) if hasattr(pcbnew, 'FLIP_DIRECTION_LEFT_RIGHT') else fp.Flip(fp.GetPosition(), False)
        fp.SetOrientationDegrees(pcb.get('rot', 0))
        fp.SetPosition(P(x, y))
        for pad in fp.Pads():
            num = pad.GetNumber()
            n = p['nets'].get(num)
            if n is None and num == '':
                continue
            nn = self.net(n) if n else None
            if nn:
                pad.SetNet(nn)
        model = MODEL_SUBST.get(name)
        if model:  # simple outline model for parts without a library 3D model (board instance only)
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = '${KIPRJMOD}/GSDongle.3dshapes/' + model + '.wrl'
            fp.Models().clear()
            fp.Models().push_back(m)
        self.fps[p['ref']] = fp
        return fp

    def pad_pos(self, ref, num):
        """Absolute position (mm) of the first pad with this number."""
        for pad in self.fps[ref].Pads():
            if pad.GetNumber() == str(num):
                v = pad.GetPosition()
                return (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))
        raise KeyError(f'{ref}.{num}')

    # ---------- outline / graphics
    def outline_rect(self, x0, y0, x1, y1, r=0.0):
        if r <= 0:
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                self.line(a, b, pcbnew.Edge_Cuts, 0.1)
            return
        self.line((x0 + r, y0), (x1 - r, y0), pcbnew.Edge_Cuts, 0.1)
        self.line((x1, y0 + r), (x1, y1 - r), pcbnew.Edge_Cuts, 0.1)
        self.line((x1 - r, y1), (x0 + r, y1), pcbnew.Edge_Cuts, 0.1)
        self.line((x0, y1 - r), (x0, y0 + r), pcbnew.Edge_Cuts, 0.1)
        for cx, cy, sx, sy in ((x0 + r, y0 + r, x0, y0 + r), (x1 - r, y0 + r, x1 - r, y0),
                               (x1 - r, y1 - r, x1, y1 - r), (x0 + r, y1 - r, x0 + r, y1)):
            a = pcbnew.PCB_SHAPE(self.b)
            a.SetShape(pcbnew.SHAPE_T_ARC)
            a.SetLayer(pcbnew.Edge_Cuts)
            a.SetWidth(mm(0.1))
            a.SetCenter(P(cx, cy))
            a.SetStart(P(sx, sy))
            a.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
            self.b.Add(a)

    def line(self, a, b, layer, w=0.15):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a))
        s.SetEnd(P(*b))
        s.SetLayer(layer)
        s.SetWidth(mm(w))
        self.b.Add(s)
        return s

    def text(self, txt, at, layer=pcbnew.F_SilkS, size=1.0, thick=0.15, rot=0, mirror=False, bold=False):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(txt)
        t.SetPosition(P(*at))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(thick))
        t.SetTextAngleDegrees(rot)
        if mirror:
            t.SetMirrored(True)
        if bold:
            t.SetBold(True)
        self.b.Add(t)
        return t

    # ---------- copper
    def track(self, pts, net, w, layer='F'):
        n = self.net(net)
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(P(*a))
            t.SetEnd(P(*b))
            t.SetWidth(mm(w))
            t.SetLayer(LAYER[layer])
            t.SetNet(n)
            self.b.Add(t)

    def arc_track(self, start, mid, end, net, w, layer='F'):
        t = pcbnew.PCB_ARC(self.b)
        t.SetStart(P(*start))
        t.SetMid(P(*mid))
        t.SetEnd(P(*end))
        t.SetWidth(mm(w))
        t.SetLayer(LAYER[layer])
        t.SetNet(self.net(net))
        self.b.Add(t)

    def via(self, at, net, d=0.5, drill=0.3):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(P(*at))
        try:
            v.SetWidth(pcbnew.F_Cu, mm(d))
        except TypeError:
            v.SetWidth(mm(d))
        v.SetDrill(mm(drill))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(self.net(net))
        self.b.Add(v)
        return v

    def zone(self, net, layer, poly, clearance=0.25, min_w=0.2, prio=0, thermal_gap=0.3, spoke=0.4,
             solid=False, name=''):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(LAYER[layer] if isinstance(layer, str) else layer)
        if net:
            z.SetNet(self.net(net))
        ol = z.Outline()
        ol.NewOutline()
        for x, y in poly:
            ol.Append(mm(x), mm(y))
        z.SetLocalClearance(mm(clearance))
        z.SetMinThickness(mm(min_w))
        z.SetAssignedPriority(prio)
        z.SetThermalReliefGap(mm(thermal_gap))
        z.SetThermalReliefSpokeWidth(mm(spoke))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        if name:
            z.SetZoneName(name)
        self.b.Add(z)
        return z

    def keepout(self, poly, layers=('F', 'In1', 'In2', 'B'), tracks=True, vias=True, pads=False, pour=True,
                footprints=False, name='keepout'):
        z = pcbnew.ZONE(self.b)
        z.SetIsRuleArea(True)
        ls = pcbnew.LSET()
        for l in layers:
            ls.AddLayer(LAYER[l])
        z.SetLayerSet(ls)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in poly:
            ol.Append(mm(x), mm(y))
        z.SetDoNotAllowTracks(tracks)
        z.SetDoNotAllowVias(vias)
        z.SetDoNotAllowPads(pads)
        z.SetDoNotAllowCopperPour(pour)
        z.SetDoNotAllowFootprints(footprints)
        z.SetZoneName(name)
        self.b.Add(z)
        return z

    def fill(self):
        f = pcbnew.ZONE_FILLER(self.b)
        f.Fill(self.b.Zones())

    def save(self, path):
        self.b.Save(path)
