#!/usr/bin/env bash
# Re-run the full system testbench with worst-case 74HC delays (+define+TIMING)
# at decreasing clock periods. Output: sim/timing_sweep.txt
#   period_ns  setup_violations  lockstep_mismatches  all_tests_passed(1/0)
set -euo pipefail
cd "$(dirname "$0")/.."
SRC="rtl/chips/hc_lib.v rtl/vending_structural.v rtl/vending_golden.v tb/tb_system.v"
mkdir -p sim/sim
: > sim/timing_sweep.txt
for P in ${PERIODS:-1000 400 300 250 240 230 220 210 200 190 180 160}; do
  iverilog -g2012 -DTIMING -I tb -P tb_system.PERIOD=$P.0 -P tb_system.N_TXN=1500 -P tb_system.N_CHAOS=30000 \
           -P tb_system.N_TRACE=0 -o sim/tt.vvp $SRC
  (cd sim && vvp -n tt.vvp > tt.log 2>&1) || true
  sv=$(grep -c SETUP-VIOLATION sim/tt.log || true)
  mm=$(grep "lockstep comparisons" sim/tt.log | sed 's/.*= //')
  ok=$(grep -c "ALL TESTS PASSED" sim/tt.log || true)
  echo "$P $sv ${mm:-0} $ok" | tee -a sim/timing_sweep.txt
done
rm -f sim/tt.vvp sim/tt.log
