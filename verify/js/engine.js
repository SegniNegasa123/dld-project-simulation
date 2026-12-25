// ============================================================================
//  Chip-level logic simulation engine (JavaScript)
//  Evaluates the SAME netlist as the Verilog model (verify/js/netlist.json is
//  generated from design/netlist.py). Each 74HC chip is a behavioural model
//  identical to rtl/chips/hc_lib.v. Cross-checked cycle-for-cycle against the
//  Verilog simulation trace by verify/js/test_engine.js.
//  Works in the browser (window.VendingEngine) and in Node (module.exports).
// ============================================================================
(function (root) {
  "use strict";

  const SEG = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7C, 0x07, 0x7F, 0x67]; // 4511 font {g..a}

  // Each model: eval(r, w, s) computes outputs from inputs + state (and applies
  // level-sensitive async controls); next(r, s) returns the state to load on a
  // rising clock edge (sequential chips only). r(pin) reads a pin, w(pin, v) drives one.
  const MODELS = {
    hc283: {
      eval(r, w) {
        const a = r("A0") | r("A1") << 1 | r("A2") << 2 | r("A3") << 3;
        const b = r("B0") | r("B1") << 1 | r("B2") << 2 | r("B3") << 3;
        const s = a + b + r("CIN");
        w("S0", s & 1); w("S1", s >> 1 & 1); w("S2", s >> 2 & 1); w("S3", s >> 3 & 1); w("COUT", s >> 4 & 1);
      }
    },
    hc85: {
      eval(r, w) {
        const a = r("A0") | r("A1") << 1 | r("A2") << 2 | r("A3") << 3;
        const b = r("B0") | r("B1") << 1 | r("B2") << 2 | r("B3") << 3;
        const lt = r("IALTB"), eq = r("IAEQB"), gt = r("IAGTB");
        const e = a === b ? 1 : 0;
        w("QAGTB", (a > b) | (e & (1 - eq) & (1 - lt)));
        w("QALTB", (a < b) | (e & (1 - eq) & (1 - gt)));
        w("QAEQB", e & eq);
      }
    },
    hc157: {
      eval(r, w) {
        const en = 1 - r("nE"), s = r("S");
        for (let u = 1; u <= 4; u++) w("Y_" + u, en & (s ? r("I1_" + u) : r("I0_" + u)));
      }
    },
    hc139: {
      eval(r, w) {
        for (let u = 1; u <= 2; u++) {
          const en = 1 - r("nE_" + u), a = r("A0_" + u) | r("A1_" + u) << 1;
          for (let k = 0; k < 4; k++) w(`nY${k}_${u}`, 1 - (en & (a === k ? 1 : 0)));
        }
      }
    },
    hc00: { eval(r, w) { for (let u = 1; u <= 4; u++) w("Y_" + u, 1 - (r("A_" + u) & r("B_" + u))); } },
    hc04: { eval(r, w) { for (let u = 1; u <= 6; u++) w("Y_" + u, 1 - r("A_" + u)); } },
    hc11: { eval(r, w) { for (let u = 1; u <= 3; u++) w("Y_" + u, r("A_" + u) & r("B_" + u) & r("C_" + u)); } },
    hc21: { eval(r, w) { for (let u = 1; u <= 2; u++) w("Y_" + u, r("A_" + u) & r("B_" + u) & r("C_" + u) & r("D_" + u)); } },
    hc27: { eval(r, w) { for (let u = 1; u <= 3; u++) w("Y_" + u, 1 - (r("A_" + u) | r("B_" + u) | r("C_" + u))); } },
    hc4511: {
      init: () => ({ lat: 0 }),
      eval(r, w, s) {
        if (!r("LE")) s.lat = r("A") | r("B") << 1 | r("C") << 2 | r("D") << 3;
        let seg = s.lat < 10 ? SEG[s.lat] : 0;
        if (!r("nBL")) seg = 0;
        if (!r("nLT")) seg = 0x7F;
        "abcdefg".split("").forEach((p, i) => w(p, seg >> i & 1));
      }
    },
    hc173: {
      init: () => ({ q: 0 }),
      eval(r, w, s) {
        if (r("MR")) s.q = 0;
        for (let i = 0; i < 4; i++) w("Q" + i, s.q >> i & 1);  // OE tied low in this design
      },
      next(r, s) {
        if (r("MR")) return { q: 0 };
        if (!r("nE1") && !r("nE2")) return { q: r("D0") | r("D1") << 1 | r("D2") << 2 | r("D3") << 3 };
        return { q: s.q };
      }
    },
    hc161: {
      init: () => ({ q: 0 }),
      eval(r, w, s) {
        if (!r("nMR")) s.q = 0;
        for (let i = 0; i < 4; i++) w("Q" + i, s.q >> i & 1);
        w("TC", r("CET") & (s.q === 15 ? 1 : 0));
      },
      next(r, s) {
        if (!r("nMR")) return { q: 0 };
        if (!r("nPE")) return { q: r("D0") | r("D1") << 1 | r("D2") << 2 | r("D3") << 3 };
        if (r("CEP") && r("CET")) return { q: (s.q + 1) & 15 };
        return { q: s.q };
      }
    },
    hc175: {
      init: () => ({ q: 0 }),
      eval(r, w, s) {
        if (!r("nMR")) s.q = 0;
        for (let i = 0; i < 4; i++) { w("Q" + i, s.q >> i & 1); w("nQ" + i, 1 - (s.q >> i & 1)); }
      },
      next(r, s) {
        if (!r("nMR")) return { q: 0 };
        return { q: r("D0") | r("D1") << 1 | r("D2") << 2 | r("D3") << 3 };
      }
    },
    hc74: {
      init: () => ({ q1: 0, q2: 0 }),
      eval(r, w, s) {
        for (const u of [1, 2]) {
          const rd = r("nRD_" + u), sd = r("nSD_" + u);
          if (!rd) s["q" + u] = 0; else if (!sd) s["q" + u] = 1;
          const both = !rd && !sd;
          w("Q_" + u, both ? 1 : s["q" + u]);
          w("nQ_" + u, both ? 1 : 1 - s["q" + u]);
        }
      },
      next(r, s) {
        const n = {};
        for (const u of [1, 2]) {
          const rd = r("nRD_" + u), sd = r("nSD_" + u);
          n["q" + u] = !rd ? 0 : !sd ? 1 : r("D_" + u);
        }
        return n;
      }
    },
  };

  class Engine {
    constructor(netlist) {
      this.N = netlist;
      this.idx = {};
      netlist.nets.forEach((n, i) => (this.idx[n] = i));
      this.v = new Uint8Array(netlist.nets.length);
      this.chips = netlist.chips.map(c => {
        const m = MODELS[c.type];
        const pins = {};
        for (const [p, n] of Object.entries(c.conns)) pins[p] = this.idx[n];
        const outs = new Set(netlist.types[c.type].outputs);
        return { ...c, m, pins, outs, s: m.init ? m.init() : null, seq: !!m.next };
      });
      this.cycle = 0;
      this.reset();
    }
    reset() {
      this.v.fill(0);
      this.v[this.idx.VCC] = 1;
      for (const c of this.chips) if (c.m.init) c.s = c.m.init();
      this.cycle = 0;
      this.settle();
    }
    get(net) { return this.v[this.idx[net]]; }
    set(net, val) { this.v[this.idx[net]] = val ? 1 : 0; }
    setInputs(obj) { for (const [k, x] of Object.entries(obj)) this.set(k, x); }
    _rw(c) {
      const v = this.v, pins = c.pins;
      let changed = false;
      const r = p => (pins[p] === undefined ? 0 : v[pins[p]]);
      const w = (p, x) => {
        const i = pins[p];
        if (i === undefined) return;
        if (v[i] !== x) { v[i] = x; changed = true; }
      };
      return { r, w, ch: () => changed };
    }
    settle() {
      for (let pass = 0; pass < 64; pass++) {
        let any = false;
        for (const c of this.chips) {
          const io = this._rw(c);
          c.m.eval(io.r, io.w, c.s);
          if (io.ch()) any = true;
        }
        if (!any) return pass;
      }
      throw new Error("combinational loop did not settle");
    }
    // rising clock edge: every flip-flop samples simultaneously, then settle
    clock() {
      const nexts = [];
      for (const c of this.chips) if (c.seq) {
        const io = this._rw(c);
        nexts.push([c, c.m.next(io.r, c.s)]);
      }
      for (const [c, n] of nexts) c.s = n;
      this.set("CLK", 1);
      this.settle();
      this.set("CLK", 0);
      this.cycle++;
      this.settle();
    }
    // one full clock cycle: apply inputs, settle, (observe), rising edge
    step(inputs, observe) {
      if (inputs) this.setInputs(inputs);
      this.settle();
      const obs = observe ? observe(this) : null;
      this.clock();
      return obs;
    }
    pinLevels(ref) {
      const c = this.chips.find(x => x.ref === ref);
      const out = {};
      for (const [p, i] of Object.entries(c.pins)) out[p] = this.v[i];
      return out;
    }
    // convenient decoded views
    view() {
      const g = n => this.get(n);
      const credit = g("C0") | g("C1") << 1 | g("C2") << 2 | g("C3") << 3;
      const inv = p => 15 - (g(p + "0") | g(p + "1") << 1 | g(p + "2") << 2 | g(p + "3") << 3);
      const seg = p => "abcdefg".split("").reduce((a, s, i) => a | g(p + "_" + s) << i, 0);
      const digit = x => SEG.indexOf(x);
      return {
        credit, money: credit * this.N.unit, V: g("V"), D: g("D"),
        state: g("V") ? (g("D") ? "ILLEGAL" : "VEND") : g("D") ? "DONE" : "IDLE",
        stock: [inv("QW"), inv("QJ"), inv("QB")],
        segT: seg("T"), segO: seg("O"), display: `${digit(seg("T"))}${digit(seg("O"))}`,
        led: { READY: g("READY"), LT: g("LT"), EMPTY: g("EMPTY"), V: g("V"), CHANGE: g("CHANGE"), D: g("D") },
        sel: g("SL1") << 1 | g("SL0"),
      };
    }
  }

  const api = { Engine, MODELS, SEG };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.VendingEngine = api;
})(typeof window !== "undefined" ? window : globalThis);
