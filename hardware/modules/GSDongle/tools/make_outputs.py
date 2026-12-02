#!/usr/bin/env python3
"""Generate fabrication + documentation outputs into hardware/modules/GSDongle/fab and /out.

  fab/gerber/      Gerbers (JLCPCB naming via KiCad defaults) + Excellon drill + zip
  fab/GSDongle_bom.csv, docs/BOM.md   hand-assembly BOM (秋月/DigiKey/マルツ) with purchase qty
  out/assembly_top.svg, out/assembly_bottom.svg   assembly drawings (refs on Fab)
  out/erc.rpt, out/drc.rpt   human readable reports
  out/GSDongle_schematic.pdf, out/render_*.png (top/bottom/iso), out/pcb_layers.pdf
Run with normal python (calls kicad-cli).
"""
import collections
import csv
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402

PRJ = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(PRJ, 'out')
FAB = os.path.join(PRJ, 'fab')
K = 'C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'
PCB = os.path.join(PRJ, 'GSDongle.kicad_pcb')
SCH = os.path.join(PRJ, 'GSDongle.kicad_sch')


def run(*args):
    r = subprocess.run([K] + list(args), capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode not in (0, 5):
        print('!!', ' '.join(args[:3]), r.returncode, (r.stdout + r.stderr)[-300:])
    return r.returncode


SUPPLIER_ORDER = ['秋月', 'DigiKey', 'マルツ']


def _bom_rows():
    """Group BOM parts by supplier part number (one purchase line each)."""
    groups = collections.OrderedDict()
    for p in D.PARTS:
        if p.get('in_bom', True) is False:
            continue
        f = p.get('fields', {})
        key = f.get('SupplierPN') or (p['value'], p['fp'])
        g = groups.setdefault(key, dict(refs=[], p=p, f=f))
        g['refs'].append(p['ref'])
    rows = []
    for key, g in groups.items():
        f, p = g['f'], g['p']
        pack, price, cur, url = D.PROCURE[f['SupplierPN']]
        vals = list(dict.fromkeys(q['value'] for q in D.PARTS if q['ref'] in g['refs']))
        rows.append(dict(supplier=f['Supplier'], spn=f['SupplierPN'], mpn=f.get('MPN', ''), value='/'.join(vals),
                         refs=' '.join(sorted(g['refs'], key=lambda r: (r.rstrip('0123456789'), int(r[len(r.rstrip('0123456789')):])))),
                         qty=len(g['refs']), fp=p['fp'].split(':')[1], pack=pack, price=price, cur=cur, url=url,
                         note=f.get('Note', '')))
    rows.sort(key=lambda r: (SUPPLIER_ORDER.index(r['supplier']), r['refs']))
    return rows


def _jpy(r, n):
    packs = -(-r['qty'] * n // r['pack'])
    unit = r['price'] * (D.USD_JPY if r['cur'] == 'USD' else 1)
    return packs, round(packs * unit)


def bom(n=5):
    """Hand-assembly BOM (no PCBA): fab/GSDongle_bom.csv + docs/BOM.md (purchase quantities for n boards)."""
    rows = _bom_rows()
    path = os.path.join(FAB, 'GSDongle_bom.csv')
    with open(path, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh)
        w.writerow(['No', '購入先', '購入先品番', 'メーカー型番', '値', '部品番号', '数/台', 'フットプリント', '入数',
                    'パック価格', '通貨', f'{n}台分 必要数', f'{n}台分 購入パック数', f'{n}台分 小計(円)', 'URL', '備考'])
        for i, r in enumerate(rows, 1):
            packs, jpy = _jpy(r, n)
            w.writerow([i, r['supplier'], r['spn'], r['mpn'], r['value'], r['refs'], r['qty'], r['fp'], r['pack'],
                        r['price'], r['cur'], r['qty'] * n, packs, jpy, r['url'], r['note']])
        for (name, q, sup, spn, price, url, note) in D.OPTIONAL:
            w.writerow(['opt', sup, spn, name, '', '', q, '', 1, price, 'JPY', q * n, q * n, price * q * n, url, note])
    # markdown
    L = [f'# GSDongle 部品表（手はんだ組立・PCBA なし）', '',
         f'`tools/make_outputs.py` が `tools/design.py` から自動生成（手編集しない）。価格は 2026-12-02 確認'
         f'（秋月=税込, DigiKey=1個単価 USD を 1 USD={D.USD_JPY} 円で換算）。在庫・価格は発注時に要再確認。', '']
    tot1 = totn = 0
    sub = collections.OrderedDict()
    for sup in SUPPLIER_ORDER:
        rs = [r for r in rows if r['supplier'] == sup]
        if not rs:
            continue
        L += [f'## {sup}', '', f'| 品番 | 型番 | 値 | 部品番号 | 数/台 | 入数 | パック価格 | {n}台分 パック数 | {n}台分 小計(円) |',
              '|---|---|---|---|---|---|---|---|---|']
        s1 = sn = 0
        for r in rs:
            packs, jpy = _jpy(r, n)
            p1, j1 = _jpy(r, 1)
            s1 += j1
            sn += jpy
            pr = f"¥{r['price']:,}" if r['cur'] == 'JPY' else f"${r['price']:.3f}"
            L.append(f"| [{r['spn']}]({r['url']}) | {r['mpn']} | {r['value']} | {r['refs']} | {r['qty']} | {r['pack']} | {pr} | {packs} | {jpy:,} |")
        L += ['', f'小計: 1台分 {s1:,} 円 / {n}台分 {sn:,} 円', '']
        sub[sup] = (s1, sn)
        tot1 += s1
        totn += sn
    L += ['## 任意（基板外）', '', '| 購入先 | 品番 | 品名 | 価格 | 備考 |', '|---|---|---|---|---|']
    for (name, q, sup, spn, price, url, note) in D.OPTIONAL:
        L.append(f'| {sup} | [{spn}]({url}) | {name} | ¥{price:,} | {note} |')
    L += ['', '## 合計（部品のみ, 送料・基板代別）', '', f'| | 1台分 | {n}台分 | {n}台分の1台あたり |', '|---|---|---|---|']
    for sup, (s1, sn) in sub.items():
        L.append(f'| {sup} | {s1:,} | {sn:,} | {round(sn / n):,} |')
    L.append(f'| **部品合計** | **{tot1:,}** | **{totn:,}** | **{round(totn / n):,}** |')
    L += ['', '- 1台分は最小パック単位で購入した場合（抵抗100個入など）の金額。',
          '- 基板（JLCPCB 4層, PCBA なし）と各社送料は `docs/procurement_cost.md` を参照。', '']
    md = os.path.join(PRJ, 'docs', 'BOM.md')
    open(md, 'w', encoding='utf-8').write('\n'.join(L))
    return path, md, tot1, totn


def main():
    os.makedirs(OUT, exist_ok=True)
    gdir = os.path.join(FAB, 'gerber')
    if os.path.isdir(gdir):
        shutil.rmtree(gdir)
    os.makedirs(gdir)
    # PCB only (no PCBA / no stencil): copper, mask, silk, outline
    layers = 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts'
    run('pcb', 'export', 'gerbers', '--no-protel-ext', '-l', layers, '-o', gdir + '/', PCB)
    run('pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th', '--generate-map',
        '--map-format', 'pdf', '-o', gdir + '/', PCB)
    shutil.make_archive(os.path.join(FAB, 'GSDongle_gerber'), 'zip', gdir)
    print('BOM:', bom())
    run('sch', 'erc', '--format', 'report', '--severity-all', '-o', os.path.join(OUT, 'erc.rpt'), SCH)
    run('pcb', 'drc', '--format', 'report', '--severity-all', '--schematic-parity', '-o', os.path.join(OUT, 'drc.rpt'), PCB)
    run('sch', 'export', 'pdf', '-o', os.path.join(OUT, 'GSDongle_schematic.pdf'), SCH)
    run('pcb', 'export', 'pdf', '--mode-separate', '-l',
        'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Fab,B.Fab', '--include-border-title',
        '-o', os.path.join(OUT, 'pcb_layers') + '/', PCB)
    # assembly drawings for hand soldering (reference designators are on the Fab layers)
    for side, lay, extra in (('top', 'F.Fab,F.Silkscreen,F.Paste,Edge.Cuts', []),
                             ('bottom', 'B.Fab,B.Silkscreen,B.Paste,Edge.Cuts', ['--mirror'])):
        run('pcb', 'export', 'svg', '--mode-single', '-l', lay, '--exclude-drawing-sheet', '--page-size-mode', '2',
            '--black-and-white', *extra, '-o', os.path.join(OUT, f'assembly_{side}.svg'), PCB)
    for side in ('top', 'bottom'):
        run('pcb', 'render', '--side', side, '-w', '1600', '-h', '1200', '--quality', 'high',
            '-o', os.path.join(OUT, f'render_{side}.png'), PCB)
    run('pcb', 'render', '--side', 'top', '--rotate', '325,0,30', '-w', '1600', '-h', '1200', '--quality', 'high',
        '-o', os.path.join(OUT, 'render_3d_iso.png'), PCB)
    run('pcb', 'export', 'step', '--subst-models', '-o', os.path.join(OUT, 'GSDongle.step'), PCB)
    print('outputs done')


if __name__ == '__main__':
    main()
