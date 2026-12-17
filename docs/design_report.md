# Automated Vending Machine Controller with Change Calculation
## Design and verification report

Digital Logic Design project, Shaggar Institute of Technology, 2026
Team: Tarik Sisay, Kenenisa Tamena, Segni Seyoum, Girma Damoz, Yemsrach Mihret

---

## 1. Summary

A vending-machine controller built only from standard 74HC logic: **20 ICs, 99 nets**. It accepts
coins of 5, 10 and 20, sells Water (15), Juice (25) and Biscuit (30), tracks stock, refuses a sale when credit or
stock is insufficient, and returns the exact change (up to 60) on a two-digit seven-segment display.

The circuit is described once, pin by pin, in `design/netlist.py`. Every model is generated from that file:
a structural Verilog netlist of the real chips, a JavaScript chip-level simulator, a Logisim Evolution circuit,
the wiring table and the bill of materials. The design was verified in eight independent ways:

| Method | Result |
|---|---|
| Chip models, exhaustive and random unit tests | 14,026 checks, 0 errors |
| System tests (directed, constrained-random, chaos) | 20 / 20 pass, 0 coverage holes |
| Lockstep with an independent golden model | 232,912 cycles, 0 mismatches |
| Formal equivalence (Yosys SAT, k-induction) | proven for all input sequences, k = 3 |
| Timing: static analysis + timed simulation | critical path 227 ns, f_max = 4.41 MHz |
| Mutation testing (injected wiring faults) | 347 / 347 detectable faults caught (100 %), 37 proven harmless |
| JavaScript simulator vs Verilog | 30,000 cycles, 449,997 comparisons, 0 mismatches |
| Logisim Evolution circuit vs Verilog | 30,000 cycles, 449,997 comparisons, 0 mismatches |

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

| Ref | Part | Block | Function |
|---|---|---|---|
| U1 | 74HC175 | input | Button synchronizer (stage 1) + reset synchronizer stage 1 |
| U2 | 74HC175 | input | Edge detector (stage 2) + reset synchronizer stage 2 |
| U3 | 74HC74 | control | FSM state register: FF1 = VEND, FF2 = DONE |
| U4 | 74HC139 | control | 1: FSM minterm generator (m2 = D·/CLR)   2: product-select decoder |
| U5 | 74HC283 | datapath | Credit adder: SUM = CREDIT + COIN |
| U6 | 74HC283 | datapath | Change subtractor: DIFF = CREDIT + (-PRICE) |
| U7 | 74HC85 | datapath | Payment comparator: CREDIT vs PRICE |
| U8 | 74HC157 | datapath | Register input mux: SUM / DIFF / 0 (sync clear via /E) |
| U9 | 74HC173 | datapath | Credit / change register (accumulator) |
| U20 | 74HC173 | input | Selection register: freezes SEL on the BUY edge and while dispensing |
| U10 | 74HC161 | inventory | Water inventory (holds ~stock, init 5) |
| U11 | 74HC161 | inventory | Juice inventory (holds ~stock, init 3) |
| U12 | 74HC161 | inventory | Biscuit inventory (holds ~stock, init 2) |
| U13 | 74HC04 | glue | Inverters |
| U14 | 74HC00 | glue | Price ROM (decoder+NAND) and FSM next-state DONE |
| U15 | 74HC11 | glue | GO, CLR, CHANGE |
| U16 | 74HC21 | glue | READY, ACCEPT |
| U17 | 74HC27 | glue | NEMPTY, /LD, IDLE_OK |
| U18 | 74HC4511 | display | Tens digit = CREDIT[3:1]  (value*5 div 10) |
| U19 | 74HC4511 | display | Ones digit = 5 if CREDIT[0] else 0 |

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

| Credit | 15 | 20 | 25 | 30 | 35 | 40 | 45 | 50 | 55 | 60 | 65 | 70 | 75 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Water | 0 | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 45 | 50 | 55 | 60 |
| Juice | – | – | 0 | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 45 | 50 |
| Biscuit | – | – | – | 0 | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 45 |

## 8. Timing

Static timing analysis with worst-case 74HC delays (4.5 V):

| # | Arc | Net | Arrival |
|---|---|---|---|
| 1 | U3.CP->Q_2 (74HC74) | D | 44 ns |
| 2 | U4.nE_2->nY1_2 (74HC139) | YW_N | 79 ns |
| 3 | U14.A_1->Y_1 (74HC00) | P0 | 97 ns |
| 4 | U7.B0->QALTB (74HC85) | LT | 152 ns |
| 5 | U13.A_4->Y_4 (74HC04) | GE | 167 ns |
| 6 | U16.D_1->Y_1 (74HC21) | READY | 187 ns |
| 7 | U15.A_1->Y_1 (74HC11) | GO | 207 ns |
| 8 | set-up of | U3.D_1 | 227 ns |

The critical path is **227 ns**, so the logic works up to **4.41 MHz**. The board runs at
about 26.7 Hz, a margin of ×165,198. Timed simulation sweep (full test suite with gate delays, period
→ result): 1000 ns PASS, 400 ns PASS, 300 ns PASS, 250 ns PASS, 240 ns PASS, 230 ns PASS, 220 ns WARN, 210 ns WARN, 200 ns FAIL, 190 ns FAIL, 180 ns FAIL, 160 ns FAIL. This agrees with the static analysis: clean at 230 ns and above, set-up warnings at 220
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
(14,026 checks).

**System testbench** (`tb/tb_system.v`). The structural 20-chip netlist and an independent behavioural
golden model run in lockstep; 15 signals are compared every clock. A scoreboard checks money conservation
(inserted = sold + returned + credit) and that nothing is dispensed without payment. Functional coverage
confirms every credit value 0 to 75 and every change value 0 to 60 occurred.

| Test | Scenario | Result |
|---|---|---|
| T01 | Power-on reset | PASS |
| T02 | Exact payment: Water 15 = 10 + 5 | PASS |
| T03 | Excess payment: Juice 25 with 20 + 10 | PASS |
| T04 | Insufficient credit: Biscuit 30 with 20, top-up | PASS |
| T05 | Cancel with credit = refund | PASS |
| T06 | Out of stock blocks dispensing | PASS |
| T07 | Coin overflow protection (max 75) | PASS |
| T08 | Maximum change: 75 - 15 = 60 | PASS |
| T09 | BUY with no product selected is ignored | PASS |
| T10 | Coin inserted while change is shown is rejected | PASS |
| T11 | BUY + CANCEL together: cancel has priority | PASS |
| T12 | INSERT + CANCEL together: cancel has priority | PASS |
| T13 | INSERT + BUY together: coin counted in change | PASS |
| T14 | Long button hold = one action (edge detect) | PASS |
| T15 | Selection moved after BUY is ignored (race-free) | PASS |
| T16 | RESET during dispensing | PASS |
| T17 | RESET mid-transaction restocks and clears | PASS |
| T18 | Exhaustive change table (every credit x product) | PASS |
| T19 | Random protocol-respecting transactions | PASS |
| T20 | Chaos: random inputs every cycle | PASS |

**Formal proof.** `formal/equiv.ys` builds a miter of the structural netlist and the golden model and
proves with SAT-based k-induction that their outputs can never differ, for every possible input sequence
from reset onward.

**Mutation testing.** 384 faulty circuits were generated, each with one breadboard-style fault:
every chip input stuck at 0 or 1, and every pair of adjacent input pins swapped. The test suite detects
347 of them. The other 37 were each proven formally equivalent to the correct circuit
(for example, swapping the two inputs of an AND gate), so no test could ever detect them: the score is
100 % with 0 real test holes. Mutation testing found one genuine design race in an earlier
version, which led to the selection register U20 (test T15).

**Independent simulators.** The JavaScript chip models used by the web simulator and the Logisim Evolution
circuit (16 chips from Logisim's own TTL library) both replay the Verilog input trace and match it on every
recorded signal for 30,000 cycles.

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

| Qty | Part | Use | Refs |
|---|---|---|---|
| 2 | 74HC175 | Quad D flip-flop, common clock, async clear, Q and /Q | U1, U2 |
| 1 | 74HC74 | Dual D flip-flop with async set/reset | U3 |
| 1 | 74HC139 | Dual 2-to-4 line decoder, active-low outputs | U4 |
| 2 | 74HC283 | 4-bit binary full adder with fast carry | U5, U6 |
| 1 | 74HC85 | 4-bit magnitude comparator | U7 |
| 1 | 74HC157 | Quad 2-input multiplexer with enable (outputs LOW when /E=1) | U8 |
| 2 | 74HC173 | 4-bit D register, load enable, async clear, 3-state | U9, U20 |
| 3 | 74HC161 | 4-bit sync binary counter, sync load, async clear | U10, U11, U12 |
| 1 | 74HC04 | Hex inverter | U13 |
| 1 | 74HC00 | Quad 2-input NAND | U14 |
| 1 | 74HC11 | Triple 3-input AND | U15 |
| 1 | 74HC21 | Dual 4-input AND | U16 |
| 1 | 74HC27 | Triple 3-input NOR | U17 |
| 2 | 74HC4511 | BCD to 7-segment latch/decoder/driver | U18, U19 |
| 1 | NE555 timer | System clock, astable: f = 1.44 / ((RA + 2 RB) C) = 1.44 / ((1 k + 2 × 2.2 k) × 10 µF) = 26.7 Hz. The 37.5 ms period is longer than switch bounce, so sampling the buttons also debounces them | U21 |
| 2 | 7-segment display, common cathode | Credit / change: tens (U18) and ones (U19) | DS1, DS2 |
| 6 | LED, 5 mm | READY green, INSUFFICIENT red, OUT OF STOCK amber, DISPENSE blue, CHANGE yellow, COMPLETE green | D1-D6 |
| 1 | DIP switch, 5 positions | K5, K10, K20 coin value; SEL1, SEL0 product select | SW1 |
| 4 | Push button, momentary | INSERT, BUY, CANCEL / COLLECT, RESET | SB1-SB4 |
| 14 | Resistor 330 Ω | Segment current limit, about 9 mA per segment | R1-R14 |
| 7 | Resistor 1 kΩ | 6 LEDs (about 3 mA, inside the 74HC 4 mA output rating) and 555 RA | R15-R21 |
| 1 | Resistor 2.2 kΩ | 555 RB | R22 |
| 9 | Resistor 10 kΩ | Pull-downs for SW1 (5) and SB1-SB3; pull-up for RESET | R23-R31 |
| 1 | Capacitor 10 µF | 555 timing capacitor | C1 |
| 1 | Capacitor 10 nF | 555 control-voltage pin | C2 |
| 1 | Capacitor 22 µF | Power-on reset: with the 10 kΩ pull-up holds RESET low for about 6 clocks | C3 |
| 21 | Capacitor 100 nF | Decoupling, one at each IC's VCC pin | C4-C24 |
| 1 | Capacitor 100 µF | Bulk decoupling at the supply input | C25 |
| 1 | 5 V supply | Regulated (USB 5 V or 7805), 200 mA is ample | - |
| 4 | Breadboard, 830 points | 21 DIP ICs at about 6 per board, plus displays, LEDs and switches | - |
| 1 | Jumper wire kit | About 300 connections (see docs/wiring_table.md) | - |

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
