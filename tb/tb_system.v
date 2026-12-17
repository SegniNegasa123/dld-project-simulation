// ============================================================================
//  SYSTEM-LEVEL SELF-CHECKING TESTBENCH
//  Automated Vending Machine Controller with Change Calculation
//
//  DUT   : vending_structural  (19 x 74HC chip models, generated netlist)
//  REF   : vending_golden      (behavioural specification model)
//
//  Layers of checking
//   1. LOCKSTEP   - every clock, every output of the chip-level DUT must equal
//                   the golden model (credit, state, LEDs, 7-seg, inventory,
//                   internal strobes GO/ACCEPT/CLR).
//   2. DIRECTED   - 16 scenarios from the project report with explicit
//                   expected values (spec-level assertions on the DUT).
//   3. SCOREBOARD - money conservation + "never dispense when out of stock
//                   or underpaid" invariants during random transactions.
//   4. COVERAGE   - functional coverage bins; the run fails if a bin is missed.
// ============================================================================
`timescale 1ns/1ps
module tb_system;
  parameter real    PERIOD   = 1000.0;     // ns
  parameter integer N_TXN    = 4000;       // random protocol-respecting actions
  parameter integer N_CHAOS  = 200000;     // random-everything cycles
  parameter integer N_TRACE  = 30000;      // cycles written to the trace file
  parameter real    STIM_DLY = 5.0;        // ns after the rising edge

  `include "params.vh"

  // ------------------------------------------------------------ stimulus
  reg CLK = 0, RESET_N = 1;   // power-on reset pulse applied at t=1 ns
  reg BTN_INS = 0, BTN_BUY = 0, BTN_CAN = 0;
  reg K5 = 0, K10 = 0, K20 = 0, SEL1 = 0, SEL0 = 0;
  always #(PERIOD / 2.0) CLK = ~CLK;

  // ------------------------------------------------------------ DUT + REF
  `include "dut_inst.vh"
  wire [3:0] g_credit, g_sw, g_sj, g_sb, g_price;
  wire g_vend, g_done, g_ready, g_insuf, g_oos, g_change, g_accept, g_cancel, g_go;
  wire [6:0] g_seg_t, g_seg_o;
  vending_golden #(.INIT_W(INIT_W), .INIT_J(INIT_J), .INIT_B(INIT_B)) ref_model (
    .CLK(CLK), .RESET_N(RESET_N), .BTN_INS(BTN_INS), .BTN_BUY(BTN_BUY), .BTN_CAN(BTN_CAN),
    .K5(K5), .K10(K10), .K20(K20), .SEL1(SEL1), .SEL0(SEL0),
    .credit(g_credit), .vend(g_vend), .done(g_done), .led_ready(g_ready), .led_insuf(g_insuf),
    .led_oos(g_oos), .led_change(g_change), .seg_t(g_seg_t), .seg_o(g_seg_o),
    .stock_w(g_sw), .stock_j(g_sj), .stock_b(g_sb), .price_now(g_price),
    .accept_now(g_accept), .cancel_now(g_cancel), .go_now(g_go), .sel_now());

  // ------------------------------------------------------------ DUT views
  wire [3:0] credit  = {C3, C2, C1, C0};
  wire [3:0] stock_w = ~{QW3, QW2, QW1, QW0};
  wire [3:0] stock_j = ~{QJ3, QJ2, QJ1, QJ0};
  wire [3:0] stock_b = ~{QB3, QB2, QB1, QB0};
  wire [6:0] seg_t   = {T_g, T_f, T_e, T_d, T_c, T_b, T_a};
  wire [6:0] seg_o   = {O_g, O_f, O_e, O_d, O_c, O_b, O_a};
  wire [1:0] sel     = {SL1, SL0};          // registered selection used by the hardware

  function integer digit(input [6:0] s);
    case (s)
      7'b0111111: digit = 0; 7'b0000110: digit = 1; 7'b1011011: digit = 2; 7'b1001111: digit = 3;
      7'b1100110: digit = 4; 7'b1101101: digit = 5; 7'b1111100: digit = 6; 7'b0000111: digit = 7;
      7'b1111111: digit = 8; 7'b1100111: digit = 9; default: digit = -1;
    endcase
  endfunction
  function integer price_money(input [1:0] p);
    price_money = (p == 1) ? 15 : (p == 2) ? 25 : (p == 3) ? 30 : 0;
  endfunction

  // ------------------------------------------------------------ bookkeeping
  integer errors = 0, lockstep_err = 0, cycles = 0, cmp_count = 0;
  integer test_err_start, n_tests = 0, n_pass = 0;
  integer flog, ftrace, fmark;
  reg [8*48-1:0] test_name;
  real t_start;
  reg tracing = 1;
  integer traced = 0;

  task fail(input [8*120-1:0] msg);
    begin
      errors = errors + 1;
      if (errors <= 40) $display("    ** ERROR @%0t: %0s", $time, msg);
    end
  endtask

  // =========================================================== 1. LOCKSTEP
  reg [1023:0] why;
  always @(posedge CLK) begin
    cycles = cycles + 1;
    if (cycles > 2) begin                      // skip power-on settling (2 clocks)
    cmp_count = cmp_count + 1;
    if (credit   !== g_credit) begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP credit"); end
    if (V        !== g_vend)   begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP VEND state"); end
    if (D        !== g_done)   begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP DONE state"); end
    if (READY    !== g_ready)  begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP READY LED"); end
    if (LT       !== g_insuf)  begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP INSUFFICIENT LED"); end
    if (EMPTY    !== g_oos)    begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP OUT-OF-STOCK LED"); end
    if (CHANGE   !== g_change) begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP CHANGE LED"); end
    if (seg_t    !== g_seg_t)  begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP tens display"); end
    if (seg_o    !== g_seg_o)  begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP ones display"); end
    if (stock_w  !== g_sw)     begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP Water stock"); end
    if (stock_j  !== g_sj)     begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP Juice stock"); end
    if (stock_b  !== g_sb)     begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP Biscuit stock"); end
    if (ACCEPT   !== g_accept) begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP ACCEPT strobe"); end
    if (CLR      !== g_cancel) begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP CLR strobe"); end
    if (GO       !== g_go)     begin lockstep_err = lockstep_err + 1; fail("LOCKSTEP GO strobe"); end
    end
    if (tracing && traced < N_TRACE) begin
      // inputs applied in this cycle | pre-edge outputs
      $fdisplay(ftrace, "%b%b%b%b%b%b%b%b%b %h %b%b %b%b%b%b%b%b %b%b%b%b %h %h %h %b %b %b %b %h %h %b%b%b%b %b%b%b",
        RESET_N, BTN_INS, BTN_BUY, BTN_CAN, K5, K10, K20, SEL1, SEL0,
        credit, V, D, READY, LT, EQ, GT, EMPTY, CHANGE, GO, ACCEPT, CLR, LD_N,
        {QW3, QW2, QW1, QW0}, {QJ3, QJ2, QJ1, QJ0}, {QB3, QB2, QB1, QB0}, seg_t, seg_o,
        {S_INS, S_BUY, S_CAN}, {NP_INS, NP_BUY, NP_CAN}, {DIFF3, DIFF2, DIFF1, DIFF0},
        {SUM3, SUM2, SUM1, SUM0}, OVF, NBORROW, SEL_OK, RST_SYNC, P2, P1, P0);
      traced = traced + 1;
    end
  end

  // ======================================================= 3. SCOREBOARD
  integer m_in = 0, m_spent = 0, m_refund = 0, m_change = 0, m_reset_loss = 0;
  integer sold_w = 0, sold_j = 0, sold_b = 0, vend_count = 0;
  reg scoreboard_on = 0;
  reg [3:0] st_pre;
  always @(posedge CLK) if (RESET_N) begin
    if (ACCEPT) m_in = m_in + 5 * (K5 + 2 * K10 + 4 * K20);
    if (V) begin
      vend_count = vend_count + 1;
      m_spent = m_spent + price_money(sel);
      st_pre = (sel == 1) ? stock_w : (sel == 2) ? stock_j : (sel == 3) ? stock_b : 4'd0;
      if (scoreboard_on) begin
        if (sel == 0) fail("SCOREBOARD: dispensed with no product selected");
        if (credit * 5 < price_money(sel)) fail("SCOREBOARD: dispensed with insufficient credit");
        if (st_pre == 0) fail("SCOREBOARD: dispensed an out-of-stock product");
      end
      if (sel == 1) sold_w = sold_w + 1; else if (sel == 2) sold_j = sold_j + 1; else if (sel == 3) sold_b = sold_b + 1;
    end
    if (CLR && !D) m_refund = m_refund + 5 * credit;
    if (CLR &&  D) m_change = m_change + 5 * credit;
  end
  always @(negedge RESET_N) begin
    m_reset_loss = m_reset_loss + 5 * credit;
  end
  always @(negedge CLK) if (scoreboard_on && RESET_N)
    if (m_in != m_spent + m_refund + m_change + m_reset_loss + 5 * credit)
      fail("SCOREBOARD: money not conserved (in != spent+refund+change+credit)");

  // ======================================================= 4. COVERAGE
  integer cov_coin5 = 0, cov_coin10 = 0, cov_coin20 = 0, cov_ovf = 0, cov_busy_coin = 0;
  integer cov_buy_insuf = 0, cov_buy_oos = 0, cov_buy_nosel = 0;
  integer cov_exact[1:3], cov_excess[1:3], cov_zero[1:3];
  integer cov_refund = 0, cov_cancel0 = 0, cov_collect_chg = 0, cov_collect_exact = 0;
  integer cov_buy_can = 0, cov_ins_can = 0, cov_ins_buy = 0, cov_long_hold = 0;
  integer cov_credit[0:15], cov_change_val[0:15];
  integer cov_t_iv = 0, cov_t_vd = 0, cov_t_di = 0, cov_t_dd = 0, cov_reset_mid = 0;
  integer ci;
  initial for (ci = 0; ci < 16; ci = ci + 1) begin cov_credit[ci] = 0; cov_change_val[ci] = 0; end
  initial for (ci = 1; ci < 4; ci = ci + 1) begin cov_exact[ci] = 0; cov_excess[ci] = 0; cov_zero[ci] = 0; end
  wire ins_p = S_INS & NP_INS, buy_p = S_BUY & NP_BUY, can_p = S_CAN & NP_CAN;
  always @(posedge CLK) if (RESET_N && RST_N_SYNC) begin
    cov_credit[credit] = cov_credit[credit] + 1;
    if (ACCEPT && K5 && !K10 && !K20) cov_coin5 = cov_coin5 + 1;
    if (ACCEPT && K10 && !K5 && !K20) cov_coin10 = cov_coin10 + 1;
    if (ACCEPT && K20 && !K5 && !K10) cov_coin20 = cov_coin20 + 1;
    if (ins_p && !V && !D && !can_p && OVF) cov_ovf = cov_ovf + 1;
    if (ins_p && D) cov_busy_coin = cov_busy_coin + 1;
    if (buy_p && !V && !D && !can_p && sel != 0 && LT && !EMPTY) cov_buy_insuf = cov_buy_insuf + 1;
    if (buy_p && !V && !D && !can_p && EMPTY) cov_buy_oos = cov_buy_oos + 1;
    if (buy_p && !V && !D && sel == 0) cov_buy_nosel = cov_buy_nosel + 1;
    if (V && sel != 0) begin
      if (EQ) cov_exact[sel] = cov_exact[sel] + 1;
      if (GT) cov_excess[sel] = cov_excess[sel] + 1;
    end
    if (D && !V) cov_change_val[credit] = cov_change_val[credit] + 1;
    if (CLR && !D && credit != 0) cov_refund = cov_refund + 1;
    if (CLR && !D && credit == 0) cov_cancel0 = cov_cancel0 + 1;
    if (CLR && D && credit != 0) cov_collect_chg = cov_collect_chg + 1;
    if (CLR && D && credit == 0) cov_collect_exact = cov_collect_exact + 1;
    if (buy_p && can_p && !D) cov_buy_can = cov_buy_can + 1;
    if (ins_p && can_p && !D) cov_ins_can = cov_ins_can + 1;
    if (ins_p && buy_p && GO && ACCEPT) cov_ins_buy = cov_ins_buy + 1;
    if (GO) cov_t_iv = cov_t_iv + 1;
    if (V) cov_t_vd = cov_t_vd + 1;
    if (D && CLR) cov_t_di = cov_t_di + 1;
    if (D && !CLR) cov_t_dd = cov_t_dd + 1;
    if (stock_w == 0) cov_zero[1] = cov_zero[1] + 1;
    if (stock_j == 0) cov_zero[2] = cov_zero[2] + 1;
    if (stock_b == 0) cov_zero[3] = cov_zero[3] + 1;
  end

  // ======================================================= stimulus tasks
  // inputs change STIM_DLY after the rising edge (synchronous environment):
  // gives input paths a whole clock period, like real quasi-static switches
  task stim_edge; begin @(posedge CLK); #(STIM_DLY); end endtask
  task tick(input integer n); repeat (n) stim_edge; endtask
  task set_coin(input integer money);
    begin K5 = (money == 5); K10 = (money == 10); K20 = (money == 20); end
  endtask
  task set_sel(input integer p); begin {SEL1, SEL0} = p; tick(2); end endtask
  // which: bit0 INS, bit1 BUY, bit2 CANCEL  (several bits = simultaneous press)
  task press(input integer which, input integer hold);
    begin
      stim_edge;
      BTN_INS = which[0]; BTN_BUY = which[1]; BTN_CAN = which[2];
      tick(hold);
      BTN_INS = 0; BTN_BUY = 0; BTN_CAN = 0;
      tick(4);
    end
  endtask
  task insert(input integer money); begin set_coin(money); tick(1); press(1, 3); set_coin(0); end endtask
  task buy;     press(2, 3); endtask
  task cancel;  press(4, 3); endtask
  task do_reset; begin stim_edge; RESET_N = 0; tick(3); RESET_N = 1; tick(4); end endtask

  // ======================================================= expectations
  task expect_money(input integer money);
    begin
      if (credit * 5 != money) begin $sformat(why, "credit = %0d, expected %0d", credit * 5, money); fail(why); end
      if (digit(seg_t) * 10 + digit(seg_o) != money) begin
        $sformat(why, "display shows %0d%0d, expected %0d", digit(seg_t), digit(seg_o), money); fail(why); end
    end
  endtask
  task expect_leds(input r, input i, input o, input c, input d);
    if ({READY, LT, EMPTY, CHANGE, D} !== {r, i, o, c, d}) begin
      $sformat(why, "LEDs READY/INSUF/OOS/CHANGE/DONE = %b%b%b%b%b, expected %b%b%b%b%b",
               READY, LT, EMPTY, CHANGE, D, r, i, o, c, d);
      fail(why);
    end
  endtask
  task expect_stock(input integer w, input integer j, input integer b);
    if (stock_w != w || stock_j != j || stock_b != b) begin
      $sformat(why, "stock W/J/B = %0d/%0d/%0d, expected %0d/%0d/%0d", stock_w, stock_j, stock_b, w, j, b);
      fail(why);
    end
  endtask
  task expect_idle; if (V || D) fail("expected IDLE state"); endtask
  task expect_vends(input integer n); if (vend_count != n) begin
    $sformat(why, "dispense count = %0d, expected %0d", vend_count, n); fail(why); end endtask

  task begin_test(input [8*48-1:0] name);
    begin
      test_name = name; test_err_start = errors; n_tests = n_tests + 1;
      t_start = $realtime;
      $display("  [T%02d] %0s", n_tests, name);
    end
  endtask
  task end_test;
    begin
      if (errors == test_err_start) n_pass = n_pass + 1;
      $display("        -> %s", errors == test_err_start ? "PASS" : "FAIL");
      $fdisplay(fmark, "T%02d|%0s|%0.0f|%0.0f|%s", n_tests, test_name, t_start, $realtime,
                errors == test_err_start ? "PASS" : "FAIL");
    end
  endtask

  // ======================================================= main sequence
  integer k, c, p, units, v0, n_vend0, act, r, hold, w;
  integer chg_table[1:3][0:15];
  initial begin
    flog   = $fopen("sim/system_summary.txt", "w");
    ftrace = $fopen("sim/trace.txt", "w");
    fmark  = $fopen("sim/test_marks.txt", "w");
    $dumpfile("sim/directed.vcd");
    $dumpvars(0, tb_system);
    $display("==============================================================");
    $display(" SYSTEM VERIFICATION - chip-level netlist vs golden model");
    $display(" clock period %0.0f ns, initial stock W/J/B = %0d/%0d/%0d", PERIOD, INIT_W, INIT_J, INIT_B);
    $display("==============================================================");
    $display(" DIRECTED SCENARIOS");

    begin_test("Power-on reset");
      #1 RESET_N = 0; tick(3); RESET_N = 1; tick(4);
      expect_idle; expect_money(0); expect_stock(INIT_W, INIT_J, INIT_B); expect_leds(0, 0, 0, 0, 0);
    end_test;

    begin_test("Exact payment: Water 15 = 10 + 5");
      set_sel(1); expect_leds(0, 1, 0, 0, 0);
      insert(10); expect_money(10); expect_leds(0, 1, 0, 0, 0);
      insert(5);  expect_money(15); expect_leds(1, 0, 0, 0, 0);
      v0 = vend_count; buy; expect_vends(v0 + 1);
      expect_money(0); expect_leds(0, 0, 0, 0, 1); expect_stock(INIT_W - 1, INIT_J, INIT_B);
      cancel; expect_idle; expect_money(0);
    end_test;

    begin_test("Excess payment: Juice 25 with 20 + 10");
      set_sel(2); insert(20); insert(10); expect_money(30); expect_leds(1, 0, 0, 0, 0);
      v0 = vend_count; buy; expect_vends(v0 + 1);
      expect_money(5); expect_leds(0, 0, 0, 1, 1); expect_stock(INIT_W - 1, INIT_J - 1, INIT_B);
      cancel; expect_idle; expect_money(0);
    end_test;

    begin_test("Insufficient credit: Biscuit 30 with 20, top-up");
      set_sel(3); insert(20); expect_money(20); expect_leds(0, 1, 0, 0, 0);
      v0 = vend_count; buy; expect_vends(v0); expect_idle; expect_money(20);
      insert(10); expect_money(30); expect_leds(1, 0, 0, 0, 0);
      buy; expect_vends(v0 + 1); expect_money(0); expect_stock(INIT_W - 1, INIT_J - 1, INIT_B - 1);
      cancel;
    end_test;

    begin_test("Cancel with credit = refund");
      set_sel(1); insert(20); insert(20); expect_money(40);
      v0 = vend_count; k = m_refund; cancel;
      expect_idle; expect_money(0); expect_vends(v0);
      if (m_refund - k != 40) fail("refund amount != 40");
      expect_stock(INIT_W - 1, INIT_J - 1, INIT_B - 1);
    end_test;

    begin_test("Out of stock blocks dispensing");
      set_sel(3); insert(20); insert(10); buy; cancel;          // last Biscuit
      expect_stock(INIT_W - 1, INIT_J - 1, 0); expect_leds(0, 1, 1, 0, 0);
      insert(20); insert(20); expect_money(40); expect_leds(0, 0, 1, 0, 0);
      v0 = vend_count; buy; expect_vends(v0); expect_idle; expect_money(40);
      set_sel(1); expect_leds(1, 0, 0, 0, 0);                  // Water still available
      cancel; expect_money(0);
    end_test;

    begin_test("Coin overflow protection (max 75)");
      set_sel(0); insert(20); insert(20); insert(20); expect_money(60);
      insert(20); expect_money(60);                             // 80 > 75 rejected
      insert(10); expect_money(70); insert(5); expect_money(75);
      insert(5);  expect_money(75);                             // rejected
    end_test;

    begin_test("Maximum change: 75 - 15 = 60");
      set_sel(1); v0 = vend_count; buy; expect_vends(v0 + 1);
      expect_money(60); expect_leds(0, 0, 0, 1, 1);
      if (seg_t !== 7'b1111100) fail("tens digit should be the 4511 tail-less 6");
      cancel; expect_money(0);
    end_test;

    begin_test("BUY with no product selected is ignored");
      set_sel(0); insert(10); v0 = vend_count; buy; expect_vends(v0); expect_idle; expect_money(10);
      cancel;
    end_test;

    begin_test("Coin inserted while change is shown is rejected");
      set_sel(2); insert(20); insert(10); buy; expect_money(5);
      insert(20); expect_money(5); expect_leds(0, 0, 0, 1, 1);
      cancel; expect_idle; expect_money(0);
    end_test;

    begin_test("BUY + CANCEL together: cancel has priority");
      set_sel(1); insert(20); v0 = vend_count;
      press(6, 3); expect_vends(v0); expect_idle; expect_money(0);
    end_test;

    begin_test("INSERT + CANCEL together: cancel has priority");
      set_sel(1); insert(10); set_coin(20); tick(1); press(5, 3); set_coin(0);
      expect_idle; expect_money(0);
    end_test;

    begin_test("INSERT + BUY together: coin counted in change");
      set_sel(1); insert(10); insert(5); set_coin(20); tick(1); v0 = vend_count;
      press(3, 3); set_coin(0); expect_vends(v0 + 1); expect_money(20); cancel;
    end_test;

    begin_test("Long button hold = one action (edge detect)");
      set_sel(0); set_coin(10); tick(1); press(1, 25); set_coin(0); expect_money(10);
      cov_long_hold = cov_long_hold + 1; cancel;
    end_test;

    begin_test("Selection moved after BUY is ignored (race-free)");
      set_sel(1); insert(20); v0 = vend_count;
      stim_edge; BTN_BUY = 1;
      k = 0;
      while (!GO && k < 10) begin @(posedge CLK); #(PERIOD * 0.6); k = k + 1; end
      {SEL1, SEL0} = 2'd3;                 // flip to Biscuit inside the GO cycle
      tick(3); BTN_BUY = 0; tick(4);
      expect_vends(v0 + 1); expect_money(5);  // charged Water (15), not Biscuit
      expect_stock(INIT_W - 4, INIT_J - 2, 0);
      cancel;
    end_test;

    begin_test("RESET during dispensing");
      set_sel(1); insert(20); v0 = vend_count;
      stim_edge; BTN_BUY = 1;
      k = 0;
      while (!V && k < 10) begin @(posedge CLK); #(PERIOD * 0.3); k = k + 1; end
      RESET_N = 0; BTN_BUY = 0; tick(3); RESET_N = 1; tick(4);
      expect_idle; expect_money(0); expect_stock(INIT_W, INIT_J, INIT_B);
    end_test;

    begin_test("RESET mid-transaction restocks and clears");
      set_sel(2); insert(20); cov_reset_mid = cov_reset_mid + 1;
      do_reset; expect_idle; expect_money(0); expect_stock(INIT_W, INIT_J, INIT_B);
    end_test;

    begin_test("Exhaustive change table (every credit x product)");
      for (p = 1; p <= 3; p = p + 1) begin
        for (c = 0; c < 16; c = c + 1) chg_table[p][c] = -1;
        for (c = price_money(p) / 5; c <= 15; c = c + 1) begin
          do_reset; set_sel(p);
          units = c;
          while (units >= 4) begin insert(20); units = units - 4; end
          if (units >= 2) begin insert(10); units = units - 2; end
          if (units >= 1) begin insert(5); units = units - 1; end
          expect_money(c * 5);
          v0 = vend_count; buy; expect_vends(v0 + 1);
          chg_table[p][c] = credit * 5;
          expect_money(c * 5 - price_money(p));
          expect_leds(0, 0, 0, c * 5 > price_money(p), 1);
          cancel;
        end
      end
      $display("        credit :  15  20  25  30  35  40  45  50  55  60  65  70  75");
      for (p = 1; p <= 3; p = p + 1) begin
        $write("        %-7s:", p == 1 ? "Water" : p == 2 ? "Juice" : "Biscuit");
        for (c = 3; c <= 15; c = c + 1)
          if (chg_table[p][c] < 0) $write("   -"); else $write(" %3d", chg_table[p][c]);
        $write("\n");
      end
    end_test;

    $dumpoff;

    // ---------------------------------------------------------- random
    $display(" CONSTRAINED-RANDOM TRANSACTIONS (%0d actions, scoreboard on)", N_TXN);
    begin_test("Random protocol-respecting transactions");
      do_reset; scoreboard_on = 1;
      for (k = 0; k < N_TXN; k = k + 1) begin
        act = $urandom % 100;
        if (act < 40) begin                              // insert a coin
          r = $urandom % 10;
          set_coin(r < 4 ? 5 : r < 7 ? 10 : 20);
          if (r == 9) begin K5 = $urandom; K10 = $urandom; K20 = $urandom; end
          tick(1); hold = 1 + $urandom % 6; press(1, hold); set_coin(0);
        end
        else if (act < 55) set_sel($urandom % 4);
        else if (act < 75) press(2, 1 + $urandom % 4);     // buy
        else if (act < 87) press(4, 1 + $urandom % 4);     // cancel / collect
        else if (act < 97) begin                          // simultaneous presses
          set_coin(($urandom % 3 == 0) ? 5 : ($urandom % 2) ? 10 : 20); tick(1);
          press(1 + $urandom % 7, 1 + $urandom % 3); set_coin(0);
        end
        else tick(1 + $urandom % 20);                     // idle time
      end
      scoreboard_on = 0;
      $display("        cumulative: sold W/J/B = %0d/%0d/%0d, money in %0d = spent %0d + refunds %0d + change %0d + credit %0d",
               sold_w, sold_j, sold_b, m_in, m_spent, m_refund, m_change, 5 * credit);
    end_test;

    $display(" CHAOS STRESS (%0d cycles, all inputs random incl. RESET, lockstep only)", N_CHAOS);
    begin_test("Chaos: random inputs every cycle");
      for (k = 0; k < N_CHAOS; k = k + 1) begin
        stim_edge;
        r = $urandom;
        if (r[3:0] == 0) BTN_INS = ~BTN_INS;
        if (r[7:4] == 0) BTN_BUY = ~BTN_BUY;
        if (r[11:8] == 0) BTN_CAN = ~BTN_CAN;
        if (r[15:12] == 0) {K20, K10, K5} = $urandom;
        if (r[19:16] == 0) {SEL1, SEL0} = $urandom;
        RESET_N = (r[31:21] != 0);                       // ~1 in 2048 cycles
        if (!RESET_N) cov_reset_mid = cov_reset_mid + 1;
      end
      RESET_N = 1; BTN_INS = 0; BTN_BUY = 0; BTN_CAN = 0; tick(5);
    end_test;

    // ---------------------------------------------------------- coverage
    $display("--------------------------------------------------------------");
    $display(" FUNCTIONAL COVERAGE");
    w = 0;
    `define COV(name, val) begin $display("   %-44s %7d  %s", name, val, (val) > 0 ? "hit" : "** MISSED **"); if ((val) == 0) w = w + 1; end
    `COV("coin 5 accepted", cov_coin5)
    `COV("coin 10 accepted", cov_coin10)
    `COV("coin 20 accepted", cov_coin20)
    `COV("coin rejected: overflow > 75", cov_ovf)
    `COV("coin rejected: change being shown", cov_busy_coin)
    `COV("BUY refused: insufficient credit", cov_buy_insuf)
    `COV("BUY refused: out of stock", cov_buy_oos)
    `COV("BUY refused: no selection", cov_buy_nosel)
    `COV("Water sold, exact payment", cov_exact[1])
    `COV("Water sold, excess payment", cov_excess[1])
    `COV("Juice sold, exact payment", cov_exact[2])
    `COV("Juice sold, excess payment", cov_excess[2])
    `COV("Biscuit sold, exact payment", cov_exact[3])
    `COV("Biscuit sold, excess payment", cov_excess[3])
    `COV("Water stock reached 0", cov_zero[1])
    `COV("Juice stock reached 0", cov_zero[2])
    `COV("Biscuit stock reached 0", cov_zero[3])
    `COV("cancel with credit (refund)", cov_refund)
    `COV("cancel with zero credit", cov_cancel0)
    `COV("collect change > 0", cov_collect_chg)
    `COV("collect after exact payment", cov_collect_exact)
    `COV("simultaneous BUY + CANCEL", cov_buy_can)
    `COV("simultaneous INSERT + CANCEL", cov_ins_can)
    `COV("simultaneous INSERT + BUY (both executed)", cov_ins_buy)
    `COV("FSM IDLE->VEND", cov_t_iv)
    `COV("FSM VEND->DONE", cov_t_vd)
    `COV("FSM DONE->IDLE", cov_t_di)
    `COV("FSM DONE hold", cov_t_dd)
    `COV("reset during operation", cov_reset_mid)
    `COV("long button hold", cov_long_hold)
    for (ci = 0; ci < 16; ci = ci + 1) if (cov_credit[ci] == 0) begin
      $display("   credit value %0d never reached  ** MISSED **", ci * 5); w = w + 1; end
    for (ci = 0; ci <= 12; ci = ci + 1) if (cov_change_val[ci] == 0) begin
      $display("   change value %0d never produced  ** MISSED **", ci * 5); w = w + 1; end
    $display("   all 16 credit values 0..75 reached        : %s", w == 0 ? "yes" : "no");
    $display("   all 13 change values 0..60 produced       : %s", w == 0 ? "yes" : "no");
    if (w) fail("coverage holes");

    $display("--------------------------------------------------------------");
    $display(" SUMMARY");
    $display("   tests passed            : %0d / %0d", n_pass, n_tests);
    $display("   clock cycles simulated  : %0d", cycles);
    $display("   lockstep comparisons    : %0d cycles x 15 signals, mismatches = %0d", cmp_count, lockstep_err);
    $display("   coverage holes          : %0d", w);
    $display("   TOTAL ERRORS            : %0d", errors);
    $display("   RESULT                  : %s", (errors == 0 && n_pass == n_tests) ? "*** ALL TESTS PASSED ***" : "*** FAILED ***");
    $display("==============================================================");
    $fdisplay(flog, "tests=%0d pass=%0d cycles=%0d lockstep_mismatch=%0d coverage_holes=%0d errors=%0d",
              n_tests, n_pass, cycles, lockstep_err, w, errors);
    $fclose(flog); $fclose(ftrace); $fclose(fmark);
    $finish;
  end
endmodule
