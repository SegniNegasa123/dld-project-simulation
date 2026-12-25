// Pin-level simulator of the two-breadboard vending controller.
//
// It reads web/board.json (exported from scripts/breadboard_full.py) and joins the
// holes exactly as a breadboard does: the five holes of a half-column are one strip,
// each rail runs the full length of its board, a wire joins two strips, and a pressed
// button joins its two legs. The flip-flops, gates and adders then work pin by pin,
// so a wire in the wrong hole behaves wrongly here too.
// web/test_board.js checks it against the Python board model.

const RAILS = new Set(["TP", "TM", "BP", "BM"]);

export function nodeOf([b, r, c]) {
  if (RAILS.has(r)) return `${b}:${r}`;
  return `${b}:${"abcde".includes(r) ? "t" : "b"}:${c}`;
}

class DSU {
  constructor() { this.p = new Map(); }
  f(a) {
    if (!this.p.has(a)) this.p.set(a, a);
    let x = a;
    while (this.p.get(x) !== x) { this.p.set(x, this.p.get(this.p.get(x))); x = this.p.get(x); }
    return x;
  }
  u(a, b) { this.p.set(this.f(a), this.f(b)); }
}

export class BoardSim {
  constructor(data) {
    this.d = data;
    this.upto = data.steps.length;
    this.powered = true;
    this.pressed = new Set();
    this.state = new Map();          // "U1:0" -> Q
    this.result = null;
  }

  pinHole(ref, pin) {
    const ch = this.d.chips[ref], n = this.d.chipdef[ch.type].n;
    return pin <= n / 2 ? [ch.board, "f", ch.col + pin - 1] : [ch.board, "e", ch.col + n - pin];
  }

  chipsPlaced() {
    const s = new Set();
    for (const st of this.d.steps.slice(0, this.upto)) for (const it of st.items) if (it.k === "chip") s.add(it.ref);
    return [...s];
  }

  setPower(on) {
    this.powered = on;
    this.state.clear();              // the 103 capacitor pulses CANCEL at switch-on
    return this.evaluate();
  }

  setStep(n) { this.upto = n; return this.evaluate(); }

  press(name, down) {
    if (down) this.pressed.add(name); else this.pressed.delete(name);
    return this.evaluate();
  }

  evaluate() {
    const D = new DSU(), res = [], leds = [], items = [];
    for (const st of this.d.steps.slice(0, this.upto)) {
      for (const it of st.items) {
        items.push(it);
        if (it.k === "wire") D.u(nodeOf(it.a), nodeOf(it.b));
        else if (it.k === "button") {
          const k = this.d.buttons[it.name].col;
          for (const c of [k, k + 2]) D.u(nodeOf([1, "e", c]), nodeOf([1, "f", c]));
          if (this.pressed.has(it.name)) D.u(nodeOf([1, "a", k]), nodeOf([1, "a", k + 2]));
        } else if (it.k === "res") res.push([nodeOf(it.a), nodeOf(it.b)]);
        else if (it.k === "led") leds.push(it);
      }
    }
    const f = x => D.f(x);
    const supplyIn = items.some(i => i.k === "supply");
    const vcc = f(nodeOf(this.d.supply.plus)), gnd = f(nodeOf(this.d.supply.minus));
    const live = this.powered && supplyIn;
    const refs = this.chipsPlaced();
    const pn = new Map();
    const powered = new Set();
    for (const ref of refs) {
      const def = this.d.chipdef[this.d.chips[ref].type];
      for (let p = 1; p <= def.n; p++) pn.set(`${ref}.${p}`, f(nodeOf(this.pinHole(ref, p))));
      if (pn.get(`${ref}.${def.vcc}`) === vcc && pn.get(`${ref}.${def.gnd}`) === gnd) powered.add(ref);
    }
    const drivers = new Map();
    for (const ref of powered) for (const p of outputs(this.d.chipdef[this.d.chips[ref].type])) {
      const n = pn.get(`${ref}.${p}`);
      if (n !== vcc && n !== gnd && !drivers.has(n)) drivers.set(n, `${ref}.${p}`);
    }
    const pulls = new Map();
    for (const [a, b] of res) for (const [x, y] of [[a, b], [b, a]]) {
      const fx = f(x), fy = f(y);
      if ((fy === vcc || fy === gnd) && fx !== vcc && fx !== gnd) pulls.set(fx, fy === vcc ? 1 : 0);
    }
    const out = new Map();
    const level = n => {
      if (!live) return 0;
      if (n === vcc) return 1;
      if (n === gnd) return 0;
      if (drivers.has(n)) return out.has(drivers.get(n)) ? out.get(drivers.get(n)) : null;
      return pulls.has(n) ? pulls.get(n) : null;
    };
    const set = (k, v) => { if (out.get(k) !== v) { out.set(k, v); return true; } return false; };
    for (let it = 0; it < 40 && live; it++) {
      let changed = false;
      for (const ref of powered) {
        const def = this.d.chipdef[this.d.chips[ref].type];
        const lv = p => level(pn.get(`${ref}.${p}`));
        (def.ffs || []).forEach((ff, i) => {
          const key = `${ref}:${i}`;
          let q = this.state.get(key) || 0;
          if (lv(ff.R) === 1) q = 0; else if (lv(ff.S) === 1) q = 1;
          this.state.set(key, q);
          changed = set(`${ref}.${ff.Q}`, q) || changed;
          changed = set(`${ref}.${ff.QB}`, 1 - q) || changed;
        });
        for (const [t, a, b, y] of def.gates || []) {
          const va = lv(a), vb = lv(b);
          if (va === null || vb === null) continue;
          changed = set(`${ref}.${y}`, t === "AND" ? va & vb : va | vb) || changed;
        }
        if (def.adder) {
          const A = def.adder, xs = [...A.A, ...A.B, A.C0].map(lv);
          if (xs.includes(null)) continue;
          const tot = xs.slice(0, 4).reduce((s, v, i) => s + (v << i), 0) +
                      xs.slice(4, 8).reduce((s, v, i) => s + (v << i), 0) + xs[8];
          A.S.forEach((p, i) => { changed = set(`${ref}.${p}`, (tot >> i) & 1) || changed; });
          changed = set(`${ref}.${A.C4}`, (tot >> 4) & 1) || changed;
        }
      }
      if (!changed) break;
    }
    const lit = {};
    for (const it of leds) {
      const an = f(nodeOf(it.a)), ca = f(nodeOf(it.b));
      const toGround = res.some(([a, b]) => [f(a), f(b)].includes(ca) && [f(a), f(b)].includes(gnd));
      const name = it.label.split(" LED")[0];
      lit[name] = live && toGround && level(an) === 1;
    }
    for (const name of ["POWER", "VEND", "CHANGE", "5", "10", "20"]) if (!(name in lit)) lit[name] = false;
    this.result = {
      lit, live,
      pin: (ref, p) => pn.has(`${ref}.${p}`) ? level(pn.get(`${ref}.${p}`)) : null,
      hole: h => level(f(nodeOf(h))),
      ff: key => this.state.get(key) || 0,
      powered,
    };
    return this.result;
  }
}

function outputs(def) {
  if (def.ffs) return def.ffs.flatMap(ff => [ff.Q, ff.QB]);
  if (def.gates) return def.gates.map(g => g[3]);
  return [...def.adder.S, def.adder.C4];
}

// what each pin is called, for the hover readout
export function pinName(def, p) {
  if (p === def.vcc) return "VCC";
  if (p === def.gnd) return "GND";
  for (const [i, ff] of (def.ffs || []).entries()) {
    for (const [k, v] of Object.entries(ff)) {
      if (k === "tie") { if (v.includes(p)) return `unused input ${i + 1} (tied)`; continue; }
      if (v === p) return { S: "SET", R: "RESET", Q: "Q", QB: "Q\u0305" }[k] + (i + 1);
    }
  }
  for (const [i, g] of (def.gates || []).entries()) {
    const j = g.indexOf(p);
    if (j > 0) return `${i + 1}${["", "A", "B", "Y"][j]}`;
  }
  if (def.adder) {
    const A = def.adder;
    for (const k of ["A", "B", "S"]) { const j = A[k].indexOf(p); if (j >= 0) return (k === "S" ? "\u03a3" : k) + (j + 1); }
    if (p === A.C0) return "C0 carry in";
    if (p === A.C4) return "C4 carry out";
  }
  return "";
}
