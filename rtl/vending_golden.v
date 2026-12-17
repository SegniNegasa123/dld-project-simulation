// ============================================================================
//  GOLDEN REFERENCE MODEL  (behavioural, written from the specification only)
//  Automated Vending Machine Controller with Change Calculation
//
//  This model knows nothing about chips, one's-complement counters, decoder
//  tricks or NAND/NOR glue logic. It describes WHAT the machine must do in
//  plain arithmetic. The chip-level netlist (vending_structural.v) is checked
//  against it cycle by cycle in simulation and proven equivalent formally.
//
//  Spec (all money in units of 5):
//   - Coins 5/10/20 = 1/2/4 units; prices Water 3, Juice 5, Biscuit 6 units.
//   - Buttons are sampled on CLK (2 flip-flop stages); each press = 1 action.
//   - The product selection is sampled while idle and frozen from BUY to DONE.
//   - IDLE : INSERT adds the coin unless credit would exceed 15 units (75).
//            BUY dispenses if a product is selected, in stock, credit>=price.
//            CANCEL clears the credit (refund). CANCEL has priority.
//   - VEND : 1 clock: dispense, stock-1, credit <- credit - price (= change).
//   - DONE : change shown; CANCEL/COLLECT pays it out and returns to IDLE.
//   - RESET: async; restocks the inventory to its initial values.
// ============================================================================
`timescale 1ns/1ps
module vending_golden #(
  parameter [3:0] INIT_W = 4'd5,
  parameter [3:0] INIT_J = 4'd3,
  parameter [3:0] INIT_B = 4'd2
)(
  input  wire       CLK, RESET_N,
  input  wire       BTN_INS, BTN_BUY, BTN_CAN,
  input  wire       K5, K10, K20,
  input  wire       SEL1, SEL0,
  output reg  [3:0] credit,
  output wire       vend, done,
  output wire       led_ready, led_insuf, led_oos, led_change,
  output wire [6:0] seg_t, seg_o,          // {g,f,e,d,c,b,a}
  output reg  [3:0] stock_w, stock_j, stock_b,
  output wire [3:0] price_now,
  output wire       accept_now, cancel_now, go_now,
  output wire [1:0] sel_now
);
  // ------------------------------------------------------------ inputs
  reg [2:0] smp1, smp2;            // {CAN,BUY,INS} sampled twice
  reg       rs1, rs2;              // reset release synchronizer
  always @(posedge CLK or negedge RESET_N)
    if (!RESET_N) begin smp1 <= 3'b000; smp2 <= 3'b000; rs1 <= 1'b0; rs2 <= 1'b0; end
    else begin smp1 <= {BTN_CAN, BTN_BUY, BTN_INS}; smp2 <= smp1; rs1 <= 1'b1; rs2 <= rs1; end
  wire ins_p = smp1[0] & ~smp2[0];
  wire buy_p = smp1[1] & ~smp2[1];
  wire can_p = smp1[2] & ~smp2[2];
  wire rst_sync = ~rs2;

  // ------------------------------------------------------------ state
  localparam [1:0] S_IDLE = 2'd0, S_VEND = 2'd1, S_DONE = 2'd2;
  reg [1:0] state;
  assign vend = (state == S_VEND);
  assign done = (state == S_DONE);

  // ------------------------------------------------------------ product/price
  // The selection is registered every clock while idle, and FROZEN on the
  // clock edge that accepts BUY and during dispensing, so a selection switch
  // moved after BUY can never change the product or the price charged.
  reg  [1:0] sel;
  wire       go;
  function [3:0] price_of(input [1:0] s);
    case (s) 2'd1: price_of = 4'd3; 2'd2: price_of = 4'd5; 2'd3: price_of = 4'd6;
             default: price_of = 4'd0; endcase
  endfunction
  // the price unit is switched off while the change is being presented
  wire [3:0] price = done ? 4'd0 : price_of(sel);
  assign price_now = price;

  reg [3:0] stock_sel;
  always @* case (sel) 2'd1: stock_sel = stock_w; 2'd2: stock_sel = stock_j;
                       2'd3: stock_sel = stock_b; default: stock_sel = 4'd1; endcase

  wire [3:0] coin   = (K5 ? 4'd1 : 4'd0) + (K10 ? 4'd2 : 4'd0) + (K20 ? 4'd4 : 4'd0);
  wire [4:0] newsum = {1'b0, credit} + {1'b0, coin};

  wire cancel   = can_p && !vend;                         // too late once dispensing
  wire idle_ok  = (state == S_IDLE) && !cancel;
  wire empty    = !done && (sel != 2'd0) && (stock_sel == 4'd0);
  wire ready    = idle_ok && (sel != 2'd0) && !empty && (credit >= price);
  assign go     = ready && buy_p;
  assign sel_now = sel;
  wire accept   = idle_ok && ins_p && (newsum <= 5'd15);
  assign accept_now = accept;
  assign cancel_now = cancel;
  assign go_now     = go;

  always @(posedge CLK or posedge rst_sync)
    if (rst_sync) sel <= 2'd0;
    else if (!vend && !go) sel <= {SEL1, SEL0};

  always @(posedge CLK or negedge RESET_N)
    if (!RESET_N) state <= S_IDLE;
    else case (state)
      S_IDLE: if (go) state <= S_VEND;
      S_VEND: state <= S_DONE;
      S_DONE: if (cancel) state <= S_IDLE;
      default: state <= S_DONE;
    endcase

  // ------------------------------------------------------------ credit
  always @(posedge CLK or posedge rst_sync)
    if (rst_sync)     credit <= 4'd0;
    else if (cancel)  credit <= 4'd0;                  // refund / collect change
    else if (vend)    credit <= credit - price;        // change = credit - price
    else if (accept)  credit <= newsum[3:0];

  // ------------------------------------------------------------ inventory
  always @(posedge CLK)
    if (!rs2) begin stock_w <= INIT_W; stock_j <= INIT_J; stock_b <= INIT_B; end
    else if (vend) case (sel)
      2'd1: stock_w <= stock_w - 4'd1;
      2'd2: stock_j <= stock_j - 4'd1;
      2'd3: stock_b <= stock_b - 4'd1;
      default: ;
    endcase

  // ------------------------------------------------------------ indicators
  assign led_ready  = ready;
  assign led_insuf  = (credit < price);
  assign led_oos    = empty;
  assign led_change = done && (credit != 4'd0);

  // ------------------------------------------------------------ display
  // shows the money value (credit*5) as two decimal digits
  wire [6:0] value = credit * 7'd5;
  wire [3:0] tens  = value / 7'd10;
  wire [3:0] ones  = value % 7'd10;
  function [6:0] seg7(input [3:0] d);   // 4511 font (tail-less 6 and 9)
    case (d)
      0: seg7 = 7'b0111111; 1: seg7 = 7'b0000110; 2: seg7 = 7'b1011011; 3: seg7 = 7'b1001111;
      4: seg7 = 7'b1100110; 5: seg7 = 7'b1101101; 6: seg7 = 7'b1111100; 7: seg7 = 7'b0000111;
      8: seg7 = 7'b1111111; 9: seg7 = 7'b1100111; default: seg7 = 7'b0000000;
    endcase
  endfunction
  assign seg_t = seg7(tens);
  assign seg_o = seg7(ones);
endmodule
