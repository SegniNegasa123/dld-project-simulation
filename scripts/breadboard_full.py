#!/usr/bin/env python3
"""Complete vending controller on two breadboards, built from the team's kit
(SN74LS283N, SN74LS32N, CD4013BE, CD4027BE, 74HC08) plus a few added parts.

Features: coin and item buttons are remembered (flip-flops), CANCEL clears, VEND only
after an item is chosen, CHANGE LED, and the change amount on three LEDs (5, 10, 20).

Logic (units of 5): credit m = coin5 + 2 coin10 + 4 coin20 (each coin counts once).
The item latches give NOT price directly:  ~p0 = Q(Biscuit), ~p1 = Q(Juice), ~p2 = Q(Water),
~p3 = ANY = Water OR Juice OR Biscuit, so with no item the price is 15 (never affordable).
  U8 74LS283, carry-in 1:  C4 = VEND (m >= p),  sum = m - p  (the change)
  U9 74LS283, carry-in 0:  C4 = CHANGE (m > p)
Electrical glue: flip-flop (CD4000) outputs drive LS inputs only through LS32 / 74HC08
gates; LS outputs that feed CMOS inputs have 10 kOhm pull-ups; every LED is driven by a
74HC08 output through 1 kOhm.

Run:  python3 scripts/breadboard_full.py && node scripts/render_svgs.js docs/breadboard-complete"""
import math
import os
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import breadboard_guide as G  # noqa: E402

ROOT, OUT = G.ROOT, "breadboard-complete"
P = G.P
RED, BLACK, YEL, BLUE, GREEN, ORANGE, PURPLE, BROWN = (
    G.RED, G.BLACK, G.YEL, G.BLUE, G.GREEN, G.ORANGE, G.PURPLE, G.BROWN)
GREY, PINK, TEAL = "#7a7f87", "#e64d9a", "#0fa3a3"

# ------------------------------------------------------------- the parts ----
CHIPDEF = {
    "CD4013": dict(n=14, vcc=14, gnd=7, fam="cmos",
                   ffs=[dict(S=6, R=4, Q=1, QB=2, tie=(3, 5)), dict(S=8, R=10, Q=13, QB=12, tie=(11, 9))]),
    "CD4027": dict(n=16, vcc=16, gnd=8, fam="cmos",
                   ffs=[dict(S=9, R=12, Q=15, QB=14, tie=(13, 10, 11)), dict(S=7, R=4, Q=1, QB=2, tie=(3, 6, 5))]),
    "74HC08": dict(n=14, vcc=14, gnd=7, fam="hc", gates=[("AND", 1, 2, 3), ("AND", 4, 5, 6), ("AND", 9, 10, 8), ("AND", 12, 13, 11)]),
    "74LS32": dict(n=14, vcc=14, gnd=7, fam="ls", gates=[("OR", 1, 2, 3), ("OR", 4, 5, 6), ("OR", 9, 10, 8), ("OR", 12, 13, 11)]),
    "74LS283": dict(n=16, vcc=16, gnd=8, fam="ls", adder=dict(A=(5, 3, 14, 12), B=(6, 2, 15, 11), S=(4, 1, 13, 10), C0=7, C4=9)),
}
CHIPS = {  # ref: (type, board, column of pin 1)
    "U1": ("CD4013", 1, 27), "U2": ("CD4027", 1, 36), "U3": ("CD4013", 1, 46), "U4": ("74LS32", 1, 55),
    "U5": ("74HC08", 2, 4), "U6": ("74HC08", 2, 13), "U7": ("74HC08", 2, 22),
    "U8": ("74LS283", 2, 31), "U9": ("74LS283", 2, 41),
}
BUTTONS = {  # name: (column k, label)   all on board 1, pitch 3
    "SW1": (3, "WATER"), "SW2": (6, "JUICE"), "SW3": (9, "BISCUIT"),
    "SW4": (12, "COIN 5"), "SW5": (15, "COIN 10"), "SW6": (18, "COIN 20"), "SW7": (21, "CANCEL"),
}
LEDS = {"VEND": 50, "CHANGE": 53, "5": 56, "10": 59, "20": 62}     # board 2 columns
PWR_LED = 25                                                        # board 1 column


def ctype(ref):
    return CHIPDEF[CHIPS[ref][0]]


def pin_strip(ref, pin):
    t, b, c0 = CHIPS[ref]
    n = CHIPDEF[t]["n"]
    return (b, "bot", c0 + pin - 1) if pin <= n // 2 else (b, "top", c0 + n - pin)


# ------------------------------------------------ hole allocation (auto) ----
used = set()
ROWS = {"top": "abcde", "bot": "fghij"}


def mark(b, r, c):
    assert (b, r, c) not in used, f"hole board {b} {r}{c} used twice"
    used.add((b, r, c))


def hole_str(b, r, c):
    return f"{r}{c}" + (f"@{b}" if b > 1 else "")


def take(strip, outer=False):
    b, half, c = strip
    order = {"top": "dcba", "bot": "ghij"}[half]
    if outer:
        order = order[::-1]
    for r in order:
        if (b, r, c) not in used:
            mark(b, r, c)
            return hole_str(b, r, c)
    raise AssertionError(f"strip board {b} {half} column {c} is full")


def take_rail(rail, b, c):
    for dc in (0, 1, -1, 2, -2, 3, -3):
        if 1 <= c + dc <= 63 and (b, rail, c + dc) not in used:
            mark(b, rail, c + dc)
            return (rail, c + dc, b)
    raise AssertionError("rail full")


def P_(ref, pin):
    return ("pin", ref, pin)


def B_(name, side):
    k = BUTTONS[name][0]
    return ("strip", (1, "top", k if side == "in" else k + 2))


def rail(name, b):
    return ("rail", name, b)


def strip_of(e):
    return pin_strip(e[1], e[2]) if e[0] == "pin" else e[1]


def resolve(a, b):
    """endpoints -> two holes; rails take the column of the other end"""
    def one(e, other):
        if e[0] == "rail":
            s = strip_of(other)
            return take_rail(e[1], e[2], s[2])
        rail_end = other[0] == "rail"
        return take(strip_of(e), outer=rail_end)
    if a[0] == "rail":
        hb = one(b, a)
        ha = one(a, b)
    else:
        ha = one(a, b)
        hb = one(b, a)
    return ha, hb


def W(a, b, color, label):
    ha, hb = resolve(a, b)
    return dict(k="wire", a=ha, b=hb, color=color, label=label)


def RES(a, b, value, label):
    ha, hb = resolve(a, b)
    return dict(k="res", a=ha, b=hb, value=value, label=label)


# ------------------------------------------------------------ drawing ------
def res_svg(a, b, value):
    (x1, y1), (x2, y2) = G.hole(a), G.hole(b)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    bands = {"10k": ["#7a4a1f", "#111", "#f07d00"], "330": ["#f07d00", "#f07d00", "#7a4a1f"],
             "1k": ["#7a4a1f", "#111", "#e03127"]}[value]
    s = f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#9aa0a6" stroke-width="2.4"/>'
    s += f'<g transform="translate({mx} {my}) rotate({ang:.1f})"><rect x="-15" y="-6" width="30" height="12" rx="5" fill="#e8d3a6" stroke="#b79b62"/>'
    s += "".join(f'<rect x="{-9 + i * 6}" y="-6" width="3" height="12" fill="{c}"/>' for i, c in enumerate(bands))
    return s + '<rect x="9" y="-6" width="3" height="12" fill="#c9a227"/></g>'


_led = G.led_svg


def led_svg(a, b, color):
    (x1, y1), (x2, y2) = G.hole(a), G.hole(b)
    bd, _, c = G.parse(a)
    name = "POWER" if bd == 1 else next(k for k, v in LEDS.items() if v == c)
    w, ly = len(name) * 8.4 + 8, y1 + 2 * P + 4
    return (_led(a, b, color) + f'<rect x="{x1 - w / 2}" y="{ly - 11}" width="{w}" height="22" rx="4" fill="#151515"/>'
            f'<text x="{x1}" y="{ly + 5}" text-anchor="middle" class="bw" style="font-size:12px;letter-spacing:0">{name}</text>')


def button_svg(name):
    b, k = G.V["SW"][name]
    o = G.boff(b)
    x1, x2, y1, y2 = G.x(k) - 9, G.x(k + 2) + 9, o + G.Y["e"] - 9, o + G.Y["f"] + 9
    s = "".join(f'<rect x="{G.x(c) - 3}" y="{o + G.Y[r] - 5}" width="6" height="10" fill="#b9bcc2"/>'
                for r in "ef" for c in (k, k + 2))
    s += f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" rx="4" fill="#2b2d31"/>'
    s += f'<circle cx="{(x1 + x2) / 2}" cy="{(y1 + y2) / 2}" r="13" fill="#111" stroke="#55585e" stroke-width="2"/>'
    s += f'<rect x="{G.x(k) - 9}" y="{o + G.Y["h"] - 2}" width="{2 * P + 18}" height="42" rx="6" fill="#ffffffee" stroke="#cfcdc4"/>'
    s += f'<text x="{G.x(k + 1)}" y="{o + G.Y["h"] + 15}" text-anchor="middle" class="sw">{name}</text>'
    s += f'<text x="{G.x(k + 1)}" y="{o + G.Y["h"] + 33}" text-anchor="middle" class="sv" style="font-size:10.5px">{BUTTONS[name][1]}</text>'
    return s


G.res_svg, G.led_svg, G.button_svg = res_svg, led_svg, button_svg


# --------------------------------------------------------------- steps -----
def build():
    used.clear()
    V = G.V
    V.clear()
    V.update(NB=2, X0=96, OUT=OUT, CHIPCOL={r: c for r, (_, _, c) in CHIPS.items()},
             SW={n: (1, k) for n, (k, _) in BUTTONS.items()},
             CHIPBOARD={r: b for r, (_, b, _) in CHIPS.items()},
             SUB={1: "buttons and memory", 2: "adders and LEDs"}, H2LEFT=True)
    V["W"] = G.x(G.NCOL) + 70
    G.PARTS = {r: (CHIPDEF[t]["n"], t) for r, (t, _, _) in CHIPS.items()}
    G.SWVAL = {n: lab.title() for n, (_, lab) in BUTTONS.items()}
    # chip legs, button legs and LED legs occupy holes
    for ref in CHIPS:
        for p in range(1, ctype(ref)["n"] + 1):
            b, half, c = pin_strip(ref, p)
            mark(b, "e" if half == "top" else "f", c)
    for n, (k, _) in BUTTONS.items():
        for c in (k, k + 2):
            mark(1, "e", c), mark(1, "f", c)
    for c in LEDS.values():
        mark(2, "e", c), mark(2, "f", c)
    mark(1, "e", PWR_LED), mark(1, "f", PWR_LED)

    S = []

    def step(title, text, items, where, check=None):
        S.append(dict(title=title, text=text, items=items, where=where, check=check))

    def chip_name(ref):
        return f"{ref} ({CHIPS[ref][0]})"

    # 1 rails
    step("Prepare the breadboards and power rails",
         "Put breadboard 2 directly below breadboard 1. Join the top and bottom rails of each board, join the two boards, "
         "then connect the regulated 5 V supply to the bottom rails of breadboard 2. On YOUR board, '+' is the row next to "
         "the red line. Keep the supply off until step 10.",
         [dict(k="supply"),
          dict(k="wire", a=("TP", 1), b=("BP", 1), color=RED, label="Join the two + rails of board 1"),
          dict(k="wire", a=("TM", 2), b=("BM", 2), color=BLACK, label="Join the two − rails of board 1"),
          dict(k="wire", a=("TP", 1, 2), b=("BP", 1, 2), color=RED, label="Join the two + rails of board 2"),
          dict(k="wire", a=("TM", 2, 2), b=("BM", 2, 2), color=BLACK, label="Join the two − rails of board 2"),
          dict(k="wire", a=("BP", 63), b=("TP", 63, 2), color=RED, label="Board 1 bottom + rail to board 2 top + rail"),
          dict(k="wire", a=("BM", 62), b=("TM", 62, 2), color=BLACK, label="Board 1 bottom − rail to board 2 top − rail")],
         (1, 2))
    for b, r, c in [(1, "TP", 1), (1, "BP", 1), (1, "TM", 2), (1, "BM", 2), (2, "TP", 1), (2, "BP", 1), (2, "TM", 2),
                    (2, "BM", 2), (1, "BP", 63), (2, "TP", 63), (1, "BM", 62), (2, "TM", 62), (2, "BP", 3), (2, "BM", 4)]:
        mark(b, r, c)

    # 2 board 1 chips
    caps1 = []
    for ref in ("U1", "U2", "U3", "U4"):
        c = CHIPS[ref][2] - 1
        mark(1, "TP", c), mark(1, "TM", c)
        caps1.append(dict(k="cap", a=("TP", c), b=("TM", c), label=f"104 (0.1 µF) next to {ref}"))
    step("Place the four chips of breadboard 1",
         "U1 CD4013, U2 CD4027, U3 CD4013 (the memory) and U4 74LS32. Notch on the LEFT, pin 1 bottom-left, across the "
         "centre gap. Put a 104 capacitor between the top + and − rails just left of each chip.",
         [dict(k="chip", ref=r) for r in ("U1", "U2", "U3", "U4")] + caps1, (1,))

    # 3 board 1 power + power LED
    items = []
    for ref in ("U1", "U2", "U3", "U4"):
        d = ctype(ref)
        items.append(W(rail("TP", 1), P_(ref, d["vcc"]), RED, f"{chip_name(ref)} pin {d['vcc']} (VCC) to 5 V"))
        items.append(W(P_(ref, d["gnd"]), rail("BM", 1), BLACK, f"{chip_name(ref)} pin {d['gnd']} (GND) to ground"))
    mark(1, "TP", PWR_LED), mark(1, "a", PWR_LED), mark(1, "j", PWR_LED), mark(1, "BM", PWR_LED)
    items += [dict(k="wire", a=("TP", PWR_LED), b=f"a{PWR_LED}", color=RED, label="5 V to the POWER LED"),
              dict(k="led", a=f"e{PWR_LED}", b=f"f{PWR_LED}", color="#22c55e",
                   label=f"POWER LED: long leg e{PWR_LED}, short leg f{PWR_LED}"),
              dict(k="res", a=f"j{PWR_LED}", b=("BM", PWR_LED), value="330", label="POWER LED 330 Ω to ground")]
    step("Power the chips of breadboard 1 and add the POWER LED",
         "Red wires to the + rail, black wires to the − rail. The POWER LED (long leg up) shows the board has 5 V.",
         items, (1,))

    # 4-5 tie-offs
    items = []
    for ref in ("U1", "U3"):
        for ff in ctype(ref)["ffs"]:
            for p in ff["tie"]:
                h = pin_strip(ref, p)[1]
                items.append(W(P_(ref, p), rail("TM" if h == "top" else "BM", 1), BLACK,
                               f"{chip_name(ref)} pin {p} ({'CLK' if p in (3, 11) else 'D'}) to ground"))
    step("Tie the unused flip-flop inputs of U1 and U3 to ground",
         "The CD4013 clock and D inputs are not used (the buttons use SET and RESET). CMOS inputs must never float, so "
         "each goes to the − rail.", items, (1,))
    items = []
    names = {13: "CLK1", 10: "J1", 11: "K1", 3: "CLK2", 6: "J2", 5: "K2"}
    for ff in ctype("U2")["ffs"]:
        for p in ff["tie"]:
            h = pin_strip("U2", p)[1]
            items.append(W(P_("U2", p), rail("TM" if h == "top" else "BM", 1), BLACK, f"{chip_name('U2')} pin {p} ({names[p]}) to ground"))
    items += [W(P_("U4", 10), rail("TM", 1), BLACK, "U4 (74LS32) pin 10 (3B) to ground"),
              W(P_("U4", 13), rail("TM", 1), BLACK, "U4 (74LS32) pin 13 (4B) to ground")]
    step("Tie the unused inputs of U2 and U4 to ground",
         "The CD4027 J, K and clock inputs go to ground. On the 74LS32, gates 3 and 4 are used as plain copies: their "
         "second inputs go to ground.", items, (1,))

    # 6-8 buttons
    def buttons(ns):
        its = []
        for n in ns:
            its += [dict(k="button", name=n),
                    W(rail("TP", 1), B_(n, "in"), RED, f"{n} {BUTTONS[n][1]}: 5 V to the left leg"),
                    RES(B_(n, "out"), rail("TM", 1), "10k", f"{n}: 10 kΩ pull-down, right leg to ground")]
        return its
    step("Add the three item buttons",
         "Each button gets 5 V on its left leg; the right leg is the output with a 10 kΩ resistor to ground "
         "(0 when released, 1 when pressed). These outputs feed CMOS inputs, so 10 kΩ is right here.",
         buttons(("SW1", "SW2", "SW3")), (1,))
    step("Add the three coin buttons", "Wired exactly like the item buttons.", buttons(("SW4", "SW5", "SW6")), (1,))
    its = buttons(("SW7",))
    k = BUTTONS["SW7"][0] + 2
    hc = take((1, "top", k), outer=True)
    hr = take_rail("TP", 1, k)
    its.append(dict(k="cap", a=hr, b=hc, label="103 (0.01 µF) from 5 V to the CANCEL line: clears the memory at power-on"))
    step("Add the CANCEL button and the power-on capacitor",
         "CANCEL is wired like the others. The 103 capacitor from 5 V to its output gives a short CANCEL pulse every time "
         "the power is switched on. A slow supply can make that pulse too short, so also press CANCEL once after switching on.", its, (1,))

    # 9 set wires
    sets = [("SW1", "U2", 7, "SET2, Water"), ("SW2", "U3", 6, "SET1, Juice"), ("SW3", "U3", 8, "SET2, Biscuit"),
            ("SW4", "U1", 6, "SET1, coin 5"), ("SW5", "U1", 8, "SET2, coin 10"), ("SW6", "U2", 9, "SET1, coin 20")]
    step("Wire each button to the SET input of its flip-flop",
         "Pressing a button sets its flip-flop to 1, and it stays 1 after you let go. That is the memory.",
         [W(B_(n, "out"), P_(r, p), BLUE if n in ("SW1", "SW2", "SW3") else YEL,
            f"{n} {BUTTONS[n][1]} to {chip_name(r)} pin {p} ({lab})") for n, r, p, lab in sets], (1,))

    # 10 reset chain
    chain = [B_("SW7", "out"), P_("U1", 4), P_("U1", 10), P_("U2", 4), P_("U2", 12), P_("U3", 4), P_("U3", 10)]
    lab = ["CANCEL", "U1 pin 4 (R1)", "U1 pin 10 (R2)", "U2 pin 4 (R2)", "U2 pin 12 (R1)", "U3 pin 4 (R1)", "U3 pin 10 (R2)"]
    step("Wire CANCEL to all six RESET inputs",
         "One chain of brown wires links CANCEL to every RESET pin. Then switch the power on: the POWER LED lights and "
         "no chip should get warm. Switch off again before going on.",
         [W(chain[i], chain[i + 1], BROWN, f"{lab[i]} to {lab[i + 1]}") for i in range(6)], (1,), check="power")

    # 11 LS32
    step("Wire the 74LS32: ANY item, and copies of coin 5 and coin 10",
         "Gates 1 and 2 make ANY = Water OR Juice OR Biscuit. Gates 3 and 4 copy coin 5 and coin 10: a flip-flop output is "
         "too weak to drive the LS283 adders directly, the 74LS32 is strong enough.",
         [W(P_("U2", 1), P_("U4", 1), BLUE, "U2 pin 1 (Q Water) to U4 pin 1 (1A)"),
          W(P_("U3", 1), P_("U4", 2), BLUE, "U3 pin 1 (Q Juice) to U4 pin 2 (1B)"),
          W(P_("U4", 3), P_("U4", 4), GREEN, "U4 pin 3 (1Y) to U4 pin 4 (2A)"),
          W(P_("U3", 13), P_("U4", 5), BLUE, "U3 pin 13 (Q Biscuit) to U4 pin 5 (2B)"),
          W(P_("U1", 1), P_("U4", 9), YEL, "U1 pin 1 (Q coin 5) to U4 pin 9 (3A)"),
          W(P_("U1", 13), P_("U4", 12), YEL, "U1 pin 13 (Q coin 10) to U4 pin 12 (4A)")], (1,))

    # 12 board 2 chips
    caps2 = []
    for ref in ("U5", "U6", "U7", "U8", "U9"):
        c = CHIPS[ref][2] - 1
        mark(2, "TP", c), mark(2, "TM", c)
        caps2.append(dict(k="cap", a=("TP", c, 2), b=("TM", c, 2), label=f"104 (0.1 µF) next to {ref}"))
    step("Place the five chips of breadboard 2",
         "U5, U6, U7 are 74HC08, U8 and U9 are 74LS283. Notch LEFT. A 104 capacitor between the top rails left of each chip.",
         [dict(k="chip", ref=r) for r in ("U5", "U6", "U7", "U8", "U9")] + caps2, (2,))

    # 13 power board 2
    items = []
    for ref in ("U5", "U6", "U7", "U8", "U9"):
        d = ctype(ref)
        items.append(W(rail("TP", 2), P_(ref, d["vcc"]), RED, f"{chip_name(ref)} pin {d['vcc']} (VCC) to 5 V"))
        items.append(W(P_(ref, d["gnd"]), rail("BM", 2), BLACK, f"{chip_name(ref)} pin {d['gnd']} (GND) to ground"))
    step("Power the chips of breadboard 2", "Same as on board 1.", items, (2,))

    # 14 fixed inputs board 2
    items = [W(P_("U5", p), rail("BP" if pin_strip("U5", p)[1] == "bot" else "TP", 2), RED, f"U5 (74HC08) pin {p} to 5 V")
             for p in (2, 5, 10, 13)]
    items += [W(P_("U6", 2), rail("BP", 2), RED, "U6 (74HC08) pin 2 (1B) to 5 V"),
              W(P_("U7", 2), rail("BP", 2), RED, "U7 (74HC08) pin 2 (1B) to 5 V")]
    step("Make the copy gates of U5, U6 and U7",
         "A 74HC08 gate with one input at 5 V simply copies its other input, with a strong output. U5 copies the "
         "three item signals and coin 20; U6 and U7 gate 1 drive the VEND and CHANGE LEDs.", items, (2,))
    items = [W(P_("U7", p), rail("BM" if pin_strip("U7", p)[1] == "bot" else "TM", 2), BLACK, f"U7 (74HC08) pin {p} (unused) to ground")
             for p in (4, 5, 9, 10, 12, 13)]
    items += [W(P_("U8", 7), rail("BP", 2), RED, "U8 (74LS283) pin 7 (carry in) to 5 V"),
              W(P_("U8", 12), rail("TM", 2), BLACK, "U8 pin 12 (A4) to ground"),
              W(P_("U9", 7), rail("BM", 2), BLACK, "U9 (74LS283) pin 7 (carry in) to ground"),
              W(P_("U9", 12), rail("TM", 2), BLACK, "U9 pin 12 (A4) to ground")]
    step("Tie the fixed inputs of U7, U8 and U9",
         "U7's three spare gates go to ground. The carry-in is the only difference between the adders: U8 (VEND and "
         "change amount) gets 5 V, U9 (CHANGE) gets ground. A4 is 0 on both.", items, (2,))

    # 15 inter-board
    step("Run the signal wires from breadboard 1 to breadboard 2",
         "Seven wires go down to board 2: the three item memories and coin 20 to the U5 copy gates, and the 74LS32 outputs "
         "(ANY, coin 5, coin 10) straight to the U8 adder.",
         [W(P_("U2", 1), P_("U5", 1), BLUE, "U2 pin 1 (Q Water) to U5 pin 1"),
          W(P_("U3", 1), P_("U5", 4), BLUE, "U3 pin 1 (Q Juice) to U5 pin 4"),
          W(P_("U3", 13), P_("U5", 9), BLUE, "U3 pin 13 (Q Biscuit) to U5 pin 9"),
          W(P_("U2", 15), P_("U5", 12), YEL, "U2 pin 15 (Q coin 20) to U5 pin 12"),
          W(P_("U4", 6), P_("U8", 11), GREEN, "U4 pin 6 (ANY) to U8 pin 11 (B4)"),
          W(P_("U4", 8), P_("U8", 5), YEL, "U4 pin 8 (coin 5) to U8 pin 5 (A1)"),
          W(P_("U4", 11), P_("U8", 3), YEL, "U4 pin 11 (coin 10) to U8 pin 3 (A2)")], (1, 2))

    # 16 U5 -> U8
    step("Wire the U5 copy gates to the U8 adder",
         "The item copies become NOT price: Water to B3, Juice to B2, Biscuit to B1. Coin 20 goes to A3.",
         [W(P_("U5", 3), P_("U8", 15), BLUE, "U5 pin 3 (Water) to U8 pin 15 (B3)"),
          W(P_("U5", 6), P_("U8", 2), BLUE, "U5 pin 6 (Juice) to U8 pin 2 (B2)"),
          W(P_("U5", 8), P_("U8", 6), BLUE, "U5 pin 8 (Biscuit) to U8 pin 6 (B1)"),
          W(P_("U5", 11), P_("U8", 14), YEL, "U5 pin 11 (coin 20) to U8 pin 14 (A3)")], (2,))

    # 17 U8 -> U9 jumpers
    step("Copy all seven inputs from U8 to U9",
         "U9 gets exactly the same A and B inputs as U8: one short wire per pin, same pin number.",
         [W(P_("U8", p), P_("U9", p), ORANGE, f"U8 pin {p} ({n}) to U9 pin {p}")
          for p, n in ((5, "A1"), (3, "A2"), (14, "A3"), (6, "B1"), (2, "B2"), (15, "B3"), (11, "B4"))], (2,))

    # 18 pull-ups and outputs to U6/U7
    items = [RES(P_("U8", 9), rail("TP", 2), "10k", "10 kΩ pull-up on U8 pin 9 (VEND)"),
             RES(P_("U8", 4), rail("BP", 2), "10k", "10 kΩ pull-up on U8 pin 4 (change bit 5)"),
             RES(P_("U8", 1), rail("BP", 2), "10k", "10 kΩ pull-up on U8 pin 1 (change bit 10)"),
             RES(P_("U8", 13), rail("TP", 2), "10k", "10 kΩ pull-up on U8 pin 13 (change bit 20)"),
             RES(P_("U9", 9), rail("TP", 2), "10k", "10 kΩ pull-up on U9 pin 9 (CHANGE)")]
    step("Add the five pull-up resistors",
         "An LS output's '1' is too low for a 74HC08 input. A 10 kΩ resistor from each of these outputs to 5 V lifts it.",
         items, (2,))
    step("Wire the adder outputs to the LED gates",
         "VEND (U8 pin 9) goes to U6 gate 1 and also enables the three change-amount gates, so the amount only shows "
         "when the item is paid for. CHANGE (U9 pin 9) goes to U7 gate 1.",
         [W(P_("U8", 9), P_("U6", 1), GREEN, "U8 pin 9 (VEND) to U6 pin 1"),
          W(P_("U6", 1), P_("U6", 5), GREEN, "U6 pin 1 to U6 pin 5"),
          W(P_("U6", 5), P_("U6", 10), GREEN, "U6 pin 5 to U6 pin 10"),
          W(P_("U6", 10), P_("U6", 13), GREEN, "U6 pin 10 to U6 pin 13"),
          W(P_("U8", 4), P_("U6", 4), PURPLE, "U8 pin 4 (change 5) to U6 pin 4"),
          W(P_("U8", 1), P_("U6", 9), PURPLE, "U8 pin 1 (change 10) to U6 pin 9"),
          W(P_("U8", 13), P_("U6", 12), PURPLE, "U8 pin 13 (change 20) to U6 pin 12"),
          W(P_("U9", 9), P_("U7", 1), PINK, "U9 pin 9 (CHANGE) to U7 pin 1")], (2,))

    # 20 LEDs
    items = []
    drv = {"VEND": ("U6", 3), "CHANGE": ("U7", 3), "5": ("U6", 6), "10": ("U6", 8), "20": ("U6", 11)}
    for name, c in LEDS.items():
        ref, p = drv[name]
        items += [W(P_(ref, p), ("strip", (2, "top", c)), GREEN if name in ("VEND", "CHANGE") else PURPLE,
                    f"{ref} pin {p} to the {name} LED"),
                  dict(k="led", a=f"e{c}@2", b=f"f{c}@2", color="#22c55e", label=f"{name} LED: long leg e{c}, short leg f{c}"),
                  RES(("strip", (2, "bot", c)), rail("BM", 2), "1k", f"{name} LED 1 kΩ to ground")]
    step("Add the five output LEDs and test",
         "Each LED: long leg (+) in row e toward the gate wire, short leg in row f, 1 kΩ from row j to the − rail. "
         "Switch on and do the final test.", items, (2,), check="all")

    for s in S:
        n = 0
        for it in s["items"]:
            if it["k"] not in ("chip", "supply"):
                n += 1
                it["_n"] = n
    V["STEPS"] = S
    return S


# -------------------------------------------------------- the simulator ----
IIL = {("74LS283", "AB"): 0.8e-3, ("74LS283", "C"): 0.4e-3, ("74LS32", "in"): 0.4e-3}
SINK = {"cmos": 0.51e-3, "hc": 4e-3, "ls": 8e-3}


def chip_inputs(ref):
    d = ctype(ref)
    t = CHIPS[ref][0]
    out = {}
    if "ffs" in d:
        for ff in d["ffs"]:
            for p in (ff["S"], ff["R"]) + ff["tie"]:
                out[p] = 0.0
    if "gates" in d:
        for g in d["gates"]:
            out[g[1]] = out[g[2]] = IIL.get((t, "in"), 0.0)
    if "adder" in d:
        a = d["adder"]
        for p in a["A"] + a["B"]:
            out[p] = IIL[(t, "AB")]
        out[a["C0"]] = IIL[(t, "C")]
    return out


def chip_outputs(ref):
    d = ctype(ref)
    if "ffs" in d:
        return [p for ff in d["ffs"] for p in (ff["Q"], ff["QB"])]
    if "gates" in d:
        return [g[3] for g in d["gates"]]
    a = d["adder"]
    return list(a["S"]) + [a["C4"]]


class Board:
    def __init__(self, steps):
        self.steps = steps
        self.state = {}          # (ref, ff index) -> Q

    def nets(self, upto, pressed):
        d = G.DSU()
        res, leds, caps = [], [], []
        for s in self.steps[:upto]:
            for it in s["items"]:
                k = it["k"]
                if k == "wire":
                    d.u(G.node(it["a"]), G.node(it["b"]))
                elif k == "button":
                    kk = BUTTONS[it["name"]][0]
                    for c in (kk, kk + 2):
                        d.u(G.node(f"e{c}"), G.node(f"f{c}"))
                    if it["name"] in pressed:
                        d.u(G.node(f"a{kk}"), G.node(f"a{kk + 2}"))
                elif k == "res":
                    res.append((G.node(it["a"]), G.node(it["b"]), float(it["value"].replace("k", "e3"))))
                elif k == "led":
                    leds.append((it, G.node(it["a"]), G.node(it["b"])))
                elif k == "cap":
                    caps.append((G.node(it["a"]), G.node(it["b"])))
        return d, res, leds, caps

    def evaluate(self, upto, pressed, refs):
        d, res, leds, caps = self.nets(upto, pressed)
        vcc, gnd = d.f(G.node(("BP", 3, 2))), d.f(G.node(("BM", 4, 2)))
        assert vcc != gnd, "5 V shorted to ground"
        f = d.f
        loc = lambda ref, p: G.node(G.hole_str_strip(pin_strip(ref, p)))
        pn = {}
        for ref in refs:
            dd = ctype(ref)
            assert f(loc(ref, dd["vcc"])) == vcc and f(loc(ref, dd["gnd"])) == gnd, f"{ref} not powered correctly"
            for p in range(1, dd["n"] + 1):
                pn[(ref, p)] = f(loc(ref, p))
        drivers = {}
        for ref in refs:
            for p in chip_outputs(ref):
                n = pn[(ref, p)]
                assert n not in (vcc, gnd), f"{ref} pin {p} is an output wired to a supply rail"
                assert n not in drivers, f"two outputs on one net: {drivers[n]} and {ref}.{p}"
                drivers[n] = (ref, p)
        loads = {}
        for ref in refs:
            for p, i in chip_inputs(ref).items():
                loads.setdefault(pn[(ref, p)], []).append((ref, p, i))
        pulls = {}
        for a, b, r in res:
            for x_, y_ in ((a, b), (b, a)):
                if f(y_) in (vcc, gnd) and f(x_) not in (vcc, gnd):
                    pulls.setdefault(f(x_), []).append((r, f(y_)))
        val = {}
        out = {}

        def level(n):
            if n == vcc:
                return 1
            if n == gnd:
                return 0
            if n in drivers:
                return out.get(drivers[n])
            pl = pulls.get(n, [])
            if not pl:
                return None
            assert len(pl) == 1, f"net {n} has two pull resistors"
            r, side = pl[0]
            if side == gnd:
                iil = sum(i for _, _, i in loads.get(n, []))
                assert r * iil <= 0.6, f"pull-down {r:.0f} Ω too weak on {loads[n]}"
                return 0
            return 1

        for _ in range(40):
            changed = False
            for ref in refs:
                dd = ctype(ref)
                lv = lambda p: level(pn[(ref, p)])
                if "ffs" in dd:
                    for i, ff in enumerate(dd["ffs"]):
                        s_, r_ = lv(ff["S"]), lv(ff["R"])
                        q = self.state.get((ref, i), 0)
                        if r_ == 1:
                            q = 0
                        elif s_ == 1:
                            q = 1
                        if self.state.get((ref, i)) != q:
                            self.state[(ref, i)] = q
                        for p, v in ((ff["Q"], q), (ff["QB"], 1 - q)):
                            if out.get((ref, p)) != v:
                                out[(ref, p)] = v
                                changed = True
                if "gates" in dd:
                    for t, a, b, y in dd["gates"]:
                        va, vb = lv(a), lv(b)
                        if va is None or vb is None:
                            continue
                        v = (va & vb) if t == "AND" else (va | vb)
                        if out.get((ref, y)) != v:
                            out[(ref, y)] = v
                            changed = True
                if "adder" in dd:
                    a = dd["adder"]
                    xs = [lv(p) for p in a["A"] + a["B"] + (a["C0"],)]
                    if None in xs:
                        continue
                    tot = sum(v << i for i, v in enumerate(xs[:4])) + sum(v << i for i, v in enumerate(xs[4:8])) + xs[8]
                    for i, p in enumerate(a["S"]):
                        if out.get((ref, p)) != (tot >> i & 1):
                            out[(ref, p)] = tot >> i & 1
                            changed = True
                    if out.get((ref, a["C4"])) != (tot >> 4 & 1):
                        out[(ref, a["C4"])] = tot >> 4 & 1
                        changed = True
            if not changed:
                break
        # electrical rules on every loaded net
        for n, ld in loads.items():
            v = level(n)
            assert v is not None, f"floating input: {[(r, p) for r, p, _ in ld]}"
            if n in drivers:
                ref, p = drivers[n]
                fam = ctype(ref)["fam"]
                iil = sum(i for _, _, i in ld)
                if v == 0:
                    assert iil <= SINK[fam], f"{ref} pin {p} ({fam}) cannot pull {[(r, q) for r, q, _ in ld]} low: needs {iil * 1e3:.1f} mA"
                if fam == "ls" and any(ctype(r)["fam"] in ("cmos", "hc") for r, _, _ in ld):
                    assert any(side == vcc for _, side in pulls.get(n, [])), f"{ref} pin {p} (LS) drives CMOS inputs without a pull-up"
        lit = {}
        for it, an, ca in leds:
            rr = [r for a, b, r in res if f(ca) in (f(a), f(b)) and gnd in (f(a), f(b))]
            assert len(rr) == 1, "LED cathode must go to ground through one resistor"
            if f(an) == vcc:
                on = True
            else:
                assert f(an) in drivers and ctype(drivers[f(an)][0])["fam"] == "hc", "LED must be driven by a 74HC08 output"
                assert (5 - 2.1) / rr[0] <= 4e-3, "LED current above the 74HC08 rating"
                on = out[drivers[f(an)]] == 1
            lit[it["label"].split(" LED")[0]] = on
        return lit, caps, vcc, f, pn


def check(steps):
    refs_all = list(CHIPS)
    bd = Board(steps)
    upto = len(steps)
    # power-on capacitor must sit between 5 V and the reset line
    _, caps, vcc, f, pn = bd.evaluate(upto, set(), refs_all)
    rst = pn[("U1", 4)]
    assert any({f(a), f(b)} == {vcc, rst} for a, b in caps), "power-on capacitor missing on the CANCEL line"
    for ref, i, p in [("U1", 0, 4), ("U1", 1, 10), ("U2", 0, 12), ("U2", 1, 4), ("U3", 0, 4), ("U3", 1, 10)]:
        assert pn[(ref, p)] == rst
    btn = {"W": "SW1", "J": "SW2", "B": "SW3", 5: "SW4", 10: "SW5", 20: "SW6"}
    price = {"W": 15, "J": 25, "B": 30}
    cases = 0

    def press(n):
        bd.evaluate(upto, {n}, refs_all)
        return bd.evaluate(upto, set(), refs_all)[0]

    def expect(lit, item, credit):
        p = price.get(item, 10 ** 6)
        vend, chg = credit >= p, credit > p
        amt = credit - p if vend else 0
        want = {"POWER": True, "VEND": vend, "CHANGE": chg, "5": bool(amt // 5 & 1), "10": bool(amt // 5 & 2), "20": bool(amt // 5 & 4)}
        assert lit == want, f"item {item} credit {credit}: got {lit}, expected {want}"

    for item in (None, "W", "J", "B"):
        for coins in product((0, 1), repeat=3):
            cs = [c for c, on in zip((5, 10, 20), coins) if on]
            for item_first in (True, False):
                lit = press("SW7")
                expect(lit, None, 0)
                seq = ([item] if item else []) + cs if item_first else cs + ([item] if item else [])
                credit = 0
                chosen = None
                for s in seq:
                    lit = press(btn[s])
                    if s in price:
                        chosen = s
                    else:
                        credit += s
                    expect(lit, chosen, credit)
                    cases += 1
    lit = press("SW7")
    expect(lit, None, 0)
    return cases


# ---------------------------------------------------------------- README ---
def readme(steps):
    t = ["# Complete vending controller on two breadboards (team kit + a few parts)", "",
         "Coins and the item choice are remembered, CANCEL clears everything, VEND lights only for a chosen and paid item, "
         "CHANGE lights when change is due, and three LEDs show the change amount (5, 10, 20; 15 = 5 + 10). "
         "Every picture comes from one wiring list. That list is checked by a simulator that knows the electrical limits of "
         "each chip family (CD4000, 74HC, 74LS) and runs every item and coin combination in both orders.", "",
         "## Bill of materials", "",
         "| Ref | Part | Qty | From the kit | Buy |", "|---|---|---|---|---|",
         "| U1, U3 | CD4013BE dual D flip-flop | 2 | 1 (HCF4013BE) | 1 |",
         "| U2 | CD4027BE dual JK flip-flop | 1 | 1 | – |",
         "| U4 | SN74LS32N quad OR | 1 | 1 | – |",
         "| U5, U6, U7 | 74HC08 quad AND | 3 | 1 | 2 |",
         "| U8, U9 | SN74LS283N 4-bit adder | 2 | 2 (of 3) | – |",
         "| SW1–SW7 | Push button | 7 | 6 | 1 |",
         "| | 10 kΩ resistor | 12 | 6 | 6 |",
         "| | 1 kΩ resistor | 5 | 0 | 5 |",
         "| | 330 Ω resistor | 1 | 6 | – |",
         "| | Green LED | 6 | 6 | – |",
         "| | 104 capacitor (0.1 µF) | 9 | 0 | 9 |",
         "| | 103 capacitor (0.01 µF) | 1 | 3 | – |",
         "| | 830-point breadboard | 2 | 2 | – |",
         "| | Regulated 5 V supply, about 110 jumper wires | | ✓ | |", "",
         "Not used: CD4069UBE, CD4511BCN and the third SN74LS283N.", "",
         "## How to use it", "",
         "1. Switch on and press **CANCEL** (SW7) once, so every memory starts empty.",
         "2. Press **one** item: SW1 Water 15, SW2 Juice 25, SW3 Biscuit 30.",
         "3. Press coins: SW4 = 5, SW5 = 10, SW6 = 20. Each coin counts once, so the credit is 5 to 35.",
         "4. Read the LEDs: **VEND**, **CHANGE**, and the change amount on **5 / 10 / 20**.",
         "5. Press CANCEL for the next customer. To change the item, press CANCEL first.", "",
         "## How it works", "",
         "- **Memory:** each button sets one flip-flop (SET input). CANCEL drives all RESET inputs. "
         "U1 = coin 5, coin 10; U2 = coin 20, Water; U3 = Juice, Biscuit.",
         "- **Price without gates:** the item memories are used directly as NOT price: Biscuit = bit 0, Juice = bit 1, "
         "Water = bit 2, and ANY (74LS32: Water OR Juice OR Biscuit) = bit 3. With no item the price is 15 × 5, "
         "which no credit can reach, so VEND stays off.",
         "- **U8** adds credit + NOT price + 1: its carry is **VEND** (credit ≥ price) and its sum is the **change** (credit − price).",
         "- **U9** adds the same with carry-in 0: its carry is **CHANGE** (credit > price).",
         "- **U6** shows the change amount only when VEND is on; U6 and U7 drive the LEDs.",
         "- **Mixing chip families safely:** CD4000 flip-flop outputs reach the LS283s only through the 74LS32 or 74HC08 "
         "copy gates; LS outputs that feed 74HC08 inputs have 10 kΩ pull-ups; LEDs hang on 74HC08 outputs through 1 kΩ.", "",
         "## How to read the pictures", "",
         "- The board with the **blue frame and WORK HERE** tag is the one you work on.",
         "- Holes: `board 1 d21` = breadboard 1, row d, column 21. Bright numbered parts are new; faded ones were added earlier.",
         "- Chip notches face LEFT. '+ rail' means the row next to the **red** line of your board.", "",
         "## Before you start", "",
         "- Check every chip's marking before pushing it in; U5–U7 are 74HC08, U8–U9 are 74LS283.",
         "- Bridge any power rail that has a gap in the middle.",
         "- Tactile buttons: the legs across the centre gap are the always-connected pair. If a flip-flop sets itself "
         "without a press, turn that button a quarter turn.",
         "- After step 10, switch on briefly: no chip may get warm. If one does, switch off and check its notch and power wires.", ""]
    for i, s in enumerate(steps):
        t += [f"## Step {i + 1}. {G.full_title(s)}", "", s["text"], "", f"![Step {i + 1}](step-{i + 1:02d}.png)", ""]
    t += ["## Final test", "", "Press CANCEL before each row.", "",
          "| Press | VEND | CHANGE | 5 | 10 | 20 |", "|---|---|---|---|---|---|"]
    rows = [("nothing", 0, 0, 0, 0, 0), ("all three coins, no item", 0, 0, 0, 0, 0),
            ("Water, coin 10", 0, 0, 0, 0, 0), ("Water, coin 5 + coin 10", 1, 0, 0, 0, 0),
            ("Water, coin 20", 1, 1, 1, 0, 0), ("Water, all three coins (35)", 1, 1, 0, 0, 1),
            ("Juice, coin 5 + coin 20", 1, 0, 0, 0, 0), ("Juice, coin 10 + coin 20", 1, 1, 1, 0, 0),
            ("Juice, all three coins", 1, 1, 0, 1, 0), ("Biscuit, coin 5 + coin 20", 0, 0, 0, 0, 0),
            ("Biscuit, coin 10 + coin 20", 1, 0, 0, 0, 0), ("Biscuit, all three coins", 1, 1, 1, 0, 0)]
    on = lambda v: "on" if v else "off"
    t += [f"| {r[0]} | {on(r[1])} | {on(r[2])} | {on(r[3])} | {on(r[4])} | {on(r[5])} |" for r in rows]
    t += ["", "## If something does not work", "",
          "- **A chip gets warm:** switch off at once. Notch direction, then its pin VCC and GND wires.",
          "- **Nothing reacts:** POWER LED on? Then check the CANCEL chain is not stuck high (the CANCEL line should read 0 V).",
          "- **A button does nothing:** measure its flip-flop's Q pin: 0 V after CANCEL, about 5 V after the press.",
          "- **VEND wrong:** measure U8's inputs against the 'How it works' table (an LS input at 0 must read below 0.8 V).",
          "- **LED never lights:** turn it round (long leg toward row e).", "",
          "## Complete wiring list", "", "| Step | # | Connection | From | To |", "|---|---|---|---|---|"]
    for i, s in enumerate(steps):
        for it in s["items"]:
            if "_n" not in it:
                continue
            if it["k"] == "button":
                k = BUTTONS[it["name"]][0]
                t.append(f"| {i + 1} | {it['_n']} | {it['name']} push button ({BUTTONS[it['name']][1]}) | board 1 e{k}, e{k + 2} | board 1 f{k}, f{k + 2} |")
            else:
                t.append(f"| {i + 1} | {it['_n']} | {it['label']} | {G.hname(it['a'])} | {G.hname(it['b'])} |")
    t += ["", "## Chip pinouts used", "",
          "- CD4013: 1 Q1, 2 Q̄1, 3 CLK1, 4 R1, 5 D1, 6 S1, 7 VSS, 8 S2, 9 D2, 10 R2, 11 CLK2, 12 Q̄2, 13 Q2, 14 VDD",
          "- CD4027: 1 Q2, 2 Q̄2, 3 CLK2, 4 R2, 5 K2, 6 J2, 7 S2, 8 VSS, 9 S1, 10 J1, 11 K1, 12 R1, 13 CLK1, 14 Q̄1, 15 Q1, 16 VDD",
          "- 74HC08 / 74LS32: 1 1A, 2 1B, 3 1Y, 4 2A, 5 2B, 6 2Y, 7 GND, 8 3Y, 9 3A, 10 3B, 11 4Y, 12 4A, 13 4B, 14 VCC",
          "- 74LS283: 1 Σ2, 2 B2, 3 A2, 4 Σ1, 5 A1, 6 B1, 7 C0, 8 GND, 9 C4, 10 Σ4, 11 B4, 12 A4, 13 Σ3, 14 A3, 15 B3, 16 VCC", "",
          "Generated by `scripts/breadboard_full.py`, which also verifies the wiring.", ""]
    return "\n".join(t)


G.hole_str_strip = lambda s: hole_str(s[0], "e" if s[1] == "top" else "f", s[2])


def main():
    steps = build()
    n = check(steps)
    out = os.path.join(ROOT, "docs", OUT)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.startswith("step-"):
            os.remove(os.path.join(out, f))
    for i in range(len(steps)):
        open(os.path.join(out, f"step-{i + 1:02d}.svg"), "w").write(G.render_step(i))
    open(os.path.join(out, "README.md"), "w").write(readme(steps))
    wires = sum(1 for s in steps for it in s["items"] if it["k"] == "wire")
    print(f"{OUT}: electrical + logic check passed ({n} button sequences); {len(steps)} steps, {wires} wires")


if __name__ == "__main__":
    main()
