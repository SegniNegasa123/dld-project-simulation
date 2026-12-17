// ============================================================================
//  BLOCK-LEVEL VERIFICATION of every 74HC chip model
//  - combinational chips: EXHAUSTIVE (all input combinations)
//  - sequential chips   : randomised sequences against a reference model
// ============================================================================
`timescale 1ns/1ps
module tb_chips;
  integer errors = 0, checks = 0, chip_err;
  task automatic ck(input cond, input [8*64-1:0] what);
    begin checks = checks + 1;
      if (!cond) begin errors = errors + 1; chip_err = chip_err + 1;
        if (errors < 20) $display("  FAIL: %0s", what); end
    end
  endtask
  task report(input [8*40-1:0] name, input integer vectors);
    $display("  %-28s %6d vectors  %s", name, vectors, chip_err == 0 ? "PASS" : "FAIL");
  endtask

  // ---------------- 74HC283 ----------------
  reg [3:0] a, b; reg ci;
  wire [3:0] s; wire co;
  hc283 u283(a[0], a[1], a[2], a[3], b[0], b[1], b[2], b[3], ci, s[0], s[1], s[2], s[3], co);
  // ---------------- 74HC85 -----------------
  reg ilt, ieq, igt; wire qlt, qeq, qgt;
  hc85 u85(a[0], a[1], a[2], a[3], b[0], b[1], b[2], b[3], ilt, ieq, igt, qlt, qeq, qgt);
  // ---------------- 74HC157 ----------------
  reg ms, mne; reg [3:0] i0, i1; wire [3:0] my;
  hc157 u157(ms, mne, i0[0], i1[0], i0[1], i1[1], i0[2], i1[2], i0[3], i1[3], my[0], my[1], my[2], my[3]);
  // ---------------- 74HC139 ----------------
  reg ne1, ne2; reg [1:0] da1, da2; wire [3:0] y1n, y2n;
  hc139 u139(ne1, da1[0], da1[1], ne2, da2[0], da2[1], y1n[0], y1n[1], y1n[2], y1n[3], y2n[0], y2n[1], y2n[2], y2n[3]);
  // ---------------- gates ------------------
  reg [3:0] g;  wire n00, n04, a11, a21, o27;
  wire d1, d2, d3, x1, x2, x3, x4, x5, e1, e2, f1, f2, h1, h2;
  hc00 u00(g[0], g[1], 1'b1, 1'b1, 1'b1, 1'b1, 1'b1, 1'b1, n00, d1, d2, d3);
  hc04 u04(g[0], 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, n04, x1, x2, x3, x4, x5);
  hc11 u11(g[0], g[1], g[2], 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, a11, e1, e2);
  hc21 u21(g[0], g[1], g[2], g[3], 1'b0, 1'b0, 1'b0, 1'b0, a21, f1);
  hc27 u27(g[0], g[1], g[2], 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, o27, h1, h2);
  // ---------------- 74HC4511 ---------------
  reg [3:0] bcd; reg nlt, nbl, le; wire [6:0] seg;
  hc4511 u4511(bcd[0], bcd[1], bcd[2], bcd[3], nlt, nbl, le, seg[0], seg[1], seg[2], seg[3], seg[4], seg[5], seg[6]);
  // ---------------- sequential -------------
  reg clk = 0; always #5 clk = ~clk;
  reg mr, ne1r, ne2r, oe1, oe2; reg [3:0] dr; wire [3:0] qr;
  hc173 u173(clk, mr, ne1r, ne2r, oe1, oe2, dr[0], dr[1], dr[2], dr[3], qr[0], qr[1], qr[2], qr[3]);
  reg cnmr, cnpe, cep, cet; reg [3:0] cd; wire [3:0] cq; wire ctc;
  hc161 u161(clk, cnmr, cnpe, cep, cet, cd[0], cd[1], cd[2], cd[3], cq[0], cq[1], cq[2], cq[3], ctc);
  reg fnmr; reg [3:0] fd; wire [3:0] fq, fqn;
  hc175 u175(clk, fnmr, fd[0], fd[1], fd[2], fd[3], fq[0], fqn[0], fq[1], fqn[1], fq[2], fqn[2], fq[3], fqn[3]);
  reg tnrd, tnsd, td; wire tq, tqn, tq2, tqn2;
  hc74 u74(tnrd, td, clk, tnsd, 1'b1, 1'b0, clk, 1'b1, tq, tqn, tq2, tqn2);

  function [6:0] font(input [3:0] d);
    case (d)
      0: font = 7'b0111111; 1: font = 7'b0000110; 2: font = 7'b1011011; 3: font = 7'b1001111;
      4: font = 7'b1100110; 5: font = 7'b1101101; 6: font = 7'b1111100; 7: font = 7'b0000111;
      8: font = 7'b1111111; 9: font = 7'b1100111; default: font = 7'b0000000;
    endcase
  endfunction

  integer i, n, k;
  reg [3:0] ref4; reg ref1; reg exp_lt, exp_eq, exp_gt;
  initial begin
    $display("==============================================================");
    $display(" BLOCK-LEVEL VERIFICATION OF 74HC CHIP MODELS");
    $display("==============================================================");
    // 283 exhaustive
    chip_err = 0; n = 0;
    for (i = 0; i < 512; i = i + 1) begin
      {ci, a, b} = i; #1; n = n + 1;
      ck({co, s} == a + b + ci, "74HC283 sum");
    end
    report("74HC283 4-bit adder", n);
    // 85 exhaustive incl. cascade inputs
    chip_err = 0; n = 0;
    for (i = 0; i < 2048; i = i + 1) begin
      {ilt, ieq, igt, a, b} = i; #1; n = n + 1;
      if (a > b) {exp_gt, exp_eq, exp_lt} = 3'b100;
      else if (a < b) {exp_gt, exp_eq, exp_lt} = 3'b001;
      else if (ieq) {exp_gt, exp_eq, exp_lt} = 3'b010;
      else if (igt & ~ilt) {exp_gt, exp_eq, exp_lt} = 3'b100;
      else if (ilt & ~igt) {exp_gt, exp_eq, exp_lt} = 3'b001;
      else if (igt & ilt) {exp_gt, exp_eq, exp_lt} = 3'b000;
      else {exp_gt, exp_eq, exp_lt} = 3'b101;
      ck({qgt, qeq, qlt} == {exp_gt, exp_eq, exp_lt}, "74HC85 compare");
    end
    report("74HC85 comparator", n);
    // 157 exhaustive
    chip_err = 0; n = 0;
    for (i = 0; i < 1024; i = i + 1) begin
      {ms, mne, i0, i1} = i; #1; n = n + 1;
      ck(my == (mne ? 4'b0 : (ms ? i1 : i0)), "74HC157 mux");
    end
    report("74HC157 quad 2:1 mux", n);
    // 139 exhaustive
    chip_err = 0; n = 0;
    for (i = 0; i < 64; i = i + 1) begin
      {ne1, ne2, da1, da2} = i; #1; n = n + 1;
      ck(y1n == (ne1 ? 4'b1111 : ~(4'b0001 << da1)), "74HC139 dec1");
      ck(y2n == (ne2 ? 4'b1111 : ~(4'b0001 << da2)), "74HC139 dec2");
    end
    report("74HC139 dual 2:4 decoder", n);
    // gates exhaustive
    chip_err = 0; n = 0;
    for (i = 0; i < 16; i = i + 1) begin
      g = i; #1; n = n + 1;
      ck(n00 == ~(g[0] & g[1]), "74HC00");
      ck(n04 == ~g[0], "74HC04");
      ck(a11 == &g[2:0], "74HC11");
      ck(a21 == &g, "74HC21");
      ck(o27 == ~|g[2:0], "74HC27");
    end
    report("74HC00/04/11/21/27 gates", n * 5);
    // 4511
    chip_err = 0; n = 0; le = 0;
    for (i = 0; i < 64; i = i + 1) begin
      {nlt, nbl, bcd} = i; #1; n = n + 1;
      ck(seg == (!nlt ? 7'h7F : (!nbl ? 7'h00 : font(bcd))), "74HC4511 decode");
    end
    nlt = 1; nbl = 1; bcd = 4'd3; #1; le = 1; #1; bcd = 4'd8; #1; n = n + 1;
    ck(seg == font(3), "74HC4511 latch hold");
    le = 0; #1; ck(seg == font(8), "74HC4511 latch transparent");
    report("74HC4511 BCD/7-seg", n + 1);

    // ------------------------------------------------ sequential chips
    // 173: random load/hold/clear vs reference
    chip_err = 0; n = 0; oe1 = 0; oe2 = 0; mr = 1; ne1r = 1; ne2r = 1; dr = 0;
    @(negedge clk); mr = 0; ref4 = 0;
    for (i = 0; i < 2000; i = i + 1) begin
      @(negedge clk);
      {ne1r, ne2r} = $random; dr = $random;
      if ($random % 13 == 0) begin mr = 1; #1; ref4 = 0; ck(qr == 0, "173 async clear"); end
      else mr = 0;
      @(posedge clk); #1; n = n + 1;
      if (!mr && !ne1r && !ne2r) ref4 = dr;
      ck(qr === ref4, "74HC173 load/hold");
    end
    oe1 = 1; #1; ck(qr === 4'bzzzz, "74HC173 3-state"); oe1 = 0;
    report("74HC173 register", n);
    // 161: random count/load/enable vs reference, TC
    chip_err = 0; n = 0; cnmr = 0; cnpe = 1; cep = 0; cet = 0; cd = 0; #1; ref4 = 0;
    @(negedge clk); cnmr = 1;
    for (i = 0; i < 3000; i = i + 1) begin
      @(negedge clk);
      cnpe = ($random % 9 != 0); cep = $random; cet = $random; cd = $random;
      #1; ck(ctc == (cet && ref4 == 15), "74HC161 TC");
      @(posedge clk); #1; n = n + 1;
      if (!cnpe) ref4 = cd; else if (cep && cet) ref4 = ref4 + 1;
      ck(cq == ref4, "74HC161 count/load");
    end
    @(negedge clk); cnmr = 0; #1; ck(cq == 0, "74HC161 async clear"); cnmr = 1;
    report("74HC161 counter", n);
    // 175
    chip_err = 0; n = 0; fnmr = 0; fd = 0; #1; ck(fq == 0 && fqn == 4'hF, "175 clear");
    @(negedge clk); fnmr = 1;
    for (i = 0; i < 1000; i = i + 1) begin
      @(negedge clk); fd = $random; ref4 = fd;
      @(posedge clk); #1; n = n + 1;
      ck(fq == ref4 && fqn == ~ref4, "74HC175 Q,/Q");
    end
    report("74HC175 quad D-FF", n);
    // 74
    chip_err = 0; n = 0; tnrd = 1; tnsd = 1; td = 0;
    for (i = 0; i < 1000; i = i + 1) begin
      @(negedge clk); td = $random; ref1 = td;
      k = $random % 17;
      if (k == 0) begin tnrd = 0; #1; ck(tq == 0 && tqn == 1, "74 async reset"); tnrd = 1; ref1 = 0; end
      @(posedge clk); #1; n = n + 1;
      if (k != 0) ck(tq == ref1 && tqn == ~ref1, "74HC74 D capture");
    end
    tnrd = 0; tnsd = 0; #1; ck(tq == 1 && tqn == 1, "74 both low");
    tnrd = 1; #1; ck(tq == 1, "74 async set"); tnsd = 1;
    report("74HC74 dual D-FF", n + 2);

    $display("--------------------------------------------------------------");
    $display(" CHIP LIBRARY: %0d checks, %0d errors  =>  %s", checks, errors, errors == 0 ? "ALL PASS" : "FAILURES");
    $display("==============================================================");
    $finish;
  end
endmodule
