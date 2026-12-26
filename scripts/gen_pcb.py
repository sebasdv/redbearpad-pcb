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
# Perforacion pasante M2 (2.2 mm NPTH) al centro de la cruceta y del diamante:
# fija el pulsador plastico que presiona los 4 tact de cada grupo.
HOLE_M2 = (os.path.join(KICAD_FP, "MountingHole.pretty"), "MountingHole_2.2mm_M2")
M2_CLEAR = 2.5                           # mm sin pistas alrededor del centro
JUMPER_FP = (os.path.join(KICAD_FP, "Jumper.pretty"),
             "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm")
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
    # JP1 (cara superior, entre los zocalos, a la altura de J2.4): cerrado =
    # Arduino Pro Micro, abierto = Blend Micro. Girado 180: pad 1 hacia J2.
    "JP1": (JUMPER_FP, 52.5, 1.667 + 3 * 2.54, False),
    "H5": (HOLE_M2, 16, 25, False), "H6": (HOLE_M2, 80, 25, False),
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
    if ref.startswith("SW") or ref in ("JP1", "H5", "H6"):
        fp.Reference().SetVisible(False)   # se rotula por funcion (UP, A, ...)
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
        fp.SetOrientationDegrees(180 if ref == "JP1" else 0)
    fps[ref] = fp

for name, nodes in NETS.items():
    for ref, pin in nodes:
        pads = [p for p in fps[ref].Pads() if p.GetNumber() == pin]
        assert pads, (ref, pin)
        for pad in pads:                 # todos los pads con ese numero
            pad.SetNet(net_objs[name])

for ref in ("SW9", "SW10"):              # anclajes de los acodados -> GND
    for pad in fps[ref].Pads():
        if pad.GetNumber() == "":
            pad.SetNet(net_objs["GND"])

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
assert fps["JP1"].FindPadByNumber("1").GetNetname() == "PM_GND"
assert fps["JP1"].FindPadByNumber("2").GetNetname() == "GND"
assert close(pad_at("J2", "4"), (55.62, 9.287)), pad_at("J2", "4")
# el embolo de L/R sobresale del canto superior (y=0) y sus pads quedan dentro
for ref in ("SW9", "SW10"):
    bb = fps[ref].GetBoundingBox(False)       # sin textos: fab incluye embolo
    assert bb.GetTop() / 1e6 < -2.0, (ref, bb.GetTop() / 1e6)
    assert min(p.GetPosition().y for p in fps[ref].Pads()) / 1e6 > 1.0, ref
    # patas de anclaje (sin numero) a GND: es el marco que toca el dedo (ESD)
    anchors = [p for p in fps[ref].Pads() if p.GetNumber() == ""]
    assert len(anchors) == 2 and all(p.GetNetname() == "GND" for p in anchors), ref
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
    if ref in ("H5", "H6"):
        npth_keepout(x, y, 2.2)          # M2: sin cobre bajo la cabeza del tornillo
    elif ref.startswith("H"):
        npth_keepout(x, y, 1.95)         # agujero de montaje 3.1 mm

# ---------- pistas ----------
# (net, capa, ancho, [(x, y), ...]) y (net, x, y). El ruteo vive aqui: regenerar
# la placa NO lo borra.
F, B, TW = pcbnew.F_Cu, pcbnew.B_Cu, 0.25
J1X, J2X = 40.38, 55.62
JP1X = 52.5                              # centro de JP1
def PIN(n):                              # y del pin n de J1/J2
    return 1.667 + (n - 1) * 2.54
# Los pads son THT (existen en ambas capas), asi que una net cambia de capa
# solo donde hace falta cruzar otra: 4 vias en total. Los tramos finales a
# J1/J2 entran siempre por el lado exterior del header.
TRACKS = [
    # ---- lado izquierdo -> J1 ----
    ("SW1", F, TW, [(12.75, 13.75), (35.3, 13.75), (35.3, PIN(12) - 1),     # Arriba
                    (36.3, PIN(12))]),
    ("SW1", B, TW, [(36.3, PIN(12)), (J1X, PIN(12))]),
    ("SW2", F, TW, [(12.75, 31.75), (33, 31.75), (33, PIN(10) + 1),         # Abajo
                    (34, PIN(10))]),
    ("SW2", B, TW, [(34, PIN(10)), (J1X, PIN(10))]),
    ("SW3", B, TW, [(3.75, 22.75), (10.25, 22.75), (12.5, 25), (12.5, 27.25),  # Izquierda:
                    (14.75, 29.5), (30, 29.5),          # rodea por abajo la perforacion M2
                    (30 + 29.5 - PIN(11), PIN(11)), (J1X, PIN(11))]),
    ("SW4", B, TW, [(21.75, 22.75), (28.25, 22.75),                         # Derecha
                    (28.25 + 22.75 - PIN(9), PIN(9)), (J1X, PIN(9))]),
    ("SW9", F, TW, [(13.75, 2.59), (16, 4.84), (16, 8), (37.5, 8),          # L
                    (37.5, PIN(14) - 1), (38.5, PIN(14)), (J1X, PIN(14))]),
    ("SW11", B, TW, [(28.75, 37.75), (35.25, 37.75), (36.25, 36.75),        # Select
                     (36.25, PIN(13) + 1), (37.25, PIN(13)), (J1X, PIN(13))]),
    # ---- lado derecho -> J2 ----
    ("SW5", F, TW, [(74.25, 22.75), (63, 22.75), (63, PIN(12) - 3.1),       # X
                    (59.9, PIN(12))]),
    ("SW5", B, TW, [(59.9, PIN(12)), (J2X, PIN(12))]),
    ("SW6", F, TW, [(83.25, 13.75), (60, 13.75), (60, PIN(11) - 1),         # Y
                    (59, PIN(11))]),
    ("SW6", B, TW, [(59, PIN(11)), (J2X, PIN(11))]),
    ("SW7", B, TW, [(83.25, 31.75), (61, 31.75), (61, PIN(9)),              # A
                    (J2X, PIN(9))]),
    ("SW8", B, TW, [(92.25, 22.75), (85.75, 22.75), (83.5, 20.5), (63, 20.5),  # B: rodea
                    (63 - (20.5 - PIN(8)), PIN(8)), (J2X, PIN(8))]),   # por arriba la M2
    ("SW10", F, TW, [(77.75, 2.59), (80, 4.84), (80, 8), (57.6, 8),         # R
                     (57.6, PIN(14) - 1), (56.6, PIN(14)), (J2X, PIN(14))]),
    ("SW12", B, TW, [(67.25, 37.75), (60.75, 37.75), (59.75, 36.75),        # Start
                     (59.75, PIN(13) + 1), (58.75, PIN(13)), (J2X, PIN(13))]),
    # ---- Pro Micro: J2.4 -> JP1 (cara superior, entre los zocalos) ----
    ("PM_GND", F, TW, [(JP1X + 0.65, PIN(4)), (J2X, PIN(4))]),
]
VIAS = [("SW1", 36.3, PIN(12)), ("SW2", 34, PIN(10)),
        ("SW5", 59.9, PIN(12)), ("SW6", 59, PIN(11))]

CHAMFER = 1.0                            # mm recortados a cada lado de la esquina
def chamfer(pts):
    """Reemplaza cada esquina de mas de 45 grados por un chaflan a 45."""
    out = [pts[0]]
    for a, b, d in zip(pts, pts[1:], pts[2:]):
        l1, l2 = math.dist(a, b), math.dist(b, d)
        u = ((b[0] - a[0]) / l1, (b[1] - a[1]) / l1)
        v = ((d[0] - b[0]) / l2, (d[1] - b[1]) / l2)
        if u[0] * v[0] + u[1] * v[1] > 0.70:
            out.append(b)
        else:
            c = min(CHAMFER, l1 / 2, l2 / 2)
            out += [(b[0] - u[0] * c, b[1] - u[1] * c), (b[0] + v[0] * c, b[1] + v[1] * c)]
    return out + [pts[-1]]
SEGS = []                                # (net, a, b) de todo segmento creado
for net, layer, width, pts in TRACKS:
    pts = chamfer(pts)
    for a, b in zip(pts, pts[1:]):
        SEGS.append((net, a, b))
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(MM(*a)); t.SetEnd(MM(*b))
        t.SetWidth(FMM(width)); t.SetLayer(layer)
        t.SetNet(net_objs[net])
        board.Add(t)
# Perforaciones M2 del pulsador plastico: ninguna pista a menos de M2_CLEAR
# del centro (cabeza de tornillo M2 ~3.8 mm + margen).
def _dist_seg(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    t = ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)
    t = max(0.0, min(1.0, t))
    return math.hypot(p[0] - (ax + t * (bx - ax)), p[1] - (ay + t * (by - ay)))
for ref in ("H5", "H6"):
    c = (PLACE[ref][1], PLACE[ref][2])
    assert c in ((16, 25), (80, 25)), (ref, c)
    assert fps[ref].Pads()[0].GetDrillSize().x == FMM(2.2), ref
    for net, a, b in SEGS:
        assert _dist_seg(c, a, b) >= M2_CLEAR, ("pista sobre perforacion M2", ref, net, a, b)

# Regla de inspeccion: ninguna esquina de pista gira mas de 45 grados (sin
# angulos rectos ni agudos), tampoco al cambiar de capa en una via ni en el
# centro de un pad.
_ends = {}
for net, a, b in SEGS:
    for p, q in ((a, b), (b, a)):
        _ends.setdefault((net, round(p[0], 3), round(p[1], 3)), []).append(q)
for (net, x, y), others in _ends.items():
    if len(others) < 2:
        continue
    assert len(others) == 2, ("union en T", net, x, y)
    (ux, uy), (vx, vy) = [((q[0] - x) / math.hypot(q[0] - x, q[1] - y),
                           (q[1] - y) / math.hypot(q[0] - x, q[1] - y)) for q in others]
    assert ux * vx + uy * vy < -0.70, ("esquina > 45 grados", net, x, y)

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

# Etiqueta de funcion encima de cada tact frontal (cuerpo 6x6: borde en
# centro-3) y debajo del cuerpo de L/R. Ninguna pisa pads.
LABEL = {"SW1": "UP", "SW2": "DN", "SW3": "LT", "SW4": "RT", "SW5": "X",
         "SW6": "Y", "SW7": "A", "SW8": "B", "SW11": "SEL", "SW12": "STA"}
for ref, (cx, cy) in CENTER.items():
    silk(LABEL[ref], cx, cy - 4.6, size=1.0)
silk("L", 16, 8.9, size=1.0)
silk("R", 80, 8.9, size=1.0)
silk("REDBEARPAD v3", 48, 44, size=1.5)
silk("JP1 PRO MICRO", 48, 11.6, size=0.8)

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
# El Pro Micro (2x12) se enchufa alineado hacia abajo: su pin 1 en la posicion 3
silk_line(42.0, 5.477, 54.0, 5.477, pcbnew.B_SilkS)
silk("PRO MICRO", 48, 7.3, layer=pcbnew.B_SilkS, mirror=True, size=1.0)
silk("BLEND MICRO", 48, 39.5, layer=pcbnew.B_SilkS, mirror=True, size=1.2)

# ---------- rellenar zonas y guardar ----------
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
board.BuildConnectivity()
unrouted = board.GetConnectivity().GetUnconnectedCount(True)
assert unrouted == 0, "nets sin rutear: %d" % unrouted
board.Save(PCB)
print("PCB escrita:", PCB)
