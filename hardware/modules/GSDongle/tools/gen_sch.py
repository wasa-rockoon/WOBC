#!/usr/bin/env python3
"""Script-driven KiCad 9 schematic writer.

Connectivity is made with short wire stubs + net labels / power symbols on every pin, so the
schematic is generated deterministically from a single design description (see design.py).

Part dict:
  ref, lib (lib_id), value, fp (footprint lib:name), pos (x,y mm), rot (deg), mirror (None|'x'|'y'),
  nets {pin_number: net_name | 'NC'}, fields {name: value}, dnp (bool), unit (int, default 1)
"""
import uuid

import kicadlib as K
from kicadlib import Sym as S

POWER_NETS = {'GND': 'power:GND', 'VDD': 'power:VDD', 'VBUS': 'power:VBUS'}
STUB = 2.54
NS = uuid.UUID('6f1c1f3e-9a52-4b8e-9d55-8a0f4a1d0001')


def uid(*parts):
    return str(uuid.uuid5(NS, '/'.join(str(p) for p in parts)))


def eff(size=1.27, justify=None, hide=False):
    e = [S('effects'), [S('font'), [S('size'), size, size]]]
    if justify:
        e.append([S('justify')] + [S(j) for j in justify.split()])
    if hide:
        e.append([S('hide'), S('yes')])
    return e


def g(v):
    """Snap to 0.01 mm."""
    return round(v * 100) / 100


class Schematic:
    def __init__(self, project, title, paper='A3', rev='', date='', company='', comments=()):
        self.project = project
        self.root_uuid = uid(project, 'root')
        self.items = []
        self.lib_symbols = {}
        self.pwr_count = 0
        self.title = title
        self.paper = paper
        self.rev, self.date, self.company, self.comments = rev, date, company, comments
        self.netpins = {}  # net -> [(ref,pin)] for self-check
        self.placed = []
        self.coincident = {}  # (x,y) -> set of refs having a pin end there
        self.junction_labels = set()

    def prepare(self, parts):
        """Register pin end locations so that pins touching each other are connected directly (no label)."""
        for p in parts:
            sd = self._lib(p['lib'])
            for pin in K.symbol_pins(sd, p.get('unit', 1)):
                ox, oy = K.xform(pin['x'], pin['y'], p.get('rot', 0), p.get('mirror'))
                key = (round(p['pos'][0] + ox, 2), round(p['pos'][1] + oy, 2))
                self.coincident.setdefault(key, set()).add(p['ref'])

    # ---------- primitives
    def _lib(self, lib_id):
        if lib_id not in self.lib_symbols:
            self.lib_symbols[lib_id] = K.get_symbol(lib_id)
        return self.lib_symbols[lib_id]

    def wire(self, a, b):
        self.items.append([S('wire'), [S('pts'), [S('xy'), g(a[0]), g(a[1])], [S('xy'), g(b[0]), g(b[1])]],
                           [S('stroke'), [S('width'), 0], [S('type'), S('default')]],
                           [S('uuid'), uid(self.project, 'w', a, b)]])

    def label(self, name, at, direction, kind='label'):
        # direction: outward unit vector; text extends along it
        dx, dy = direction
        angle = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
        just = 'left bottom' if angle in (0, 90) else 'right bottom'
        node = [S(kind), name, [S('at'), g(at[0]), g(at[1]), angle]]
        if kind == 'global_label':
            node += [[S('shape'), S('bidirectional')], [S('fields_autoplaced'), S('yes')]]
            just = 'left' if angle in (0, 90) else 'right'
        node += [eff(1.27, just), [S('uuid'), uid(self.project, kind, name, at)]]
        self.items.append(node)

    def no_connect(self, at):
        self.items.append([S('no_connect'), [S('at'), g(at[0]), g(at[1])], [S('uuid'), uid(self.project, 'nc', at)]])

    def text(self, txt, at, size=1.27, bold=False):
        e = eff(size, 'left bottom')
        if bold:
            e[1].append([S('bold'), S('yes')])
        self.items.append([S('text'), txt, [S('exclude_from_sim'), S('no')], [S('at'), g(at[0]), g(at[1]), 0], e,
                           [S('uuid'), uid(self.project, 'text', txt, at)]])

    def rect(self, a, b):
        self.items.append([S('rectangle'), [S('start'), g(a[0]), g(a[1])], [S('end'), g(b[0]), g(b[1])],
                           [S('stroke'), [S('width'), 0.2], [S('type'), S('dash')]],
                           [S('fill'), [S('type'), S('none')]], [S('uuid'), uid(self.project, 'rect', a, b)]])

    def _symbol_node(self, lib_id, ref, value, at, rot, mirror, fields, uuid_, in_bom=True, on_board=True,
                     dnp=False, unit=1, ref_at=None, val_at=None, hide_ref=False, hide_val=False, fp=''):
        sd = self._lib(lib_id)
        node = [S('symbol'), [S('lib_id'), lib_id], [S('at'), g(at[0]), g(at[1]), rot]]
        if mirror:
            node.append([S('mirror'), S(mirror)])
        node += [[S('unit'), unit], [S('exclude_from_sim'), S('no')], [S('in_bom'), S('yes' if in_bom else 'no')],
                 [S('on_board'), S('yes' if on_board else 'no')], [S('dnp'), S('yes' if dnp else 'no')],
                 [S('uuid'), uuid_]]
        ra = ref_at or (at[0] + 2.54, at[1] - 1.27)
        va = val_at or (at[0] + 2.54, at[1] + 1.27)
        props = [('Reference', ref, ra, hide_ref), ('Value', value, va, hide_val), ('Footprint', fp, at, True),
                 ('Datasheet', (K.prop(sd, 'Datasheet') or [0, 0, ''])[2], at, True),
                 ('Description', (K.prop(sd, 'Description') or [0, 0, ''])[2], at, True)]
        for k, v in (fields or {}).items():
            props.append((k, v, at, True))
        for name, v, pa, hide in props:
            # field angle is stored relative to the symbol: compensate so text stays horizontal
            node.append([S('property'), name, v, [S('at'), g(pa[0]), g(pa[1]), (rot % 180)],
                         eff(1.27, 'left' if name in ('Reference', 'Value') else None, hide)])
        for p in K.symbol_pins(sd, unit):
            node.append([S('pin'), p['number'], [S('uuid'), uid(uuid_, 'pin', p['number'])]])
        node.append([S('instances'), [S('project'), self.project,
                                      [S('path'), '/' + self.root_uuid, [S('reference'), ref], [S('unit'), unit]]]])
        self.items.append(node)
        return sd

    def power(self, net, at, outward):
        """Place power symbol whose pin is at `at`, body extending along `outward`."""
        lib_id = POWER_NETS.get(net, net)
        sd = self._lib(lib_id)
        body = (0, -1) if net == 'GND' or lib_id == 'power:GND' else (0, 1)  # lib coords direction of body
        rot = 0
        for r in (0, 90, 180, 270):
            if K.xform(body[0], body[1], r) == (outward[0], outward[1]):
                rot = r
                break
        self.pwr_count += 1
        ref = f'#PWR0{self.pwr_count:02d}'
        ox, oy = outward
        va = (at[0] + ox * 5.0 - (1.5 if ox == 0 else 0), at[1] + oy * 5.0 + (1.0 if oy == 0 else 0))
        self._symbol_node(lib_id, ref, K.prop(sd, 'Value')[2], at, rot, None, None,
                          uid(self.project, 'pwr', self.pwr_count), in_bom=False, on_board=False,
                          hide_ref=True, val_at=va)

    def pwr_flag(self, net, at):
        """PWR_FLAG + power symbol sharing a point (for ERC: net is externally driven)."""
        self.pwr_count += 1
        self._symbol_node('power:PWR_FLAG', f'#FLG0{self.pwr_count:02d}', 'PWR_FLAG', at, 0, None, None,
                          uid(self.project, 'flg', self.pwr_count), in_bom=False, on_board=False, hide_ref=True,
                          val_at=(at[0] - 3, at[1] - 4))
        if net == 'GND':
            self.power(net, at, (0, 1))
        elif net in POWER_NETS:  # offset the power symbol so its value text does not overlap PWR_FLAG's
            b = (at[0] + 7.62, at[1])
            self.wire(at, b)
            self.power(net, b, (0, -1))
        else:
            self.wire(at, (at[0], at[1] + STUB))
            self.label(net, (at[0], at[1] + STUB), (0, 1))

    TWO_PIN = ('Device:R', 'Device:C', 'Device:LED', 'Device:Polyfuse', 'Device:D_TVS', 'Switch:SW_Push')

    def _auto_ref(self, p):
        x, y = p['pos']
        if p['lib'] in self.TWO_PIN and p.get('rot', 0) in (90, 270):
            return (x - 2.54, y - 3.3)
        return None

    def _auto_val(self, p):
        x, y = p['pos']
        if p['lib'] in self.TWO_PIN and p.get('rot', 0) in (90, 270):
            return (x - 2.54, y + 4.3)
        return None

    # ---------- parts
    def part(self, p):
        lib_id = p['lib']
        at = p['pos']
        rot = p.get('rot', 0)
        mirror = p.get('mirror')
        unit = p.get('unit', 1)
        u = uid(self.project, 'sym', p['ref'])
        p['uuid'] = u
        sd = self._symbol_node(lib_id, p['ref'], p['value'], at, rot, mirror, p.get('fields'), u,
                               dnp=p.get('dnp', False), in_bom=p.get('in_bom', True), unit=unit, ref_at=p.get('ref_at') or self._auto_ref(p), val_at=p.get('val_at') or self._auto_val(p),
                               fp=p.get('fp', ''), hide_val=p.get('hide_val', False))
        pins = K.symbol_pins(sd, unit)
        nets = p['nets']
        done_pts = {}
        for pin in pins:
            num = pin['number']
            if num not in nets:
                raise ValueError(f"{p['ref']} pin {num} ({pin['name']}) has no net assignment")
            net = nets[num]
            ox, oy = K.xform(pin['x'], pin['y'], rot, mirror)
            px, py = at[0] + ox, at[1] + oy
            d = K.pin_dir(pin['angle'], rot)
            if mirror == 'y':
                d = (-d[0], d[1])
            elif mirror == 'x':
                d = (d[0], -d[1])
            key = (round(px, 2), round(py, 2))
            self.netpins.setdefault(net, []).append((p['ref'], num))
            if key in done_pts:  # stacked pins (e.g. multiple GND at same spot)
                if done_pts[key] != net:
                    raise ValueError(f"{p['ref']} stacked pin {num} net conflict {net} vs {done_pts[key]}")
                continue
            done_pts[key] = net
            if net == 'NC':
                self.no_connect((px, py))
                continue
            if len(self.coincident.get(key, ())) > 1:  # direct pin-to-pin connection: label the junction once
                if key not in self.junction_labels and net not in POWER_NETS:
                    self.junction_labels.add(key)
                    self.label(net, (px, py), (-1, 0))
                continue
            stub = p.get('stub', {}).get(num, STUB)
            ex, ey = px + d[0] * stub, py + d[1] * stub
            self.wire((px, py), (ex, ey))
            if net in POWER_NETS:
                self.power(net, (ex, ey), d)
            else:
                self.label(net, (ex, ey), d)
        unknown = set(nets) - {pp['number'] for pp in pins}
        if unknown:
            raise ValueError(f"{p['ref']}: nets given for unknown pins {unknown}")

    # ---------- output
    def write(self, path):
        tb = [S('title_block'), [S('title'), self.title], [S('date'), self.date], [S('rev'), self.rev],
              [S('company'), self.company]]
        for i, c in enumerate(self.comments, 1):
            tb.append([S('comment'), i, c])
        root = [S('kicad_sch'), [S('version'), 20250114], [S('generator'), 'eeschema'],
                [S('generator_version'), '9.0'], [S('uuid'), self.root_uuid], [S('paper'), self.paper], tb,
                [S('lib_symbols')] + list(self.lib_symbols.values())]
        root += self.items
        root += [[S('sheet_instances'), [S('path'), '/', [S('page'), '1']]], [S('embedded_fonts'), S('no')]]
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(K.dump(root) + '\n')
