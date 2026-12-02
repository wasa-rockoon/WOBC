#!/usr/bin/env python3
"""KiCad S-expression netlist summarizer (token-saving helper).

Usage: python netsum.py <file.net> [--comps] [--nets] [--filter REGEX]
Prints components (ref, value, footprint, part fields) and nets (name: ref.pin(pinfunc)).
"""
import re
import sys


def parse_sexpr(text):
    tokens = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', text)
    stack = [[]]
    for t in tokens:
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop()
            stack[-1].append(x)
        else:
            if t.startswith('"'):
                t = t[1:-1].replace('\\"', '"')
            stack[-1].append(t)
    return stack[0][0]


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def first(node, key, default=None):
    r = find(node, key)
    return r[0] if r else default


def val(node, key, default=''):
    r = first(node, key)
    return r[1] if r and len(r) > 1 else default


def load(path):
    with open(path, encoding='utf-8') as f:
        root = parse_sexpr(f.read())
    comps = {}
    for c in find(first(root, 'components'), 'comp'):
        ref = val(c, 'ref')
        fields = {}
        fl = first(c, 'fields')
        if fl:
            for f in find(fl, 'field'):
                name = val(f, 'name')
                fields[name] = f[-1] if len(f) > 2 else ''
        lib = first(c, 'libsource')
        comps[ref] = dict(value=val(c, 'value'), footprint=val(c, 'footprint'),
                          lib=(val(lib, 'lib') + ':' + val(lib, 'part')) if lib else '',
                          fields=fields, sheet=val(first(c, 'sheetpath') or [], 'names'))
    nets = {}
    for n in find(first(root, 'nets'), 'net'):
        name = val(n, 'name')
        nodes = []
        for nd in find(n, 'node'):
            nodes.append((val(nd, 'ref'), val(nd, 'pin'), val(nd, 'pinfunction'), val(nd, 'pintype')))
        nets[name] = nodes
    return comps, nets


def main():
    args = sys.argv[1:]
    path = args[0]
    flt = None
    if '--filter' in args:
        flt = re.compile(args[args.index('--filter') + 1])
    comps, nets = load(path)
    if '--comps' in args or '--nets' not in args:
        for ref in sorted(comps, key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0))):
            c = comps[ref]
            line = f"{ref:6s} {c['value']:28s} {c['footprint']:55s} {c['lib']}"
            if flt and not flt.search(line):
                continue
            print(line)
    if '--nets' in args:
        for name, nodes in sorted(nets.items()):
            line = f"{name}: " + ' '.join(f"{r}.{p}({f})" if f else f"{r}.{p}" for r, p, f, _ in nodes)
            if flt and not flt.search(line):
                continue
            print(line)


if __name__ == '__main__':
    main()
