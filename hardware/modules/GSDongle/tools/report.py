#!/usr/bin/env python3
"""Summarize kicad-cli ERC/DRC JSON reports. Usage: report.py erc.json|drc.json [...]  (exit 1 if errors)"""
import collections
import json
import sys


def violations(d):
    if 'sheets' in d:
        for s in d['sheets']:
            for v in s['violations']:
                yield 'erc', v
    else:
        for k in ('violations', 'unconnected_items', 'schematic_parity'):
            for v in d.get(k, []):
                yield k, v


def main():
    bad = 0
    for f in sys.argv[1:]:
        d = json.load(open(f, encoding='utf-8'))
        cnt = collections.Counter()
        lines = []
        for kind, v in violations(d):
            cnt[(kind, v['severity'], v['type'])] += 1
            if v['severity'] in ('error', 'warning'):
                items = '; '.join(i['description'][:70] for i in v.get('items', [])[:2])
                lines.append(f"  [{kind}/{v['severity']}/{v['type']}] {v['description'][:80]} :: {items}")
            if v['severity'] == 'error':
                bad += 1
        print(f'== {f}: ' + (', '.join(f'{k[0]}/{k[1]}/{k[2]}={n}' for k, n in sorted(cnt.items())) or 'CLEAN'))
        for l in lines[:40]:
            print(l)
        if len(lines) > 40:
            print(f'  ... {len(lines) - 40} more')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
