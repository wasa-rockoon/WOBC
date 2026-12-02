"""Reload board with project settings (rules, hole clearance, .kicad_dru) and refill zones."""
import sys, pcbnew
path = sys.argv[1] if len(sys.argv) > 1 else 'GSDongle.kicad_pcb'
b = pcbnew.LoadBoard(path)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(path)
print('refilled', path)
