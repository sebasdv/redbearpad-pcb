"""Verifica que redbearpad.net contiene EXACTAMENTE las nets del spec."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NET = os.path.normpath(os.path.join(HERE, "..", "redbearpad.net"))

EXPECTED = {
    "GND": {("J1", "1"), ("J1", "2"), ("J2", "1"),
            ("SW1", "2"), ("SW2", "2"), ("SW3", "2"), ("SW4", "2"),
            ("SW5", "2"), ("SW6", "2"), ("SW7", "2"), ("SW8", "2"),
            ("SW9", "2"), ("SW10", "2"), ("SW11", "2"), ("SW12", "2"),
            ("JP1", "2")},
    # Pro Micro: su GND cae en J2.4 (A5 en la Blend); JP1 cerrado lo une a GND
    "PM_GND": {("J2", "4"), ("JP1", "1")},
    "SW1":  {("SW1", "1"),  ("J1", "12")},
    "SW2":  {("SW2", "1"),  ("J1", "10")},
    "SW3":  {("SW3", "1"),  ("J1", "11")},
    "SW4":  {("SW4", "1"),  ("J1", "9")},
    "SW5":  {("SW5", "1"),  ("J2", "12")},
    "SW6":  {("SW6", "1"),  ("J2", "11")},
    "SW7":  {("SW7", "1"),  ("J2", "9")},
    "SW8":  {("SW8", "1"),  ("J2", "8")},
    "SW9":  {("SW9", "1"),  ("J1", "14")},
    "SW10": {("SW10", "1"), ("J2", "14")},
    "SW11": {("SW11", "1"), ("J1", "13")},
    "SW12": {("SW12", "1"), ("J2", "13")},
}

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

text = open(NET, encoding="utf-8").read()
found = {}
idx = 0
while True:
    m = re.search(r"\(net\s+\(code", text[idx:])
    if not m:
        break
    blk = balanced(text, idx + m.start())
    name = re.search(r'\(name\s+"([^"]+)"\)', blk).group(1)
    nodes = set()
    for nm in re.finditer(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', blk):
        nodes.add((nm.group(1), nm.group(2)))
    if nodes:
        found[name.lstrip("/")] = nodes
    idx = idx + m.start() + len(blk)

ok = True
for net, nodes in EXPECTED.items():
    if found.get(net) != nodes:
        print("MISMATCH", net, "\n  esperado:", sorted(nodes),
              "\n  obtenido:", sorted(found.get(net, set())))
        ok = False
for net in set(found) - set(EXPECTED):
    if len(found[net]) > 1:
        print("Net extra con >1 nodo:", net, sorted(found[net]))
        ok = False
print("NETLIST OK" if ok else "NETLIST CON ERRORES")
sys.exit(0 if ok else 1)
