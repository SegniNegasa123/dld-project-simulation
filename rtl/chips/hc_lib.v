// ============================================================================
//  74HC-series chip library  (behavioural models of the real ICs)
//  Automated Vending Machine Controller - DLD project
//
//  * Port names follow the netlist (design/netlist.py); physical pin numbers
//    are listed next to each port.
//  * Compile with  +define+TIMING  for a timing simulation: every output
//    then carries a conservative worst-case propagation delay (ns, VCC=4.5 V
//    order of magnitude) and every flip-flop checks its set-up time.
//  * Compile with  +define+FORMAL  for Yosys formal equivalence (removes
//    3-state outputs and transparent latches that are tied off in this design).
// ============================================================================
`timescale 1ns/1ps

`ifdef TIMING
  `define TPD(x) #(x)
`else
  `define TPD(x)
`endif

`ifdef TIMING
// Set-up time monitor used by every edge-triggered chip
module tsu_check #(parameter W = 1, parameter real TSU = 20.0, parameter NAME = "FF")
                  (input CP, input EN, input [W-1:0] D);
  // EN = 0 while the flip-flop is held by its asynchronous clear/set: the
  // data inputs are then don't-care, so no set-up requirement applies.
  realtime last_change = -1.0e9;
  always @(D) last_change = $realtime;
  always @(posedge CP)
    if (EN && $realtime > 2000.0 && $realtime - last_change < TSU)   // ignore power-on
      $display("SETUP-VIOLATION %0s at %0t ns: data changed %0.1f ns before clock (tSU=%0.1f)",
               NAME, $time, $realtime - last_change, TSU);
endmodule
`endif

// ---------------------------------------------------------------------------
// 1-bit full adder (gate level) - building block of the 74HC283 model
// ---------------------------------------------------------------------------
module full_adder(input a, input b, input ci, output s, output co);
  wire p = a ^ b;
  assign s  = p ^ ci;
  assign co = (a & b) | (p & ci);
endmodule

// ---------------------------------------------------------------------------
// 74HC283 - 4-bit binary full adder
// pins: A0=5 A1=3 A2=14 A3=12  B0=6 B1=2 B2=15 B3=11  S0=4 S1=1 S2=13 S3=10
//       CIN=7 COUT=9
// ---------------------------------------------------------------------------
module hc283(input A0, A1, A2, A3, B0, B1, B2, B3, CIN,
             output S0, S1, S2, S3, COUT);
  wire c1, c2, c3, c4;
  wire s0, s1, s2, s3;
  full_adder fa0(A0, B0, CIN, s0, c1);
  full_adder fa1(A1, B1, c1,  s1, c2);
  full_adder fa2(A2, B2, c2,  s2, c3);
  full_adder fa3(A3, B3, c3,  s3, c4);
  assign `TPD(50) {COUT, S3, S2, S1, S0} = {c4, s3, s2, s1, s0};
endmodule

// ---------------------------------------------------------------------------
// 74HC85 - 4-bit magnitude comparator with cascade inputs
// pins: A0=10 A1=12 A2=13 A3=15  B0=9 B1=11 B2=14 B3=1
//       IA<B=2 IA=B=3 IA>B=4   QA>B=5 QA=B=6 QA<B=7
// ---------------------------------------------------------------------------
module hc85(input A0, A1, A2, A3, B0, B1, B2, B3, IALTB, IAEQB, IAGTB,
            output QALTB, QAEQB, QAGTB);
  wire [3:0] a = {A3, A2, A1, A0};
  wire [3:0] b = {B3, B2, B1, B0};
  wire gt = (a > b) | ((a == b) & ~IAEQB & ~IALTB);
  wire lt = (a < b) | ((a == b) & ~IAEQB & ~IAGTB);
  wire eq = (a == b) & IAEQB;
  assign `TPD(55) {QAGTB, QAEQB, QALTB} = {gt, eq, lt};
endmodule

// ---------------------------------------------------------------------------
// 74HC157 - quad 2-to-1 multiplexer; /E=HIGH forces all outputs LOW
// pins: S=1 /E=15  I0_1=2 I1_1=3 Y_1=4  I0_2=5 I1_2=6 Y_2=7
//       I0_3=11 I1_3=10 Y_3=9  I0_4=14 I1_4=13 Y_4=12
// ---------------------------------------------------------------------------
module hc157(input S, nE, I0_1, I1_1, I0_2, I1_2, I0_3, I1_3, I0_4, I1_4,
             output Y_1, Y_2, Y_3, Y_4);
  assign `TPD(45) Y_1 = ~nE & (S ? I1_1 : I0_1);
  assign `TPD(45) Y_2 = ~nE & (S ? I1_2 : I0_2);
  assign `TPD(45) Y_3 = ~nE & (S ? I1_3 : I0_3);
  assign `TPD(45) Y_4 = ~nE & (S ? I1_4 : I0_4);
endmodule

// ---------------------------------------------------------------------------
// 74HC139 - dual 2-to-4 decoder, active-LOW enable and outputs
// pins: /E_1=1 A0_1=2 A1_1=3 /Y0_1..3=4..7   /E_2=15 A0_2=14 A1_2=13 /Y0_2=12 /Y1_2=11 /Y2_2=10 /Y3_2=9
// ---------------------------------------------------------------------------
module hc139(input nE_1, A0_1, A1_1, nE_2, A0_2, A1_2,
             output nY0_1, nY1_1, nY2_1, nY3_1, nY0_2, nY1_2, nY2_2, nY3_2);
  wire [1:0] a1 = {A1_1, A0_1};
  wire [1:0] a2 = {A1_2, A0_2};
  assign `TPD(35) nY0_1 = ~(~nE_1 & (a1 == 2'd0));
  assign `TPD(35) nY1_1 = ~(~nE_1 & (a1 == 2'd1));
  assign `TPD(35) nY2_1 = ~(~nE_1 & (a1 == 2'd2));
  assign `TPD(35) nY3_1 = ~(~nE_1 & (a1 == 2'd3));
  assign `TPD(35) nY0_2 = ~(~nE_2 & (a2 == 2'd0));
  assign `TPD(35) nY1_2 = ~(~nE_2 & (a2 == 2'd1));
  assign `TPD(35) nY2_2 = ~(~nE_2 & (a2 == 2'd2));
  assign `TPD(35) nY3_2 = ~(~nE_2 & (a2 == 2'd3));
endmodule

// ---------------------------------------------------------------------------
// 74HC173 - 4-bit D register: load when /E1=/E2=0, async clear MR (HIGH),
//           3-state outputs (OE1/OE2 HIGH => Z)
// pins: OE1=1 OE2=2 Q0..Q3=3..6 CP=7 /E1=9 /E2=10 D3=11 D2=12 D1=13 D0=14 MR=15
// ---------------------------------------------------------------------------
module hc173(input CP, MR, nE1, nE2, OE1, OE2, D0, D1, D2, D3,
             output Q0, Q1, Q2, Q3);
  reg [3:0] q;
  always @(posedge CP or posedge MR)
    if (MR) q <= 4'b0000;
    else if (!nE1 && !nE2) q <= {D3, D2, D1, D0};
`ifdef FORMAL
  assign {Q3, Q2, Q1, Q0} = q;
`else
  assign `TPD(40) {Q3, Q2, Q1, Q0} = (OE1 | OE2) ? 4'bzzzz : q;
`endif
`ifdef TIMING
  tsu_check #(.W(6), .TSU(20.0), .NAME("74HC173")) chk(CP, !MR, {nE1, nE2, D3, D2, D1, D0});
`endif
endmodule

// ---------------------------------------------------------------------------
// 74HC161 - 4-bit synchronous binary counter, sync parallel load (/PE),
//           async clear (/MR), count when CEP&CET, TC = CET & (Q==15)
// pins: /MR=1 CP=2 D0..D3=3..6 CEP=7 /PE=9 CET=10 Q3=11 Q2=12 Q1=13 Q0=14 TC=15
// ---------------------------------------------------------------------------
module hc161(input CP, nMR, nPE, CEP, CET, D0, D1, D2, D3,
             output Q0, Q1, Q2, Q3, TC);
  reg [3:0] q;
  always @(posedge CP or negedge nMR)
    if (!nMR) q <= 4'b0000;
    else if (!nPE) q <= {D3, D2, D1, D0};
    else if (CEP && CET) q <= q + 4'd1;
  assign `TPD(44) {Q3, Q2, Q1, Q0} = q;
  assign `TPD(40) TC = CET & (q == 4'hF);
`ifdef TIMING
  tsu_check #(.W(7), .TSU(25.0), .NAME("74HC161")) chk(CP, nMR, {nPE, CEP, CET, D3, D2, D1, D0});
`endif
endmodule

// ---------------------------------------------------------------------------
// 74HC175 - quad D flip-flop, common clock, async clear, Q and /Q outputs
// pins: /MR=1 Q0=2 /Q0=3 D0=4 D1=5 /Q1=6 Q1=7 CP=9 Q2=10 /Q2=11 D2=12 D3=13 /Q3=14 Q3=15
// ---------------------------------------------------------------------------
module hc175(input CP, nMR, D0, D1, D2, D3,
             output Q0, nQ0, Q1, nQ1, Q2, nQ2, Q3, nQ3);
  reg [3:0] q;
  always @(posedge CP or negedge nMR)
    if (!nMR) q <= 4'b0000;
    else q <= {D3, D2, D1, D0};
  assign `TPD(35) {Q3, Q2, Q1, Q0}     = q;
  assign `TPD(35) {nQ3, nQ2, nQ1, nQ0} = ~q;
`ifdef TIMING
  tsu_check #(.W(4), .TSU(20.0), .NAME("74HC175")) chk(CP, nMR, {D3, D2, D1, D0});
`endif
endmodule

// ---------------------------------------------------------------------------
// 74HC74 - dual D flip-flop with async set (/SD) and reset (/RD)
// pins: /RD_1=1 D_1=2 CP_1=3 /SD_1=4 Q_1=5 /Q_1=6  /Q_2=8 Q_2=9 /SD_2=10 CP_2=11 D_2=12 /RD_2=13
// ---------------------------------------------------------------------------
module hc74_ff(input CP, D, nSD, nRD, output Q, nQ);
  reg q;
  always @(posedge CP or negedge nRD or negedge nSD)
    if (!nRD) q <= 1'b0;
    else if (!nSD) q <= 1'b1;
    else q <= D;
`ifndef FORMAL
  // /SD and /RD are LEVEL sensitive: releasing one while the other is still
  // active must leave the flip-flop in the state forced by the active one.
  always @(posedge nRD) if (!nSD) q <= 1'b1;
  always @(posedge nSD) if (!nRD) q <= 1'b0;
`endif
  wire both = ~nSD & ~nRD;             // datasheet: both LOW -> Q = /Q = HIGH
  assign `TPD(44) Q  = both ? 1'b1 : q;
  assign `TPD(44) nQ = both ? 1'b1 : ~q;
`ifdef TIMING
  tsu_check #(.W(1), .TSU(20.0), .NAME("74HC74")) chk(CP, nRD & nSD, D);
`endif
endmodule

module hc74(input nRD_1, D_1, CP_1, nSD_1, nRD_2, D_2, CP_2, nSD_2,
            output Q_1, nQ_1, Q_2, nQ_2);
  hc74_ff ff1(CP_1, D_1, nSD_1, nRD_1, Q_1, nQ_1);
  hc74_ff ff2(CP_2, D_2, nSD_2, nRD_2, Q_2, nQ_2);
endmodule

// ---------------------------------------------------------------------------
// 74HC4511 - BCD to 7-segment latch/decoder/driver (common-cathode)
//   LE=0 transparent; /LT=0 lamp test (all on); /BL=0 blank; codes 10-15 blank.
//   Note: genuine 4511 shows '6' without segment a and '9' without segment d.
// pins: A=7 B=1 C=2 D=6 /LT=3 /BL=4 LE=5  a=13 b=12 c=11 d=10 e=9 f=15 g=14
// ---------------------------------------------------------------------------
module hc4511(input A, B, C, D, nLT, nBL, LE,
              output a, b, c, d, e, f, g);
  reg [3:0] lat;
`ifdef FORMAL
  always @* lat = {D, C, B, A};
`else
  always @* if (!LE) lat = {D, C, B, A};
`endif
  reg [6:0] seg;   // {g,f,e,d,c,b,a}
  always @* begin
    case (lat)
      4'd0: seg = 7'b0111111;
      4'd1: seg = 7'b0000110;
      4'd2: seg = 7'b1011011;
      4'd3: seg = 7'b1001111;
      4'd4: seg = 7'b1100110;
      4'd5: seg = 7'b1101101;
      4'd6: seg = 7'b1111100;
      4'd7: seg = 7'b0000111;
      4'd8: seg = 7'b1111111;
      4'd9: seg = 7'b1100111;
      default: seg = 7'b0000000;
    endcase
    if (!nBL) seg = 7'b0000000;
    if (!nLT) seg = 7'b1111111;
  end
  assign `TPD(60) {g, f, e, d, c, b, a} = seg;
endmodule

// ---------------------------------------------------------------------------
// SSI gates
// ---------------------------------------------------------------------------
// 74HC00 quad 2-input NAND  (1A=1 1B=2 1Y=3 2A=4 2B=5 2Y=6 3Y=8 3A=9 3B=10 4Y=11 4A=12 4B=13)
module hc00(input A_1, B_1, A_2, B_2, A_3, B_3, A_4, B_4, output Y_1, Y_2, Y_3, Y_4);
  assign `TPD(18) Y_1 = ~(A_1 & B_1);
  assign `TPD(18) Y_2 = ~(A_2 & B_2);
  assign `TPD(18) Y_3 = ~(A_3 & B_3);
  assign `TPD(18) Y_4 = ~(A_4 & B_4);
endmodule

// 74HC04 hex inverter (1A=1 1Y=2 2A=3 2Y=4 3A=5 3Y=6 4Y=8 4A=9 5Y=10 5A=11 6Y=12 6A=13)
module hc04(input A_1, A_2, A_3, A_4, A_5, A_6, output Y_1, Y_2, Y_3, Y_4, Y_5, Y_6);
  assign `TPD(15) {Y_6, Y_5, Y_4, Y_3, Y_2, Y_1} = ~{A_6, A_5, A_4, A_3, A_2, A_1};
endmodule

// 74HC11 triple 3-input AND (1A=1 1B=2 1C=13 1Y=12 2A=3 2B=4 2C=5 2Y=6 3A=9 3B=10 3C=11 3Y=8)
module hc11(input A_1, B_1, C_1, A_2, B_2, C_2, A_3, B_3, C_3, output Y_1, Y_2, Y_3);
  assign `TPD(20) Y_1 = A_1 & B_1 & C_1;
  assign `TPD(20) Y_2 = A_2 & B_2 & C_2;
  assign `TPD(20) Y_3 = A_3 & B_3 & C_3;
endmodule

// 74HC21 dual 4-input AND (1A=1 1B=2 1C=4 1D=5 1Y=6 2Y=8 2A=9 2B=10 2C=12 2D=13)
module hc21(input A_1, B_1, C_1, D_1, A_2, B_2, C_2, D_2, output Y_1, Y_2);
  assign `TPD(20) Y_1 = A_1 & B_1 & C_1 & D_1;
  assign `TPD(20) Y_2 = A_2 & B_2 & C_2 & D_2;
endmodule

// 74HC27 triple 3-input NOR (1A=1 1B=2 1C=13 1Y=12 2A=3 2B=4 2C=5 2Y=6 3A=9 3B=10 3C=11 3Y=8)
module hc27(input A_1, B_1, C_1, A_2, B_2, C_2, A_3, B_3, C_3, output Y_1, Y_2, Y_3);
  assign `TPD(20) Y_1 = ~(A_1 | B_1 | C_1);
  assign `TPD(20) Y_2 = ~(A_2 | B_2 | C_2);
  assign `TPD(20) Y_3 = ~(A_3 | B_3 | C_3);
endmodule
