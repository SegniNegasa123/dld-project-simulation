#!/usr/bin/env python3
"""Generate the Logisim Evolution (3.9) chip-level circuit logisim/vending.circ
from design/netlist.py.

* 16 chips come from Logisim's own TTL library (7400, 74175, 74283, ...); their
  pin positions were read from the Logisim API and match the datasheet pinout.
* 74HC173 and 74HC4511 are not in that library. They are subcircuits drawn as
  16-pin DIP packages with the real pin numbers, built from Logisim primitives
  (Register + NOR for the 173, a decode ROM for the 4511).
* Every chip pin is tied to a tunnel named after its net, so the schematic
  reads like the wiring table and needs no hand routing.

Circuits in the file:
  vending    - interactive board: clock, DIP switches, push buttons, 6 LEDs,
               2 seven-segment displays. Open it and press Simulate.
  testbench  - the same 20 chips driven by a ROM that replays the Verilog
               simulation's input trace; output pins are compared cycle by cycle
               (scripts/logisim_check.py, headless with -tty).
  HC173, HC4511 - the two macro chips (Logisim circuit names must not start
               with a digit; the package text reads 74HC173 / 74HC4511).
"""
import os
import sys
from xml.sax.saxutils import quoteattr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "design"))
import netlist as N  # noqa: E402

LIB = dict(Wiring=0, Gates=1, Plexers=2, Arithmetic=3, Memory=4, IO=5, TTL=6, Base=7)
LIBDESC = ["#Wiring", "#Gates", "#Plexers", "#Arithmetic", "#Memory", "#I/O", "#TTL", "#Base"]
FONT = "SansSerif bold 12"
IN_ORDER = ["RESET_N", "BTN_INS", "BTN_BUY", "BTN_CAN", "K5", "K10", "K20", "SEL1", "SEL0"]
SEG = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7C, 0x07, 0x7F, 0x67]  # 4511 font, bit0 = a
TB_BITS = 15                       # testbench ROM address width -> up to 32767 cycles


class Circ:
    def __init__(self, name):
        self.name, self.out, self.extra = name, [], ""

    def comp(self, lib, name, loc, **a):
        attrs = "".join(f'<a name="{k}" val={quoteattr(str(v))}/>' for k, v in a.items())
        libattr = f' lib="{LIB[lib]}"' if lib else ""
        self.out.append(f'  <comp{libattr} loc="({loc[0]},{loc[1]})" name="{name}">{attrs}</comp>')

    def wire(self, a, b):
        if a != b:
            self.out.append(f'  <wire from="({a[0]},{a[1]})" to="({b[0]},{b[1]})"/>')

    def path(self, *pts):
        for a, b in zip(pts, pts[1:]):
            self.wire(a, b)

    def tun(self, loc, label, facing, width=1):
        a = dict(facing=facing, label=label, labelfont=FONT)
        if width > 1:
            a["width"] = width
        self.comp("Wiring", "Tunnel", loc, **a)

    def text(self, loc, t, size=13, bold=False):
        self.comp("Base", "Text", loc, text=t, font=f"SansSerif {'bold' if bold else 'plain'} {size}")

    def pin(self, loc, label, facing, output=False, width=1):
        a = dict(facing=facing, label=label, labelfont=FONT)
        if output:
            a["output"] = "true"
        if width > 1:
            a["width"] = width
        self.comp("Wiring", "Pin", loc, **a)

    def splitter(self, loc, nets, bus_label=None, bus_facing="east"):
        """Splitter (facing east, 20 px spacing): bus end at loc, bit i at the
        right; every bit gets a net tunnel, the bus end optionally a tunnel."""
        f = len(nets)
        self.comp("Wiring", "Splitter", loc, fanout=f, incoming=f, spacing=2)
        for i, n in enumerate(nets):
            if n:
                self.tun((loc[0] + 20, loc[1] - 10 - 20 * (f - 1 - i)), n, "west")
        if bus_label:
            self.tun(loc, bus_label, bus_facing, f)

    def xml(self):
        return (f'  <circuit name="{self.name}">\n  <a name="circuit" val="{self.name}"/>\n'
                + "\n".join(self.out) + "\n" + self.extra + "  </circuit>\n")


def dip_pin(n, k):
    """Port offset of DIP pin k (n pins) for a chip placed facing south:
    pin 1 top-left, pins run down the left side and back up the right side."""
    return (-30, 10 + 20 * (k - 1)) if k <= n // 2 else (30, 10 + 20 * (n - k))


# ---------------------------------------------------------------------------
# Macro chips as subcircuits with a DIP-shaped custom appearance
# ---------------------------------------------------------------------------
def macro(name, inputs, outputs, build):
    t = N.CHIP_TYPES["hc173" if name == "HC173" else "hc4511"]
    pm, n = t["pinmap"], t["pins"]
    c = Circ(name)
    locs = {}
    for i, p in enumerate(inputs):
        loc = (60, 60 + 30 * i)
        c.pin(loc, p, "east")
        c.tun(loc, p, "west")
        locs[p] = loc
    for i, p in enumerate(outputs):
        loc = (820, 60 + 30 * i)
        c.pin(loc, p, "west", output=True)
        c.tun(loc, p, "east")
        locs[p] = loc
    build(c)
    # appearance: anchor at (100,100) = instance location; body like a TTL chip
    ap = ['    <rect fill="#202020" height="%d" stroke="#000000" stroke-width="2" width="60" x="70" y="100"/>' % (n // 2 * 20),
          '    <text dominant-baseline="central" fill="#ffffff" font-family="SansSerif" font-size="12" '
          f'text-anchor="middle" x="100" y="{100 + n * 5}">74{name}</text>']
    for p, k in pm.items():
        if p in ("VCC", "GND"):
            continue
        dx, dy = dip_pin(n, k)
        d = "out" if p in outputs else "in"
        ap.append(f'    <circ-port dir="{d}" height="8" pin="{locs[p][0]},{locs[p][1]}" width="8" x="{96 + dx}" y="{96 + dy}"/>')
    ap.append('    <circ-anchor facing="east" height="6" width="6" x="97" y="97"/>')
    c.extra = "  <appear>\n" + "\n".join(ap) + "\n  </appear>\n"
    c.out.insert(0, '  <a name="appearance" val="custom"/>')
    return c


def build_173(c):
    c.text((380, 30), "74HC173: 4-bit register, load when /E1 = /E2 = 0, async clear MR (outputs always enabled: OE1 = OE2 = GND on the board)")
    c.comp("Gates", "NOR Gate", (400, 120), size=30, inputs=2)
    c.tun((360, 110), "nE1", "east")
    c.tun((360, 130), "nE2", "east")
    c.tun((400, 120), "EN", "west")
    c.splitter((300, 330), ["D0", "D1", "D2", "D3"], "DBUS")
    c.comp("Memory", "Register", (480, 280), width=4)
    c.tun((480, 310), "DBUS", "east", 4)
    c.tun((480, 330), "EN", "east")
    c.tun((480, 350), "CP", "east")
    c.tun((510, 370), "MR", "north")
    c.tun((540, 310), "QBUS", "west", 4)
    c.splitter((680, 330), ["Q0", "Q1", "Q2", "Q3"], "QBUS")


def build_4511(c):
    c.text((380, 30), "74HC4511: BCD to 7-segment decoder; ROM address = /LT /BL D C B A (LE = GND on the board: latch transparent)")
    c.splitter((300, 330), ["A", "B", "C", "D", "nBL", "nLT"], "ADDR")
    words = []
    for a in range(64):
        bcd, nbl, nlt = a & 15, a >> 4 & 1, a >> 5 & 1
        words.append(0x7F if not nlt else 0 if not nbl else SEG[bcd] if bcd < 10 else 0)
    c.comp("Memory", "ROM", (420, 220), addrWidth=6, dataWidth=7,
           contents="addr/data: 6 7\n" + " ".join(f"{w:x}" for w in words) + "\n")
    c.tun((420, 230), "ADDR", "east", 6)
    c.tun((660, 280), "SEG", "west", 7)
    c.splitter((700, 400), list("abcdefg"), "SEG")


# ---------------------------------------------------------------------------
# The 20-chip board, shared by both top-level circuits
# ---------------------------------------------------------------------------
SHORT = dict(U1="button sync, reset sync 1", U2="edge detect, reset sync 2", U20="selection register",
             U3="FSM state: V, D", U4="FSM minterm, product decoder", U5="credit adder", U6="change subtractor",
             U7="payment comparator", U8="register input mux", U9="credit register", U10="Water stock",
             U11="Juice stock", U12="Biscuit stock", U13="inverters", U14="price ROM, D_NEXT", U15="GO, CLR, CHANGE",
             U16="READY, ACCEPT", U17="NEMPTY, /LD, IDLE_OK", U18="tens digit", U19="ones digit")
ROWS = [["U1", "U2", "U20", "U3", "U4"], ["U5", "U6", "U7", "U8", "U9"],
        ["U10", "U11", "U12", "U13", "U14"], ["U15", "U16", "U17", "U18", "U19"]]


def board(c, ox, oy):
    c.text((ox + 850, oy - 70), "Automated Vending Machine Controller: 20 x 74HC, generated from design/netlist.py", 18, True)
    for r, row in enumerate(ROWS):
        for col, ref in enumerate(row):
            typ, _blk, _fn, conns = N.CHIPS[ref]
            t = N.CHIP_TYPES[typ]
            X, Y = ox + 170 + 340 * col, oy + 260 * r
            c.text((X, Y - 48), f"{ref}  {t['part']}", 14, True)
            c.text((X, Y - 32), SHORT[ref], 12)
            part = t["part"].replace("HC", "")
            if typ in ("hc173", "hc4511"):
                c.comp(None, t["part"].replace("74", "", 1), (X, Y), label=ref)
            else:
                c.comp("TTL", part, (X, Y), facing="south", label=ref)
            for p, k in t["pinmap"].items():
                if p in ("VCC", "GND") or p not in conns:
                    continue
                dx, dy = dip_pin(t["pins"], k)
                loc = (X + dx, Y + dy)
                stub = (loc[0] - 10, loc[1]) if dx < 0 else (loc[0] + 10, loc[1])
                c.wire(loc, stub)
                c.tun(stub, conns[p], "east" if dx < 0 else "west")
    # power rails
    c.comp("Wiring", "Power", (ox - 60, oy - 40))
    c.tun((ox - 60, oy - 40), "VCC", "west")
    c.comp("Wiring", "Ground", (ox - 60, oy))
    c.tun((ox - 60, oy), "GND", "west")


def seg_display(c, dx, dy, prefix, right):
    """7-segment display with each segment routed to a net tunnel."""
    c.comp("IO", "7-Segment Display", (dx, dy), decimalPoint="false")
    top = [("g", 0), ("f", 10), ("a", 20), ("b", 30)]
    bot = [("e", 0), ("d", 10), ("c", 20)]
    for group, y0, sgn in ((top, dy, -1), (bot, dy + 60, 1)):
        order = sorted(group, key=lambda s: -s[1] if right else s[1])
        for lvl, (s, x) in enumerate(order, 1):
            px, yl = dx + x, y0 + sgn * 20 * lvl
            tx = dx + 60 if right else dx - 30
            c.path((px, y0), (px, yl), (tx, yl))
            c.tun((tx, yl), f"{prefix}_{s}", "west" if right else "east")


LEDNAME = dict(READY="READY", LT="INSUFFICIENT", EMPTY="OUT_OF_STOCK", V="DISPENSE", CHANGE="CHANGE_DUE", D="COMPLETE")


def vending():
    c = Circ("vending")
    c.text((150, 20), "Board I/O", 16, True)
    c.comp("Wiring", "Clock", (120, 60), label="CLK", highDuration=1, lowDuration=1)
    c.text((230, 64), "26.7 Hz on the board", 12)
    c.tun((120, 60), "CLK", "west")
    c.text((150, 105), "SW1: coin value and product (poke to toggle)", 12)
    for i, (n, lab) in enumerate([("K5", "COIN5"), ("K10", "COIN10"), ("K20", "COIN20"), ("SEL1", "SEL1"), ("SEL0", "SEL0")]):
        loc = (120, 140 + 40 * i)
        c.pin(loc, lab, "east")
        c.tun(loc, n, "west")
    c.text((150, 345), "SB1 to SB4: push buttons", 12)
    for i, (n, lab) in enumerate([("BTN_INS", "INSERT"), ("BTN_BUY", "BUY"), ("BTN_CAN", "CANCEL")]):
        loc = (120, 380 + 40 * i)
        c.comp("IO", "Button", loc, label=lab)
        c.tun(loc, n, "west")
    c.comp("IO", "Button", (120, 500), label="RESET")
    c.wire((120, 500), (150, 500))
    c.comp("Gates", "NOT Gate", (180, 500))
    c.tun((180, 500), "RESET_N", "west")
    c.text((150, 565), "LEDs D1 to D6", 12)
    colours = dict(green="#20c060", red="#f02020", amber="#ffa000", blue="#2070ff", yellow="#ffe000")
    for i, (_ref, net, col, lab) in enumerate(N.LEDS):
        loc = (160, 600 + 30 * i)
        c.comp("IO", "LED", loc, color=colours[col], label=LEDNAME[net])
        c.tun(loc, net, "east")
    c.text((150, 790), "Credit / change display (U18, U19)", 12)
    seg_display(c, 110, 900, "T", False)
    seg_display(c, 180, 900, "O", True)
    board(c, 420, 120)
    return c


def testbench(n_cycles):
    """Replays the first n_cycles of the Verilog trace through the board."""
    c = Circ("testbench")
    lines = open(os.path.join(ROOT, "sim", "trace.txt")).read().split("\n")[:n_cycles]
    words = []
    for ln in lines:
        b = ln.split()[0]
        words.append(sum((b[i] == "1") << i for i in range(9)))
    words.append(words[-1] | 1 << 9)                         # last word: halt
    c.text((240, 20), f"Stimulus: {len(lines)} cycles of the Verilog trace (sim/trace.txt)", 14, True)
    c.comp("Wiring", "Clock", (60, 60), highDuration=1, lowDuration=1)
    c.tun((60, 60), "CLK", "west")
    c.comp("Memory", "Counter", (100, 120), width=TB_BITS, max=hex((1 << TB_BITS) - 1))
    c.path((100, 140), (80, 140), (80, 150), (100, 150))     # CLR, LD = 0
    c.tun((80, 140), "GND", "east")
    c.path((100, 170), (80, 170), (80, 190), (100, 190))     # UD, EN = 1
    c.tun((80, 170), "VCC", "east")
    c.path((100, 200), (60, 200))
    c.tun((60, 200), "CLK", "east")
    c.tun((300, 230), "CNT", "west", TB_BITS)
    rows = []
    for i in range(0, len(words), 16):
        rows.append(" ".join(f"{w:x}" for w in words[i:i + 16]))
    c.comp("Memory", "ROM", (100, 560), addrWidth=TB_BITS, dataWidth=10,
           contents=f"addr/data: {TB_BITS} 10\n" + "\n".join(rows) + "\n")
    c.tun((100, 570), "CNT", "east", TB_BITS)
    c.splitter((340, 620), IN_ORDER + ["HALT"])
    # observed outputs (same signals as the JS cross-check)
    groups = [("cycle", None), ("halt", None),
              ("C", ["C0", "C1", "C2", "C3"]), ("QW", ["QW0", "QW1", "QW2", "QW3"]),
              ("QJ", ["QJ0", "QJ1", "QJ2", "QJ3"]), ("QB", ["QB0", "QB1", "QB2", "QB3"]),
              ("SUM", ["SUM0", "SUM1", "SUM2", "SUM3"]), ("DIFF", ["DIFF0", "DIFF1", "DIFF2", "DIFF3"]),
              ("TSEG", [f"T_{s}" for s in "abcdefg"]), ("OSEG", [f"O_{s}" for s in "abcdefg"]),
              ("P", ["P0", "P1", "P2"]),
              ("CTRL", ["V", "D", "READY", "LT", "EQ", "GT", "EMPTY", "CHANGE", "GO", "ACCEPT", "CLR", "LD_N",
                        "OVF", "NBORROW", "SEL_OK", "RST_SYNC"]),
              ("SYNC", ["S_INS", "S_BUY", "S_CAN", "NP_INS", "NP_BUY", "NP_CAN"])]
    x, y = 160, 960
    placed = []
    for name, nets in groups:
        if nets is None:
            y += 30
            c.pin((x, y), name, "east", output=True, width=TB_BITS if name == "cycle" else 1)
            c.tun((x, y), "CNT" if name == "cycle" else "HALT", "west", TB_BITS if name == "cycle" else 1)
            if name != "halt":          # the tty table leaves out the halt pin
                placed.append((y, x, name, None))
            y += 20
            continue
        y += 20 * len(nets) + 20
        c.pin((x, y), name, "east", output=True, width=len(nets))
        c.splitter((x, y), nets)
        placed.append((y, x, name, nets))
        if y > 1900:
            x, y = 400, 960
    board(c, 820, 120)
    # Logisim's tty table prints output pins ordered by position (y, then x)
    c.columns = [dict(name=n, nets=nets) for _y, _x, n, nets in sorted(placed)]
    c.n_cycles = len(lines)
    return c


def project(circs):
    libs = "\n".join(f'  <lib desc="{d}" name="{i}"/>' for i, d in enumerate(LIBDESC))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n<project source="3.9.0" version="1.0">\n'
            "  This file is intended to be loaded by Logisim-evolution v3.9.0 (https://github.com/logisim-evolution/).\n"
            "  Generated by scripts/gen_logisim.py from design/netlist.py - do not edit by hand.\n"
            f"{libs}\n  <main name=\"vending\"/>\n"
            '  <options>\n    <a name="simlimit" val="10000"/>\n  </options>\n'
            + "".join(c.xml() for c in circs) + "</project>\n")


def main():
    trace_len = len(open(os.path.join(ROOT, "sim", "trace.txt")).read().split("\n")) - 1
    n = int(os.environ.get("TB_CYCLES", min(trace_len, (1 << TB_BITS) - 1)))
    tb = testbench(n)
    circs = [vending(), tb,
             macro("HC173", ["OE1", "OE2", "nE1", "nE2", "D0", "D1", "D2", "D3", "CP", "MR"], ["Q0", "Q1", "Q2", "Q3"], build_173),
             macro("HC4511", ["A", "B", "C", "D", "LE", "nBL", "nLT"], list("abcdefg"), build_4511)]
    os.makedirs(os.path.join(ROOT, "logisim"), exist_ok=True)
    path = os.path.join(ROOT, "logisim", "vending.circ")
    open(path, "w").write(project(circs))
    import json
    json.dump(dict(cycles=tb.n_cycles, columns=tb.columns),
              open(os.path.join(ROOT, "logisim", "testbench_columns.json"), "w"), indent=1)
    print(f"wrote {path}: circuits {[c.name for c in circs]}, testbench {n} cycles")


if __name__ == "__main__":
    main()
