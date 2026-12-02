#!/usr/bin/env python3
"""Build GSDongle PCB (run with KiCad python). Stages:
  place   : board outline, footprints, keepouts, silkscreen
  route   : hand-defined critical routes (RF, USB, power, GND stitching) from routes.py (locked)
  auto    : Freerouting for remaining signal nets (optional, --no-auto to skip)
  zones   : GND pours L1/L2/L3/L4, fill
Usage: python build_pcb.py [--stage place|full] [--no-auto]
"""
import json
import os
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402
from gen_pcb import Board, P, mm  # noqa: E402

PRJ = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(PRJ, 'out')
PCB = os.path.join(PRJ, D.PROJECT + '.kicad_pcb')
W, H = D.BOARD_W, D.BOARD_H

# ESP32 antenna keepout (module antenna section, all layers)
ANT_KO = [(15.0, 0.0), (33.0, 0.0), (33.0, 6.0), (15.0, 6.0)]


def setup_board(b):
    ds = b.b.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    try:
        ds.m_HasStackup = True
    except Exception:
        pass
    b.outline_rect(0, 0, W, H, r=1.0)


def nc_names():
    import netsum
    _, nets = netsum.load(os.path.join(OUT, 'GSDongle.net'))
    m = {}
    for name, nodes in nets.items():
        if name.startswith('unconnected-'):
            for r, pin, _, _ in nodes:
                m[(r, pin)] = name
    return m


def place(b, meta):
    ncm = nc_names()
    for p in D.PARTS:
        p = dict(p)
        p['nets'] = {k: (ncm.get((p['ref'], k), 'NC') if v == 'NC' else v) for k, v in p['nets'].items()}
        p['uuid'] = meta['uuids'][p['ref']]
        fp = b.add_part(p, D.PROJECT + '.kicad_sch')
        # reference text: small, keep on fab for crowded parts (silk handled separately)
        ref = fp.Reference()
        ref.SetTextSize(pcbnew.VECTOR2I(mm(0.7), mm(0.7)))
        ref.SetTextThickness(mm(0.1))
        # reference designators go to the Fab layer (assembly drawing: out/pcb_layers/*Fab*.pdf);
        # silkscreen only carries user-facing legends (see silk())
        ref.SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
        ref.SetPosition(fp.GetPosition())
        fp.Value().SetVisible(False)
    # antenna keepout: provided by the ESP32 footprint itself (Espressif recommendation, X+-14, 5.7mm deep)


def silk(b):
    T = pcbnew.F_SilkS
    t = lambda txt, at, size=0.8, rot=0, layer=T, mirror=False: b.text(txt, at, layer=layer, size=size,
                                                                     thick=0.15 if size >= 1 else 0.12,
                                                                     rot=rot, mirror=mirror)
    # LED legend (left of each LED, top side)
    for ref, txt in (('D1', 'P'), ('D2', 'S'), ('D3', 'E'), ('D4', 'R')):
        x, y = D.PLACE[ref][0], D.PLACE[ref][1]
        t(txt, (x - 2.15, y), size=0.8)  # clear of the E220 body edge (x<=32.65)
    t('RST', (3.55, 5.4), size=0.8)
    t('BOOT', (5.05, 24.4), size=0.8, rot=90)
    t('ANT', (37.0, 17.05), size=0.8)
    t('GSDongle r0.2  WOBC', (16.0, 27.2), size=0.9)
    # bottom side
    B = pcbnew.B_SilkS
    t('TXoff', (31.9, 26.6), size=0.8, layer=B, mirror=True)


def main():
    stage = 'full'
    if '--stage' in sys.argv:
        stage = sys.argv[sys.argv.index('--stage') + 1]
    meta = json.load(open(os.path.join(OUT, 'sch_meta.json')))
    b = Board(D.PROJECT, meta['root'], layers=4)
    setup_board(b)
    place(b, meta)
    silk(b)
    if stage != 'place':
        import routes
        routes.apply(b)
        print('pad gnd via sites reserved', routes.gnd_vias_near_pads(b))
        routes._lock_all(b)
        if '--no-auto' not in sys.argv:
            routes.autoroute(b, PCB)
        if '--keep-reserve' not in sys.argv:
            routes.gnd_hand(b)  # (SES import drops GND items)
            print('pad gnd vias placed', routes.realize_reserved(b))
            print('postfix', routes.postfix(b, os.path.join(OUT, 'drc_prev.json')))
        print('cleanup (dangling, silk)', routes.cleanup(b))
        routes.zones(b)
        n = routes.stitch(b)
        print('stitch vias', n)
        b.fill()
    b.save(PCB)
    print('saved', PCB)
    if '--pads' in sys.argv:
        for ref, fp in sorted(b.fps.items()):
            print(ref, ' '.join(f"{p.GetNumber()}:{pcbnew.ToMM(p.GetPosition().x):.2f},{pcbnew.ToMM(p.GetPosition().y):.2f}"
                                for p in fp.Pads() if p.GetNumber()))


if __name__ == '__main__':
    main()
