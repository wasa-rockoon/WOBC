"""Print courtyard bbox per footprint (KiCad python): cyd.py [refs...]"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith('.kicad_pcb') else 'GSDongle.kicad_pcb')
refs = [a for a in sys.argv[1:] if not a.endswith('.kicad_pcb')]
for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    if refs and fp.GetReference() not in refs: continue
    fp.BuildCourtyardCaches()
    side = "B" if fp.IsFlipped() else "F"
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if side == 'B' else pcbnew.F_CrtYd).BBox()
    f = lambda v: round(pcbnew.ToMM(v), 2)
    print(f"{fp.GetReference():4s} {side} cy x[{f(cy.GetLeft())},{f(cy.GetRight())}] y[{f(cy.GetTop())},{f(cy.GetBottom())}]")
