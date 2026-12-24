#!/usr/bin/env python3
"""Step-by-step breadboard build guide for the 3-chip vending controller demo
(74HC04 or CD4069UBE, 74HC283, 74HC32, six switches, two LEDs).

One list of parts and wires (LAYOUT) drives everything:
  * an SVG drawing of the breadboard for every build step,
  * a connectivity check: the wires are turned into nets exactly as a real
    breadboard connects them, the three chips are simulated, and all 64
    switch combinations are compared with the intended behaviour
      Vend LED   = money >= price
      Change LED = money >  price
  * docs/breadboard/README.md with the instructions.

Run:  python3 scripts/breadboard_guide.py   (then render the SVGs to PNG with
      node scripts/render_svgs.js docs/breadboard)"""
import os
import sys
from itertools import product

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "breadboard")

# ----------------------------------------------------------------- board ----
P = 22                       # hole pitch in px
NCOL = 63
X0 = 96                      # x of column 1
ROWS_TOP = "abcde"
ROWS_BOT = "fghij"
Y = {"TP": 70, "TM": 92}     # top rails: + outer, - inner
for i, r in enumerate(ROWS_TOP):
    Y[r] = 136 + i * P
Y["f"] = Y["e"] + 3 * P
for i, r in enumerate(ROWS_BOT):
    Y[r] = Y["f"] + i * P
Y["BM"] = Y["j"] + 44
Y["BP"] = Y["BM"] + P
BOARD_TOP, BOARD_BOT = 44, Y["BP"] + 26
W = X0 + (NCOL - 1) * P + 70


def x(col):
    return X0 + (col - 1) * P


def hole(h):
    """'a14' or ('TP', 3) -> (x, y)"""
    if isinstance(h, tuple):
        return x(h[1]), Y[h[0]]
    return x(int(h[1:])), Y[h[0]]


RAILNAME = {"TP": "top + rail", "TM": "top − rail", "BP": "bottom + rail", "BM": "bottom − rail"}


def hname(h):
    return RAILNAME[h[0]] if isinstance(h, tuple) else h


# ----------------------------------------------------------------- chips ----
# pin 1 at row f, column c; pins 1..n/2 along row f, n..n/2+1 along row e
CHIPS = {
    "U1": dict(col=4, pins=14, part="74HC04", alt="or CD4069UBE", fn="hex inverter"),
    "U2": dict(col=14, pins=16, part="74HC283", alt="", fn="4-bit adder"),
    "U3": dict(col=25, pins=14, part="74HC32", alt="", fn="quad OR"),
}


def pin_hole(ref, pin, row=None):
    c = CHIPS[ref]
    n = c["pins"]
    if pin <= n // 2:
        return f"{row or 'g'}{c['col'] + pin - 1}"
    return f"{row or 'd'}{c['col'] + n - pin}"


def ph(ref, pin, row):
    return pin_hole(ref, pin, row)


# ----------------------------------------------------------------- layout ---
# switches: (name, value, column k) -- button legs at e/f of k and k+2;
# pressing connects column k (top half) to column k+2 (top half)
SWITCHES = [("SW4", "price 1", 41), ("SW5", "price 2", 45), ("SW6", "price 4", 49),
            ("SW1", "money 1", 53), ("SW2", "money 2", 57), ("SW3", "money 4", 61)]
SWCOL = {s[0]: s[2] for s in SWITCHES}


def sw_out(name, row="d"):
    return f"{row}{SWCOL[name] + 2}"


RED, BLACK, YEL, BLUE, GREEN, ORANGE, PURPLE, BROWN, WHITE = (
    "#e03127", "#222222", "#f2c200", "#1f6fe0", "#1e9e4a", "#f07d00", "#8e44c9", "#8a5a2b", "#9aa0a6")

STEPS = []   # (title, what it does, [items])


def step(title, text, items, check=None):
    STEPS.append(dict(title=title, text=text, items=items, check=check))


# item kinds: wire(a,b,color,label), chip(ref), cap(a,b,label), res(a,b,value,label),
#             led(anode,cathode,color,label), button(name), supply()
def wire(a, b, color, label):
    return dict(k="wire", a=a, b=b, color=color, label=label)


step("Prepare the breadboard and power rails",
     "Join the top and bottom rails so 5 V and ground reach both sides of the board, then connect the "
     "5 V supply to the bottom rails. Keep the supply switched off until step 8.",
     [dict(k="supply"),
      wire(("TP", 1), ("BP", 1), RED, "Join the two + rails"),
      wire(("TM", 2), ("BM", 2), BLACK, "Join the two − rails")])

step("Place the three chips and the decoupling capacitors",
     "Push each chip across the centre gap with its notch (the half-circle) on the LEFT, so pin 1 is "
     "bottom-left. Put one 0.1 µF capacitor (104) between the top + and − rails next to each chip.",
     [dict(k="chip", ref="U1"), dict(k="chip", ref="U2"), dict(k="chip", ref="U3"),
      dict(k="cap", a=("TP", 3), b=("TM", 3), label="C1 0.1 µF next to U1"),
      dict(k="cap", a=("TP", 13), b=("TM", 13), label="C2 0.1 µF next to U2"),
      dict(k="cap", a=("TP", 24), b=("TM", 24), label="C3 0.1 µF next to U3")])

step("Power every chip",
     "Each chip needs 5 V and ground. Red wires go to the + rail, black wires to the − rail.",
     [wire(("TP", 4), ph("U1", 14, "a"), RED, "U1 pin 14 (VCC) to 5 V"),
      wire(("TP", 14), ph("U2", 16, "a"), RED, "U2 pin 16 (VCC) to 5 V"),
      wire(("TP", 25), ph("U3", 14, "a"), RED, "U3 pin 14 (VCC) to 5 V"),
      wire(ph("U1", 7, "j"), ("BM", 10), BLACK, "U1 pin 7 (GND) to ground"),
      wire(ph("U2", 8, "j"), ("BM", 21), BLACK, "U2 pin 8 (GND) to ground"),
      wire(ph("U3", 7, "j"), ("BM", 31), BLACK, "U3 pin 7 (GND) to ground")])

step("Tie the fixed inputs high or low",
     "These adder and OR inputs never change. Carry-in and B3 go to 5 V, which turns the adder into a "
     "subtractor (money − price). A3 and the two inputs of the unused fourth OR gate go to ground.",
     [wire(ph("U2", 7, "j"), ("BP", 20), RED, "U2 pin 7 (carry in) to 5 V"),
      wire(("TP", 19), ph("U2", 11, "a"), RED, "U2 pin 11 (B3) to 5 V"),
      wire(ph("U2", 12, "a"), ("TM", 18), BLACK, "U2 pin 12 (A3) to ground"),
      wire(ph("U3", 13, "a"), ("TM", 26), BLACK, "U3 pin 13 (unused gate) to ground"),
      wire(ph("U3", 12, "a"), ("TM", 27), BLACK, "U3 pin 12 (unused gate) to ground")])

sw_items = []
for name, val, k in SWITCHES:
    sw_items += [dict(k="button", name=name),
                 wire(("TP", k), f"a{k}", RED, f"{name}: 5 V to the left leg"),
                 dict(k="res", a=f"b{k + 2}", b=("TM", k + 2), value="10k",
                      label=f"{name}: 10 kΩ pull-down from the right leg to ground")]
step("Add the six switches with pull-down resistors",
     "Each push button sits across the centre gap. One side gets 5 V; the other side is the switch output and "
     "gets a 10 kΩ resistor to ground, so it reads 0 when released and 1 when pressed.",
     sw_items)

step("Wire the money switches to the adder A inputs",
     "SW1, SW2 and SW3 are the coin bits worth 1, 2 and 4 units (5, 10 and 20).",
     [wire(sw_out("SW1"), ph("U2", 5, "g"), YEL, "SW1 (1) to U2 pin 5 (A0)"),
      wire(sw_out("SW2"), ph("U2", 3, "g"), YEL, "SW2 (2) to U2 pin 3 (A1)"),
      wire(sw_out("SW3"), ph("U2", 14, "d"), YEL, "SW3 (4) to U2 pin 14 (A2)")])

step("Wire the price switches through the inverter to the adder B inputs",
     "SW4, SW5 and SW6 set the price bits 1, 2 and 4. The inverter flips each bit before the adder, so the "
     "adder computes money + (NOT price) + 1 = money − price.",
     [wire(sw_out("SW4"), ph("U1", 1, "g"), BLUE, "SW4 (1) to U1 pin 1 (input 1A)"),
      wire(sw_out("SW5"), ph("U1", 3, "g"), BLUE, "SW5 (2) to U1 pin 3 (input 2A)"),
      wire(sw_out("SW6"), ph("U1", 5, "g"), BLUE, "SW6 (4) to U1 pin 5 (input 3A)"),
      wire(ph("U1", 2, "h"), ph("U2", 6, "h"), GREEN, "U1 pin 2 (1Y) to U2 pin 6 (B0)"),
      wire(ph("U1", 4, "i"), ph("U2", 2, "i"), GREEN, "U1 pin 4 (2Y) to U2 pin 2 (B1)"),
      wire(ph("U1", 6, "h"), ph("U2", 15, "b"), GREEN, "U1 pin 6 (3Y) to U2 pin 15 (B2)")])

step("Add the green Vend LED and test it",
     "The adder's carry-out (pin 9) is 1 when money ≥ price. Long LED leg (+) goes to the resistor side. "
     "Now switch the power on and test: hold price and money buttons and check the green LED.",
     [wire(ph("U2", 9, "c"), "d32", ORANGE, "U2 pin 9 (carry out) to the Vend LED resistor"),
      dict(k="res", a="b32", b="b35", value="1k", label="R7 1 kΩ (330 Ω to 1 kΩ)"),
      dict(k="led", a="a35", b=("TM", 35), color="#22c55e", label="Vend LED, green: long leg in a35, short leg in − rail")],
     check="vend")

step("Build the zero detector from the OR gates",
     "OR gate 1 and OR gate 2 combine the three difference bits. Their output (U3 pin 6) is 1 whenever "
     "money − price is not zero.",
     [wire(ph("U2", 4, "h"), ph("U3", 1, "g"), PURPLE, "U2 pin 4 (S0) to U3 pin 1 (1A)"),
      wire(ph("U2", 1, "h"), ph("U3", 2, "g"), PURPLE, "U2 pin 1 (S1) to U3 pin 2 (1B)"),
      wire(ph("U3", 3, "h"), ph("U3", 4, "h"), PURPLE, "U3 pin 3 (1Y) to U3 pin 4 (2A)"),
      wire(ph("U2", 13, "b"), ph("U3", 5, "g"), PURPLE, "U2 pin 13 (S2) to U3 pin 5 (2B)")])

step("Finish the change logic and add the orange Change LED",
     "Change = (difference not zero) AND (money ≥ price), built with the spare inverters and OR gate 3: "
     "NOT( NOT(not zero) OR NOT(carry) ). The orange LED lights only when money is more than the price.",
     [wire(ph("U3", 6, "i"), ph("U1", 9, "b"), BROWN, "U3 pin 6 (2Y) to U1 pin 9 (4A)"),
      wire(ph("U1", 8, "b"), ph("U3", 9, "b"), BROWN, "U1 pin 8 (4Y) to U3 pin 9 (3A)"),
      wire(ph("U2", 9, "d"), ph("U1", 11, "c"), ORANGE, "U2 pin 9 (carry out) to U1 pin 11 (5A)"),
      wire(ph("U1", 10, "b"), ph("U3", 10, "c"), BROWN, "U1 pin 10 (5Y) to U3 pin 10 (3B)"),
      wire(ph("U3", 8, "b"), ph("U1", 13, "c"), BROWN, "U3 pin 8 (3Y) to U1 pin 13 (6A)"),
      wire(ph("U1", 12, "b"), "d36", ORANGE, "U1 pin 12 (6Y) to the Change LED resistor"),
      dict(k="res", a="b36", b="b39", value="1k", label="R8 1 kΩ (330 Ω to 1 kΩ)"),
      dict(k="led", a="a39", b=("TM", 39), color="#f59e0b", label="Change LED, orange: long leg in a39, short leg in − rail")],
     check="all")

# ------------------------------------------------------- connectivity check --
GATES = {  # (type, inputs, output) per chip, datasheet pin numbers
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
    """breadboard connectivity: a hole -> its strip"""
    if isinstance(h, tuple):
        return ("rail", h[0])
    r, c = h[0], int(h[1:])
    return ("strip", "top" if r in ROWS_TOP else "bot", c)


def chip_node(ref, pin):
    return node(pin_hole(ref, pin, "e" if pin > CHIPS[ref]["pins"] // 2 else "f"))


def build_nets(upto, pressed=()):
    d = DSU()
    pulls, leds = [], []
    for s in STEPS[:upto]:
        for it in s["items"]:
            if it["k"] == "wire":
                d.u(node(it["a"]), node(it["b"]))
            elif it["k"] == "res" and it["value"] == "10k":
                pulls.append(node(it["a"]))
            elif it["k"] == "res":
                leds.append(node(it["a"]))
            elif it["k"] == "button" and it["name"] in pressed:
                k = SWCOL[it["name"]]
                d.u(("strip", "top", k), ("strip", "top", k + 2))
    return d, pulls, leds


def simulate(upto, pressed):
    d, pulls, _ = build_nets(upto, pressed)
    vcc, gnd = d.f(("rail", "TP")), d.f(("rail", "TM"))
    assert vcc != gnd, "5 V shorted to ground"
    val = {vcc: 1, gnd: 0}
    for p in pulls:
        val.setdefault(d.f(p), 0)          # pulled down unless driven
    drivers = {}

    def drive(n, v, who):
        r = d.f(n)
        if r in drivers and drivers[r] != who:
            raise AssertionError(f"two outputs on one net: {drivers[r]} and {who}")
        if r in (vcc, gnd):
            raise AssertionError(f"output {who} wired to a supply rail")
        drivers[r] = who
        val[r] = v

    for _ in range(12):                     # settle the combinational logic
        for ref, gates in GATES.items():
            for t, ins, out in gates:
                iv = [val.get(d.f(chip_node(ref, i))) for i in ins]
                if None in iv:
                    continue
                drive(chip_node(ref, out), int(not iv[0]) if t == "NOT" else int(any(iv)), f"{ref}.{out}")
        a = [val.get(d.f(chip_node("U2", p))) for p in ADDER["A"]]
        b = [val.get(d.f(chip_node("U2", p))) for p in ADDER["B"]]
        ci = val.get(d.f(chip_node("U2", ADDER["CIN"])))
        if None not in a + b + [ci]:
            tot = sum(v << i for i, v in enumerate(a)) + sum(v << i for i, v in enumerate(b)) + ci
            for i, p in enumerate(ADDER["S"]):
                drive(chip_node("U2", p), tot >> i & 1, f"U2.{p}")
            drive(chip_node("U2", ADDER["COUT"]), tot >> 4 & 1, "U2.9")
    for ref, c in CHIPS.items():            # every chip powered
        n = c["pins"]
        assert d.f(chip_node(ref, n)) == vcc and d.f(chip_node(ref, n // 2)) == gnd, f"{ref} not powered"
    return d, val


def led_states(upto, pressed):
    d, val = simulate(upto, pressed)
    _, _, leds = build_nets(upto, pressed)
    return [val.get(d.f(n)) for n in leds]


def check():
    rows = []
    for bits in product((0, 1), repeat=6):
        money = bits[0] + 2 * bits[1] + 4 * bits[2]
        price = bits[3] + 2 * bits[4] + 4 * bits[5]
        pressed = {n for n, b in zip(("SW1", "SW2", "SW3", "SW4", "SW5", "SW6"), bits) if b}
        vend8 = led_states(8, pressed)
        assert vend8 == [int(money >= price)], (money, price, vend8)
        got = led_states(len(STEPS), pressed)
        want = [int(money >= price), int(money > price)]
        assert got == want, f"money {money} price {price}: LEDs {got}, expected {want}"
        rows.append((money, price, *got))
    # no input pin left floating
    d, val = simulate(len(STEPS), set())
    for ref, c in CHIPS.items():
        for p in range(1, c["pins"] + 1):
            if ref == "U3" and p == 11:
                continue  # unused output
            assert d.f(chip_node(ref, p)) in val, f"{ref} pin {p} floating"
    return rows


# ------------------------------------------------------------------ drawing --
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wire_path(a, b, lift):
    (x1, y1), (x2, y2) = hole(a), hole(b)
    dx, dy = x2 - x1, y2 - y1
    L = max(1.0, (dx * dx + dy * dy) ** 0.5)
    bend = min(70, 10 + L * 0.12)
    ny = dx / L                               # vertical part of the normal
    if abs(ny) > 0.3:                         # mostly horizontal: arc away from the chips
        away = -1 if (y1 + y2) / 2 < (Y["e"] + Y["f"]) / 2 else 1
        bend *= away * (1 if ny > 0 else -1)
    else:
        bend *= lift
    mx, my = (x1 + x2) / 2 - dy / L * bend, (y1 + y2) / 2 + dx / L * bend
    return f"M{x1} {y1}Q{mx:.1f} {my:.1f} {x2} {y2}", (x1 + 2 * mx + x2) / 4, (y1 + 2 * my + y2) / 4


def board_svg():
    s = [f'<rect x="{X0 - 54}" y="{BOARD_TOP}" width="{(NCOL - 1) * P + 104}" height="{BOARD_BOT - BOARD_TOP}" rx="10" fill="#f7f6f1" stroke="#cfcdc4"/>']
    # centre channel
    s.append(f'<rect x="{X0 - 40}" y="{Y["e"] + P}" width="{(NCOL - 1) * P + 80}" height="{P}" fill="#e9e7df"/>')
    for r, col, sign, y0 in (("TP", "#e03127", "+", Y["TP"]), ("TM", "#1f6fe0", "−", Y["TM"]),
                             ("BM", "#1f6fe0", "−", Y["BM"]), ("BP", "#e03127", "+", Y["BP"])):
        off = -11 if r in ("TP", "BM") else 11
        if r in ("TP", "BP"):
            s.append(f'<line x1="{X0 - 30}" y1="{y0 + (-11 if r == "TP" else 11)}" x2="{x(NCOL) + 30}" y2="{y0 + (-11 if r == "TP" else 11)}" stroke="{col}" stroke-width="2"/>')
        else:
            s.append(f'<line x1="{X0 - 30}" y1="{y0 + (11 if r == "TM" else -11)}" x2="{x(NCOL) + 30}" y2="{y0 + (11 if r == "TM" else -11)}" stroke="{col}" stroke-width="2"/>')
        for xx in (X0 - 42, x(NCOL) + 42):
            s.append(f'<text x="{xx}" y="{y0 + 6}" text-anchor="middle" class="rl" fill="{col}">{sign}</text>')
        for c in range(1, NCOL + 1):
            s.append(f'<rect x="{x(c) - 3.5}" y="{y0 - 3.5}" width="7" height="7" rx="1.5" fill="#55534c"/>')
    for r in ROWS_TOP + ROWS_BOT:
        for c in range(1, NCOL + 1):
            s.append(f'<rect x="{x(c) - 3.5}" y="{Y[r] - 3.5}" width="7" height="7" rx="1.5" fill="#55534c"/>')
        for xx in (X0 - 24, x(NCOL) + 24):
            s.append(f'<text x="{xx}" y="{Y[r] + 4.5}" text-anchor="middle" class="rw">{r}</text>')
    for c in [1] + list(range(5, NCOL + 1, 5)):
        s.append(f'<text x="{x(c)}" y="{Y["a"] - 16}" text-anchor="middle" class="cn">{c}</text>')
        s.append(f'<text x="{x(c)}" y="{Y["j"] + 24}" text-anchor="middle" class="cn">{c}</text>')
    return "".join(s)


def chip_svg(ref, cur):
    c = CHIPS[ref]
    n, c0 = c["pins"], c["col"]
    x1, x2 = x(c0) - 11, x(c0 + n // 2 - 1) + 11
    y1, y2 = Y["e"] - 8, Y["f"] + 8
    s = []
    for p in range(1, n + 1):
        hx, hy = hole(pin_hole(ref, p, "e" if p > n // 2 else "f"))
        s.append(f'<rect x="{hx - 4}" y="{hy - 6}" width="8" height="12" fill="#b9bcc2" stroke="#8d9096"/>')
    s.append(f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" rx="3" fill="#25272b"/>')
    s.append(f'<path d="M{x1} {(y1 + y2) / 2 - 8}a8 8 0 0 1 0 16" fill="#55585e"/>')
    s.append(f'<circle cx="{x1 + 9}" cy="{y2 - 9}" r="3" fill="#55585e"/>')
    for p in range(1, n + 1):
        hx, _ = hole(pin_hole(ref, p, "e" if p > n // 2 else "f"))
        yy = y2 - 6 if p <= n // 2 else y1 + 14
        s.append(f'<text x="{hx}" y="{yy}" text-anchor="middle" class="pn">{p}</text>')
    s.append(f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 + 5}" text-anchor="middle" class="cl">{ref} {c["part"]}</text>')
    return "".join(s)


def res_svg(a, b, value, cur):
    (x1, y1), (x2, y2) = hole(a), hole(b)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    import math
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    bands = {"10k": ["#7a4a1f", "#111", "#f07d00"], "1k": ["#7a4a1f", "#111", "#e03127"]}[value]
    s = f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#9aa0a6" stroke-width="2.4"/>'
    s += f'<g transform="translate({mx} {my}) rotate({ang:.1f})"><rect x="-15" y="-6" width="30" height="12" rx="5" fill="#e8d3a6" stroke="#b79b62"/>'
    s += "".join(f'<rect x="{-9 + i * 6}" y="-6" width="3" height="12" fill="{c}"/>' for i, c in enumerate(bands))
    s += '<rect x="9" y="-6" width="3" height="12" fill="#c9a227"/></g>'
    return s


def led_svg(a, b, color, cur):
    (x1, y1), (x2, y2) = hole(a), hole(b)
    mx, my = (x1 + x2) / 2 + 12, (y1 + y2) / 2
    s = f'<path d="M{x1} {y1}L{mx - 3} {my + 6}M{x2} {y2}L{mx - 3} {my - 6}" stroke="#9aa0a6" stroke-width="2.4" fill="none"/>'
    s += f'<circle cx="{mx}" cy="{my}" r="10" fill="{color}" stroke="#00000055"/><circle cx="{mx - 3}" cy="{my - 3}" r="3" fill="#ffffff88"/>'
    s += f'<text x="{x1 - 7}" y="{y1 + 4}" text-anchor="end" class="pl">+</text>'
    return s


def cap_svg(a, b, cur):
    (x1, y1), (x2, y2) = hole(a), hole(b)
    mx, my = x1 + 13, (y1 + y2) / 2
    return (f'<path d="M{x1} {y1}L{mx} {my}M{x2} {y2}L{mx} {my}" stroke="#9aa0a6" stroke-width="2"/>'
            f'<ellipse cx="{mx}" cy="{my}" rx="8" ry="7" fill="#e7a33e" stroke="#a86d17"/>')


def button_svg(name, cur):
    k = SWCOL[name]
    x1, x2, y1, y2 = x(k) - 9, x(k + 2) + 9, Y["e"] - 9, Y["f"] + 9
    val = dict((s[0], s[1]) for s in SWITCHES)[name]
    s = "".join(f'<rect x="{hole(h)[0] - 3}" y="{hole(h)[1] - 5}" width="6" height="10" fill="#b9bcc2"/>'
                for h in (f"e{k}", f"f{k}", f"e{k + 2}", f"f{k + 2}"))
    s += f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" rx="4" fill="#2b2d31"/>'
    s += f'<circle cx="{(x1 + x2) / 2}" cy="{(y1 + y2) / 2}" r="13" fill="#111" stroke="#55585e" stroke-width="2"/>'
    s += f'<rect x="{x(k) - 8}" y="{Y["h"] - 2}" width="{2 * P + 16}" height="42" rx="6" fill="#ffffffee" stroke="#cfcdc4"/>'
    s += f'<text x="{x(k + 1)}" y="{Y["h"] + 15}" text-anchor="middle" class="sw">{name}</text>'
    s += f'<text x="{x(k + 1)}" y="{Y["h"] + 33}" text-anchor="middle" class="sv">{val}</text>'
    return s


def supply_svg():
    bx, by = 18, BOARD_BOT + 18
    s = f'<rect x="{bx}" y="{by}" width="118" height="54" rx="6" fill="#2b2d31"/><text x="{bx + 59}" y="{by + 23}" text-anchor="middle" class="ps">5 V supply</text><text x="{bx + 59}" y="{by + 42}" text-anchor="middle" class="ps2">regulated</text>'
    for h, c, dx in ((("BP", 3), RED, 92), (("BM", 4), BLACK, 104)):
        hx, hy = hole(h)
        s += f'<path d="M{bx + dx} {by}C{bx + dx} {by - 30} {hx} {hy + 40} {hx} {hy}" stroke="{c}" stroke-width="4" fill="none" stroke-linecap="round"/>'
    return s


def render_step(si):
    items_by_state = []
    for i, s in enumerate(STEPS[: si + 1]):
        for it in s["items"]:
            items_by_state.append((it, i == si))
    H_TABLE = 40 + 26 * max(len([it for it in STEPS[si]["items"] if it["k"] != "chip"]), 1)
    H = BOARD_BOT + 100 + H_TABLE + 120
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="IBM Plex Sans, Segoe UI, Arial, sans-serif">',
           '<style>.rl{font:700 18px sans-serif}.rw{font:13px monospace;fill:#7d7b73}.cn{font:12px monospace;fill:#7d7b73}'
           '.pn{font:600 10px monospace;fill:#cfd2d6}.cl{font:600 14px sans-serif;fill:#fff}.sw{font:700 14px sans-serif;fill:#222}'
           '.sv{font:12px sans-serif;fill:#555}.ps{font:600 14px sans-serif;fill:#fff}.ps2{font:12px sans-serif;fill:#bbb}.pl{font:700 14px sans-serif;fill:#e03127}'
           '.bd{font:700 11px sans-serif;fill:#fff}.t1{font:700 26px sans-serif;fill:#151515}.t2{font:15px sans-serif;fill:#3d3d3a}'
           '.th{font:600 13px sans-serif;fill:#6b6a64}.td{font:14px sans-serif;fill:#151515}.tm{font:14px monospace;fill:#151515}</style>',
           f'<rect width="{W}" height="{H}" fill="#fff"/>']
    st = STEPS[si]
    out.append(f'<text x="24" y="38" class="t1">Step {si + 1} of {len(STEPS)}: {esc(st["title"])}</text>')
    # description wrapped to ~150 chars per line
    words, lines, cur_l = st["text"].split(), [], ""
    for w_ in words:
        if len(cur_l) + len(w_) > 150:
            lines.append(cur_l)
            cur_l = w_
        else:
            cur_l = (cur_l + " " + w_).strip()
    lines.append(cur_l)
    for i, ln in enumerate(lines):
        out.append(f'<text x="24" y="{64 + i * 21}" class="t2">{esc(ln)}</text>')
    top = 64 + len(lines) * 21 - 24
    out.append(f'<g transform="translate(0 {top})">')
    out.append(board_svg())
    # order: chips, buttons, passives, wires (old dimmed first, then new)
    layers = {"chip": [], "button": [], "pass": [], "wold": [], "wnew": [], "badge": []}
    n = 0
    lifts = {}
    for it, isnew in items_by_state:
        k = it["k"]
        if k == "chip":
            layers["chip"].append(chip_svg(it["ref"], isnew))
        elif k == "button":
            layers["button"].append(button_svg(it["name"], isnew))
        elif k == "supply":
            layers["pass"].append(supply_svg())
        elif k in ("res", "cap", "led"):
            g = res_svg(it["a"], it["b"], it["value"], isnew) if k == "res" else cap_svg(it["a"], it["b"], isnew) if k == "cap" else led_svg(it["a"], it["b"], it["color"], isnew)
            layers["pass"].append(f'<g opacity="{1 if isnew else 0.55}">{g}</g>')
        if isnew and k != "chip" and k != "supply":
            n += 1
            it["_n"] = n
        if k == "wire":
            key = (str(it["a"]), str(it["b"]))
            lift = 1 if (len(lifts) % 2 == 0) else -1
            lifts[key] = lift
            d, bx, by = wire_path(it["a"], it["b"], lift)
            if isnew:
                layers["wnew"].append(f'<path d="{d}" stroke="#ffffff" stroke-width="8" fill="none" stroke-linecap="round"/>'
                                      f'<path d="{d}" stroke="{it["color"]}" stroke-width="5" fill="none" stroke-linecap="round"/>')
                for h in (it["a"], it["b"]):
                    hx, hy = hole(h)
                    layers["wnew"].append(f'<circle cx="{hx}" cy="{hy}" r="4.5" fill="{it["color"]}" stroke="#fff" stroke-width="1.5"/>')
                for h in (it["a"], it["b"]):
                    hx, hy = hole(h)
                    tx, ty_ = hx - 12, hy - 13
                    layers["badge"].append(f'<circle cx="{tx:.1f}" cy="{ty_:.1f}" r="9.5" fill="#151515" stroke="#fff" stroke-width="1.5"/><text x="{tx:.1f}" y="{ty_ + 4:.1f}" text-anchor="middle" class="bd">{n}</text>')
            else:
                layers["wold"].append(f'<path d="{d}" stroke="{it["color"]}" stroke-width="3.5" fill="none" stroke-linecap="round" opacity="0.38"/>')
        elif isnew and k in ("res", "cap", "led", "button"):
            if k == "button":
                hx, hy = x(SWCOL[it["name"]] + 1), Y["e"] - 24
            else:
                (ax, ay), (bx2, by2) = hole(it["a"]), hole(it["b"])
                hx, hy = (ax + bx2) / 2 + (26 if k != "res" else 0), (ay + by2) / 2 + (0 if k != "res" else -18)
            layers["badge"].append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="11" fill="#c2410c" stroke="#fff" stroke-width="2"/><text x="{hx:.1f}" y="{hy + 4:.1f}" text-anchor="middle" class="bd">{it["_n"]}</text>')
    for k in ("chip", "button", "pass", "wold", "wnew", "badge"):
        out.append("".join(layers[k]))
    out.append("</g>")
    # table
    ty = top + BOARD_BOT + 92
    out.append(f'<text x="24" y="{ty}" class="th">#</text><text x="64" y="{ty}" class="th">Part or wire</text><text x="560" y="{ty}" class="th">From</text><text x="800" y="{ty}" class="th">To</text>')
    ty += 10
    for it in st["items"]:
        if "_n" not in it:
            continue
        ty += 26
        if it["k"] == "wire":
            desc, a, b, sw = it["label"], hname(it["a"]), hname(it["b"]), it["color"]
        elif it["k"] == "res":
            desc, a, b, sw = it["label"], hname(it["a"]), hname(it["b"]), None
        elif it["k"] == "cap":
            desc, a, b, sw = it["label"], hname(it["a"]), hname(it["b"]), None
        elif it["k"] == "led":
            desc, a, b, sw = it["label"], hname(it["a"]) + " (long leg)", hname(it["b"]), None
        else:
            k = SWCOL[it["name"]]
            desc, a, b, sw = f'{it["name"]} push button ({dict((s[0], s[1]) for s in SWITCHES)[it["name"]]}) across the gap', f"e{k}, e{k + 2}", f"f{k}, f{k + 2}", None
        bc = "#c2410c" if it["k"] != "wire" else "#151515"
        out.append(f'<line x1="18" y1="{ty - 18}" x2="{W - 18}" y2="{ty - 18}" stroke="#e5e4de"/>')
        out.append(f'<circle cx="32" cy="{ty - 5}" r="10" fill="{bc}"/><text x="32" y="{ty - 1}" text-anchor="middle" class="bd">{it["_n"]}</text>')
        if sw:
            out.append(f'<rect x="64" y="{ty - 11}" width="22" height="8" rx="3" fill="{sw}"/>')
        out.append(f'<text x="{96 if sw else 64}" y="{ty}" class="td">{esc(desc)}</text>')
        out.append(f'<text x="560" y="{ty}" class="tm">{esc(a)}</text><text x="800" y="{ty}" class="tm">{esc(b)}</text>')
    out.append("</svg>")
    svg = "".join(out)
    # crop height to content
    return svg.replace(f'viewBox="0 0 {W} {H}" width="{W}" height="{H}"', f'viewBox="0 0 {W} {ty + 24}" width="{W}" height="{ty + 24}"').replace(f'<rect width="{W}" height="{H}" fill="#fff"/>', f'<rect width="{W}" height="{ty + 24}" fill="#fff"/>')


# ------------------------------------------------------------------ README ---
def readme(rows):
    t = ["# Breadboard build guide: 3-chip vending controller", "",
         "Step-by-step wiring for the breadboard version of the vending machine controller: a "
         "74HC04 (or CD4069UBE) inverter, a 74HC283 adder and a 74HC32 OR gate, six switches and two LEDs. "
         "Every picture is drawn from one wiring list, and that list is checked by simulating the "
         "finished board for all 64 switch combinations.", "",
         "## What the circuit does", "",
         "- **Money** (SW1, SW2, SW3) is a 3-bit number: 1, 2 and 4 units (5, 10 and 20).",
         "- **Price** (SW4, SW5, SW6) is a 3-bit number in the same units: Water 3 (SW4 + SW5), "
         "Juice 5 (SW4 + SW6), Biscuit 6 (SW5 + SW6).",
         "- The adder computes money − price. **Green Vend LED** = money ≥ price.",
         "- **Orange Change LED** = money > price (change is due).", "",
         "## How to read the pictures", "",
         "- Columns are numbered 1 to 63, rows are lettered a to j. A hole is named like `d21`: row d, column 21.",
         "- The five holes a to e of one column are connected; so are f to j. The centre gap separates them.",
         "- **Bright, numbered parts are new in this step.** Faded parts were added in earlier steps.",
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
    for i, s in enumerate(STEPS):
        t += [f"## Step {i + 1}. {s['title']}", "", s["text"], "", f"![Step {i + 1}](step-{i + 1:02d}.png)", ""]
        if s["check"] == "vend":
            t += ["**Test now.** Hold SW4 + SW5 (price 3, Water). Green LED off with no money; "
                  "hold SW1 + SW2 too (money 3) and it turns on. If it never lights, check the LED direction "
                  "(long leg toward the resistor).", ""]
    t += ["## Final test", "",
          "Hold the buttons for each row and compare both LEDs. On = lit.", "",
          "| Item | Price buttons | Money buttons | Money | Vend (green) | Change (orange) |", "|---|---|---|---|---|---|"]
    names = {1: "SW1", 2: "SW2", 4: "SW4"}
    cases = [("Water", 3, 0), ("Water", 3, 2), ("Water", 3, 3), ("Water", 3, 4), ("Juice", 5, 4), ("Juice", 5, 5),
             ("Juice", 5, 6), ("Biscuit", 6, 5), ("Biscuit", 6, 6), ("Biscuit", 6, 7)]
    look = {(m, p): (v, c) for m, p, v, c in rows}
    pb = lambda v: " + ".join(f"SW{4 + i}" for i in range(3) if v >> i & 1) or "none"
    mb = lambda v: " + ".join(f"SW{1 + i}" for i in range(3) if v >> i & 1) or "none"
    for item, p, m in cases:
        v, c = look[(m, p)]
        t.append(f"| {item} ({p * 5}) | {pb(p)} | {mb(m)} | {m * 5} | {'on' if v else 'off'} | {'on' if c else 'off'} |")
    t += ["", "With no price buttons held, the price is 0, so the green LED is on even without money. "
          "That is expected for this circuit: always select an item first.", "",
          "## Complete wiring list", "", "| Step | # | Connection | From | To |", "|---|---|---|---|---|"]
    for i, s in enumerate(STEPS):
        for it in s["items"]:
            if "_n" not in it:
                continue
            if it["k"] == "button":
                k = SWCOL[it["name"]]
                t.append(f"| {i + 1} | {it['_n']} | {it['name']} push button | e{k}, e{k + 2} | f{k}, f{k + 2} |")
            else:
                t.append(f"| {i + 1} | {it['_n']} | {it['label']} | {hname(it['a'])} | {hname(it['b'])} |")
    t += ["", "Generated by `scripts/breadboard_guide.py`, which also verifies the wiring.", ""]
    return "\n".join(t)


def main():
    rows = check()
    os.makedirs(OUT, exist_ok=True)
    for i in range(len(STEPS)):
        open(os.path.join(OUT, f"step-{i + 1:02d}.svg"), "w").write(render_step(i))
    open(os.path.join(OUT, "README.md"), "w").write(readme(rows))
    print(f"wiring check: 64 switch combinations, both LEDs correct; {len(STEPS)} steps written to {OUT}")


if __name__ == "__main__":
    sys.exit(main())
