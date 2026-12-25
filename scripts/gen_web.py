#!/usr/bin/env python3
"""Export design/netlist.py as verify/js/netlist.json for the JavaScript reference model."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "design"))
import netlist as N  # noqa: E402


def main():
    nets = sorted(N.nets().keys() | set(N.INPUTS) | {"VCC", "GND"})
    data = {
        "unit": N.UNIT,
        "coins": N.COINS,
        "products": [dict(code=c, name=n, price=p, stock=s) for c, n, p, s in N.PRODUCTS],
        "inputs": N.INPUTS,
        "nets": nets,
        "types": {t: dict(part=v["part"], desc=v["desc"], pins=v["pins"], pinmap=v["pinmap"],
                          outputs=sorted(N.OUTPUT_PINS[t])) for t, v in N.CHIP_TYPES.items()},
        "chips": [dict(ref=r, type=t, block=b, fn=f, conns=c) for r, (t, b, f, c) in N.CHIPS.items()],
        "leds": [dict(ref=r, net=n, colour=c, label=l) for r, n, c, l in N.LEDS],
        "devices": [dict(ref=r, net=n, device=d, label=l) for r, n, d, l in N.INPUT_DEVICES],
    }
    path = os.path.join(ROOT, "verify", "js", "netlist.json")
    json.dump(data, open(path, "w"), indent=1)
    print(f"wrote {path}: {len(data['chips'])} chips, {len(nets)} nets")


if __name__ == "__main__":
    main()
