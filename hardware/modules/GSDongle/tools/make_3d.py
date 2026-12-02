#!/usr/bin/env python3
"""Simple box-shaped VRML 3D models for parts that have no 3D model in WOBC/KiCad libraries.

Only used for visual 3D rendering / interference checks (outline dimensions from datasheets). Output:
GSDongle.3dshapes/*.wrl. KiCad VRML unit = 0.1 inch; VRML +Y = board -Y.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'GSDongle.3dshapes'))
U = 1 / 2.54  # mm -> VRML units


def box(x0, x1, y0, y1, z0, z1, rgb):
    """Box in footprint mm coordinates (y down)."""
    cx, cy, cz = (x0 + x1) / 2, -(y0 + y1) / 2, (z0 + z1) / 2
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    return (f'Transform {{ translation {cx*U:.4f} {cy*U:.4f} {cz*U:.4f} children [ Shape {{ '
            f'appearance Appearance {{ material Material {{ diffuseColor {rgb} }} }} '
            f'geometry Box {{ size {sx*U:.4f} {sy*U:.4f} {sz*U:.4f} }} }} ] }}\n')


MODELS = {
    # E220-900T22S(JP): 16 x 26 x 3 mm, pads at x=+-8.25, pin1 row y=0, body to y=-24.1..+1.9
    'E220-900T22S_JP': [box(-8.0, 8.0, -24.1, 1.9, 0, 2.2, '0.1 0.35 0.15'),
                        box(-7.0, 7.0, -21.5, -1.0, 2.2, 3.0, '0.75 0.75 0.75')],
    # USB-A plug (Chang Enn USB-4AM103AS): shell 12.0 x 4.5, front at x=-19, rear insulator to x=+0.2
    'USB_A_Plug_ChangEnn': [box(-19.0, -4.3, -6.0, 6.0, 0, 4.5, '0.8 0.8 0.82'),
                            box(-4.3, 0.2, -6.0, 6.0, 0, 4.5, '0.15 0.15 0.15')],
    # SMA edge jack S-063-49: threaded body d6.35 (x -8.29..-0.41), flange 6.35 sq, centered on pin (z~0.5)
    'SMA_edge_S-063-49': [box(-8.29, -0.41, -2.65, 2.65, 0.5 - 2.65, 0.5 + 2.65, '0.85 0.7 0.2'),
                          box(-0.41, 0.74, -3.17, 3.17, 0.5 - 3.17, 0.5 + 3.17, '0.85 0.7 0.2'),
                          box(0.74, 5.5, -0.4, 0.4, 0.0, 0.4, '0.9 0.8 0.3')],
    # TVAF06-A020B-R tactile switch: ~3.4 x 5.8 body, 2.5 h
    'TVAF06-A020B-R': [box(-1.7, 1.7, -2.9, 2.9, 0, 2.0, '0.2 0.2 0.2'),
                       box(-0.8, 0.8, -1.2, 1.2, 2.0, 2.5, '0.9 0.9 0.9')],
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, shapes in MODELS.items():
        with open(os.path.join(OUT, name + '.wrl'), 'w', newline='\n') as f:
            f.write('#VRML V2.0 utf8\n# GSDongle simple outline model (tools/make_3d.py)\n')
            f.writelines(shapes)
    print('3d ok', OUT)


if __name__ == '__main__':
    main()
