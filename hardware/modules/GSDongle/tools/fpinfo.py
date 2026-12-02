#!/usr/bin/env python3
"""Print footprint summary (pads, bbox, courtyard) using KiCad pcbnew API.

Run with KiCad's python:  "C:/Program Files/KiCad/9.0/bin/python.exe" fpinfo.py <lib.pretty> <name> [...]
"""
import sys
import pcbnew

mm = pcbnew.ToMM


def info(lib, name, pads=True):
    fp = pcbnew.FootprintLoad(lib, name)
    if fp is None:
        print(f"!! {name} not found in {lib}")
        return
    bb = fp.GetBoundingBox(False, False)
    print(f"== {name}  bbox x[{mm(bb.GetLeft()):.2f},{mm(bb.GetRight()):.2f}] y[{mm(bb.GetTop()):.2f},{mm(bb.GetBottom()):.2f}]  attrs={fp.GetAttributes()}")
    try:
        cy = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        print(f"   courtyard x[{mm(cy.GetLeft()):.2f},{mm(cy.GetRight()):.2f}] y[{mm(cy.GetTop()):.2f},{mm(cy.GetBottom()):.2f}]")
    except Exception:
        pass
    if pads:
        for p in fp.Pads():
            pos = p.GetPosition(); sz = p.GetSize()
            drill = p.GetDrillSize()
            layers = 'TH' if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else ('NPTH' if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else 'SMD')
            print(f"   pad {p.GetNumber():>4s} ({mm(pos.x):7.2f},{mm(pos.y):7.2f}) {mm(sz.x):.2f}x{mm(sz.y):.2f} {layers} drill={mm(drill.x):.2f}")


if __name__ == '__main__':
    lib = sys.argv[1]
    for n in sys.argv[2:]:
        info(lib, n)
