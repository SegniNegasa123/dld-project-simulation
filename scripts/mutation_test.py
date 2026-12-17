#!/usr/bin/env python3
"""Mutation testing: how good is the testbench at catching wiring faults?

Each mutant is the real netlist with ONE injected breadboard fault:
  * stuck-at-0 / stuck-at-1 on every chip input pin (open wire, short to rail)
  * swap of two physically adjacent input pins (wire placed one hole off)
The full self-checking testbench is run against every mutant; a mutant is
"killed" when the testbench reports a failure. Mutation score = killed/total.
"""
import copy
import multiprocessing as mp
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "design"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import netlist as N  # noqa: E402
import gen_verilog as G  # noqa: E402

RUN_ARGS = ["-P", "tb_system.N_TXN=700", "-P", "tb_system.N_CHAOS=15000", "-P", "tb_system.N_TRACE=0"]


def mutants():
    out = []
    for ref, (typ, blk, fn, conns) in N.CHIPS.items():
        outs = N.OUTPUT_PINS[typ]
        for pin, net in conns.items():
            if pin in outs:
                continue
            for rail in ("GND", "VCC"):
                if net == rail:
                    continue
                m = copy.deepcopy(N.CHIPS)
                m[ref][3][pin] = rail
                part = N.CHIP_TYPES[typ]["part"]
                out.append((f"{ref}({part}) pin {N.CHIP_TYPES[typ]['pinmap'][pin]} {pin}={net} stuck-at-{1 if rail == 'VCC' else 0}", m))
        # adjacent-pin swaps
        pm = N.CHIP_TYPES[typ]["pinmap"]
        bypin = {v: k for k, v in pm.items()}
        npins = N.CHIP_TYPES[typ]["pins"]
        half = npins // 2
        for p in range(1, npins):
            if p == half:
                continue                       # pins on opposite sides
            a, b = bypin.get(p), bypin.get(p + 1)
            if not a or not b or a in outs or b in outs or a not in conns or b not in conns:
                continue
            if conns[a] == conns[b]:
                continue
            m = copy.deepcopy(N.CHIPS)
            m[ref][3][a], m[ref][3][b] = conns[b], conns[a]
            out.append((f"{ref}({N.CHIP_TYPES[typ]['part']}) pins {p}<->{p + 1} ({a}={conns[a]} / {b}={conns[b]}) swapped", m))
    return out


def run(args):
    idx, name, chips = args
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "mut.v")
        open(src, "w").write(G.structural_text(chips))
        vvp = os.path.join(d, "m.vvp")
        os.makedirs(os.path.join(d, "sim"), exist_ok=True)
        c = subprocess.run(["iverilog", "-g2012", "-I", os.path.join(ROOT, "tb"), *RUN_ARGS, "-o", vvp,
                            os.path.join(ROOT, "rtl/chips/hc_lib.v"), src,
                            os.path.join(ROOT, "rtl/vending_golden.v"), os.path.join(ROOT, "tb/tb_system.v")],
                           capture_output=True, text=True)
        if c.returncode:
            return idx, name, "COMPILE-ERROR", c.stderr[:200]
        try:
            r = subprocess.run(["vvp", "-n", vvp], cwd=d, capture_output=True, text=True, timeout=300)
            log = r.stdout
        except subprocess.TimeoutExpired:
            return idx, name, "KILLED", "timeout"
        if "ALL TESTS PASSED" in log:
            return idx, name, "SURVIVED", ""
        first = next((l.strip() for l in log.splitlines() if "ERROR" in l), "")
        return idx, name, "KILLED", first


OBSERVABLE = ["C0", "C1", "C2", "C3", "V", "D", "READY", "LT", "EMPTY", "CHANGE",
              "T_a", "T_b", "T_c", "T_d", "T_e", "T_f", "T_g", "O_a", "O_b", "O_c", "O_d", "O_e", "O_f", "O_g",
              "QW0", "QW1", "QW2", "QW3", "QJ0", "QJ1", "QJ2", "QJ3", "QB0", "QB1", "QB2", "QB3"]


def formal_equivalent(args):
    """Prove with Yosys k-induction that a mutant is observably identical to the
    real netlist (an 'equivalent mutant' that no test could ever detect)."""
    idx, name, chips = args
    with tempfile.TemporaryDirectory() as d:
        mut = G.structural_text(chips).replace("module vending_structural (", "module vending_mutant (")
        open(os.path.join(d, "mut.v"), "w").write(mut)
        ports = N.INPUTS + G.OUT_PORTS
        a = ", ".join(f".{p}({p if p in N.INPUTS else 'a_' + p})" for p in ports)
        b = ", ".join(f".{p}({p if p in N.INPUTS else 'b_' + p})" for p in ports)
        decl = "\n".join(f"  wire a_{p}, b_{p};" for p in G.OUT_PORTS)
        cmp = " | ".join(f"(a_{p} != b_{p})" for p in OBSERVABLE)
        miter = (f"module miter(input {', '.join(N.INPUTS)}, output mismatch);\n{decl}\n"
                 f"  vending_structural A({a});\n  vending_mutant B({b});\n"
                 f"  assign mismatch = {cmp};\nendmodule\n")
        open(os.path.join(d, "miter.v"), "w").write(miter)
        ys = (f"read_verilog -DFORMAL {ROOT}/rtl/chips/hc_lib.v\n"
              f"read_verilog -DFORMAL {ROOT}/rtl/vending_structural.v\n"
              f"read_verilog -DFORMAL {d}/mut.v\nread_verilog -DFORMAL {d}/miter.v\n"
              "hierarchy -top miter\nproc\nmemory\nflatten\nopt_clean\nasync2sync\ndffunmap\nopt -fast\n"
              "sat -tempinduct -prove mismatch 0 -set-at 1 RESET_N 0 -seq 1 -maxsteps 25\n")
        open(os.path.join(d, "m.ys"), "w").write(ys)
        r = subprocess.run(["yosys", "-q", "-l", os.path.join(d, "log"), os.path.join(d, "m.ys")],
                           capture_output=True, text=True, timeout=600)
        log = open(os.path.join(d, "log")).read()
        if "Induction step proven: SUCCESS" in log:
            return idx, "EQUIVALENT"
        if "model found for base case" in log:
            return idx, "DETECTABLE"
        return idx, "UNKNOWN"


def main():
    ms = mutants()
    jobs = [(i, n, m) for i, (n, m) in enumerate(ms)]
    print(f"{len(jobs)} mutants, {os.cpu_count()} workers")
    with mp.Pool(os.cpu_count()) as pool:
        res = sorted(pool.map(run, jobs, chunksize=2))
    killed = [r for r in res if r[2] == "KILLED"]
    surv = [r for r in res if r[2] != "KILLED"]
    # classify survivors formally
    with mp.Pool(os.cpu_count()) as pool:
        verdict = dict(pool.map(formal_equivalent, [(r[0], r[1], ms[r[0]][1]) for r in surv]))
    equiv = [r for r in surv if verdict[r[0]] == "EQUIVALENT"]
    holes = [r for r in surv if verdict[r[0]] != "EQUIVALENT"]
    nonequiv_total = len(res) - len(equiv)
    lines = ["# Mutation Testing Report\n",
             f"Mutants: **{len(res)}**  |  killed by simulation: **{len(killed)}**  |  survived: **{len(surv)}**\n",
             f"Survivors proven **formally equivalent** to the correct circuit (undetectable by ANY test, "
             f"e.g. swapping the two inputs of an AND gate): **{len(equiv)}**\n",
             f"Real test holes: **{len(holes)}**\n",
             f"**Mutation score = killed / non-equivalent = {len(killed)} / {nonequiv_total} = "
             f"{100.0 * len(killed) / max(1, nonequiv_total):.1f} %**\n",
             "Fault model: stuck-at-0 and stuck-at-1 on every chip input pin, and swap of every pair of "
             "physically adjacent input pins (a wire placed one hole off on the breadboard).\n"]
    if holes:
        lines.append("## Real test holes (NOT equivalent)\n")
        for r in holes:
            lines.append(f"- {r[1]}  ({verdict[r[0]]})")
    if equiv:
        lines.append("\n## Equivalent mutants (formally proven harmless)\n")
        for r in equiv:
            lines.append(f"- {r[1]}")
    lines.append("\n## Sample of killed mutants (first error reported)\n")
    for r in killed[:: max(1, len(killed) // 25)]:
        lines.append(f"- {r[1]} -> `{r[3]}`")
    text = "\n".join(lines) + "\n"
    open(os.path.join(ROOT, "docs", "mutation_report.md"), "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
