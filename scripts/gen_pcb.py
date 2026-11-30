"""Genera redbearpad.kicad_pcb desde el netlist + tabla de placement del spec.
Ejecutar con el python de KiCad (tiene el modulo pcbnew).
"""
import math
import os, re
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
PCB = os.path.join(ROOT, "redbearpad.kicad_pcb")
NETFILE = os.path.join(ROOT, "redbearpad.net")
LOCAL_LIB = os.path.join(ROOT, "libs", "redbearpad.pretty")
# Ruta de los footprints estandar de KiCad. Ajustar segun instalacion local
# si se mueve a otra maquina o cambia la version (p.ej. 9.0 -> 9.1).
KICAD_FP = os.path.join(os.environ.get(
    "KICAD_SHARE", r"C:\Program Files\KiCad\9.0\share\kicad"), "footprints")

def MM(x, y):
    return pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6)))

def FMM(v):
    return int(round(v * 1e6))

# ---------- parsear netlist ----------
# El parser asume el orden (ref ...)(pin ...) del exportador de netlist de
# KiCad 9. Si una version futura reordena las subclaves del nodo, la regex
# dejaria de coincidir y se perderian conexiones (sin error visible): revisar
# aqui si tras un upgrade de KiCad aparecen nets sin rutear.
def balanced(text, start):
    depth = 0
    j = start
    while True:
        if text[j] == "(":
            depth += 1
        elif text[j] == ")":
            depth -= 1
            if depth == 0:
                return text[start:j + 1]
        j += 1

text = open(NETFILE, encoding="utf-8").read()
NETS = {}          # nombre -> [(ref, pin)]
idx = 0
while True:
    m = re.search(r"\(net\s+\(code", text[idx:])
    if not m:
        break
    blk = balanced(text, idx + m.start())
    name = re.search(r'\(name\s+"([^"]+)"\)', blk).group(1)
    nodes = [(n.group(1), n.group(2)) for n in
             re.finditer(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', blk)]
    if len(nodes) > 1:
        NETS[name.lstrip("/")] = nodes
    idx = idx + m.start() + len(blk)

# ---------- placement ----------
BTN_LIB = os.path.join(KICAD_FP, "Button_Switch_THT.pretty")
TACT_FP = (BTN_LIB, "SW_PUSH_6mm")           # origen en pad 1; centro = +(3.25, 2.25)
ANGLED_FP = (BTN_LIB, "SW_Tactile_SPST_Angled_PTS645Vx58-2LFS")
S14 = (os.path.join(KICAD_FP, "Connector_PinSocket_2.54mm.pretty"),
       "PinSocket_1x14_P2.54mm_Vertical")
HOLE = (LOCAL_LIB, "MountingHole_3.1mm")
BLENDMICRO_FP = (LOCAL_LIB, "BlendMicro_Module")

W, H = 96.0, 46.0                      # contorno de la placa (mm)
# Centro del cuerpo de cada tact frontal. Cruceta en cruz centrada en (16, 25),
# ABXY en diamante centrado en (80, 25), radio 9 mm.
CENTER = {
    "SW1": (16, 16), "SW2": (16, 34), "SW3": (7, 25), "SW4": (25, 25),   # Up Dn Iz De
    "SW5": (71, 25), "SW6": (80, 16), "SW7": (80, 34), "SW8": (89, 25),  # X Y A B
    "SW11": (32, 40), "SW12": (64, 40),                                  # Select Start
}

PLACE = {
    # L y R acodados: cara frontal del cuerpo a ras del canto (origen y=2.59),
    # centro del cuerpo en x=16 / x=80 (origen x = centro - 2.25). Embolo x58
    # sobresale 3.26 mm. Orientacion 0: el footprint ya apunta a -y.
    "SW9":  (ANGLED_FP, 13.75, 2.59, False),
    "SW10": (ANGLED_FP, 77.75, 2.59, False),
    "J1": (S14, 40.38, 1.667, True),
    "J2": (S14, 55.62, 1.667, True),
    "H1": (HOLE, 4, 4, False), "H2": (HOLE, 92, 4, False),
    "H3": (HOLE, 4, H - 4, False), "H4": (HOLE, 92, H - 4, False),
    # Placeholder visual (sin pads, sin nets) del modulo Blend Micro enchufado
    # en J1/J2; ver libs/redbearpad.pretty/BlendMicro_Module.kicad_mod. NO se
    # flipea: el footprint ya se autoria nativo en B.Cu.
    "BLENDMICRO1": (BLENDMICRO_FP, 48.0, 21.044, False),
}
for _ref, (_cx, _cy) in CENTER.items():
    PLACE[_ref] = (TACT_FP, _cx - 3.25, _cy - 2.25, False)

board = pcbnew.NewBoard(PCB)

net_objs = {}
for name in NETS:
    n = pcbnew.NETINFO_ITEM(board, name)
    board.Add(n)
    net_objs[name] = n

fps = {}
for ref, ((lib, fpname), x, y, flip) in PLACE.items():
    fp = pcbnew.FootprintLoad(lib, fpname)
    assert fp is not None, (lib, fpname)
    fp.SetReference(ref)
    if ref in ("J1", "J2"):
        # BlendMicro_Module_V1_mirrored.step ya incluye sus propios headers
        # modelados; el modelo de fabrica del PinSocket queda redundante y
        # duplicado visualmente si se deja (se probo, quedaba superpuesto).
        # Se limpia aca en vez de editar el .kicad_mod de la libreria del
        # sistema de KiCad (compartida con otros proyectos).
        fp.Models().clear()
    board.Add(fp)
    if flip:
        # KiCad 9: el espejo izq-der deja la orientacion en 180 y las Y de los
        # pads correctas (pad 1 arriba, pad 14 abajo); no resetear orientacion
        # despues porque rotaria los pads hacia arriba.
        fp.Flip(MM(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetPosition(MM(x, y))
    else:
        fp.SetPosition(MM(x, y))
        fp.SetOrientationDegrees(0)
    fps[ref] = fp

for name, nodes in NETS.items():
    for ref, pin in nodes:
        pads = [p for p in fps[ref].Pads() if p.GetNumber() == pin]
        assert pads, (ref, pin)
        for pad in pads:                 # todos los pads con ese numero
            pad.SetNet(net_objs[name])

# ---------- asserts de posiciones de pads (el "test" de placement) ----------
def pad_at(ref, pin):
    p = fps[ref].FindPadByNumber(pin).GetPosition()
    return (p.x / 1e6, p.y / 1e6)

def close(a, b, tol=0.01):
    return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol

# centro de cada tact frontal = promedio de sus 4 pads
for ref, (cx, cy) in CENTER.items():
    xs = [p.GetPosition().x / 1e6 for p in fps[ref].Pads()]
    ys = [p.GetPosition().y / 1e6 for p in fps[ref].Pads()]
    assert close((sum(xs) / len(xs), sum(ys) / len(ys)), (cx, cy)), ref
# toda pata numerada "1"/"2" de todo switch tiene net (SW_PUSH_6mm trae dos
# pads "1" y dos "2": si solo se asigna el primero, dos patas quedan flotando)
for ref, fp in fps.items():
    if ref.startswith("SW"):
        for p in fp.Pads():
            if p.GetNumber() in ("1", "2"):
                assert p.GetNetname() in (ref, "GND"), (ref, p.GetNumber())
# el embolo de L/R sobresale del canto superior (y=0) y sus pads quedan dentro
for ref in ("SW9", "SW10"):
    bb = fps[ref].GetBoundingBox(False)       # sin textos: fab incluye embolo
    assert bb.GetTop() / 1e6 < -2.0, (ref, bb.GetTop() / 1e6)
    assert min(p.GetPosition().y for p in fps[ref].Pads()) / 1e6 > 1.0, ref
assert close(pad_at("J1", "1"), (40.38, 1.667)), pad_at("J1", "1")
assert close(pad_at("J1", "14"), (40.38, 34.687)), pad_at("J1", "14")
assert close(pad_at("J2", "2"), (55.62, 4.207)), pad_at("J2", "2")
assert close(pad_at("J2", "8"), (55.62, 19.447)), pad_at("J2", "8")
assert fps["J1"].GetLayer() == pcbnew.B_Cu, "J1 debe estar en la cara inferior"
assert fps["J2"].GetLayer() == pcbnew.B_Cu, "J2 debe estar en la cara inferior"

# ---------- contorno: rect W x H, esquinas r=1 ----------
def edge_seg(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(MM(x1, y1)); s.SetEnd(MM(x2, y2))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FMM(0.1))
    board.Add(s)

def edge_arc(sx, sy, mx, my, ex, ey):
    a = pcbnew.PCB_SHAPE(board)
    a.SetShape(pcbnew.SHAPE_T_ARC)
    a.SetArcGeometry(MM(sx, sy), MM(mx, my), MM(ex, ey))
    a.SetLayer(pcbnew.Edge_Cuts); a.SetWidth(FMM(0.1))
    board.Add(a)

R = 1.0
K = R * (1 - 0.70710678)   # sagita del punto medio del arco de 90 grados
edge_seg(R, 0, W - R, 0)
edge_seg(W, R, W, H - R)
edge_seg(W - R, H, R, H)
edge_seg(0, H - R, 0, R)
edge_arc(W - R, 0, W - K, K, W, R)
edge_arc(W, H - R, W - K, H - K, W - R, H)
edge_arc(R, H, K, H - K, 0, H - R)
edge_arc(0, R, K, K, R, 0)

# ---------- zonas GND ----------
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net_objs["GND"])
    z.SetLocalClearance(FMM(0.3))
    z.SetMinThickness(FMM(0.25))
    outline = z.Outline()
    outline.NewOutline()
    for px, py in ((0, 0), (W, 0), (W, H), (0, H)):
        outline.Append(FMM(px), FMM(py))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    board.Add(z)

# ---------- keepouts: la zona no debe acercarse a los agujeros NPTH ----------
def npth_keepout(cx, cy, r, segs=32):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowTracks(False)
    z.SetDoNotAllowVias(False)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    lset = pcbnew.LSET()
    lset.AddLayer(pcbnew.F_Cu)
    lset.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(lset)
    o = z.Outline()
    o.NewOutline()
    for i in range(segs):
        a = 2 * math.pi * i / segs
        o.Append(FMM(cx + r * math.cos(a)), FMM(cy + r * math.sin(a)))
    board.Add(z)

for ref, (_, x, y, _) in PLACE.items():
    if ref.startswith("H"):
        npth_keepout(x, y, 1.95)         # agujero de montaje 3.1 mm

# ---------- pistas ----------
# (net, capa, ancho, [(x, y), ...]) y (net, x, y). El ruteo vive aqui: regenerar
# la placa NO lo borra.
TRACKS = []
VIAS = []
for net, layer, width, pts in TRACKS:
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(MM(*a)); t.SetEnd(MM(*b))
        t.SetWidth(FMM(width)); t.SetLayer(layer)
        t.SetNet(net_objs[net])
        board.Add(t)
for net, x, y in VIAS:
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(MM(x, y))
    v.SetWidth(pcbnew.F_Cu, FMM(0.8)); v.SetDrill(FMM(0.4))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net_objs[net])
    board.Add(v)

# ---------- serigrafia ----------
def silk(textstr, x, y, layer=pcbnew.F_SilkS, size=1.2, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(textstr)
    t.SetPosition(MM(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(FMM(size), FMM(size)))
    t.SetTextThickness(FMM(0.2))
    t.SetMirrored(mirror)
    board.Add(t)

def silk_line(x1, y1, x2, y2, layer):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(MM(x1, y1)); s.SetEnd(MM(x2, y2))
    s.SetLayer(layer); s.SetWidth(FMM(0.15))
    board.Add(s)

for (x1, y1, x2, y2) in ((38.8, 0.2, 38.8, 42.1), (57.2, 0.2, 57.2, 42.1),
                          (38.8, 42.1, 57.2, 42.1)):
    silk_line(x1, y1, x2, y2, pcbnew.B_SilkS)
silk("USB", 48, 3.0, layer=pcbnew.B_SilkS, mirror=True, size=1.2)
silk("BLEND MICRO", 48, 39.5, layer=pcbnew.B_SilkS, mirror=True, size=1.2)

# ---------- rellenar zonas y guardar ----------
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
board.Save(PCB)
print("PCB escrita:", PCB)
