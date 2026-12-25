// Cross-check: replay the Verilog simulation trace (sim/trace.txt) through the
// JavaScript engine and compare every recorded signal on every clock cycle.
// usage: node verify/js/test_engine.js
"use strict";
const fs = require("fs");
const path = require("path");
const { Engine } = require("./engine.js");

const root = path.join(__dirname, "..", "..");
const N = JSON.parse(fs.readFileSync(path.join(__dirname, "netlist.json"), "utf8"));
const lines = fs.readFileSync(path.join(root, "sim", "trace.txt"), "utf8").trim().split("\n");
const IN = ["RESET_N", "BTN_INS", "BTN_BUY", "BTN_CAN", "K5", "K10", "K20", "SEL1", "SEL0"];

const e = new Engine(N);
const g = n => e.get(n);
const nib = (p) => (g(p + "3") << 3 | g(p + "2") << 2 | g(p + "1") << 1 | g(p + "0")).toString(16);
const segs = p => "gfedcba".split("").map(s => g(p + "_" + s)).join("");
// field extractors in the same order as the $fdisplay in tb/tb_system.v
const FIELDS = [
  ["credit", () => nib("C")],
  ["V D", () => `${g("V")}${g("D")}`],
  ["READY LT EQ GT EMPTY CHANGE", () => ["READY", "LT", "EQ", "GT", "EMPTY", "CHANGE"].map(g).join("")],
  ["GO ACCEPT CLR LD_N", () => ["GO", "ACCEPT", "CLR", "LD_N"].map(g).join("")],
  ["QW", () => nib("QW")], ["QJ", () => nib("QJ")], ["QB", () => nib("QB")],
  ["tens segments", () => segs("T")], ["ones segments", () => segs("O")],
  ["S_INS/BUY/CAN", () => ["S_INS", "S_BUY", "S_CAN"].map(g).join("")],
  ["NP_INS/BUY/CAN", () => ["NP_INS", "NP_BUY", "NP_CAN"].map(g).join("")],
  ["DIFF", () => nib("DIFF")], ["SUM", () => nib("SUM")],
  ["OVF NBORROW SEL_OK RST_SYNC", () => ["OVF", "NBORROW", "SEL_OK", "RST_SYNC"].map(g).join("")],
  ["P2 P1 P0", () => ["P2", "P1", "P0"].map(g).join("")],
];

let compared = 0, skipped = 0, mism = 0;
const first = [];
lines.forEach((line, k) => {
  const f = line.trim().split(/\s+/);
  const ins = {};
  IN.forEach((n, i) => (ins[n] = f[0][i] === "1" ? 1 : 0));
  e.step(ins, () => {
    // f[1..] align with FIELDS
    FIELDS.forEach(([name, fn], i) => {
      const want = f[i + 1];
      if (/[xz]/i.test(want)) { skipped++; return; }      // Verilog X before reset
      compared++;
      const got = fn();
      if (got !== want.toLowerCase()) {
        mism++;
        if (first.length < 10) first.push(`cycle ${k + 1}: ${name} js=${got} verilog=${want}`);
      }
    });
  });
});
console.log(`JS engine vs Verilog: ${lines.length} cycles, ${compared} field comparisons, ` +
            `${skipped} skipped (X), ${mism} mismatches`);
first.forEach(x => console.log("  " + x));
fs.writeFileSync(path.join(root, "sim", "js_crosscheck.txt"),
  `cycles=${lines.length} comparisons=${compared} skipped_x=${skipped} mismatches=${mism}\n`);
process.exit(mism ? 1 : 0);
