#!/usr/bin/env bash
# ============================================================================
#  Full regression: netlist -> Verilog -> simulation -> timing -> formal
#                   -> mutation -> waveforms -> JS + Logisim cross-checks
#                   -> documentation -> web page
#  Usage:  ./run_all.sh            (everything, a few minutes)
#          ./run_all.sh --quick    (skip mutation testing and timing sweep)
# ============================================================================
set -euo pipefail
cd "$(dirname "$0")"
QUICK=${1:-}
mkdir -p sim docs/waves
step() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
SRC="rtl/chips/hc_lib.v rtl/vending_structural.v rtl/vending_golden.v tb/tb_system.v"

step "1. Netlist design-rule check + code generation"
python3 design/netlist.py
python3 scripts/gen_verilog.py
python3 scripts/gen_web.py

step "2. Block-level verification of the 74HC chip models"
iverilog -g2012 -o sim/tb_chips.vvp rtl/chips/hc_lib.v tb/tb_chips.v
vvp -n sim/tb_chips.vvp | tee sim/chips.log | tail -3

step "3. System verification (functional, zero-delay)"
iverilog -g2012 -I tb -o sim/tb_system.vvp $SRC
vvp -n sim/tb_system.vvp > sim/system.log
grep -E "RESULT|lockstep|tests passed|coverage holes" sim/system.log

step "4. Timing simulation with worst-case 74HC delays (4 MHz clock)"
iverilog -g2012 -DTIMING -I tb -P tb_system.PERIOD=250.0 -P tb_system.N_TXN=1500 -P tb_system.N_CHAOS=30000 \
         -P tb_system.N_TRACE=0 -o sim/tb_timing.vvp $SRC
(cd sim && mkdir -p sim && vvp -n tb_timing.vvp > timing_4MHz.log)
echo "setup violations: $(grep -c SETUP-VIOLATION sim/timing_4MHz.log || true)"
grep RESULT sim/timing_4MHz.log

if [ "$QUICK" != "--quick" ]; then
  step "4b. Clock-frequency sweep"
  scripts/timing_sweep.sh
fi

step "5. Static timing analysis"
python3 scripts/sta.py | sed -n 3,4p

step "6. Formal equivalence proof (Yosys, k-induction)"
yosys -q -l sim/formal.log formal/equiv.ys > /dev/null
grep -E "Induction step proven|failed" sim/formal.log | tail -1

if [ "$QUICK" != "--quick" ]; then
  step "7. Mutation testing (fault injection + formal triage)"
  python3 scripts/mutation_test.py | sed -n 3,9p
fi

step "8. Waveform diagrams"
python3 scripts/waves.py | wc -l | xargs echo "PNG timing diagrams:"

step "9. JavaScript engine vs Verilog cross-check"
node verify/js/test_engine.js

step "10. Logisim Evolution circuit + headless replay of the Verilog trace"
python3 scripts/gen_logisim.py
LOGISIM_JAR=${LOGISIM_JAR:-tools/logisim-evolution-3.9.0-all.jar}
if [ -f "$LOGISIM_JAR" ] && command -v java > /dev/null; then
  LOGISIM_JAR="$LOGISIM_JAR" python3 scripts/logisim_check.py
else
  echo "skipped: set LOGISIM_JAR to the Logisim Evolution 3.9.0 jar (Java 17+) to run it"
fi

step "11. Documentation (wiring table, BOM, design report, README)"
python3 scripts/gen_docs.py

step "12. 3D simulator of the two-breadboard build"
python3 scripts/export_board.py
(cd web && npm ci --no-audit --no-fund --silent && npm run build --silent)
node web/test_board.js
echo; echo "ALL DONE"
