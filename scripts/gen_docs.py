#!/usr/bin/env python3
"""Generate the project documentation from design/netlist.py and the latest
verification results:

  docs/wiring_table.csv   one row per IC pin (Proteus / breadboard wiring)
  docs/wiring_table.md    the same per chip, plus a net list (driver -> loads)
  docs/bom.csv            bill of materials
  docs/design_report.md   design report (architecture, equations, FSM, timing,
                          verification, changes from the progress report)
  README.md               project overview and how to run everything
"""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "design"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import netlist as N  # noqa: E402
import facts as build_web  # noqa: E402

DOCS = os.path.join(ROOT, "docs")
fmt = "{:,}".format


def pin_rows():
    """(ref, part, pin, name, net, direction, also-on-net) for every IC pin."""
    users = {}
    for ref, (typ, _b, _f, conns) in N.CHIPS.items():
        pm = N.CHIP_TYPES[typ]["pinmap"]
        for p, net in conns.items():
            users.setdefault(net, []).append(f"{ref}.{pm[p]}")
    for _r, net, _c, _l in N.LEDS:
        users.setdefault(net, []).append(f"LED {_r}")
    for r, net, _d, _l in N.INPUT_DEVICES:
        users.setdefault(net, []).append(r)
    users.setdefault("CLK", []).append("U21.3 (NE555 OUT)")
    rows = []
    for ref, (typ, _b, _f, conns) in N.CHIPS.items():
        t = N.CHIP_TYPES[typ]
        by_pin = {v: k for k, v in t["pinmap"].items()}
        for pin in range(1, t["pins"] + 1):
            name = by_pin.get(pin, "NC")
            if name in ("VCC", "GND"):
                net, d, also = name, "power", ""
            elif name == "NC":
                net, d, also = "", "no internal connection", ""
            else:
                net = conns.get(name, "")
                d = "out" if name in N.OUTPUT_PINS[typ] else "in"
                also = " ".join(u for u in users.get(net, []) if u != f"{ref}.{pin}") if net not in ("VCC", "GND") else ""
            rows.append((ref, t["part"], pin, name, net or "not connected", d, also))
    return rows


def bom_rows():
    by = {}
    for ref, (typ, _b, _f, _c) in N.CHIPS.items():
        by.setdefault(typ, []).append(ref)
    rows = [(len(refs), N.CHIP_TYPES[t]["part"], N.CHIP_TYPES[t]["desc"], ", ".join(refs)) for t, refs in by.items()]
    return rows + list(N.BOARD_PARTS)


def write_wiring():
    rows = pin_rows()
    with open(os.path.join(DOCS, "wiring_table.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Ref", "Part", "Pin", "Pin name", "Net", "Direction", "Also on this net"])
        w.writerows(rows)
    out = ["# Wiring table", "",
           "Generated from `design/netlist.py`. Pin numbers are the physical DIP pins (pin 1 next to the notch).",
           "`/X` or `nX` means active LOW. Pin names follow the datasheets with 0-based bit numbers.", "",
           "Board connections: every DIP-switch and push-button net has a 10 kΩ pull-down (RESET_N a 10 kΩ pull-up",
           "plus 22 µF to GND and the RESET button to GND). LEDs connect from their net through 1 kΩ to GND.",
           "Segment outputs of U18/U19 drive DS1/DS2 through 330 Ω; the displays' common cathodes go to GND.", ""]
    cur = None
    for ref, part, pin, name, net, d, also in rows:
        if ref != cur:
            cur = ref
            typ, _b, fn, _c = N.CHIPS[ref]
            out += ["", f"## {ref} · {part}", "", f"{N.CHIP_TYPES[typ]['desc']}. {fn}.", "",
                    "| Pin | Name | Net | Dir | Also on this net |", "|---:|---|---|---|---|"]
        out.append(f"| {pin} | {name} | {net} | {d} | {also} |")
    out += ["", "## Net list", "", "| Net | Driven by | Loads |", "|---|---|---|"]
    nets = N.nets()
    devmap = {net: r for r, net, _d, _l in N.INPUT_DEVICES}
    for net in sorted(nets):
        if net in ("VCC", "GND"):
            continue
        drv = [f"{r}.{N.CHIP_TYPES[N.CHIPS[r][0]]['pinmap'][p]} ({p})" for r, p, d in nets[net] if d == "out"]
        loads = [f"{r}.{N.CHIP_TYPES[N.CHIPS[r][0]]['pinmap'][p]} ({p})" for r, p, d in nets[net] if d == "in"]
        loads += [f"LED {r}" for r, n, _c, _l in N.LEDS if n == net]
        out.append(f"| {net} | {', '.join(drv) or devmap.get(net, 'U21.3 (NE555 OUT)' if net == 'CLK' else 'board')} | {', '.join(loads)} |")
    open(os.path.join(DOCS, "wiring_table.md"), "w").write("\n".join(out) + "\n")
    return len(rows)


def write_bom():
    rows = bom_rows()
    with open(os.path.join(DOCS, "bom.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Qty", "Part", "Use", "Refs"])
        w.writerows(rows)
    return rows


def nice(t):
    """ASCII units (kept in the CSV for spreadsheet tools) -> symbols for Markdown."""
    import re
    t = str(t).replace(" kOhm", " kΩ").replace(" Ohm", " Ω").replace(" x ", " × ")
    return re.sub(r"(\d) ?uF", r"\1 µF", t)


def md_table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
                     + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def write_report(F, bom):
    S, MU, STA, JS, LG = F["system"], F["mutation"], F["sta"], F["js"], F["logisim"]
    score = round(100 * MU["killed"] / (MU["total"] - MU["equivalent"]))
    sweep = ", ".join(f"{s['period']} ns {'PASS' if s['ok'] and not s['setup'] else 'WARN' if s['ok'] else 'FAIL'}"
                      for s in F["sweep"])
    chip_tab = md_table(["Ref", "Part", "Block", "Function"],
                        [(r, N.CHIP_TYPES[t]["part"], b, f) for r, (t, b, f, _c) in N.CHIPS.items()])
    change = md_table(["Credit"] + [str(c * 5) for c in range(3, 16)],
                      [[p] + ["–" if v is None else v for v in row] for p, row in F["change"].items()])
    tests = md_table(["Test", "Scenario", "Result"], [(t["id"], t["name"], t["res"]) for t in F["tests"]])
    path = md_table(["#", "Arc", "Net", "Arrival"], [(i + 1, p["arc"], p["net"], f"{p['t']} ns") for i, p in enumerate(STA["path"])])
    bomt = md_table(["Qty", "Part", "Use", "Refs"], [[nice(x) for x in r] for r in bom])
    rep = f"""# Automated Vending Machine Controller with Change Calculation
## Design and verification report

Digital Logic Design project, Shaggar Institute of Technology, 2026
Team: Tarik Sisay, Kenenisa Tamena, Segni Seyoum, Girma Damoz, Yemsrach Mihret

---

## 1. Summary

A vending-machine controller built only from standard 74HC logic: **{F['chips']} ICs, {F['nets']} nets**. It accepts
coins of 5, 10 and 20, sells Water (15), Juice (25) and Biscuit (30), tracks stock, refuses a sale when credit or
stock is insufficient, and returns the exact change (up to 60) on a two-digit seven-segment display.

The circuit is described once, pin by pin, in `design/netlist.py`. Every model is generated from that file:
a structural Verilog netlist of the real chips, a JavaScript chip-level simulator, a Logisim Evolution circuit,
the wiring table and the bill of materials. The design was verified in eight independent ways:

| Method | Result |
|---|---|
| Chip models, exhaustive and random unit tests | {fmt(F['chip_checks'])} checks, {F['chip_errors']} errors |
| System tests (directed, constrained-random, chaos) | {S['pass']} / {S['tests']} pass, {S['coverage_holes']} coverage holes |
| Lockstep with an independent golden model | {fmt(S['cycles'])} cycles, {S['lockstep_mismatch']} mismatches |
| Formal equivalence (Yosys SAT, k-induction) | proven for all input sequences, k = {F['formal_k']} |
| Timing: static analysis + timed simulation | critical path {STA['ns']} ns, f_max = {STA['fmax']} MHz |
| Mutation testing (injected wiring faults) | {MU['killed']} / {MU['total'] - MU['equivalent']} detectable faults caught ({score} %), {MU['equivalent']} proven harmless |
| JavaScript simulator vs Verilog | {fmt(JS['cycles'])} cycles, {fmt(JS['comparisons'])} comparisons, {JS['mismatches']} mismatches |
| Logisim Evolution circuit vs Verilog | {fmt(LG['cycles'])} cycles, {fmt(LG['comparisons'])} comparisons, {LG['mismatches']} mismatches |

## 2. Specification

* **Inputs.** DIP switch SW1: coin value lines K5, K10, K20 and product select SEL1 SEL0
  (01 Water, 10 Juice, 11 Biscuit, 00 none). Push buttons: INSERT, BUY, CANCEL / COLLECT, RESET.
* **Outputs.** Two-digit display (credit, then change), LEDs READY, INSUFFICIENT, OUT OF STOCK, DISPENSE,
  CHANGE, COMPLETE.
* **Initial stock** (loaded on reset): Water 5, Juice 3, Biscuit 2.
* **Policies.**
  * Credit is limited to 75; a coin that would exceed it is refused (OVF).
  * CANCEL has priority over BUY and INSERT pressed in the same clock.
  * Coins are refused while change is waiting (DONE); the customer collects the change with CANCEL / COLLECT.
  * BUY is accepted only when a product is selected, it is in stock and the credit covers its price (READY).
  * One press is one action however long the button is held (edge detection).

## 3. Number system

All amounts are multiples of 5, so the datapath counts in **units of 5**:

| Item | Value | Units | Binary |
|---|---|---|---|
| Coin | 5 | 1 | 0001 |
| Coin | 10 | 2 | 0010 |
| Coin | 20 | 4 | 0100 |
| Water | 15 | 3 | 0011 |
| Juice | 25 | 5 | 0101 |
| Biscuit | 30 | 6 | 0110 |
| Maximum credit | 75 | 15 | 1111 |

A single 4-bit register, adder, subtractor and comparator therefore handle every amount, and the coin
switches are the adder's B inputs directly (one-hot). The display shows `units × 5`: the tens digit is
`C[3:1]` and the ones digit is 5 when `C0 = 1`, else 0, so two 74HC4511 decoders need no arithmetic.

## 4. Architecture

{chip_tab}

**Input conditioning (U1, U2).** Each button passes through two flip-flops (synchronizer, U1, then U2). The
pulse `S · /P` (new sample high, previous sample low) lasts exactly one clock per press. The fourth flip-flop
pair is a reset synchronizer: RESET_N clears both asynchronously, and the release reaches the logic
synchronously as `RST_N_SYNC` / `RST_SYNC`.

**Selection register (U20).** Loads SEL every clock while idle, but not in the clock where BUY is accepted
(`/E2 = GO`) nor while dispensing (`/E1 = V`). The price and the counter being decremented therefore always
belong to the same product, even if the switch moves during the purchase.

**Price ROM (U4 + U14).** The 2-to-4 decoder turns the selection into one-hot lines; three NAND gates
encode the price and its two's complement:
`P0 = NAND(/YW, /YJ)`, `P1 = NAND(/YW, /YB)`, `P2 = NAND(/YJ, /YB)`, and `−P = (SEL_OK, W, P2, P0)`.
The decoder is disabled in DONE, which forces P = 0, so the comparator then reports `credit > 0`
(the CHANGE LED) without extra gates.

**Datapath (U5 to U9).** U5 adds the coin to the credit, U6 adds −P (subtraction), U7 compares credit with
price. U8 selects what U9 loads: SUM when a coin is accepted, DIFF (the change) when dispensing, and 0 on
CANCEL (its enable input forces the outputs LOW, a synchronous clear).

**Inventory (U10 to U12).** Each 74HC161 holds the one's complement of its stock. Counting up decrements the
stock, and the counter's TC output (Q = 1111 and CET) means "selected product is empty". CET is the
product's decoder line, CEP is VEND, and `/PE = RST_N_SYNC` loads the initial stock during reset.

## 5. Control: state machine (U3)

| State | D V | What happens | Leaves when |
|---|---|---|---|
| IDLE | 0 0 | Coins accepted up to 75; READY, INSUFFICIENT, OUT OF STOCK show live | GO (BUY with READY) |
| VEND | 0 1 | One clock: counter decrements, register loads change = credit − price | always, next clock |
| DONE | 1 0 | Display shows change, CHANGE LED if non-zero, coins refused | CANCEL / COLLECT |

Next state: `V+ = GO`, `D+ = V + D·/CLR`. The second half of U4 is a minterm generator for `m2 = D·/CLR`,
so `D+ = NAND(/V, /m2)` uses one NAND gate.

## 6. Logic equations

```
SUM     = C + K                         U5 74HC283
DIFF    = C + (−P)                      U6 74HC283
LT,EQ,GT= compare(C, P)                 U7 74HC85
GE      = NOT LT                        U13
NEMPTY  = NOR(TC_W, TC_J, TC_B)         U17     EMPTY = NOT NEMPTY
IDLE_OK = NOR(V, D, CLR)                U17
READY   = IDLE_OK · SEL_OK · NEMPTY · GE   U16
GO      = READY · S_BUY · /P_BUY        U15
ACCEPT  = S_INS · /P_INS · IDLE_OK · NOVF  U16
CLR     = S_CAN · /P_CAN · /V           U15
/LD     = NOR(ACCEPT, V, CLR)           U17
CHANGE  = D · GT                        U15
Y       = CLR ? 0 : (V ? DIFF : SUM)    U8 74HC157
```

## 7. Change table

Change returned for every credit and product (currency). A dash means BUY is refused (insufficient credit).
Verified exhaustively by test T18.

{change}

## 8. Timing

Static timing analysis with worst-case 74HC delays (4.5 V):

{path}

The critical path is **{STA['ns']} ns**, so the logic works up to **{STA['fmax']} MHz**. The board runs at
about 26.7 Hz, a margin of ×{STA['margin']}. Timed simulation sweep (full test suite with gate delays, period
→ result): {sweep}. This agrees with the static analysis: clean at 230 ns and above, set-up warnings at 220
and 210 ns, functional failures from 200 ns.

**Clock and debouncing.** The NE555 astable gives f = 1.44 / ((RA + 2·RB)·C) = 1.44 / ((1 kΩ + 2 × 2.2 kΩ) × 10 µF)
≈ 26.7 Hz (period 37.5 ms). Contact bounce (typically under 10 ms) is shorter than one clock period, so at most
one sample can fall inside the bounce and each press produces exactly one edge pulse.

**Power-on reset.** RESET_N has a 10 kΩ pull-up and 22 µF to ground (τ ≈ 220 ms, about six clocks), with the
RESET button across the capacitor. During reset the counters load the initial stock and the credit and
selection registers are cleared.

## 9. Verification

**Chip library.** Each 74HC model in `rtl/chips/hc_lib.v` is tested against its datasheet function table:
exhaustively for the combinational chips, with thousands of random vectors for the sequential ones
({fmt(F['chip_checks'])} checks).

**System testbench** (`tb/tb_system.v`). The structural 20-chip netlist and an independent behavioural
golden model run in lockstep; 15 signals are compared every clock. A scoreboard checks money conservation
(inserted = sold + returned + credit) and that nothing is dispensed without payment. Functional coverage
confirms every credit value 0 to 75 and every change value 0 to 60 occurred.

{tests}

**Formal proof.** `formal/equiv.ys` builds a miter of the structural netlist and the golden model and
proves with SAT-based k-induction that their outputs can never differ, for every possible input sequence
from reset onward.

**Mutation testing.** {MU['total']} faulty circuits were generated, each with one breadboard-style fault:
every chip input stuck at 0 or 1, and every pair of adjacent input pins swapped. The test suite detects
{MU['killed']} of them. The other {MU['equivalent']} were each proven formally equivalent to the correct circuit
(for example, swapping the two inputs of an AND gate), so no test could ever detect them: the score is
{score} % with {MU['holes']} real test holes. Mutation testing found one genuine design race in an earlier
version, which led to the selection register U20 (test T15).

**Independent simulators.** The JavaScript chip models (`verify/js/`) and the Logisim Evolution
circuit (16 chips from Logisim's own TTL library) both replay the Verilog input trace and match it on every
recorded signal for {fmt(LG['cycles'])} cycles.

## 10. Changes from the progress report

Compared with Table IV (proposed bill of materials) of the progress report:

| Part | Report | Final | Reason |
|---|---|---|---|
| 74HC283 adder | 3 | 2 | The price ROM produces −P directly, so one adder subtracts; no separate change adder needed |
| 74HC173 register | 1 | 2 | Second register U20 holds the selection during a purchase (fixes a race found by mutation testing) |
| 74HC161 counter | 2 | 3 | One stock counter per product |
| 74HC74 flip-flop | 2 | 1 | Binary-encoded 3-state FSM needs two flip-flops: one chip |
| 74HC08 AND, 74HC32 OR | 1 + 1 | 0 | Replaced by 74HC00, 74HC11, 74HC21, 74HC27: each control equation is then a single 3- or 4-input gate |
| 74HC00, 11, 21, 27 | – | 1 each | Price encoding, AND3 / AND4 control terms, NOR3 terms |
| 74HC175 | – | 2 | Button synchronizers, edge detection, reset synchronizer |
| 74HC139, 74HC157 | – | 1 each | Price decoder; credit-register input multiplexer |
| 74HC4511 + 7-segment | 1 + 1–2 | 2 + 2 | Two digits: tens and ones (credit up to 75) |
| NE555 clock | – | 1 | System clock, 26.7 Hz; also debounces the buttons |
| DIP switches | 2 | 1 (5-position) | 3 coin lines + 2 select lines fit one switch |
| LED resistors | 220 Ω × 6 | 1 kΩ × 6 | About 3 mA, inside the 74HC rated output current of 4 mA |
| 10 kΩ resistors | 6 | 9 | 8 input pull-downs plus the RESET pull-up |
| Added | – | 14 × 330 Ω, 22 µF, timing parts, 100 nF per IC | Segment resistors, power-on reset, 555, decoupling |

## 11. Bill of materials

{bomt}

## 12. Testing the built board

Set only one coin switch at a time: the coin lines are the adder inputs, so two switches add both values.

1. Power on. The display shows 00. With a product selected, INSUFFICIENT lights (credit 0 is below every price).
2. Select Water (SEL = 01), set K10, press INSERT, then set K5 only and press INSERT: display 15, READY on.
3. Press BUY: DISPENSE flashes, COMPLETE on, display 00.
4. Press CANCEL / COLLECT: back to IDLE.
5. Select Juice, insert 20 and 10, BUY: display 05, CHANGE on; COLLECT returns to 00.
6. Insert 20 with Biscuit selected: INSUFFICIENT on, BUY does nothing; CANCEL refunds.
7. Buy Biscuit twice: OUT OF STOCK lights for Biscuit.
8. Insert 20 four times: the fourth coin is refused, display stays 60.

## 13. Files

See `README.md` for the directory layout and commands.
"""
    open(os.path.join(DOCS, "design_report.md"), "w").write(rep)


def write_readme(F):
    S, LG, JS, MU = F["system"], F["logisim"], F["js"], F["mutation"]
    txt = f"""# Automated Vending Machine Controller: chip-level simulation

**[Open the live 3D simulator](https://segninegasa123.github.io/dld-project-simulation/)** of the device we built: both breadboards,
all nine chips and every wire at its real hole, simulated pin by pin. It runs in any browser; nothing to install.

A coin-operated vending machine controller with change calculation, built from {F['chips']} standard 74HC chips.
It takes 5, 10 and 20 coins, sells three products, returns exact change and tracks stock, using a 4-bit
datapath and a three-state machine. Every chip pin is simulated, and the design is verified in Verilog,
by formal proof, with timing analysis, and in Logisim Evolution.

**Results.** {S['pass']}/{S['tests']} system tests pass, {fmt(S['cycles'])} cycles in lockstep with a golden model
({S['lockstep_mismatch']} mismatches), formal equivalence proven, {MU['killed']}/{MU['total'] - MU['equivalent']} detectable wiring faults
caught, f_max {F['sta']['fmax']} MHz, and the JavaScript and Logisim models match Verilog on every recorded signal.

## What is here

| Path | Content |
|---|---|
| `design/netlist.py` | **Single source of truth**: every chip, pin and net, plus the board parts. Run it for a design-rule check. |
| `rtl/chips/hc_lib.v` | Verilog models of the 74HC chips (with datasheet delays under `+define+TIMING`) |
| `rtl/vending_structural.v` | Generated chip-level netlist (20 chip instances) |
| `rtl/vending_golden.v` | Independent behavioural specification |
| `tb/tb_chips.v`, `tb/tb_system.v` | Chip unit tests; system testbench (directed, random, chaos, scoreboard, coverage) |
| `formal/` | Yosys equivalence proof (k-induction) |
| `logisim/vending.circ` | **Logisim Evolution 3.9 circuit**: `vending` is the interactive board, `testbench` replays the Verilog trace |
| `web/index.html` | **3D simulator of the built two-breadboard device** (single file, open in any browser); source in `web/src/`, circuit data from `scripts/export_board.py` |
| `verify/js/` | JavaScript chip-level reference model of the 20-chip design, replays the Verilog trace |
| `docs/design_report.md` | Design and verification report |
| `docs/wiring_table.md`, `.csv` | Pin-by-pin wiring for the breadboard or a Proteus schematic, and the net list |
| `docs/bom.csv` | Bill of materials |
| `docs/breadboard-ls283/` | **Breadboard build for the team kit:** two SN74LS283N chips on two breadboards, VEND and CHANGE LEDs, 10 illustrated steps, electrically checked |
| `docs/breadboard-complete/` | **Complete breadboard build (team kit + a few parts):** coin and item memory, CANCEL, VEND, CHANGE and change-amount LEDs on two breadboards, 21 illustrated steps, electrically and logically checked |
| `docs/breadboard/` | **Breadboard build guide** for the 3-chip 74HC version (74HC04, 74HC283, 74HC32): 11 illustrated steps, wiring checked by simulation |
| `docs/breadboard-2boards/` | The same build on **two breadboards**: chips and LEDs on board 1, switch panel on board 2 |
| `docs/timing_report.md`, `docs/mutation_report.md` | Static timing analysis; mutation testing |
| `docs/waves/*.png` | Timing diagrams of the main test scenarios |
| `run_all.sh` | Regenerates and re-verifies everything |

## Run it

Requirements: Python 3, Icarus Verilog, Yosys, Node.js, matplotlib; Java 17+ and the Logisim Evolution 3.9.0 jar
for the Logisim check.

```bash
./run_all.sh            # everything (a few minutes)
./run_all.sh --quick    # skip mutation testing and the clock sweep
```

```bash
LOGISIM_JAR=/path/to/logisim-evolution-3.9.0-all.jar python3 scripts/logisim_check.py
```

## Use the Logisim circuit

Open `logisim/vending.circ` in Logisim Evolution 3.9. The `vending` circuit is the board: poke the COIN and SEL
input pins (the DIP switch), hold the INSERT / BUY / CANCEL buttons, and enable the clock with
Simulate → Auto-Tick Enabled (Ctrl+K) at 4 to 16 Hz. Each chip is a real 74xx part from Logisim's TTL library,
except the 74HC173 and 74HC4511, which are subcircuits (`HC173`, `HC4511`) drawn as 16-pin DIPs with the
datasheet pin numbers. Every pin is labelled with its net name, matching `docs/wiring_table.md`.

## Proteus

Proteus design files are a proprietary format and are not generated. Draw the schematic from
`docs/wiring_table.md`: it lists every pin of every chip with its net and the other pins on that net.
The power-on, clock and LED/segment resistor values are in `docs/bom.csv`.
"""
    open(os.path.join(ROOT, "README.md"), "w").write(txt)


def main():
    os.makedirs(DOCS, exist_ok=True)
    F = build_web.facts()
    n = write_wiring()
    bom = write_bom()
    write_report(F, bom)
    write_readme(F)
    print(f"docs: wiring table {n} pins, BOM {len(bom)} lines, design_report.md, README.md")


if __name__ == "__main__":
    main()
