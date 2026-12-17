// ============================================================================
//  FORMAL EQUIVALENCE MITER
//  Drives the chip-level netlist and the golden specification model with the
//  SAME arbitrary inputs. 'mismatch' is 1 if any observable output differs.
//  Yosys proves (SAT k-induction) that mismatch can never become 1 after reset.
// ============================================================================
module equiv_top(input CLK, RESET_N, BTN_INS, BTN_BUY, BTN_CAN, K5, K10, K20, SEL1, SEL0,
                 output mismatch);
  `include "dut_inst.vh"
  wire [3:0] g_credit, g_sw, g_sj, g_sb, g_price;
  wire g_vend, g_done, g_ready, g_insuf, g_oos, g_change, g_accept, g_cancel, g_go;
  wire [6:0] g_seg_t, g_seg_o;
  wire [1:0] g_sel;
  vending_golden #(.INIT_W(4'd5), .INIT_J(4'd3), .INIT_B(4'd2)) ref_model (
    .CLK(CLK), .RESET_N(RESET_N), .BTN_INS(BTN_INS), .BTN_BUY(BTN_BUY), .BTN_CAN(BTN_CAN),
    .K5(K5), .K10(K10), .K20(K20), .SEL1(SEL1), .SEL0(SEL0),
    .credit(g_credit), .vend(g_vend), .done(g_done), .led_ready(g_ready), .led_insuf(g_insuf),
    .led_oos(g_oos), .led_change(g_change), .seg_t(g_seg_t), .seg_o(g_seg_o),
    .stock_w(g_sw), .stock_j(g_sj), .stock_b(g_sb), .price_now(g_price),
    .accept_now(g_accept), .cancel_now(g_cancel), .go_now(g_go), .sel_now(g_sel));
  assign mismatch =
      ({C3, C2, C1, C0} != g_credit) | (V != g_vend) | (D != g_done)
    | (READY != g_ready) | (LT != g_insuf) | (EMPTY != g_oos) | (CHANGE != g_change)
    | ({T_g, T_f, T_e, T_d, T_c, T_b, T_a} != g_seg_t)
    | ({O_g, O_f, O_e, O_d, O_c, O_b, O_a} != g_seg_o)
    | (~{QW3, QW2, QW1, QW0} != g_sw) | (~{QJ3, QJ2, QJ1, QJ0} != g_sj) | (~{QB3, QB2, QB1, QB0} != g_sb)
    | (ACCEPT != g_accept) | (CLR != g_cancel) | (GO != g_go) | ({SL1, SL0} != g_sel);
endmodule
