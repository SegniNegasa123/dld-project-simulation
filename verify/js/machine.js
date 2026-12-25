// ============================================================================
//  Machine: drives the chip-level Engine like a person at the front panel.
//  - persistent board inputs (DIP switch SW1, RESET line)
//  - a per-clock-cycle input queue (button presses last whole cycles, exactly
//    like the Verilog testbench), so the UI and the headless scenario runner
//    use the same code
//  - event detection + money ledger (scoreboard) + history for the analyzer
//  Browser: window.VendingMachine   Node: module.exports
// ============================================================================
(function (root) {
  "use strict";
  const ENG = typeof module !== "undefined" && module.exports ? require("./engine.js") : root.VendingEngine;

  const COIN_NET = { 5: "K5", 10: "K10", 20: "K20" };
  const HIST = 2048;

  class Machine {
    constructor(netlist) {
      this.N = netlist;
      this.e = new ENG.Engine(netlist);
      this.names = { 0: "none", 1: "Water", 2: "Juice", 3: "Biscuit" };
      this.price = { 0: 0, 1: 15, 2: 25, 3: 30 };
      netlist.products.forEach(p => { this.names[p.code] = p.name; this.price[p.code] = p.price; });
      this.hist = [];          // [{c, v: Uint8Array}] sampled just before each rising edge
      this.cycle = 0;
      this.powerOn();
    }

    powerOn() {
      this.e.reset();
      this.cycle = 0;
      this.hist = [];
      this.dip = { K5: 0, K10: 0, K20: 0, SEL1: 0, SEL0: 0 };
      this.held = { BTN_INS: 0, BTN_BUY: 0, BTN_CAN: 0, RESET_N: 0 }; // hardware push buttons (1 = pressed)
      this.pressAt = {};
      this.rel = {};
      this.q = [];
      this.log = [];
      this.checks = [];
      this.tray = [];          // dispensed products waiting to be collected
      this.coins = [];         // coins in the change/return tray
      this.ledger = { in: 0, spent: 0, out: 0, rejected: 0, sold: 0 };
      this.last = null;        // last event message
      this.q.push(...Array(2).fill({ ov: { RESET_N: 0 } }), ...Array(3).fill({}));
      this.runQueue(true);
    }

    // ---------------- actions (each = whole clock cycles) -----------------
    coin(v) {
      const k = COIN_NET[v];
      this.q.push({ ov: { [k]: 1 } }, ...Array(3).fill({ ov: { [k]: 1, BTN_INS: 1 } }), { ov: { [k]: 1 } }, {});
    }
    select(code) { this.q.push({ set: { SEL1: code >> 1 & 1, SEL0: code & 1 } }, {}); }
    buy() { this.q.push(...Array(3).fill({ ov: { BTN_BUY: 1 } }), {}, {}); }
    cancel() { this.q.push(...Array(3).fill({ ov: { BTN_CAN: 1 } }), {}); }
    reset() { this.q.push(...Array(2).fill({ ov: { RESET_N: 0 } }), {}, {}, {}); }
    wait(n) { for (let i = 0; i < n; i++) this.q.push({}); }
    frame(f) { this.q.push(f); }
    check(label, fn) { this.q.push({ chk: label, fn }); }
    busy() { return this.q.length > 0; }

    // ---------------- one clock cycle -------------------------------------
    inputs(f) {
      if (f.set) Object.assign(this.dip, f.set);
      const inp = { ...this.dip, BTN_INS: this.held.BTN_INS, BTN_BUY: this.held.BTN_BUY, BTN_CAN: this.held.BTN_CAN,
        RESET_N: this.held.RESET_N ? 0 : 1, ...(f.ov || {}) };
      return inp;
    }
    tick() {
      while (this.q.length && this.q[0].chk) {
        const c = this.q.shift();
        let ok = false, got;
        try { [ok, got] = c.fn(this); } catch (err) { got = String(err); }
        this.checks.push({ label: c.chk, ok: !!ok, got, cycle: this.cycle });
      }
      const f = this.q.length ? this.q.shift() : {};
      const e = this.e;
      e.setInputs(this.inputs(f));
      e.settle();
      this.observe();
      this.hist.push({ c: this.cycle, v: e.v.slice() });
      if (this.hist.length > HIST) this.hist.shift();
      e.clock();
      this.cycle++;
      for (const k of Object.keys(this.rel)) if (this.cycle >= this.rel[k]) { this.held[k] = 0; delete this.rel[k]; }
    }
    // hardware push buttons: a press always lasts at least 3 clock cycles, so a
    // quick tap is never lost between two clock edges (as with a real slow clock)
    press(k) { this.held[k] = 1; this.pressAt[k] = this.cycle; delete this.rel[k]; }
    release(k) {
      if (!this.held[k]) return;
      const t = this.pressAt[k] + 3;
      if (this.cycle >= t) this.held[k] = 0; else this.rel[k] = t;
    }
    // settle the circuit with the inputs that the NEXT clock edge will see
    preview() {
      const f = this.q.find(x => !x.chk) || {};
      const save = this.dip;
      this.dip = { ...save, ...(f.set || {}) };
      const inp = this.inputs({ ov: f.ov });
      this.dip = save;
      this.e.setInputs(inp);
      this.e.settle();
    }
    save() {
      return { v: Array.from(this.e.v), s: this.e.chips.map(c => c.s), dip: this.dip, ledger: this.ledger, tray: this.tray,
        coins: this.coins, cycle: this.cycle, log: this.log.slice(-40), last: this.last };
    }
    load(d) {
      this.e.v.set(d.v);
      this.e.chips.forEach((c, i) => { c.s = d.s[i]; });
      Object.assign(this, { dip: d.dip, ledger: d.ledger, tray: d.tray, coins: d.coins, cycle: d.cycle, log: d.log, last: d.last });
      this.e.cycle = d.cycle;
      this.q = []; this.hist = []; this.rel = {};
      for (const k of Object.keys(this.held)) this.held[k] = 0;
    }
    runQueue(silent) { let n = 0; while (this.q.length && n++ < 100000) this.tick(); if (silent) this.log = []; }

    // ------------- event detection: what a person would notice ------------
    say(kind, text) {
      this.last = { kind, text, cycle: this.cycle };
      this.log.push(this.last);
      if (this.log.length > 200) this.log.shift();
    }
    observe() {
      const g = n => this.e.get(n);
      const credit = (g("C0") | g("C1") << 1 | g("C2") << 2 | g("C3") << 3) * 5;
      const coin = g("K5") * 5 + g("K10") * 10 + g("K20") * 20;
      const sl = g("SL1") << 1 | g("SL0");
      if (!g("RESET_N")) {
        if (g("RST_N_SYNC") || this.ledger.in) this.say("info", "Reset: credit cleared, shelves restocked");
        this.ledger = { in: 0, spent: 0, out: 0, rejected: 0, sold: 0 };
        return;
      }
      if (g("S_INS") && g("NP_INS")) {
        if (g("ACCEPT")) {
          this.ledger.in += coin;
          if (coin) this.say("ok", `Coin ${coin} accepted, credit ${credit + coin}`);
        } else if (coin) {
          this.ledger.rejected += coin;
          this.coins.push(...this.split(coin));
          const why = !g("NOVF") ? `credit would exceed 75` : g("D") ? "collect your change first" : "machine busy";
          this.say("warn", `Coin ${coin} returned: ${why}`);
        }
      }
      if (g("S_BUY") && g("NP_BUY") && !g("GO")) {
        const why = g("V") || g("D") ? "transaction in progress"
          : !g("SEL_OK") ? "choose a product first"
            : g("EMPTY") ? `${this.names[sl]} is sold out`
              : g("LT") ? `insufficient credit (${this.names[sl]} costs ${this.price[sl]})` : "refused";
        this.say("warn", `Buy refused: ${why}`);
      }
      if (g("GO")) this.say("ok", `Buy accepted: ${this.names[sl]} for ${this.price[sl]}`);
      if (g("V")) {
        this.ledger.spent += this.price[sl];
        this.ledger.sold++;
        this.tray.push(sl);
        const ch = credit - this.price[sl];
        this.say("ok", `Dispensing ${this.names[sl]}` + (ch ? `, change due ${ch}` : ", exact payment"));
      }
      if (g("CLR")) {
        this.ledger.out += credit;
        if (credit) { this.coins.push(...this.split(credit)); this.say("ok", `${g("D") ? "Change" : "Refund"} of ${credit} returned`); }
        else if (g("D")) this.say("info", "Transaction complete");
      }
    }
    split(v) { const out = []; for (const c of [20, 10, 5]) while (v >= c) { out.push(c); v -= c; } return out; }

    // ---------------- decoded state for UI and checks ---------------------
    view() {
      const v = this.e.view();
      v.ledger = this.ledger;
      v.balanced = this.ledger.in === this.ledger.spent + this.ledger.out + v.money;
      return v;
    }
  }

  // ==========================================================================
  //  Browser-side directed tests (mirror tb/tb_system.v T02..T17)
  // ==========================================================================
  const S = [];
  const eq = (a, b) => [JSON.stringify(a) === JSON.stringify(b), JSON.stringify(a)];
  const credit = m => m.view().money;
  const disp = m => m.view().display;
  const sold = m => m.tray.map(c => m.names[c]);
  const ret = m => m.ledger.out;
  const stock = m => m.view().stock;
  const st = m => m.view().state;

  S.push({ id: "T02", name: "Exact payment: Water 15 = 10 + 5",
    steps: "select Water, insert 10 and 5, BUY",
    run(m) {
      m.select(1); m.coin(10); m.coin(5);
      m.check("display shows 15", m => eq(disp(m), "15"));
      m.check("READY LED on", m => eq(m.e.get("READY"), 1));
      m.buy();
      m.check("Water dispensed", m => eq(sold(m), ["Water"]));
      m.check("state DONE, no change", m => eq([st(m), credit(m), m.e.get("CHANGE")], ["DONE", 0, 0]));
      m.check("Water stock 5 to 4", m => eq(stock(m)[0], 4));
      m.cancel();
      m.check("back to IDLE", m => eq(st(m), "IDLE"));
    } });
  S.push({ id: "T03", name: "Excess payment: Juice 25 with 20 + 10",
    steps: "select Juice, insert 20 and 10, BUY, COLLECT",
    run(m) {
      m.select(2); m.coin(20); m.coin(10); m.buy();
      m.check("Juice dispensed", m => eq(sold(m), ["Juice"]));
      m.check("display shows change 05", m => eq(disp(m), "05"));
      m.check("CHANGE LED on", m => eq(m.e.get("CHANGE"), 1));
      m.cancel();
      m.check("5 returned as change", m => eq(ret(m), 5));
    } });
  S.push({ id: "T04", name: "Insufficient credit: Biscuit 30 with 20",
    steps: "select Biscuit, insert 20, BUY, CANCEL",
    run(m) {
      m.select(3); m.coin(20);
      m.check("INSUFFICIENT LED on", m => eq(m.e.get("LT"), 1));
      m.buy();
      m.check("nothing dispensed", m => eq(sold(m), []));
      m.check("credit kept: 20", m => eq(credit(m), 20));
      m.cancel();
      m.check("refund 20", m => eq(ret(m), 20));
    } });
  S.push({ id: "T05", name: "Cancel refunds full credit",
    steps: "insert 20 + 20 + 5, CANCEL",
    run(m) {
      m.coin(20); m.coin(20); m.coin(5);
      m.check("display shows 45", m => eq(disp(m), "45"));
      m.cancel();
      m.check("refund 45, credit 0", m => eq([ret(m), credit(m)], [45, 0]));
    } });
  S.push({ id: "T06", name: "Out of stock: Biscuit (stock 2)",
    steps: "buy Biscuit twice, then try a third time",
    run(m) {
      m.select(3);
      for (let i = 0; i < 2; i++) { m.coin(20); m.coin(10); m.buy(); m.cancel(); }
      m.check("2 Biscuits sold, stock 0", m => eq([sold(m).length, stock(m)[2]], [2, 0]));
      m.check("OUT OF STOCK LED on", m => eq(m.e.get("EMPTY"), 1));
      m.coin(20); m.coin(10); m.buy();
      m.check("third buy refused", m => eq(sold(m).length, 2));
      m.cancel();
      m.check("refund 30", m => eq(ret(m), 30));
    } });
  S.push({ id: "T07", name: "Overflow protection at 75",
    steps: "insert 20 x 3, then 20 (rejected), 10, 5, 5 (rejected)",
    run(m) {
      for (let i = 0; i < 3; i++) m.coin(20);
      m.coin(20);
      m.check("4th 20 coin returned, credit 60", m => eq([m.ledger.rejected, credit(m)], [20, 60]));
      m.coin(10); m.coin(5);
      m.check("credit 75 (maximum)", m => eq(disp(m), "75"));
      m.coin(5);
      m.check("next 5 returned, credit 75", m => eq([m.ledger.rejected, credit(m)], [25, 75]));
      m.cancel();
    } });
  S.push({ id: "T08", name: "Maximum change: 75 for Water gives 60",
    steps: "insert 75, buy Water",
    run(m) {
      m.select(1); for (const c of [20, 20, 20, 10, 5]) m.coin(c); m.buy();
      m.check("change 60 on display", m => eq(disp(m), "60"));
      m.cancel();
      m.check("60 returned", m => eq(ret(m), 60));
    } });
  S.push({ id: "T09", name: "No product selected",
    steps: "SEL = 00, insert 20, BUY",
    run(m) {
      m.coin(20); m.buy();
      m.check("buy refused, READY off", m => eq([sold(m), m.e.get("READY")], [[], 0]));
      m.cancel();
    } });
  S.push({ id: "T10", name: "Coin inserted while change is waiting",
    steps: "buy Water with 20, insert 10 during DONE",
    run(m) {
      m.select(1); m.coin(20); m.buy(); m.coin(10);
      m.check("10 returned, change still 5", m => eq([m.ledger.rejected, credit(m)], [10, 5]));
      m.cancel();
    } });
  S.push({ id: "T11", name: "BUY and CANCEL pressed together",
    steps: "Juice with 25, press both buttons in the same cycle",
    run(m) {
      m.select(2); m.coin(20); m.coin(5);
      for (let i = 0; i < 3; i++) m.frame({ ov: { BTN_BUY: 1, BTN_CAN: 1 } });
      m.wait(3);
      m.check("cancel wins: no vend, refund 25", m => eq([sold(m), ret(m)], [[], 25]));
    } });
  S.push({ id: "T14", name: "Long button hold counts once",
    steps: "hold INSERT for 40 cycles, hold BUY for 40 cycles",
    run(m) {
      m.select(1);
      m.frame({ ov: { K10: 1 } });
      for (let i = 0; i < 40; i++) m.frame({ ov: { K10: 1, BTN_INS: 1 } });
      m.wait(2);
      m.check("one coin of 10 accepted", m => eq(credit(m), 10));
      m.coin(10);
      for (let i = 0; i < 40; i++) m.frame({ ov: { BTN_BUY: 1 } });
      m.wait(3);
      m.check("exactly one Water", m => eq(sold(m), ["Water"]));
      m.cancel();
    } });
  S.push({ id: "T15", name: "Selection moved during BUY (race-free)",
    steps: "Juice with 30, flip SEL to Water in the BUY cycle",
    run(m) {
      m.select(2); m.coin(20); m.coin(10);
      m.frame({ ov: { BTN_BUY: 1 } });
      m.frame({ ov: { BTN_BUY: 1 }, set: { SEL1: 0, SEL0: 1 } });
      m.frame({ ov: { BTN_BUY: 1 } });
      m.wait(3);
      m.check("Juice dispensed, not Water", m => eq(sold(m), ["Juice"]));
      m.check("change 5 (Juice price used)", m => eq(credit(m), 5));
      m.check("Juice stock 3 to 2, Water 5", m => eq([stock(m)[1], stock(m)[0]], [2, 5]));
      m.cancel();
    } });
  S.push({ id: "T17", name: "Reset in the middle of a transaction",
    steps: "buy Biscuit, insert 20, press RESET",
    run(m) {
      m.select(3); m.coin(20); m.coin(10); m.buy(); m.cancel(); m.coin(20);
      m.reset();
      m.check("credit cleared, IDLE", m => eq([credit(m), st(m)], [0, "IDLE"]));
      m.check("shelves restocked 5/3/2", m => eq(stock(m), [5, 3, 2]));
    } });

  function runScenario(netlist, sc) {
    const m = new Machine(netlist);
    sc.run(m);
    m.runQueue();
    m.wait(4); m.runQueue();
    const v = m.view();
    m.checks.push({ label: "money balance holds", ok: v.balanced, got: JSON.stringify(m.ledger), cycle: m.cycle });
    return { id: sc.id, pass: m.checks.every(c => c.ok), checks: m.checks, cycles: m.cycle };
  }

  const api = { Machine, SCENARIOS: S, runScenario };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.VendingMachine = api;
})(typeof window !== "undefined" ? window : globalThis);
