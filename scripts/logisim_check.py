#!/usr/bin/env python3
"""Headless verification of the Logisim circuit.

Runs logisim/vending.circ (circuit 'testbench') with Logisim Evolution in tty
mode: a ROM replays the Verilog simulation's input trace (sim/trace.txt) into
the 20-chip board, one word per clock. Every output column Logisim prints is
compared, cycle by cycle, with the values the Verilog model recorded.

usage: LOGISIM_JAR=/path/logisim-evolution-3.9.0-all.jar python3 scripts/logisim_check.py
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAR = os.environ.get("LOGISIM_JAR", os.path.join(ROOT, "tools", "logisim-evolution-3.9.0-all.jar"))


def main():
    meta = json.load(open(os.path.join(ROOT, "logisim", "testbench_columns.json")))
    cols = meta["columns"]
    cmd = ["java", "-Djava.awt.headless=true", "-jar", JAR, "-t", "table,halt",
           "--toplevel-circuit", "testbench", os.path.join(ROOT, "logisim", "vending.circ")]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=1800).stdout
    state = {}
    for ln in out.splitlines():
        f = [x.replace(" ", "") for x in ln.split("\t")]
        if len(f) != len(cols) or not set(f[0]) <= {"0", "1"}:
            continue
        row = {}
        for c, v in zip(cols, f):
            if c["nets"] is None:
                row[c["name"]] = v
            else:          # printed MSB first: v[0] is the last net of the group
                for i, n in enumerate(c["nets"]):
                    row[n] = v[len(v) - 1 - i]
        state[int(row["cycle"], 2)] = row     # keep the settled (last) row per cycle

    def nib(r, p):
        s = "".join(r[f"{p}{i}"] for i in (3, 2, 1, 0))
        return format(int(s, 2), "x") if set(s) <= {"0", "1"} else s

    fields = [
        ("credit", lambda r: nib(r, "C")),
        ("V D", lambda r: r["V"] + r["D"]),
        ("READY LT EQ GT EMPTY CHANGE", lambda r: "".join(r[n] for n in ["READY", "LT", "EQ", "GT", "EMPTY", "CHANGE"])),
        ("GO ACCEPT CLR LD_N", lambda r: "".join(r[n] for n in ["GO", "ACCEPT", "CLR", "LD_N"])),
        ("QW", lambda r: nib(r, "QW")), ("QJ", lambda r: nib(r, "QJ")), ("QB", lambda r: nib(r, "QB")),
        ("tens segments", lambda r: "".join(r[f"T_{s}"] for s in "gfedcba")),
        ("ones segments", lambda r: "".join(r[f"O_{s}"] for s in "gfedcba")),
        ("S_INS/BUY/CAN", lambda r: r["S_INS"] + r["S_BUY"] + r["S_CAN"]),
        ("NP_INS/BUY/CAN", lambda r: r["NP_INS"] + r["NP_BUY"] + r["NP_CAN"]),
        ("DIFF", lambda r: nib(r, "DIFF")), ("SUM", lambda r: nib(r, "SUM")),
        ("OVF NBORROW SEL_OK RST_SYNC", lambda r: "".join(r[n] for n in ["OVF", "NBORROW", "SEL_OK", "RST_SYNC"])),
        ("P2 P1 P0", lambda r: r["P2"] + r["P1"] + r["P0"]),
    ]
    trace = open(os.path.join(ROOT, "sim", "trace.txt")).read().split("\n")[:meta["cycles"]]
    compared = skipped = mism = 0
    first = []
    for k, ln in enumerate(trace):
        want = ln.split()[1:]
        r = state.get(k)
        if r is None:
            mism += 1
            first.append(f"cycle {k}: no Logisim output")
            continue
        for (name, fn), w in zip(fields, want):
            if any(ch in "xXzZ" for ch in w):
                skipped += 1
                continue
            compared += 1
            got = fn(r)
            if got != w.lower():
                mism += 1
                if len(first) < 12:
                    first.append(f"cycle {k}: {name} logisim={got} verilog={w}")
    print(f"Logisim vs Verilog: {len(trace)} cycles, {compared} field comparisons, {skipped} skipped (X), {mism} mismatches")
    for x in first:
        print("  " + x)
    open(os.path.join(ROOT, "sim", "logisim_check.txt"), "w").write(
        f"cycles={len(trace)} comparisons={compared} skipped_x={skipped} mismatches={mism}\n")
    sys.exit(1 if mism or not state else 0)


if __name__ == "__main__":
    main()
