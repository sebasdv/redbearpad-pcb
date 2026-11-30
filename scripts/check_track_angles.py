"""Comprueba sobre redbearpad.kicad_pcb (no sobre el generador) que ninguna
esquina de pista gira mas de 45 grados. Cuenta tambien los cambios de capa en
vias; las esquinas en el centro de un pad no cuentan. Ejecutar con el python
de KiCad. Sale con codigo 1 si alguna esquina no cumple.
"""
import math, os, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
board = pcbnew.LoadBoard(os.path.normpath(os.path.join(HERE, "..", "redbearpad.kicad_pcb")))

def key(p):
    return (round(p.x / 1e6, 3), round(p.y / 1e6, 3))

pads = {key(p.GetPosition()) for fp in board.GetFootprints() for p in fp.Pads()}
ends = {}                                   # (net, punto) -> [otro extremo]
nseg = 0
for t in board.GetTracks():
    if t.Type() != pcbnew.PCB_TRACE_T:
        continue
    nseg += 1
    a, b = key(t.GetStart()), key(t.GetEnd())
    for p, q in ((a, b), (b, a)):
        ends.setdefault((t.GetNetname(), p), []).append(q)

bad, worst = [], 0.0
for (net, (x, y)), others in ends.items():
    if (x, y) in pads or len(others) < 2:
        continue
    if len(others) != 2:
        bad.append((net, x, y, "union en T"))
        continue
    u, v = [((q[0] - x) / math.hypot(q[0] - x, q[1] - y),
             (q[1] - y) / math.hypot(q[0] - x, q[1] - y)) for q in others]
    turn = 180 - math.degrees(math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))))
    worst = max(worst, turn)
    if turn > 45.5:
        bad.append((net, x, y, "%.1f grados" % turn))

print("segmentos: %d, giro maximo: %.1f grados" % (nseg, worst))
for b in bad:
    print("NO CUMPLE:", *b)
sys.exit(1 if bad else 0)
