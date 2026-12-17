#!/usr/bin/env python3
"""Static timing analysis of the chip-level netlist.

Walks every register-to-register path in design/netlist.py using the same
worst-case delays as rtl/chips/hc_lib.v (TIMING mode) and reports the critical
path, the maximum clock frequency and the margin at the board clock (NE555: RA = 1 k, RB = 2.2 k, C = 10 uF).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "design"))
import netlist as N  # noqa: E402

# ---- delay model (ns) - keep identical to hc_lib.v `TPD values ----------------
COMB = {"hc283": 50, "hc85": 55, "hc157": 45, "hc139": 35, "hc00": 18, "hc04": 15,
        "hc11": 20, "hc21": 20, "hc27": 20, "hc4511": 60}
LAUNCH = {"hc173": 40, "hc161": 44, "hc175": 35, "hc74": 44}   # CP -> Q
SETUP = {"hc173": 20, "hc161": 25, "hc175": 20, "hc74": 20}
CLOCK_HZ = 1.44 / ((1e3 + 2 * 2.2e3) * 10e-6)   # 26.7 Hz


def comb_arcs(typ, pin):
    """input pins of the same chip that output `pin` depends on"""
    pm = N.CHIP_TYPES[typ]["pinmap"]
    ins = [p for p in pm if p not in N.OUTPUT_PINS[typ] and p not in ("VCC", "GND")]
    if typ in ("hc00", "hc04", "hc11", "hc21", "hc27"):
        unit = pin.split("_")[1]
        return [p for p in ins if p.endswith("_" + unit)]
    if typ == "hc139":
        unit = pin.split("_")[1]
        return [p for p in ins if p.endswith("_" + unit)]
    if typ == "hc157":
        unit = pin.split("_")[1]
        return ["S", "nE", f"I0_{unit}", f"I1_{unit}"]
    return ins


def analyse():
    drivers = {}   # net -> (ref, pin, typ)
    for ref, (typ, _b, _f, conns) in N.CHIPS.items():
        for pin, net in conns.items():
            if pin in N.OUTPUT_PINS[typ]:
                drivers[net] = (ref, pin, typ)
    memo = {}

    def arrival(net):
        """latest arrival time of `net` after the clock edge and the path"""
        if net in memo:
            return memo[net]
        if net in ("VCC", "GND") or net in N.INPUTS:
            memo[net] = (0.0, [f"{net} (static input)"])
            return memo[net]
        ref, pin, typ = drivers[net]
        if typ in LAUNCH:
            if typ == "hc161" and pin == "TC":       # TC also has a CET -> TC arc
                t0 = (40.0, [f"{ref}.CP->TC ({N.CHIP_TYPES[typ]['part']}) {net} @40"])
                cet = N.CHIPS[ref][3]["CET"]
                ta, pa = arrival(cet)
                cand = (ta + 40, pa + [f"{ref}.CET->TC ({N.CHIP_TYPES[typ]['part']}) {net} @{ta + 40:.0f}"])
                memo[net] = max(t0, cand, key=lambda x: x[0])
            else:
                memo[net] = (float(LAUNCH[typ]), [f"{ref}.CP->{pin} ({N.CHIP_TYPES[typ]['part']}) {net} @{LAUNCH[typ]}"])
            return memo[net]
        conns = N.CHIPS[ref][3]
        best = (0.0, [])
        for ip in comb_arcs(typ, pin):
            src = conns.get(ip)
            if src is None:
                continue
            ta, pa = arrival(src)
            if ta + COMB[typ] > best[0]:
                best = (ta + COMB[typ], pa + [f"{ref}.{ip}->{pin} ({N.CHIP_TYPES[typ]['part']}) {net} @{ta + COMB[typ]:.0f}"])
        memo[net] = best
        return best

    endpoints = []
    for ref, (typ, _b, _f, conns) in N.CHIPS.items():
        if typ not in SETUP:
            continue
        for pin, net in conns.items():
            if pin in N.OUTPUT_PINS[typ] or pin in ("CP", "MR", "nMR", "nRD_1", "nRD_2", "nSD_1", "nSD_2", "CP_1", "CP_2"):
                continue
            t, path = arrival(net)
            if net in N.INPUTS or net in ("VCC", "GND"):
                continue
            only_static = all("static input" in p for p in path[:1]) and len(path) == 1
            if only_static:
                continue
            endpoints.append((t + SETUP[typ], f"{ref}.{pin}", net, path, typ))
    endpoints.sort(key=lambda e: -e[0])
    return endpoints


def main():
    eps = analyse()
    out = []
    crit = eps[0]
    fmax = 1e3 / crit[0]
    out.append("# Static Timing Analysis (worst-case delays, VCC = 4.5 V class)\n")
    out.append(f"Critical path: **{crit[0]:.0f} ns** (incl. {SETUP[crit[4]]} ns set-up) -> "
               f"**f_max = {fmax:.2f} MHz**\n")
    out.append(f"Operating clock {CLOCK_HZ:.1f} Hz (NE555, period {1e3 / CLOCK_HZ:.1f} ms): slack = "
               f"{1e9 / CLOCK_HZ - crit[0]:,.0f} ns -> margin factor x{(1e9 / CLOCK_HZ) / crit[0]:,.0f}\n")
    out.append("## Critical path\n")
    out.append("| # | Arc | Arrival |\n|---|-----|---------|")
    for i, step in enumerate(crit[3]):
        arc, at = step.rsplit(" @", 1) if " @" in step else (step, "0")
        out.append(f"| {i + 1} | {arc} | {at} ns |")
    out.append(f"| {len(crit[3]) + 1} | set-up of {crit[1]} | {crit[0]:.0f} ns |\n")
    out.append("## Ten worst endpoints\n")
    out.append("| Endpoint | Net | Required period |\n|---|---|---|")
    for t, ep, net, _p, _typ in eps[:10]:
        out.append(f"| {ep} | {net} | {t:.0f} ns |")
    text = "\n".join(out) + "\n"
    path = os.path.join(ROOT, "docs", "timing_report.md")
    open(path, "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
