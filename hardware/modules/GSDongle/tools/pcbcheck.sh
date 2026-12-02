#!/bin/bash
# full PCB rebuild + refill + DRC summary (run from project dir)
export PYTHONIOENCODING=utf-8
KP="/c/Program Files/KiCad/9.0/bin/python.exe"; K="/c/Program Files/KiCad/9.0/bin/kicad-cli.exe"
"$KP" tools/build_pcb.py "$@" 2>&1 | grep -vE "image handler" | tail -3
"$KP" tools/refill.py 2>&1 | tail -1
"$K" pcb drc --schematic-parity --format json --severity-all -o out/drc.json GSDongle.kicad_pcb >/dev/null 2>&1
python - <<'PY'
import json,collections
d=json.load(open('out/drc.json',encoding='utf-8'))
print(dict(collections.Counter((v['severity'],v['type']) for v in d['violations'])), 'unconnected', len(d['unconnected_items']),'parity',len(d.get('schematic_parity',[])))
for v in d['unconnected_items'][:10]+[v for v in d['violations'] if v['severity']=='error'][:15]+d.get('schematic_parity',[])[:5]:
    print(' ', v['type'], ' | '.join(i['description'][:45]+str((round(i['pos']['x'],2),round(i['pos']['y'],2))) for i in v['items']))
PY
