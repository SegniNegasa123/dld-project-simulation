# Automated Vending Machine Controller: chip-level simulation

**[Open the live 3D simulator](https://segninegasa123.github.io/dld-project-simulation/)** of the device we built: both breadboards,
all nine chips and every wire at its real hole, simulated pin by pin. It runs in any browser; nothing to install.

A coin-operated vending machine controller with change calculation, built from 20 standard 74HC chips.
It takes 5, 10 and 20 coins, sells three products, returns exact change and tracks stock, using a 4-bit
datapath and a three-state machine. Every chip pin is simulated, and the design is verified in Verilog,
by formal proof, with timing analysis, and in Logisim Evolution.

**Results.** 20/20 system tests pass, 232,912 cycles in lockstep with a golden model
(0 mismatches), formal equivalence proven, 347/347 detectable wiring faults
caught, f_max 4.41 MHz, and the JavaScript and Logisim models match Verilog on every recorded signal.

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
