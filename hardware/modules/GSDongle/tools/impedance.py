#!/usr/bin/env python3
"""Controlled-impedance estimates for the assumed stackup (JLCPCB JLC04161H-7628, 1.6mm, 4L).

L1/L4 outer 1oz (t=0.035mm), prepreg 7628 h=0.2104mm er=4.4 (L1-L2, L3-L4). Closed-form approximations
(Hammerstad-Jensen microstrip, Wadell CPWG, IPC-2141 style coupling) — accuracy ~±5-10%.
Final values must be confirmed with the fab's impedance calculator before ordering (see TODO).
"""
import math

H, T, ER = 0.2104, 0.035, 4.4


def ms_z0(w, h=H, t=T, er=ER):
    # Hammerstad-Jensen with thickness correction
    if t > 0:
        dw = (t / math.pi) * (1 + math.log(4 * math.e / math.sqrt((t / h) ** 2 + (1 / math.pi / (w / t + 1.1)) ** 2)))
        w = w + dw * (1 + 1 / math.cosh(math.sqrt(er - 1))) / 2
    u = w / h
    a = 1 + (1 / 49) * math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) + (1 / 18.7) * math.log(1 + (u / 18.1) ** 3)
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    eeff = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
    z0 = 60 / math.sqrt(eeff) * math.log(f / u + math.sqrt(1 + (2 / u) ** 2))
    return z0, eeff


def diff_z(w, s, h=H):
    z0, _ = ms_z0(w, h)
    return 2 * z0 * (1 - 0.48 * math.exp(-0.96 * s / h))


def _k_ratio(k):
    kp = math.sqrt(1 - k * k)
    if k <= 0.7071:
        return math.pi / math.log(2 * (1 + math.sqrt(kp)) / (1 - math.sqrt(kp)))
    return math.log(2 * (1 + math.sqrt(k)) / (1 - math.sqrt(k))) / math.pi


def cpwg_z0(w, g, h=H, er=ER):
    k = w / (w + 2 * g)
    k1 = math.tanh(math.pi * w / (4 * h)) / math.tanh(math.pi * (w + 2 * g) / (4 * h))
    r = _k_ratio(k)       # K(k)/K(k')
    r1 = _k_ratio(k1)     # K(k1)/K(k1')
    eeff = (1 + er * r1 / r) / (1 + r1 / r)
    z0 = 60 * math.pi / math.sqrt(eeff) / (r + r1)
    return z0, eeff


if __name__ == '__main__':
    print('stackup: h=%.4f t=%.3f er=%.1f' % (H, T, ER))
    for w in (0.30, 0.34, 0.36, 0.38, 0.40):
        print(f'  microstrip w={w:.2f}: Z0={ms_z0(w)[0]:.1f} ohm')
    for w, g in ((0.36, 0.20), (0.40, 0.20), (0.40, 0.25), (0.45, 0.30), (0.38, 0.30)):
        print(f'  CPWG w={w:.2f} g={g:.2f}: Z0={cpwg_z0(w, g)[0]:.1f} ohm')
    for w, s in ((0.20, 0.15), (0.18, 0.15), (0.20, 0.20), (0.16, 0.15), (0.15, 0.15)):
        print(f'  diff w={w:.2f} s={s:.2f}: Zdiff={diff_z(w, s):.1f} ohm')
