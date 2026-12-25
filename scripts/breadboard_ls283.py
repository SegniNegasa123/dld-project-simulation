#!/usr/bin/env python3
"""Two-breadboard vending controller built from two SN74LS283N adders.

Parts (from the team's kit): 2 x SN74LS283N, 6 push buttons, 3 x 10 kOhm,
5 x 330 Ohm, 2 green LEDs, 2 x 103 capacitors, 2 breadboards, 5 V supply.

Logic
  price buttons SW4..SW6 (5, 10, 20)  -> active HIGH: button to +5 V, 330 Ohm pull-down
  money buttons SW1..SW3 (5, 10, 20)  -> active LOW : button to GND, 10 kOhm pull-up,
                                          so the adder sees NOT money directly (no inverter)
  Both adders add  price + (NOT money) + carry-in, with A4 = 0 and B4 = 1:
      p + (15 - m) + c0 >= 16   <=>   p - m + c0 >= 1
  U1 (c0 = 0): C4 = 1 when price >  money  ->  LED on C4 low = VEND   (money >= price)
  U2 (c0 = 1): C4 = 1 when price >= money  ->  LED on C4 low = CHANGE (money >  price)
  The LEDs sit between +5 V (through 330 Ohm) and C4, because an LS output sinks
  8 mA but sources only 0.4 mA.

Electrical rules checked (SN74LS283 datasheet): input low current 0.8 mA (A, B) and
0.4 mA (C0), V_IL max 0.8 V, input high current 40 uA, V_IH min 2.0 V, I_OL 8 mA.

Run:  python3 scripts/breadboard_ls283.py
      node scripts/render_svgs.js docs/breadboard-ls283"""
import os
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import breadboard_guide as G  # noqa: E402  (drawing code shared with the other guides)

ROOT = G.ROOT
OUT = "breadboard-ls283"
RED, BLACK, YEL, BLUE, GREEN, ORANGE = G.RED, G.BLACK, G.YEL, G.BLUE, G.GREEN, G.ORANGE

V = G.V
V.clear()
V.update(NB=2, X0=96, OUT=OUT, CHIPCOL={"U1": 18, "U2": 34},
         SW={"SW4": (2, 3), "SW5": (2, 9), "SW6": (2, 15), "SW1": (2, 24), "SW2": (2, 30), "SW3": (2, 36)})
V["W"] = G.x(G.NCOL) + 70
G.PARTS = {"U1": (16, "74LS283"), "U2": (16, "74LS283")}
G.SWVAL = {"SW1": "coin 5", "SW2": "coin 10", "SW3": "coin 20",
           "SW4": "price 5", "SW5": "price 10", "SW6": "price 20"}
PRICE = ("SW4", "SW5", "SW6")
MONEY = ("SW1", "SW2", "SW3")
ph, wire, sw_hole, sw_rail, pc = G.pin_hole, G.wire, G.sw_hole, G.sw_rail, G.pcol
VL, CL = 46, 50     # LED columns on board 1
A_PINS, B_PINS = (5, 3, 14), (6, 2, 15)          # A1 A2 A3, B1 B2 B3


def res_svg(a, b, value):                         # add 330 Ohm colour bands
    import math
    (x1, y1), (x2, y2) = G.hole(a), G.hole(b)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    bands = {"10k": ["#7a4a1f", "#111", "#f07d00"], "330": ["#f07d00", "#f07d00", "#7a4a1f"]}[value]
    s = f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#9aa0a6" stroke-width="2.4"/>'
    s += f'<g transform="translate({mx} {my}) rotate({ang:.1f})"><rect x="-15" y="-6" width="30" height="12" rx="5" fill="#e8d3a6" stroke="#b79b62"/>'
    s += "".join(f'<rect x="{-9 + i * 6}" y="-6" width="3" height="12" fill="{c}"/>' for i, c in enumerate(bands))
    s += '<rect x="9" y="-6" width="3" height="12" fill="#c9a227"/></g>'
    return s


G.res_svg = res_svg
_led_svg = G.led_svg


def led_svg(a, b, color):                         # name the LED on the board
    (x1, y1), (x2, y2) = G.hole(a), G.hole(b)
    name = "VEND" if G.parse(a)[2] == VL else "CHANGE"
    w, ly = len(name) * 10 + 12, y1 + 2 * G.P + 4         # under the LED, over rows g to h
    return (_led_svg(a, b, color) + f'<rect x="{x1 - w / 2}" y="{ly - 11}" width="{w}" height="22" rx="4" fill="#151515"/>'
            f'<text x="{x1}" y="{ly + 5}" text-anchor="middle" class="bw">{name}</text>')


G.led_svg = led_svg


# ------------------------------------------------------------------- steps ---
def build_steps():
    S = []

    def step(title, text, items, where, check=None):
        S.append(dict(title=title, text=text, items=items, where=where, check=check))

    step("Prepare the breadboards and power rails",
         "Put breadboard 2 directly below breadboard 1. Join the top and bottom rails of each board, join the two "
         "boards' rails, then connect the 5 V supply to the bottom rails of breadboard 2. Use a regulated 5 V supply "
         "(LS chips need 4.75 to 5.25 V). Keep it switched off until step 9.",
         [dict(k="supply"),
          wire(("TP", 1), ("BP", 1), RED, "Join the two + rails of board 1"),
          wire(("TM", 2), ("BM", 2), BLACK, "Join the two − rails of board 1"),
          wire(("TP", 1, 2), ("BP", 1, 2), RED, "Join the two + rails of board 2"),
          wire(("TM", 2, 2), ("BM", 2, 2), BLACK, "Join the two − rails of board 2"),
          wire(("BP", 62), ("TP", 62, 2), RED, "Board 1 bottom + rail to board 2 top + rail"),
          wire(("BM", 63), ("TM", 63, 2), BLACK, "Board 1 bottom − rail to board 2 top − rail")], (1, 2))

    step("Place the two 74LS283 chips and the capacitors",
         "U1 and U2 are both SN74LS283N adders. Push each across the centre gap with the notch on the LEFT (pin 1 "
         "bottom-left). Put one 103 capacitor between the top + and − rails next to each chip.",
         [dict(k="chip", ref="U1"), dict(k="chip", ref="U2"),
          dict(k="cap", a=("TP", pc("U1", 1) - 2), b=("TM", pc("U1", 1) - 2), label="C1 103 (0.01 µF) next to U1"),
          dict(k="cap", a=("TP", pc("U2", 1) - 2), b=("TM", pc("U2", 1) - 2), label="C2 103 (0.01 µF) next to U2")], (1,))

    step("Power both chips",
         "Pin 16 is +5 V and pin 8 is ground on the 74LS283.",
         [wire(("TP", pc("U1", 16)), ph("U1", 16, "a"), RED, "U1 pin 16 (VCC) to 5 V"),
          wire(("TP", pc("U2", 16)), ph("U2", 16, "a"), RED, "U2 pin 16 (VCC) to 5 V"),
          wire(ph("U1", 8, "j"), ("BM", pc("U1", 8)), BLACK, "U1 pin 8 (GND) to ground"),
          wire(ph("U2", 8, "j"), ("BM", pc("U2", 8)), BLACK, "U2 pin 8 (GND) to ground")], (1,))

    step("Tie the fixed inputs",
         "Bit 4 is fixed: A4 to ground and B4 to 5 V on both chips. The carry-in is what makes the two chips "
         "different: U1 carry-in to ground (VEND chip), U2 carry-in to 5 V (CHANGE chip).",
         [wire(ph("U1", 12, "a"), ("TM", pc("U1", 12)), BLACK, "U1 pin 12 (A4) to ground"),
          wire(("TP", pc("U1", 11)), ph("U1", 11, "b"), RED, "U1 pin 11 (B4) to 5 V"),
          wire(ph("U1", 7, "j"), ("BM", pc("U1", 7)), BLACK, "U1 pin 7 (carry in) to ground"),
          wire(ph("U2", 12, "a"), ("TM", pc("U2", 12)), BLACK, "U2 pin 12 (A4) to ground"),
          wire(("TP", pc("U2", 11)), ph("U2", 11, "b"), RED, "U2 pin 11 (B4) to 5 V"),
          wire(ph("U2", 7, "j"), ("BP", pc("U2", 7)), RED, "U2 pin 7 (carry in) to 5 V")], (1,))

    items = []
    for n in PRICE:
        items += [dict(k="button", name=n),
                  wire(sw_rail(n, "TP", 0), sw_hole(n, "a", 0), RED, f"{n}: 5 V to the left leg"),
                  dict(k="res", a=sw_hole(n, "b", 2), b=sw_rail(n, "TM", 2), value="330",
                       label=f"{n}: 330 Ω pull-down, right leg to ground")]
    step("Add the three price buttons",
         "Price buttons give 1 when pressed: the left leg gets 5 V, the right leg is the output with a 330 Ω "
         "resistor to ground. It must be 330 Ω, not 10 kΩ: a 10 kΩ resistor is too weak to hold an LS input at 0.",
         items, (2,))

    items = []
    for n in MONEY:
        items += [dict(k="button", name=n),
                  wire(sw_rail(n, "TM", 0), sw_hole(n, "a", 0), BLACK, f"{n}: ground to the left leg"),
                  dict(k="res", a=sw_hole(n, "b", 2), b=sw_rail(n, "TP", 2), value="10k",
                       label=f"{n}: 10 kΩ pull-up, right leg to 5 V")]
    step("Add the three coin buttons",
         "Coin buttons are wired the other way round: the left leg goes to GROUND and the right leg has a 10 kΩ "
         "resistor to 5 V. So a coin button gives 0 when pressed. That is on purpose: the adder needs NOT money, "
         "so no inverter chip is needed.",
         items, (2,))

    rows_a = {5: ("g", "i"), 3: ("g", "h"), 14: ("d", "c")}     # switch row, jumper row
    items = []
    for n, pin in zip(PRICE, A_PINS):
        sr, jr = rows_a[pin]
        items.append(wire(sw_hole(n, "c", 2), ph("U1", pin, sr), BLUE, f"{n} ({G.SWVAL[n]}) to U1 pin {pin} (A{A_PINS.index(pin) + 1})"))
    for pin in A_PINS:
        jr = rows_a[pin][1]
        items.append(wire(ph("U1", pin, jr), ph("U2", pin, jr), GREEN, f"U1 pin {pin} to U2 pin {pin} (A{A_PINS.index(pin) + 1})"))
    step("Wire the price buttons to the A inputs of both chips",
         "Each price signal goes to the same pin on BOTH chips: a blue wire from the button up to U1, then a green "
         "wire from U1 across to the same pin of U2.", items, (2, 1))

    rows_b = {6: ("g", "j"), 2: ("h", "g"), 15: ("d", "b")}
    items = []
    for n, pin in zip(MONEY, B_PINS):
        sr, jr = rows_b[pin]
        items.append(wire(sw_hole(n, "c", 2), ph("U1", pin, sr), YEL, f"{n} ({G.SWVAL[n]}) to U1 pin {pin} (B{B_PINS.index(pin) + 1})"))
    for pin in B_PINS:
        jr = rows_b[pin][1]
        items.append(wire(ph("U1", pin, jr), ph("U2", pin, jr), ORANGE, f"U1 pin {pin} to U2 pin {pin} (B{B_PINS.index(pin) + 1})"))
    step("Wire the coin buttons to the B inputs of both chips",
         "Same idea for the coins: a yellow wire from each coin button up to U1, then an orange wire from U1 across "
         "to the same pin of U2.", items, (2, 1))

    step("Add the VEND LED and test it",
         "The LED goes from 5 V (through 330 Ω) to U1 pin 9, so it lights when pin 9 is LOW. It sits across the "
         f"centre gap: long leg (+) in f{VL} on the resistor side, short leg in e{VL} on the chip side. Switch the power on and test.",
         [dict(k="res", a=("BP", VL), b=f"j{VL}", value="330", label=f"R VEND 330 Ω, bottom + rail to j{VL}"),
          dict(k="led", a=f"f{VL}", b=f"e{VL}", color="#22c55e", label=f"VEND LED: long leg f{VL}, short leg e{VL}"),
          wire(ph("U1", 9, "d"), f"d{VL}", GREEN, "U1 pin 9 (carry out) to the VEND LED")], (1,), check="vend")

    step("Add the CHANGE LED and do the final test",
         "Same as the VEND LED, but driven by U2 pin 9. It lights when money is more than the price.",
         [dict(k="res", a=("BP", CL), b=f"j{CL}", value="330", label=f"R CHANGE 330 Ω, bottom + rail to j{CL}"),
          dict(k="led", a=f"f{CL}", b=f"e{CL}", color="#22c55e", label=f"CHANGE LED: long leg f{CL}, short leg e{CL}"),
          wire(ph("U2", 9, "d"), f"d{CL}", GREEN, "U2 pin 9 (carry out) to the CHANGE LED")], (1,), check="all")

    for s in S:
        n = 0
        for it in s["items"]:
            if it["k"] not in ("chip", "supply"):
                n += 1
                it["_n"] = n
    V["STEPS"] = S
    return S


# ------------------------------------------------------- electrical check ----
ADDER = G.ADDER
IIL = {"A": 0.8e-3, "B": 0.8e-3, "C": 0.4e-3}    # LS283 input low current (A)
IIH = {"A": 40e-6, "B": 40e-6, "C": 20e-6}


def in_kind(pin):
    return "A" if pin in ADDER["A"] else "B" if pin in ADDER["B"] else "C"


def simulate(upto, pressed):
    d = G.DSU()
    pulls, leds = [], []
    for s in V["STEPS"][:upto]:
        for it in s["items"]:
            k = it["k"]
            if k == "wire":
                d.u(G.node(it["a"]), G.node(it["b"]))
            elif k == "button":
                n = it["name"]
                for dc in (0, 2):        # legs across the gap are always connected
                    d.u(G.node(sw_hole(n, "e", dc)), G.node(sw_hole(n, "f", dc)))
                if n in pressed:
                    d.u(G.node(sw_hole(n, "a", 0)), G.node(sw_hole(n, "a", 2)))
            elif k == "res":
                pulls.append((G.node(it["a"]), G.node(it["b"]), float(it["value"].replace("k", "e3"))))
            elif k == "led":
                leds.append((G.node(it["a"]), G.node(it["b"])))
    vcc, gnd = d.f(G.node(("BP", 3, 2))), d.f(G.node(("BM", 4, 2)))      # where the supply plugs in
    assert vcc != gnd, "5 V shorted to ground"
    rail = lambda n: 5.0 if d.f(n) == vcc else 0.0 if d.f(n) == gnd else None
    for ref in G.PARTS:
        assert d.f(G.chip_node(ref, 16)) == vcc and d.f(G.chip_node(ref, 8)) == gnd, f"{ref} not powered"
    # loads on every net: LS inputs
    inputs = {}
    for ref in G.PARTS:
        for p in ADDER["A"] + ADDER["B"] + (ADDER["CIN"],):
            inputs.setdefault(d.f(G.chip_node(ref, p)), []).append((ref, p))
    outputs = {}
    for ref in G.PARTS:
        for p in ADDER["S"] + (ADDER["COUT"],):
            r = d.f(G.chip_node(ref, p))
            assert r not in outputs, f"two outputs on one net: {outputs[r]} and {ref}.{p}"
            assert r not in (vcc, gnd), f"{ref} pin {p} (output) wired to a supply rail"
            outputs[r] = f"{ref}.{p}"
    # logic level of every input net
    level = {}
    for net, loads in inputs.items():
        v = 5.0 if net == vcc else 0.0 if net == gnd else None
        if v is None:
            rs = [(r, d.f(a) if d.f(b) == net else d.f(b)) for a, b, r in pulls if net in (d.f(a), d.f(b))]
            rs = [(r, o) for r, o in rs if o in (vcc, gnd)]
            assert rs, f"input net of {loads} is floating"
            assert len(rs) == 1, f"input net of {loads} has two pull resistors"
            r, other = rs[0]
            if other == vcc:
                v = 5.0 - r * sum(IIH[in_kind(p)] for _, p in loads)
                assert v >= 2.0 + 0.4, f"pull-up {r} too weak for {loads}: {v:.2f} V"
            else:
                v = r * sum(IIL[in_kind(p)] for _, p in loads)
                assert v <= 0.8 - 0.2, f"pull-down {r:.0f} Ω too weak for {loads}: input sits at {v:.2f} V (needs < 0.8 V)"
        level[net] = 1 if v >= 2.0 else 0
    val = {}
    for ref in G.PARTS:
        a = [level[d.f(G.chip_node(ref, p))] for p in ADDER["A"]]
        b = [level[d.f(G.chip_node(ref, p))] for p in ADDER["B"]]
        ci = level[d.f(G.chip_node(ref, ADDER["CIN"]))]
        tot = sum(v << i for i, v in enumerate(a)) + sum(v << i for i, v in enumerate(b)) + ci
        for i, p in enumerate(ADDER["S"]):
            val[d.f(G.chip_node(ref, p))] = tot >> i & 1
        val[d.f(G.chip_node(ref, ADDER["COUT"]))] = tot >> 4 & 1
    # LEDs: anode must reach 5 V through one 330 Ohm resistor, cathode on a chip output
    lit = []
    for an, ca in leds:
        rr = [r for a, b, r in pulls if d.f(an) in (d.f(a), d.f(b)) and vcc in (d.f(a), d.f(b))]
        assert rr == [330.0], "LED anode must go to 5 V through 330 Ω"
        out = d.f(ca)
        assert out in outputs, "LED cathode not on a chip output"
        i_led = (5.0 - 2.1 - 0.35) / 330
        assert i_led <= 8e-3, "LED current above the LS output rating"
        lit.append(int(val[out] == 0))
    return lit


def check():
    rows = []
    for bits in product((0, 1), repeat=6):
        money = 5 * (bits[0] + 2 * bits[1] + 4 * bits[2])
        price = 5 * (bits[3] + 2 * bits[4] + 4 * bits[5])
        pressed = {n for n, b in zip(MONEY + PRICE, bits) if b}
        assert simulate(9, pressed) == [int(money >= price)], (money, price)
        got = simulate(10, pressed)
        want = [int(money >= price), int(money > price)]
        assert got == want, f"money {money} price {price}: LEDs {got}, expected {want}"
        rows.append((money, price, *got))
    return rows


# ------------------------------------------------------------------ README ---
def readme(rows):
    S = V["STEPS"]
    t = ["# Breadboard build: vending controller with two 74LS283 chips (two breadboards)", "",
         "A simple, working vending controller built only from parts in the team's kit. "
         "It has **two LEDs: VEND** (money ≥ price) **and CHANGE** (money > price). "
         "Every picture is drawn from one wiring list, and that list is checked by simulating the finished "
         "boards for all 64 button combinations, including the electrical limits of LS-TTL chips.", "",
         "## Why the earlier wiring did not work", "",
         "The earlier guides were drawn for **74HC** chips. Your adders are **SN74LS283N** (LS-TTL), and LS chips "
         "behave differently:", "",
         "- An LS input pushes out up to 0.8 mA when it is at 0. Through a 10 kΩ pull-down that would need 8 V, "
         "so the input simply reads **1**: the buttons looked permanently pressed.",
         "- A CD4069UBE output cannot reliably pull an LS input down to 0.",
         "- An LS output can sink 8 mA but source only 0.4 mA, so an LED from the output to ground stays dim or dark.", "",
         "This design avoids all three: no CMOS chips are mixed in, the pull-downs are 330 Ω, and the LEDs are "
         "driven from 5 V into the chip output.", "",
         "## Parts", "",
         "| Part | Qty | Used for |", "|---|---|---|",
         "| SN74LS283N 4-bit adder | 2 | U1 = VEND chip, U2 = CHANGE chip |",
         "| Push button | 6 | 3 price buttons, 3 coin buttons |",
         "| 330 Ω resistor | 5 | 3 price pull-downs, 2 LED resistors |",
         "| 10 kΩ resistor | 3 | 3 coin pull-ups |",
         "| Green LED | 2 | VEND, CHANGE |",
         "| 103 capacitor (0.01 µF) | 2 | one across each chip's supply |",
         "| Breadboard | 2 | board 1 = chips and LEDs, board 2 = buttons |",
         "| Regulated 5 V supply, jumper wires | | |", "",
         "Not needed: the third SN74LS283N, SN74HC08N, CD4027BE, CD4069UBE, CD4511BCN, HCF4013BE and SN74LS32N.", "",
         "## How it works", "",
         "- **Price** buttons SW4, SW5, SW6 are worth 5, 10 and 20. Pressed = 1. Items: Water 15 (SW4 + SW5), "
         "Juice 25 (SW4 + SW6), Biscuit 30 (SW5 + SW6).",
         "- **Coin** buttons SW1, SW2, SW3 are worth 5, 10 and 20. They are wired to give **0 when pressed**, so the "
         "chips receive NOT money without an inverter.",
         "- Each chip adds price + (NOT money) + carry-in. Its carry output (pin 9) is 1 when "
         "price − money + carry-in ≥ 1.",
         "- **U1** has carry-in 0: pin 9 = 1 when price > money. The VEND LED lights when pin 9 is 0, i.e. "
         "**money ≥ price**.",
         "- **U2** has carry-in 1: pin 9 = 1 when price ≥ money. The CHANGE LED lights when pin 9 is 0, i.e. "
         "**money > price**.", "",
         "## How to read the pictures", "",
         "- The board with the **blue frame and WORK HERE** tag is the one you work on in that step.",
         "- Holes are named like `board 1 d21`: breadboard 1, row d, column 21. Columns 1 to 63, rows a to j.",
         "- The five holes a to e of one column are connected; so are f to j. The centre gap separates them.",
         "- Bright, numbered parts are new in this step; faded parts were added earlier. A wire's number is printed at both ends.",
         "- Chip notches face LEFT: pin 1 bottom-left, pins 1 to 8 left to right along the bottom, 9 to 16 right to left along the top.", "",
         "## Before you start", "",
         "- If a board's power rails have a gap in the middle of the red/blue lines, bridge each rail across the gap.",
         "- Tactile buttons have two legs that are always connected. They must be the two legs **across the centre gap**. "
         "If an LED acts as if a button is always pressed, turn that button a quarter turn.",
         "- Buttons only act while held. Hold the item's price buttons with one hand and the coin buttons with the other.", ""]
    for i, s in enumerate(S):
        t += [f"## Step {i + 1}. {G.full_title(s)}", "", s["text"], "", f"![Step {i + 1}](step-{i + 1:02d}.png)", ""]
        if s["check"] == "vend":
            t += ["**Test now.** Hold SW4 + SW5 (Water, 15): VEND off. Also hold SW1 + SW2 (coins 5 + 10 = 15): VEND on. "
                  "If it never lights, turn the LED round (long leg toward the resistor).", ""]
    t += ["## Final test", "", "| Item | Price buttons | Coin buttons | Money | VEND | CHANGE |", "|---|---|---|---|---|---|"]
    look = {(m, p): (v, c) for m, p, v, c in rows}
    pb = lambda v: " + ".join(f"SW{4 + i}" for i in range(3) if (v // 5) >> i & 1) or "none"
    mb = lambda v: " + ".join(f"SW{1 + i}" for i in range(3) if (v // 5) >> i & 1) or "none"
    for item, p, m in [("Water", 15, 0), ("Water", 15, 10), ("Water", 15, 15), ("Water", 15, 20), ("Juice", 25, 20),
                       ("Juice", 25, 25), ("Juice", 25, 30), ("Biscuit", 30, 25), ("Biscuit", 30, 30), ("Biscuit", 30, 35)]:
        v, c = look[(m, p)]
        t.append(f"| {item} ({p}) | {pb(p)} | {mb(m)} | {m} | {'on' if v else 'off'} | {'on' if c else 'off'} |")
    t += ["", "With no price button held the price is 0, so VEND is on even without coins. Always hold the item's "
          "buttons first.", "",
          "## If something does not work", "",
          "- **Nothing lights:** check the 5 V supply, the rail joins of step 1, and pins 16 and 8 of both chips.",
          "- **An LED is always on or always off:** check that LED's direction, then the carry-in wire of its chip "
          "(U1 pin 7 to ground, U2 pin 7 to 5 V).",
          "- **A button does nothing:** turn the button a quarter turn, then check its resistor value (330 Ω for "
          "price, 10 kΩ for coins).",
          "- **Measure with a multimeter:** a price line reads below 0.8 V released and about 5 V pressed; "
          "a coin line reads about 4 V or more released and 0 V pressed.", "",
          "## Complete wiring list", "", "| Step | # | Connection | From | To |", "|---|---|---|---|---|"]
    for i, s in enumerate(S):
        for it in s["items"]:
            if "_n" not in it:
                continue
            if it["k"] == "button":
                b, k = V["SW"][it["name"]]
                t.append(f"| {i + 1} | {it['_n']} | {it['name']} push button ({G.SWVAL[it['name']]}) | board {b} e{k}, e{k + 2} | board {b} f{k}, f{k + 2} |")
            else:
                t.append(f"| {i + 1} | {it['_n']} | {it['label']} | {G.hname(it['a'])} | {G.hname(it['b'])} |")
    t += ["", "Generated by `scripts/breadboard_ls283.py`, which also verifies the wiring.",
          "Datasheet values used: SN74LS283 input low current 0.8 mA (A, B) and 0.4 mA (C0), V_IL 0.8 V, I_OL 8 mA.", ""]
    return "\n".join(t)


def main():
    build_steps()
    rows = check()
    out = os.path.join(ROOT, "docs", OUT)
    os.makedirs(out, exist_ok=True)
    for i in range(len(V["STEPS"])):
        open(os.path.join(out, f"step-{i + 1:02d}.svg"), "w").write(G.render_step(i))
    open(os.path.join(out, "README.md"), "w").write(readme(rows))
    print(f"{OUT}: electrical + logic check passed (64 combinations, VEND and CHANGE); {len(V['STEPS'])} steps")


if __name__ == "__main__":
    main()
