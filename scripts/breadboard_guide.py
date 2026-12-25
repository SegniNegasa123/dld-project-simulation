#!/usr/bin/env python3
"""Step-by-step breadboard build guides for the 3-chip vending controller demo
(74HC04 or CD4069UBE, 74HC283, 74HC32, six switches, two LEDs).

Two layouts are generated from the same circuit:
  docs/breadboard/          everything on one 830-point breadboard
  docs/breadboard-2boards/  board 1 = chips and LEDs, board 2 = switch panel

For each layout one list of parts and wires drives everything:
  * an SVG drawing of the breadboard(s) for every build step,
  * a connectivity check: the wires are turned into nets exactly as a real
    breadboard connects them, the three chips are simulated, and all 64
    switch combinations are compared with the intended behaviour
      Vend LED   = money >= price
      Change LED = money >  price
  * README.md with the instructions.

Run:  python3 scripts/breadboard_guide.py
      node scripts/render_svgs.js docs/breadboard
      node scripts/render_svgs.js docs/breadboard-2boards"""
import math
import os
import sys
from itertools import product

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------ board geometry --
P = 22                       # hole pitch in px
NCOL = 63
ROWS_TOP = "abcde"
ROWS_BOT = "fghij"
Y = {"TP": 26, "TM": 48}     # top rails: + outer, - inner (relative to board top)
for i, r in enumerate(ROWS_TOP):
    Y[r] = 92 + i * P
Y["f"] = Y["e"] + 3 * P
for i, r in enumerate(ROWS_BOT):
    Y[r] = Y["f"] + i * P
Y["BM"] = Y["j"] + 44
Y["BP"] = Y["BM"] + P
BOARD_H = Y["BP"] + 26
BOARD_GAP = 34

# set by setup()
V = {}


def x(col):
    return V["X0"] + (col - 1) * P


def parse(h):
    """hole spec -> (board, row, col).  'd21', 'd21@2', ('TP', 3), ('TP', 3, 2)"""
    if isinstance(h, tuple):
        return (h[2] if len(h) > 2 else 1), h[0], h[1]
    s, b = (h.split("@") + ["1"])[:2]
    return int(b), s[0], int(s[1:])


def lab_h():
    return 46 if V.get("NB", 1) > 1 else 0     # space for the BREADBOARD n heading


def boff(b):
    return (b - 1) * (BOARD_H + BOARD_GAP) + b * lab_h()


def boards_bottom():
    return boff(V["NB"]) + BOARD_H


def hole(h):
    b, r, c = parse(h)
    return x(c), Y[r] + boff(b)


RAILNAME = {"TP": "top + rail", "TM": "top − rail", "BP": "bottom + rail", "BM": "bottom − rail"}


def hname(h):
    b, r, c = parse(h)
    s = RAILNAME.get(r, f"{r}{c}")
    return f"board {b} {s}" if V["NB"] > 1 else s


# ------------------------------------------------------------------- chips ----
PARTS = {"U1": (14, "74HC04"), "U2": (16, "74HC283"), "U3": (14, "74HC32")}


def pin_hole(ref, pin, row):
    n = PARTS[ref][0]
    c0 = V["CHIPCOL"][ref]
    return f"{row}{c0 + pin - 1}" if pin <= n // 2 else f"{row}{c0 + n - pin}"


ph = pin_hole


def pcol(ref, pin):
    return int(pin_hole(ref, pin, "a")[1:])


RED, BLACK, YEL, BLUE, GREEN, ORANGE, PURPLE, BROWN = (
    "#e03127", "#222222", "#f2c200", "#1f6fe0", "#1e9e4a", "#f07d00", "#8e44c9", "#8a5a2b")
SWVAL = {"SW1": "money 1", "SW2": "money 2", "SW3": "money 4", "SW4": "price 1", "SW5": "price 2", "SW6": "price 4"}


def wire(a, b, color, label):
    return dict(k="wire", a=a, b=b, color=color, label=label)


def sw_hole(name, row, dc):
    b, k = V["SW"][name]
    return f"{row}{k + dc}" + (f"@{b}" if b > 1 else "")


def sw_rail(name, rail, dc):
    b, k = V["SW"][name]
    return (rail, k + dc, b)


# ------------------------------------------------------------------ layouts --
LAYOUTS = {
    1: dict(NB=1, X0=96, OUT="breadboard",
            CHIPCOL={"U1": 4, "U2": 14, "U3": 25}, CAPS=(3, 13, 24),
            SW={"SW4": (1, 41), "SW5": (1, 45), "SW6": (1, 49), "SW1": (1, 53), "SW2": (1, 57), "SW3": (1, 61)},
            VEND=(32, 35), CHANGE=(36, 39)),
    2: dict(NB=2, X0=96, OUT="breadboard-2boards",
            CHIPCOL={"U1": 6, "U2": 22, "U3": 40}, CAPS=(5, 21, 39),
            SW={"SW4": (2, 4), "SW5": (2, 10), "SW6": (2, 16), "SW1": (2, 30), "SW2": (2, 36), "SW3": (2, 42)},
            VEND=(52, 55), CHANGE=(57, 60)),
}


def setup(n):
    V.clear()
    V.update(LAYOUTS[n])
    V["W"] = x(NCOL) + 70
    two = V["NB"] > 1
    S = []

    def step(title, text, items, check=None):
        S.append(dict(title=title, text=text, items=items, check=check))

    rails = [dict(k="supply"),
             wire(("TP", 1), ("BP", 1), RED, "Join the two + rails" + (" of board 1" if two else "")),
             wire(("TM", 2), ("BM", 2), BLACK, "Join the two − rails" + (" of board 1" if two else ""))]
    if two:
        rails += [wire(("TP", 1, 2), ("BP", 1, 2), RED, "Join the two + rails of board 2"),
                  wire(("TM", 2, 2), ("BM", 2, 2), BLACK, "Join the two − rails of board 2"),
                  wire(("BP", 62), ("TP", 62, 2), RED, "Board 1 bottom + rail to board 2 top + rail"),
                  wire(("BM", 63), ("TM", 63, 2), BLACK, "Board 1 bottom − rail to board 2 top − rail")]
    step("Prepare the breadboard" + ("s" if two else "") + " and power rails",
         ("Put board 2 directly below board 1, touching it. " if two else "") +
         "Join the top and bottom rails so 5 V and ground reach every part of the board" + ("s" if two else "") +
         ", then connect the 5 V supply to the bottom rails" + (" of board 2" if two else "") +
         ". Keep the supply switched off until step 8.", rails)

    c = V["CAPS"]
    step("Place the three chips and the decoupling capacitors",
         ("All three chips go on board 1. " if two else "") +
         "Push each chip across the centre gap with its notch (the half-circle) on the LEFT, so pin 1 is "
         "bottom-left. Put one 0.1 µF capacitor (104) between the top + and − rails next to each chip.",
         [dict(k="chip", ref="U1"), dict(k="chip", ref="U2"), dict(k="chip", ref="U3"),
          dict(k="cap", a=("TP", c[0]), b=("TM", c[0]), label="C1 0.1 µF next to U1"),
          dict(k="cap", a=("TP", c[1]), b=("TM", c[1]), label="C2 0.1 µF next to U2"),
          dict(k="cap", a=("TP", c[2]), b=("TM", c[2]), label="C3 0.1 µF next to U3")])

    step("Power every chip",
         "Each chip needs 5 V and ground. Red wires go to the + rail, black wires to the − rail.",
         [wire(("TP", pcol("U1", 14)), ph("U1", 14, "a"), RED, "U1 pin 14 (VCC) to 5 V"),
          wire(("TP", pcol("U2", 16)), ph("U2", 16, "a"), RED, "U2 pin 16 (VCC) to 5 V"),
          wire(("TP", pcol("U3", 14)), ph("U3", 14, "a"), RED, "U3 pin 14 (VCC) to 5 V"),
          wire(ph("U1", 7, "j"), ("BM", pcol("U1", 7)), BLACK, "U1 pin 7 (GND) to ground"),
          wire(ph("U2", 8, "j"), ("BM", pcol("U2", 8)), BLACK, "U2 pin 8 (GND) to ground"),
          wire(ph("U3", 7, "j"), ("BM", pcol("U3", 7)), BLACK, "U3 pin 7 (GND) to ground")])

    step("Tie the fixed inputs high or low",
         "These adder and OR inputs never change. Carry-in and B3 go to 5 V, which turns the adder into a "
         "subtractor (money − price). A3 and the two inputs of the unused fourth OR gate go to ground.",
         [wire(ph("U2", 7, "j"), ("BP", pcol("U2", 7)), RED, "U2 pin 7 (carry in) to 5 V"),
          wire(("TP", pcol("U2", 11)), ph("U2", 11, "a"), RED, "U2 pin 11 (B3) to 5 V"),
          wire(ph("U2", 12, "a"), ("TM", pcol("U2", 12)), BLACK, "U2 pin 12 (A3) to ground"),
          wire(ph("U3", 13, "a"), ("TM", pcol("U3", 13)), BLACK, "U3 pin 13 (unused gate) to ground"),
          wire(ph("U3", 12, "a"), ("TM", pcol("U3", 12)), BLACK, "U3 pin 12 (unused gate) to ground")])

    items = []
    for name in ("SW4", "SW5", "SW6", "SW1", "SW2", "SW3"):
        items += [dict(k="button", name=name),
                  wire(sw_rail(name, "TP", 0), sw_hole(name, "a", 0), RED, f"{name}: 5 V to the left leg"),
                  dict(k="res", a=sw_hole(name, "b", 2), b=sw_rail(name, "TM", 2), value="10k",
                       label=f"{name}: 10 kΩ pull-down from the right leg to ground")]
    step("Add the six switches with pull-down resistors",
         ("The switches go on board 2, the control panel: price on the left, money on the right. " if two else "") +
         "Each push button sits across the centre gap. One side gets 5 V; the other side is the switch output and "
         "gets a 10 kΩ resistor to ground, so it reads 0 when released and 1 when pressed.", items)

    step("Wire the money switches to the adder A inputs",
         "SW1, SW2 and SW3 are the coin bits worth 1, 2 and 4 units (5, 10 and 20)." +
         (" These wires run from board 2 up to board 1." if two else ""),
         [wire(sw_hole("SW1", "c", 2), ph("U2", 5, "g"), YEL, "SW1 (1) to U2 pin 5 (A0)"),
          wire(sw_hole("SW2", "c", 2), ph("U2", 3, "g"), YEL, "SW2 (2) to U2 pin 3 (A1)"),
          wire(sw_hole("SW3", "c", 2), ph("U2", 14, "d"), YEL, "SW3 (4) to U2 pin 14 (A2)")])

    step("Wire the price switches through the inverter to the adder B inputs",
         "SW4, SW5 and SW6 set the price bits 1, 2 and 4. The inverter flips each bit before the adder, so the "
         "adder computes money + (NOT price) + 1 = money − price.",
         [wire(sw_hole("SW4", "c", 2), ph("U1", 1, "g"), BLUE, "SW4 (1) to U1 pin 1 (input 1A)"),
          wire(sw_hole("SW5", "c", 2), ph("U1", 3, "g"), BLUE, "SW5 (2) to U1 pin 3 (input 2A)"),
          wire(sw_hole("SW6", "c", 2), ph("U1", 5, "g"), BLUE, "SW6 (4) to U1 pin 5 (input 3A)"),
          wire(ph("U1", 2, "h"), ph("U2", 6, "h"), GREEN, "U1 pin 2 (1Y) to U2 pin 6 (B0)"),
          wire(ph("U1", 4, "i"), ph("U2", 2, "i"), GREEN, "U1 pin 4 (2Y) to U2 pin 2 (B1)"),
          wire(ph("U1", 6, "h"), ph("U2", 15, "b"), GREEN, "U1 pin 6 (3Y) to U2 pin 15 (B2)")])

    v0, v1 = V["VEND"]
    step("Add the green Vend LED and test it",
         "The adder's carry-out (pin 9) is 1 when money ≥ price. Long LED leg (+) goes to the resistor side. "
         "Now switch the power on and test: hold price and money buttons and check the green LED.",
         [wire(ph("U2", 9, "c"), f"d{v0}", ORANGE, "U2 pin 9 (carry out) to the Vend LED resistor"),
          dict(k="res", a=f"b{v0}", b=f"b{v1}", value="1k", label="R7 1 kΩ (330 Ω to 1 kΩ)"),
          dict(k="led", a=f"a{v1}", b=("TM", v1), color="#22c55e",
               label=f"Vend LED, green: long leg in a{v1}, short leg in − rail")],
         check="vend")

    step("Build the zero detector from the OR gates",
         "OR gate 1 and OR gate 2 combine the three difference bits. Their output (U3 pin 6) is 1 whenever "
         "money − price is not zero.",
         [wire(ph("U2", 4, "h"), ph("U3", 1, "g"), PURPLE, "U2 pin 4 (S0) to U3 pin 1 (1A)"),
          wire(ph("U2", 1, "h"), ph("U3", 2, "g"), PURPLE, "U2 pin 1 (S1) to U3 pin 2 (1B)"),
          wire(ph("U3", 3, "h"), ph("U3", 4, "h"), PURPLE, "U3 pin 3 (1Y) to U3 pin 4 (2A)"),
          wire(ph("U2", 13, "b"), ph("U3", 5, "g"), PURPLE, "U2 pin 13 (S2) to U3 pin 5 (2B)")])

    c0, c1 = V["CHANGE"]
    step("Feed the three spare inverters",
         "The change logic uses the last three inverters of U1. This step wires their inputs: the zero detector "
         "(U3 pin 6), the adder carry-out (U2 pin 9) and OR gate 3 (U3 pin 8).",
         [wire(ph("U3", 6, "i"), ph("U1", 9, "b"), BROWN, "U3 pin 6 (2Y) to U1 pin 9 (4A)"),
          wire(ph("U2", 9, "d"), ph("U1", 11, "c"), ORANGE, "U2 pin 9 (carry out) to U1 pin 11 (5A)"),
          wire(ph("U3", 8, "b"), ph("U1", 13, "c"), BROWN, "U3 pin 8 (3Y) to U1 pin 13 (6A)")])

    step("Connect the inverter outputs and add the orange Change LED",
         "Inverters 4 and 5 feed OR gate 3, and inverter 6 drives the Change LED. Together: Change = NOT( NOT(not zero) "
         "OR NOT(carry) ) = (difference not zero) AND (money ≥ price), so the orange LED lights only when money is more than the price.",
         [wire(ph("U1", 8, "b"), ph("U3", 9, "b"), BROWN, "U1 pin 8 (4Y) to U3 pin 9 (3A)"),
          wire(ph("U1", 10, "b"), ph("U3", 10, "c"), BROWN, "U1 pin 10 (5Y) to U3 pin 10 (3B)"),
          wire(ph("U1", 12, "b"), f"d{c0}", ORANGE, "U1 pin 12 (6Y) to the Change LED resistor"),
          dict(k="res", a=f"b{c0}", b=f"b{c1}", value="1k", label="R8 1 kΩ (330 Ω to 1 kΩ)"),
          dict(k="led", a=f"a{c1}", b=("TM", c1), color="#f59e0b",
               label=f"Change LED, orange: long leg in a{c1}, short leg in − rail")],
         check="all")
    if two:      # which breadboard each step is done on
        for st_, w in zip(S, [(1, 2), (1,), (1,), (1,), (2,), (2, 1), (2, 1), (1,), (1,), (1,), (1,)]):
            st_["where"] = w
    V["STEPS"] = S
    n = 0
    for s in S:                      # number the new parts of each step
        n = 0
        for it in s["items"]:
            if it["k"] not in ("chip", "supply"):
                n += 1
                it["_n"] = n


# ------------------------------------------------------- connectivity check --
GATES = {
    "U1": [("NOT", (1,), 2), ("NOT", (3,), 4), ("NOT", (5,), 6), ("NOT", (9,), 8), ("NOT", (11,), 10), ("NOT", (13,), 12)],
    "U3": [("OR", (1, 2), 3), ("OR", (4, 5), 6), ("OR", (9, 10), 8), ("OR", (12, 13), 11)],
}
ADDER = dict(A=(5, 3, 14, 12), B=(6, 2, 15, 11), S=(4, 1, 13, 10), CIN=7, COUT=9)


class DSU:
    def __init__(self):
        self.p = {}

    def f(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def u(self, a, b):
        self.p[self.f(a)] = self.f(b)


def node(h):
    """breadboard connectivity: hole -> its strip (rails run the full length)"""
    b, r, c = parse(h)
    if r in ("TP", "TM", "BP", "BM"):
        return ("rail", b, r)
    return ("strip", b, "top" if r in ROWS_TOP else "bot", c)


def chip_node(ref, pin):
    return node(pin_hole(ref, pin, "e" if pin > PARTS[ref][0] // 2 else "f"))


def build_nets(upto, pressed=()):
    d = DSU()
    pulls, leds = [], []
    for s in V["STEPS"][:upto]:
        for it in s["items"]:
            if it["k"] == "wire":
                d.u(node(it["a"]), node(it["b"]))
            elif it["k"] == "res" and it["value"] == "10k":
                pulls.append(node(it["a"]))
            elif it["k"] == "res":
                leds.append(node(it["a"]))
            elif it["k"] == "button" and it["name"] in pressed:
                d.u(node(sw_hole(it["name"], "a", 0)), node(sw_hole(it["name"], "a", 2)))
    return d, pulls, leds


def simulate(upto, pressed):
    d, pulls, leds = build_nets(upto, pressed)
    nb = V["NB"]                            # the supply feeds the bottom rails of the last board
    vcc, gnd = d.f(node(("BP", 3, nb))), d.f(node(("BM", 4, nb)))
    assert vcc != gnd, "5 V shorted to ground"
    val = {vcc: 1, gnd: 0}
    for p in pulls:
        if not pressed:
            assert d.f(p) not in (vcc, gnd), "switch output tied to a supply"
        val.setdefault(d.f(p), 0)
    drivers = {}

    def drive(n, v, who):
        r = d.f(n)
        if r in drivers and drivers[r] != who:
            raise AssertionError(f"two outputs on one net: {drivers[r]} and {who}")
        if r in (vcc, gnd):
            raise AssertionError(f"output {who} wired to a supply rail")
        drivers[r] = who
        val[r] = v

    for _ in range(12):
        for ref, gates in GATES.items():
            for t, ins, out in gates:
                iv = [val.get(d.f(chip_node(ref, i))) for i in ins]
                if None not in iv:
                    drive(chip_node(ref, out), int(not iv[0]) if t == "NOT" else int(any(iv)), f"{ref}.{out}")
        a = [val.get(d.f(chip_node("U2", p))) for p in ADDER["A"]]
        b = [val.get(d.f(chip_node("U2", p))) for p in ADDER["B"]]
        ci = val.get(d.f(chip_node("U2", ADDER["CIN"])))
        if None not in a + b + [ci]:
            tot = sum(v << i for i, v in enumerate(a)) + sum(v << i for i, v in enumerate(b)) + ci
            for i, p in enumerate(ADDER["S"]):
                drive(chip_node("U2", p), tot >> i & 1, f"U2.{p}")
            drive(chip_node("U2", ADDER["COUT"]), tot >> 4 & 1, "U2.9")
    for ref, (n, _) in PARTS.items():
        assert d.f(chip_node(ref, n)) == vcc and d.f(chip_node(ref, n // 2)) == gnd, f"{ref} not powered"
    return d, val, leds


def check():
    rows = []
    ns = len(V["STEPS"])
    for bits in product((0, 1), repeat=6):
        money = bits[0] + 2 * bits[1] + 4 * bits[2]
        price = bits[3] + 2 * bits[4] + 4 * bits[5]
        pressed = {n for n, b in zip(("SW1", "SW2", "SW3", "SW4", "SW5", "SW6"), bits) if b}
        d, val, leds = simulate(8, pressed)
        assert [val.get(d.f(n)) for n in leds] == [int(money >= price)], (money, price)
        d, val, leds = simulate(ns, pressed)
        got = [val.get(d.f(n)) for n in leds]
        want = [int(money >= price), int(money > price)]
        assert got == want, f"money {money} price {price}: LEDs {got}, expected {want}"
        rows.append((money, price, *got))
    d, val, _ = simulate(ns, set())
    for ref, (n, _) in PARTS.items():
        for p in range(1, n + 1):
            if not (ref == "U3" and p == 11):
                assert d.f(chip_node(ref, p)) in val, f"{ref} pin {p} floating"
    # switch panel supplied: the + jumper of every switch reaches 5 V
    vcc = d.f(node(("BP", 3, V["NB"])))
    for name in V["SW"]:
        assert d.f(node(sw_hole(name, "a", 0))) == vcc, f"{name} has no 5 V"
    return rows


# ------------------------------------------------------------------ drawing --
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wire_path(a, b, lift):
    (x1, y1), (x2, y2) = hole(a), hole(b)
    dx, dy = x2 - x1, y2 - y1
    L = max(1.0, math.hypot(dx, dy))
    bend = min(70, 10 + L * 0.12)
    ny = dx / L
    if abs(ny) > 0.3 and parse(a)[0] == parse(b)[0]:     # mostly horizontal: arc away from the chips
        mid = boff(parse(a)[0]) + (Y["e"] + Y["f"]) / 2
        away = -1 if (y1 + y2) / 2 < mid else 1
        bend *= away * (1 if ny > 0 else -1)
    else:
        bend *= lift
    mx, my = (x1 + x2) / 2 - dy / L * bend, (y1 + y2) / 2 + dx / L * bend
    return f"M{x1} {y1}Q{mx:.1f} {my:.1f} {x2} {y2}"


def board_svg(b):
    o = boff(b)
    X0 = V["X0"]
    s = [f'<rect x="{X0 - 54}" y="{o}" width="{(NCOL - 1) * P + 108}" height="{BOARD_H}" rx="10" fill="#f7f6f1" stroke="#cfcdc4"/>',
         f'<rect x="{X0 - 40}" y="{o + Y["e"] + P}" width="{(NCOL - 1) * P + 80}" height="{P}" fill="#e9e7df"/>']
    for r, col, sign in (("TP", "#e03127", "+"), ("TM", "#1f6fe0", "−"), ("BM", "#1f6fe0", "−"), ("BP", "#e03127", "+")):
        y0 = o + Y[r]
        ly = y0 + (-11 if r in ("TP", "BM") else 11)
        s.append(f'<line x1="{X0 - 30}" y1="{ly}" x2="{x(NCOL) + 30}" y2="{ly}" stroke="{col}" stroke-width="2"/>')
        for xx in (X0 - 42, x(NCOL) + 42):
            s.append(f'<text x="{xx}" y="{y0 + 6}" text-anchor="middle" class="rl" fill="{col}">{sign}</text>')
        for c in range(1, NCOL + 1):
            s.append(f'<rect x="{x(c) - 3.5}" y="{y0 - 3.5}" width="7" height="7" rx="1.5" fill="#55534c"/>')
    for r in ROWS_TOP + ROWS_BOT:
        for c in range(1, NCOL + 1):
            s.append(f'<rect x="{x(c) - 3.5}" y="{o + Y[r] - 3.5}" width="7" height="7" rx="1.5" fill="#55534c"/>')
        for xx in (X0 - 24, x(NCOL) + 24):
            s.append(f'<text x="{xx}" y="{o + Y[r] + 4.5}" text-anchor="middle" class="rw">{r}</text>')
    for c in [1] + list(range(5, NCOL + 1, 5)):
        s.append(f'<text x="{x(c)}" y="{o + Y["a"] - 16}" text-anchor="middle" class="cn">{c}</text>')
        s.append(f'<text x="{x(c)}" y="{o + Y["j"] + 24}" text-anchor="middle" class="cn">{c}</text>')
    if V["NB"] > 1:
        sub = V.get("SUB", {1: "chips and LEDs", 2: "switch panel"})[b]
        active = b in V.get("_where", ())
        if active:
            s.append(f'<rect x="{X0 - 60}" y="{o - 6}" width="{(NCOL - 1) * P + 120}" height="{BOARD_H + 12}" rx="14" '
                     f'fill="none" stroke="#1f6fe0" stroke-width="5"/>')
        ty = o - 14
        # board 1's heading sits top-left; board 2's sits right of the wires that cross the gap
        hx = X0 - 54 if b == 1 or V.get("H2LEFT") else x(44)
        s.append(f'<text x="{hx}" y="{ty}" class="bh">BREADBOARD {b}</text>')
        px = hx + 222
        if b == 1:
            s.append(f'<text x="{hx + 222}" y="{ty}" class="bs">{sub}</text>')
            px = hx + max(354, 222 + round(len(sub) * 9.2))
        if active:
            s.append(f'<rect x="{px}" y="{ty - 20}" width="150" height="27" rx="13.5" fill="#1f6fe0"/>'
                     f'<text x="{px + 75}" y="{ty - 1}" text-anchor="middle" class="bw">WORK HERE</text>')
    return "".join(s)


def chip_svg(ref):
    n, part = PARTS[ref]
    c0 = V["CHIPCOL"][ref]
    cb = V.get("CHIPBOARD", {}).get(ref, 1)
    sfx = f"@{cb}" if cb > 1 else ""
    x1, x2 = x(c0) - 11, x(c0 + n // 2 - 1) + 11
    y1, y2 = boff(cb) + Y["e"] - 8, boff(cb) + Y["f"] + 8
    s = []
    for p in range(1, n + 1):
        hx, hy = hole(pin_hole(ref, p, "e" if p > n // 2 else "f") + sfx)
        s.append(f'<rect x="{hx - 4}" y="{hy - 6}" width="8" height="12" fill="#b9bcc2" stroke="#8d9096"/>')
    s.append(f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" rx="3" fill="#25272b"/>')
    s.append(f'<path d="M{x1} {(y1 + y2) / 2 - 8}a8 8 0 0 1 0 16" fill="#55585e"/>')
    s.append(f'<circle cx="{x1 + 9}" cy="{y2 - 9}" r="3" fill="#55585e"/>')
    for p in range(1, n + 1):
        hx, _ = hole(pin_hole(ref, p, "e" if p > n // 2 else "f") + sfx)
        s.append(f'<text x="{hx}" y="{y2 - 6 if p <= n // 2 else y1 + 14}" text-anchor="middle" class="pn">{p}</text>')
    s.append(f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 + 5}" text-anchor="middle" class="cl">{ref} {part}</text>')
    return "".join(s)


def res_svg(a, b, value):
    (x1, y1), (x2, y2) = hole(a), hole(b)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    bands = {"10k": ["#7a4a1f", "#111", "#f07d00"], "1k": ["#7a4a1f", "#111", "#e03127"]}[value]
    s = f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#9aa0a6" stroke-width="2.4"/>'
    s += f'<g transform="translate({mx} {my}) rotate({ang:.1f})"><rect x="-15" y="-6" width="30" height="12" rx="5" fill="#e8d3a6" stroke="#b79b62"/>'
    s += "".join(f'<rect x="{-9 + i * 6}" y="-6" width="3" height="12" fill="{c}"/>' for i, c in enumerate(bands))
    s += '<rect x="9" y="-6" width="3" height="12" fill="#c9a227"/></g>'
    return s


def led_svg(a, b, color):
    (x1, y1), (x2, y2) = hole(a), hole(b)
    mx, my = (x1 + x2) / 2 + 12, (y1 + y2) / 2
    s = f'<path d="M{x1} {y1}L{mx - 3} {my + 6}M{x2} {y2}L{mx - 3} {my - 6}" stroke="#9aa0a6" stroke-width="2.4" fill="none"/>'
    s += f'<circle cx="{mx}" cy="{my}" r="10" fill="{color}" stroke="#00000055"/><circle cx="{mx - 3}" cy="{my - 3}" r="3" fill="#ffffff88"/>'
    s += f'<text x="{x1 - 7}" y="{y1 + 4}" text-anchor="end" class="pl">+</text>'
    return s


def cap_svg(a, b):
    (x1, y1), (x2, y2) = hole(a), hole(b)
    mx, my = x1 + 13, (y1 + y2) / 2
    return (f'<path d="M{x1} {y1}L{mx} {my}M{x2} {y2}L{mx} {my}" stroke="#9aa0a6" stroke-width="2"/>'
            f'<ellipse cx="{mx}" cy="{my}" rx="8" ry="7" fill="#e7a33e" stroke="#a86d17"/>')


def button_svg(name):
    b, k = V["SW"][name]
    o = boff(b)
    x1, x2, y1, y2 = x(k) - 9, x(k + 2) + 9, o + Y["e"] - 9, o + Y["f"] + 9
    s = "".join(f'<rect x="{x(c) - 3}" y="{o + Y[r] - 5}" width="6" height="10" fill="#b9bcc2"/>'
                for r in "ef" for c in (k, k + 2))
    s += f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" rx="4" fill="#2b2d31"/>'
    s += f'<circle cx="{(x1 + x2) / 2}" cy="{(y1 + y2) / 2}" r="13" fill="#111" stroke="#55585e" stroke-width="2"/>'
    s += f'<rect x="{x(k) - 8}" y="{o + Y["h"] - 2}" width="{2 * P + 16}" height="42" rx="6" fill="#ffffffee" stroke="#cfcdc4"/>'
    s += f'<text x="{x(k + 1)}" y="{o + Y["h"] + 15}" text-anchor="middle" class="sw">{name}</text>'
    s += f'<text x="{x(k + 1)}" y="{o + Y["h"] + 33}" text-anchor="middle" class="sv">{SWVAL[name]}</text>'
    return s


def supply_svg():
    bx, by = 18, boards_bottom() + 18
    s = (f'<rect x="{bx}" y="{by}" width="118" height="54" rx="6" fill="#2b2d31"/>'
         f'<text x="{bx + 59}" y="{by + 23}" text-anchor="middle" class="ps">5 V supply</text>'
         f'<text x="{bx + 59}" y="{by + 42}" text-anchor="middle" class="ps2">regulated</text>')
    nb = V["NB"]
    for h, c, dx in ((("BP", 3, nb), RED, 92), (("BM", 4, nb), BLACK, 104)):
        hx, hy = hole(h)
        s += f'<path d="M{bx + dx} {by}C{bx + dx} {by - 30} {hx} {hy + 40} {hx} {hy}" stroke="{c}" stroke-width="4" fill="none" stroke-linecap="round"/>'
    return s


CSS = ('<style>.rl{font:700 18px sans-serif}.rw{font:13px monospace;fill:#7d7b73}.cn{font:12px monospace;fill:#7d7b73}'
       '.pn{font:600 10px monospace;fill:#cfd2d6}.cl{font:600 14px sans-serif;fill:#fff}.sw{font:700 14px sans-serif;fill:#222}'
       '.sv{font:12px sans-serif;fill:#555}.ps{font:600 14px sans-serif;fill:#fff}.ps2{font:12px sans-serif;fill:#bbb}'
       '.bh{font:800 24px sans-serif;fill:#151515;letter-spacing:1px}.bs{font:17px sans-serif;fill:#6b6a64}'
       '.bw{font:700 14px sans-serif;fill:#fff;letter-spacing:1px}'
       '.pl{font:700 14px sans-serif;fill:#e03127}.bl{font:600 13px sans-serif;fill:#fff}'
       '.bd{font:700 11px sans-serif;fill:#fff}.t1{font:700 26px sans-serif;fill:#151515}.t2{font:15px sans-serif;fill:#3d3d3a}'
       '.th{font:600 13px sans-serif;fill:#6b6a64}.td{font:14px sans-serif;fill:#151515}.tm{font:14px monospace;fill:#151515}</style>')


def full_title(st):
    w = st.get("where")
    if not w:
        return st["title"]
    where = "Both breadboards" if w == (1, 2) else (f"Breadboard {w[0]}" if len(w) == 1 else f"Breadboard {w[0]} → {w[1]}")
    return f"{where} · {st['title']}"


def render_step(si):
    S = V["STEPS"]
    W = V["W"]
    st = S[si]
    words, lines, cur = st["text"].split(), [], ""
    for w_ in words:
        if len(cur) + len(w_) > 150:
            lines.append(cur)
            cur = w_
        else:
            cur = (cur + " " + w_).strip()
    lines.append(cur)
    head = [f'<text x="24" y="38" class="t1">Step {si + 1} of {len(S)}: {esc(full_title(st))}</text>']
    head += [f'<text x="24" y="{64 + i * 21}" class="t2">{esc(ln)}</text>' for i, ln in enumerate(lines)]
    top = 64 + len(lines) * 21
    boards_h = boards_bottom()
    V["_where"] = st.get("where", ())
    layers = {k: [] for k in ("chip", "button", "pass", "wold", "wnew", "badge")}
    nwire = 0
    for i, s in enumerate(S[: si + 1]):
        new = i == si
        for it in s["items"]:
            k = it["k"]
            if k == "chip":
                layers["chip"].append(chip_svg(it["ref"]))
            elif k == "button":
                layers["button"].append(button_svg(it["name"]))
            elif k == "supply":
                layers["pass"].append(supply_svg())
            elif k in ("res", "cap", "led"):
                g = (res_svg(it["a"], it["b"], it["value"]) if k == "res" else
                     cap_svg(it["a"], it["b"]) if k == "cap" else led_svg(it["a"], it["b"], it["color"]))
                layers["pass"].append(f'<g opacity="{1 if new else 0.55}">{g}</g>')
            if k == "wire":
                nwire += 1
                d = wire_path(it["a"], it["b"], 1 if nwire % 2 else -1)
                if new:
                    layers["wnew"].append(f'<path d="{d}" stroke="#ffffff" stroke-width="8" fill="none" stroke-linecap="round"/>'
                                          f'<path d="{d}" stroke="{it["color"]}" stroke-width="5" fill="none" stroke-linecap="round"/>')
                    for h in (it["a"], it["b"]):
                        hx, hy = hole(h)
                        layers["wnew"].append(f'<circle cx="{hx}" cy="{hy}" r="4.5" fill="{it["color"]}" stroke="#fff" stroke-width="1.5"/>')
                        layers["badge"].append(f'<circle cx="{hx - 12}" cy="{hy - 13}" r="9.5" fill="#151515" stroke="#fff" stroke-width="1.5"/>'
                                               f'<text x="{hx - 12}" y="{hy - 9}" text-anchor="middle" class="bd">{it["_n"]}</text>')
                else:
                    layers["wold"].append(f'<path d="{d}" stroke="{it["color"]}" stroke-width="3.5" fill="none" stroke-linecap="round" opacity="0.38"/>')
            elif new and k in ("res", "cap", "led", "button"):
                if k == "button":
                    b, kk = V["SW"][it["name"]]
                    hx, hy = x(kk + 1), boff(b) + Y["e"] - 24
                else:
                    (ax, ay), (bx2, by2) = hole(it["a"]), hole(it["b"])
                    hx, hy = (ax + bx2) / 2 + (26 if k != "res" else 0), (ay + by2) / 2 + (0 if k != "res" else -18)
                layers["badge"].append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="11" fill="#c2410c" stroke="#fff" stroke-width="2"/>'
                                       f'<text x="{hx:.1f}" y="{hy + 4:.1f}" text-anchor="middle" class="bd">{it["_n"]}</text>')
    body = [f'<g transform="translate(0 {top})">'] + [board_svg(b) for b in range(1, V["NB"] + 1)]
    for k in ("chip", "button", "pass", "wold", "wnew", "badge"):
        body.append("".join(layers[k]))
    body.append("</g>")
    ty = top + boards_h + 104
    tab = [f'<text x="24" y="{ty}" class="th">#</text><text x="64" y="{ty}" class="th">Part or wire</text>'
           f'<text x="600" y="{ty}" class="th">From</text><text x="900" y="{ty}" class="th">To</text>']
    ty += 10
    for it in st["items"]:
        if "_n" not in it:
            continue
        ty += 26
        sw = None
        if it["k"] == "wire":
            desc, a, b, sw = it["label"], hname(it["a"]), hname(it["b"]), it["color"]
        elif it["k"] in ("res", "cap"):
            desc, a, b = it["label"], hname(it["a"]), hname(it["b"])
        elif it["k"] == "led":
            desc, a, b = it["label"], hname(it["a"]) + " (long leg)", hname(it["b"])
        else:
            bb, k = V["SW"][it["name"]]
            pre = f"board {bb} " if V["NB"] > 1 else ""
            desc, a, b = f'{it["name"]} push button ({SWVAL[it["name"]]}) across the gap', f"{pre}e{k}, e{k + 2}", f"{pre}f{k}, f{k + 2}"
        tab.append(f'<line x1="18" y1="{ty - 18}" x2="{W - 18}" y2="{ty - 18}" stroke="#e5e4de"/>')
        tab.append(f'<circle cx="32" cy="{ty - 5}" r="10" fill="{"#c2410c" if it["k"] != "wire" else "#151515"}"/>'
                   f'<text x="32" y="{ty - 1}" text-anchor="middle" class="bd">{it["_n"]}</text>')
        if sw:
            tab.append(f'<rect x="64" y="{ty - 11}" width="22" height="8" rx="3" fill="{sw}"/>')
        tab.append(f'<text x="{96 if sw else 64}" y="{ty}" class="td">{esc(desc)}</text>'
                   f'<text x="600" y="{ty}" class="tm">{esc(a)}</text><text x="900" y="{ty}" class="tm">{esc(b)}</text>')
    H = ty + 24
    return "".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="IBM Plex Sans, Segoe UI, Arial, sans-serif">',
                    CSS, f'<rect width="{W}" height="{H}" fill="#fff"/>'] + head + body + tab + ["</svg>"])


# ------------------------------------------------------------------ README ---
def readme(rows):
    two = V["NB"] > 1
    S = V["STEPS"]
    t = ["# Breadboard build guide: 3-chip vending controller" + (" on two breadboards" if two else ""), "",
         "Step-by-step wiring for the breadboard version of the vending machine controller: a "
         "74HC04 (or CD4069UBE) inverter, a 74HC283 adder and a 74HC32 OR gate, six switches and two LEDs. "
         "Every picture is drawn from one wiring list, and that list is checked by simulating the "
         "finished board for all 64 switch combinations.", "",
         "> **This guide needs 74HC chips (74HC283, 74HC04, 74HC32).** It does not work with an SN74LS283N. "
         "For the LS kit, use [`../breadboard-ls283/`](../breadboard-ls283/README.md).", ""]
    if two:
        t += ["Two 830-point breadboards: **board 1** holds the chips and LEDs, **board 2** below it is the switch panel. "
              "Board 2 gets 5 V and ground from board 1 through two wires, and the six switch outputs run up to board 1. "
              "The same circuit on a single board is in [`../breadboard/`](../breadboard/README.md).", ""]
    else:
        t += ["A two-board version (chips on one board, switches on another) is in "
              "[`../breadboard-2boards/`](../breadboard-2boards/README.md).", ""]
    t += ["## What the circuit does", "",
          "- **Money** (SW1, SW2, SW3) is a 3-bit number: 1, 2 and 4 units (5, 10 and 20).",
          "- **Price** (SW4, SW5, SW6) is a 3-bit number in the same units: Water 3 (SW4 + SW5), "
          "Juice 5 (SW4 + SW6), Biscuit 6 (SW5 + SW6).",
          "- The adder computes money − price. **Green Vend LED** = money ≥ price.",
          "- **Orange Change LED** = money > price (change is due).", "",
          "## How to read the pictures", "",
          "- Columns are numbered 1 to 63, rows are lettered a to j. A hole is named like `d21`: row d, column 21"
          + (". With two boards, `board 2 d21` is on the switch panel." if two else "."),
          "- The five holes a to e of one column are connected; so are f to j. The centre gap separates them.",
          "- **Bright, numbered parts are new in this step.** Faded parts were added in earlier steps. "
          "A wire's number is printed at both of its ends.",
          "- Wire colours: red = 5 V, black = ground, yellow = money, blue = price, green = inverted price, "
          "orange = carry, purple = zero detector, brown = change logic. Use any colour you have, but red and black for power help a lot.",
          "- Chip notches always face LEFT. Pin 1 is then bottom-left; pins count left to right along the bottom "
          "and right to left along the top.", "",
          "## Before you start", "",
          "- Check whether your 830-point board's power rails are split in the middle (a gap in the red/blue "
          "lines). If they are, bridge each rail across the gap with a short wire.",
          "- Push buttons only give a 1 while held. A 6-position DIP switch is easier for testing (it stays set) "
          "and wires the same way, one switch per button position.",
          "- Tactile buttons can be put in rotated by 90°. If a switch output reads 1 without pressing, turn the button a quarter turn.",
          "- A CD4069UBE has the same pinout as the 74HC04 and works here at 5 V, but it drives the orange LED weakly; "
          "use 1 kΩ for that LED, or a 74HC04 if you have one.", ""]
    if two:
        t[-1:-1] = ["- Many breadboards have small tabs on their sides that clip two boards together. Clip board 2 "
                    "under board 1 so the wires between them stay short."]
    for i, s in enumerate(S):
        t += [f"## Step {i + 1}. {full_title(s)}", "", s["text"], "", f"![Step {i + 1}](step-{i + 1:02d}.png)", ""]
        if s["check"] == "vend":
            t += ["**Test now.** Hold SW4 + SW5 (price 3, Water). Green LED off with no money; "
                  "hold SW1 + SW2 too (money 3) and it turns on. If it never lights, check the LED direction "
                  "(long leg toward the resistor).", ""]
    t += ["## Final test", "", "Hold the buttons for each row and compare both LEDs.", "",
          "| Item | Price buttons | Money buttons | Money | Vend (green) | Change (orange) |", "|---|---|---|---|---|---|"]
    look = {(m, p): (v, c) for m, p, v, c in rows}
    pb = lambda v: " + ".join(f"SW{4 + i}" for i in range(3) if v >> i & 1) or "none"
    mb = lambda v: " + ".join(f"SW{1 + i}" for i in range(3) if v >> i & 1) or "none"
    for item, p, m in [("Water", 3, 0), ("Water", 3, 2), ("Water", 3, 3), ("Water", 3, 4), ("Juice", 5, 4), ("Juice", 5, 5),
                       ("Juice", 5, 6), ("Biscuit", 6, 5), ("Biscuit", 6, 6), ("Biscuit", 6, 7)]:
        v, c = look[(m, p)]
        t.append(f"| {item} ({p * 5}) | {pb(p)} | {mb(m)} | {m * 5} | {'on' if v else 'off'} | {'on' if c else 'off'} |")
    t += ["", "With no price buttons held, the price is 0, so the green LED is on even without money. "
          "That is expected for this circuit: always select an item first.", "",
          "## Complete wiring list", "", "| Step | # | Connection | From | To |", "|---|---|---|---|---|"]
    for i, s in enumerate(S):
        for it in s["items"]:
            if "_n" not in it:
                continue
            if it["k"] == "button":
                bb, k = V["SW"][it["name"]]
                pre = f"board {bb} " if two else ""
                t.append(f"| {i + 1} | {it['_n']} | {it['name']} push button | {pre}e{k}, e{k + 2} | {pre}f{k}, f{k + 2} |")
            else:
                t.append(f"| {i + 1} | {it['_n']} | {it['label']} | {hname(it['a'])} | {hname(it['b'])} |")
    t += ["", "Generated by `scripts/breadboard_guide.py`, which also verifies the wiring.", ""]
    return "\n".join(t)


def main():
    for n in LAYOUTS:
        setup(n)
        rows = check()
        out = os.path.join(ROOT, "docs", V["OUT"])
        os.makedirs(out, exist_ok=True)
        for i in range(len(V["STEPS"])):
            open(os.path.join(out, f"step-{i + 1:02d}.svg"), "w").write(render_step(i))
        open(os.path.join(out, "README.md"), "w").write(readme(rows))
        print(f"{V['OUT']}: wiring check passed (64 switch combinations, both LEDs); {len(V['STEPS'])} steps")


if __name__ == "__main__":
    sys.exit(main())
