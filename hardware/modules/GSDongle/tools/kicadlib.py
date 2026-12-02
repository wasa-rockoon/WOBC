#!/usr/bin/env python3
"""Minimal KiCad S-expression utilities + symbol library access (no KiCad dependency).

Used by gen_sch.py. Works with KiCad 9 .kicad_sym files.
"""
import copy
import math
import os
import re

KICAD_SHARE = os.environ.get('KICAD_SHARE', 'C:/Program Files/KiCad/9.0/share/kicad')
WOBC_LIB = os.path.normpath(os.path.join(os.path.dirname(__file__), '../../../library'))


class Sym(str):
    """Unquoted atom."""


def parse(text):
    tokens = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', text)
    stack = [[]]
    for t in tokens:
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop()
            stack[-1].append(x)
        elif t.startswith('"'):
            stack[-1].append(t[1:-1].replace('\\"', '"').replace('\\\\', '\\'))
        else:
            stack[-1].append(Sym(t))
    return stack[0]


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'


def dump(node, indent=0):
    """Serialize nested list to S-expression text."""
    if not isinstance(node, list):
        if isinstance(node, Sym):
            return str(node)
        if isinstance(node, bool):
            return 'yes' if node else 'no'
        if isinstance(node, (int,)):
            return str(node)
        if isinstance(node, float):
            s = f'{node:.4f}'.rstrip('0').rstrip('.')
            return s if s not in ('-0', '') else '0'
        return q(node)
    simple = all(not isinstance(c, list) for c in node)
    if simple and len(node) < 12:
        return '(' + ' '.join(dump(c) for c in node) + ')'
    pad = '\t' * (indent + 1)
    out = '(' + dump(node[0])
    for c in node[1:]:
        if isinstance(c, list):
            out += '\n' + pad + dump(c, indent + 1)
        else:
            out += ' ' + dump(c)
    out += '\n' + '\t' * indent + ')'
    return out


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def first(node, key):
    r = find(node, key)
    return r[0] if r else None


def prop(symnode, name):
    for p in find(symnode, 'property'):
        if p[1] == name:
            return p
    return None


_lib_cache = {}


def lib_path(libname):
    cands = [os.path.join(os.path.dirname(__file__), '..', libname + '.kicad_sym'),
             os.path.join(WOBC_LIB, libname + '.kicad_sym'),
             os.path.join(KICAD_SHARE, 'symbols', libname + '.kicad_sym')]
    for c in cands:
        if os.path.exists(c):
            return c
    raise FileNotFoundError(libname)


def load_lib(libname):
    if libname not in _lib_cache:
        with open(lib_path(libname), encoding='utf-8') as f:
            root = parse(f.read())[0]
        _lib_cache[libname] = {s[1]: s for s in find(root, 'symbol')}
    return _lib_cache[libname]


def get_symbol(lib_id):
    """Return flattened symbol definition (deep copy) named 'Lib:Name' for lib_symbols."""
    libname, name = lib_id.split(':', 1)
    lib = load_lib(libname)
    s = copy.deepcopy(lib[name])
    ext = first(s, 'extends')
    if ext:
        parent = get_symbol(libname + ':' + ext[1])
        # child overrides properties; geometry/units come from parent (renamed)
        merged = [Sym('symbol'), name]
        child_props = {p[1]: p for p in find(s, 'property')}
        for item in parent[2:]:
            if isinstance(item, list) and item[0] == 'property':
                merged.append(child_props.pop(item[1], item))
            elif isinstance(item, list) and item[0] == 'symbol':
                u = copy.deepcopy(item)
                u[1] = re.sub(r'^.*?(_\d+_\d+)$', name + r'\1', u[1])
                merged.append(u)
            else:
                merged.append(item)
        for p in child_props.values():
            merged.append(p)
        s = merged
    s = copy.deepcopy(s)
    s[1] = lib_id
    return s


def symbol_pins(symdef, unit=1, convert=1):
    """Return list of dict(number,name,type,x,y,angle,length) in library coords (Y up)."""
    pins = []
    for u in find(symdef, 'symbol'):
        m = re.search(r'_(\d+)_(\d+)$', u[1])
        uu, cc = int(m.group(1)), int(m.group(2))
        if uu not in (0, unit) or cc not in (0, convert):
            continue
        for p in find(u, 'pin'):
            at = first(p, 'at')
            pins.append(dict(type=str(p[1]), number=first(p, 'number')[1], name=first(p, 'name')[1],
                             x=float(at[1]), y=float(at[2]), angle=float(at[3]) if len(at) > 3 else 0.0,
                             length=float(first(p, 'length')[1]),
                             hidden=any(isinstance(c, Sym) and c == 'hide' for c in p) or bool(first(p, 'hide'))))
    return pins


def xform(x, y, rot, mirror=None):
    """Library coords (Y up) -> schematic offset (Y down) for symbol rotation rot (deg, CCW)."""
    if mirror == 'x':
        y = -y
    elif mirror == 'y':
        x = -x
    r = math.radians(rot)
    xr = x * math.cos(r) - y * math.sin(r)
    yr = x * math.sin(r) + y * math.cos(r)
    return round(xr, 4), round(-yr, 4)


def pin_dir(angle, rot):
    """Outward direction (schematic, Y down) unit vector of the pin's free end."""
    a = math.radians(angle + 180 + rot)
    dx, dy = math.cos(a), math.sin(a)
    return round(dx), round(-dy)
