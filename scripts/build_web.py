#!/usr/bin/env python3
"""Assemble the single-file web simulator web/index.html.

Inlines web/engine.js, web/machine.js, web/ui.js, web/netlist.json and a
FACTS object parsed from the actual verification outputs (sim/, docs/), so the
numbers shown on the page are always those of the last regression run."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "design"))
import netlist as N  # noqa: E402


def rd(*p):
    path = os.path.join(ROOT, *p)
    return open(path).read() if os.path.exists(path) else ""


def facts():
    f = {}
    m = re.search(r"CHIP LIBRARY: (\d+) checks, (\d+) errors", rd("sim", "chips.log"))
    f["chip_checks"], f["chip_errors"] = (int(m[1]), int(m[2])) if m else (0, -1)
    f["chip_rows"] = [dict(name=a.strip(), n=int(b), res=c) for a, b, c in
                      re.findall(r"^\s+(74HC.+?)\s{2,}(\d+) (?:vectors|checks)\s+(PASS|FAIL)", rd("sim", "chips.log"), re.M)]
    s = dict(kv.split("=") for kv in rd("sim", "system_summary.txt").split())
    f["system"] = {k: int(v) for k, v in s.items()}
    f["tests"] = [dict(id=a, name=b, res=e) for a, b, c, d, e in
                  (ln.split("|") for ln in rd("sim", "test_marks.txt").strip().splitlines())]
    fl = rd("sim", "formal.log")
    m = re.findall(r"\[induction step (\d+)\].*\n.*Induction step proven: SUCCESS", fl)
    f["formal_k"] = int(m[-1]) if m else 0
    f["formal_ok"] = "Induction step proven: SUCCESS" in fl
    mr = rd("docs", "mutation_report.md")
    m = re.search(r"Mutants: \*\*(\d+)\*\*.*killed by simulation: \*\*(\d+)\*\*.*survived: \*\*(\d+)\*\*", mr)
    eqv = re.search(r"formally equivalent.*?: \*\*(\d+)\*\*", mr, re.S)
    holes = re.search(r"Real test holes: \*\*(\d+)\*\*", mr)
    f["mutation"] = dict(total=int(m[1]), killed=int(m[2]), survived=int(m[3]),
                         equivalent=int(eqv[1]), holes=int(holes[1])) if m else None
    tr = rd("docs", "timing_report.md")
    m = re.search(r"Critical path: \*\*(\d+) ns\*\*.*f_max = ([\d.]+) MHz", tr)
    f["sta"] = dict(ns=int(m[1]), fmax=float(m[2]),
                    margin=re.search(r"margin factor x([\d,]+)", tr)[1],
                    path=[dict(arc=a, net=b.strip(), t=int(c)) for a, b, c in
                          re.findall(r"^\| \d+ \| (.+?) (\S*) \| (\d+) ns \|", tr, re.M)])
    js = dict(kv.split("=") for kv in rd("sim", "js_crosscheck.txt").split())
    f["js"] = {k: int(v) for k, v in js.items()}
    sweep = []
    for ln in rd("sim", "timing_sweep.txt").splitlines():
        p, sv, mm, ok = (ln.split() + ["0"] * 4)[:4]
        sweep.append(dict(period=int(p), setup=int(sv), mism=int(mm), ok=ok == "1"))
    f["sweep"] = sweep
    lg = rd("sim", "logisim_check.txt").split()
    f["logisim"] = {k: int(v) for k, v in (kv.split("=") for kv in lg)} if lg else None
    f["bom_board"] = [dict(qty=q, part=p, use=u, refs=r) for q, p, u, r in N.BOARD_PARTS]
    f["chips"] = len(N.CHIPS)
    f["nets"] = len(N.nets())
    f["change"] = {name: [(c * 5 - price) if c * 5 >= price else None for c in range(3, 16)]
                   for _, name, price, _ in N.PRODUCTS}
    return f


def main():
    src = rd("web", "index.src.html")
    fx = facts()
    parts = {
        "/*@ENGINE*/": rd("web", "engine.js"),
        "/*@MACHINE*/": rd("web", "machine.js"),
        "/*@UI*/": rd("web", "ui.js"),
        "/*@NETLIST*/": json.dumps(json.load(open(os.path.join(ROOT, "web", "netlist.json"))), separators=(",", ":")),
        "/*@FACTS*/": json.dumps(fx, separators=(",", ":")),
    }
    for k, v in parts.items():
        assert k in src, k
        src = src.replace(k, v.replace("</script", "<\\/script"))
    out = os.path.join(ROOT, "web", "index.html")
    open(out, "w").write(src)
    print(f"wrote {out}: {len(src) // 1024} KB, facts: {fx['system']}, sweep points {len(fx['sweep'])}")


if __name__ == "__main__":
    main()
