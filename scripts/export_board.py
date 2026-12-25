#!/usr/bin/env python3
"""Export the two-breadboard build (scripts/breadboard_full.py) for the 3D web simulator.

Writes web/board.json with
  * every chip, button, LED, wire, resistor and capacitor at its real hole,
    step by step, exactly as in docs/breadboard-complete,
  * the chip pin functions, so the browser simulates the same circuit pin by pin,
  * reference results from the Python board model: the LEDs after every press of
    every button sequence that the electrical + logic check uses.
web/test_board.js replays those sequences in the browser engine and must agree.

Run:  python3 scripts/export_board.py"""
import json
import os
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import breadboard_full as F  # noqa: E402
import breadboard_guide as G  # noqa: E402

ROLE = {  # what each chip does on the board (shown on hover)
    "U1": "Memory: coin 5, coin 10", "U2": "Memory: coin 20, Water", "U3": "Memory: Juice, Biscuit",
    "U4": "ANY item, copies of coin 5 and coin 10", "U5": "Copies of the items and coin 20",
    "U6": "VEND LED and the change LEDs", "U7": "CHANGE LED",
    "U8": "Adder, carry-in 1: VEND and the change amount", "U9": "Adder, carry-in 0: CHANGE",
}
MARK = {"CD4013": "HCF4013BE", "CD4027": "CD4027BE", "74HC08": "SN74HC08N", "74LS32": "SN74LS32N",
        "74LS283": "SN74LS283N"}


def hole(h):
    b, r, c = G.parse(h)
    return [b, r, c]


def item(it):
    o = {"k": it["k"]}
    for key in ("a", "b"):
        if key in it:
            o[key] = hole(it[key])
    for key in ("color", "label", "value", "name", "ref"):
        if key in it:
            o[key] = it[key]
    return o


def reference(steps):
    """LEDs after each press, from the Python board model, for the 144 check sequences."""
    bd = F.Board(steps)
    upto, refs = len(steps), list(F.CHIPS)
    btn = {"W": "SW1", "J": "SW2", "B": "SW3", 5: "SW4", 10: "SW5", 20: "SW6"}

    def press(n):
        bd.evaluate(upto, {n}, refs)
        return bd.evaluate(upto, set(), refs)[0]

    seqs = []
    for itm in (None, "W", "J", "B"):
        for coins in product((0, 1), repeat=3):
            cs = [c for c, on in zip((5, 10, 20), coins) if on]
            for item_first in (True, False):
                order = ([itm] if itm else []) + cs if item_first else cs + ([itm] if itm else [])
                names = ["SW7"] + [btn[s] for s in order]
                seqs.append([[n, press(n)] for n in names])
    return seqs


def main():
    steps = F.build()
    n = F.check(steps)
    data = {
        "chipdef": F.CHIPDEF,
        "chips": {r: {"type": t, "board": b, "col": c, "mark": MARK[t], "role": ROLE[r]} for r, (t, b, c) in F.CHIPS.items()},
        "buttons": {k: {"col": c, "label": lab} for k, (c, lab) in F.BUTTONS.items()},
        "leds": F.LEDS, "powerLed": F.PWR_LED,
        "supply": {"plus": [2, "BP", 3], "minus": [2, "BM", 4]},
        "steps": [{"title": s["title"], "text": s["text"], "items": [item(i) for i in s["items"]]} for s in steps],
        "reference": reference(steps),
    }
    out = os.path.join(G.ROOT, "web", "board.json")
    with open(out, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    parts = sum(len(s["items"]) for s in steps)
    print(f"wrote {out}: {len(steps)} steps, {parts} parts, {len(data['reference'])} reference sequences "
          f"(Python check: {n} presses passed)")


if __name__ == "__main__":
    main()
