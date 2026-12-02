import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import pcbnew
from gen_pcb import Board, uid
d = json.load(open('test_parts.json'))
b = Board('test', d['root'], layers=4)
for p in d['parts']: b.add_part(p, 'test.kicad_sch')
b.outline_rect(0, 0, 16, 10, r=1)
ra = b.pad_pos('R1','2'); da = b.pad_pos('D1','2'); r1 = b.pad_pos('R1','1'); j1 = b.pad_pos('J1','1'); c1=b.pad_pos('C1','1')
b.track([ra, da], 'LED_A', 0.3)
b.track([j1, (j1[0]+2, r1[1]), r1], 'VDD', 0.4)
b.track([r1, (r1[0], c1[1])], 'VDD', 0.4)
for vx in (1, 15):
    b.via((vx, 9), 'GND')
b.via(( b.pad_pos('D1','1')[0]+1.2, b.pad_pos('D1','1')[1]), 'GND')
b.track([b.pad_pos('D1','1'), (b.pad_pos('D1','1')[0]+1.2, b.pad_pos('D1','1')[1])], 'GND', 0.3)
b.via((b.pad_pos('C1','2')[0]+1.0, b.pad_pos('C1','2')[1]), 'GND'); b.track([b.pad_pos('C1','2'), (b.pad_pos('C1','2')[0]+1.0, b.pad_pos('C1','2')[1])], 'GND', 0.3)
outline = [(0,0),(16,0),(16,10),(0,10)]
b.zone('GND', 'In1', outline, prio=0)
b.zone('GND', 'B', outline, prio=0)
b.zone('GND', 'F', outline, prio=0)
b.fill()
b.text('WOBC P0', (8, 8.5), size=1.0)
b.save('test.kicad_pcb')
print('pcb ok')
