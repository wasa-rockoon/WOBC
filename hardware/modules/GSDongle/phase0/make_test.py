"""Phase0 tool-chain test: schematic -> ERC -> PCB (place/route/zone) -> DRC -> Gerber -> render."""
import os, sys, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
PRJ = 'test'
parts = [
 dict(ref='J1', lib='Connector:Conn_01x02_Pin', value='PWR', fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
      pos=(50.8, 50.8), nets={'1': 'VDD', '2': 'GND'}, pcb=dict(pos=(3, 5), rot=0)),
 dict(ref='R1', lib='Device:R', value='470', fp='Resistor_SMD:R_0603_1608Metric', pos=(76.2, 45.72),
      nets={'1': 'VDD', '2': 'LED_A'}, pcb=dict(pos=(9, 4), rot=0)),
 dict(ref='D1', lib='Device:LED', value='RED', fp='LED_SMD:LED_0805_2012Metric', pos=(91.44, 50.8), rot=0,
      nets={'1': 'GND', '2': 'LED_A'}, pcb=dict(pos=(13, 4), rot=180)),
 dict(ref='C1', lib='Device:C', value='100n', fp='Capacitor_SMD:C_0603_1608Metric', pos=(66.04, 60.96),
      nets={'1': 'VDD', '2': 'GND'}, pcb=dict(pos=(9, 7), rot=0)),
]
if __name__ == '__main__' and 'pcb' not in sys.argv:
    from gen_sch import Schematic
    s = Schematic(PRJ, 'Phase0 test', paper='A4')
    for p in parts: s.part(p)
    s.pwr_flag('VDD', (40.64, 76.2)); s.pwr_flag('GND', (50.8, 76.2))
    s.write(PRJ + '.kicad_sch')
    json.dump({'root': s.root_uuid, 'parts': parts}, open(PRJ + '_parts.json', 'w'))
    print('sch ok')
