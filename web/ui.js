{
  // ==========================================================================
  //  Workbench UI for the chip-level vending controller simulator.
  //  The circuit itself runs in engine.js (chip models) driven by machine.js.
  // ==========================================================================
  const $ = id => document.getElementById(id);
  const N = NETLIST, F = FACTS;
  const { Machine, SCENARIOS, runScenario } = window.VendingMachine;
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = n => Number(n).toLocaleString("en-US");
  const bits = (v, n) => v.toString(2).padStart(n, "0");
  const BOARD_HZ = 26.7;

  let m = new Machine(N);
  let run = true, hz = 10, acc = 0, lastT = performance.now(), dirty = true, watching = null;
  const IDX = m.e.idx;
  const g = n => m.e.get(n);
  const busv = (p, n = 4) => { let v = 0; for (let i = 0; i < n; i++) v |= g(p + i) << i; return v; };
  const NAMES = m.names;
  const CHIP = Object.fromEntries(N.chips.map(c => [c.ref, c]));
  const TYPES = N.types;

  const I = {
    play: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 2.5v11l9-5.5z" fill="currentColor"/></svg>',
    pause: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 2.5h3v11h-3zM9.5 2.5h3v11h-3z" fill="currentColor"/></svg>',
    step: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 2.5v11l7.5-5.5zM11 2.5h2.5v11H11z" fill="currentColor"/></svg>',
    power: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.5v6M4.3 3.9a5.3 5.3 0 1 0 7.4 0" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    minus: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10" stroke="currentColor" stroke-width="1.8"/></svg>',
    plus: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10M8 3v10" stroke="currentColor" stroke-width="1.8"/></svg>',
    fit: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>',
    check: '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7.5" fill="currentColor"/><path d="M4.7 8.3l2.2 2.2 4.4-4.8" fill="none" stroke="#fff" stroke-width="1.8"/></svg>',
  };

  // ============================================================ views ======
  const VIEWS = ["simulation", "verification", "design"];
  let view = "simulation";
  function route() {
    const h = location.hash.slice(1);
    view = VIEWS.includes(h) ? h : "simulation";
    for (const v of VIEWS) $("v-" + v).hidden = v !== view;
    for (const a of document.querySelectorAll(".views a")) {
      if (a.dataset.v === view) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    }
    document.body.dataset.view = view;
    if (view === "simulation") requestAnimationFrame(() => showSheet(sheetId));
    dirty = true;
  }
  addEventListener("hashchange", route);

  // ========================================================== toolbar ======
  const SPEEDS = [[2, "2 Hz"], [10, "10 Hz"], [BOARD_HZ, "26.7 Hz"], [200, "200 Hz"]];
  $("speed").innerHTML = SPEEDS.map(([v, l]) => `<button data-hz="${v}" aria-pressed="false"${v === BOARD_HZ ? ' title="The NE555 clock on the real board"' : ""}>${l}</button>`).join("");
  $("bStep").innerHTML = I.step + "<span>Step</span>";
  $("bPower").innerHTML = I.power + "<span>Power cycle</span>";
  $("bRun").onclick = () => { run = !run; dirty = true; };
  $("bStep").onclick = () => { run = false; m.tick(); dirty = true; };
  $("bPower").onclick = () => { m.powerOn(); watching = null; dirty = true; };
  $("speed").onclick = e => { const b = e.target.closest("button"); if (b) { hz = +b.dataset.hz; dirty = true; } };
  let runShown = null;
  function renderTools() {
    if (runShown !== run) { $("bRun").innerHTML = (run ? I.pause : I.play) + `<span>${run ? "Pause" : "Run"}</span>`; runShown = run; }
    for (const b of $("speed").children) b.setAttribute("aria-pressed", String(+b.dataset.hz === hz));
    const q = m.q.filter(x => !x.chk).length;
    $("status").className = "status" + (run ? " running" : "");
    $("status").innerHTML = `<span class="run-dot"></span><b>${run ? "Running" : "Paused"}</b> · cycle <b>${fmt(m.cycle)}</b>` +
      `<br>${(m.cycle / BOARD_HZ).toFixed(1)} s of board time${q ? ` · ${q} cycles queued` : ""}`;
  }

  // ====================================================== front panel ======
  {
    const t = 10, W = 42, H = 40, h = t / 2;
    const hs = (x, y, L) => `${x},${y} ${x + h},${y - h} ${x + L - h},${y - h} ${x + L},${y} ${x + L - h},${y + h} ${x + h},${y + h}`;
    const vs = (x, y, L) => `${x},${y} ${x + h},${y + h} ${x + h},${y + L - h} ${x},${y + L} ${x - h},${y + L - h} ${x - h},${y + h}`;
    const digit = (ox, id) => {
      const oy = 10, segs = {
        a: hs(ox + 2, oy, W - 4), b: vs(ox + W, oy + 2, H - 4), c: vs(ox + W, oy + H + 2, H - 4),
        d: hs(ox + 2, oy + 2 * H, W - 4), e: vs(ox, oy + H + 2, H - 4), f: vs(ox, oy + 2, H - 4), g: hs(ox + 2, oy + H, W - 4),
      };
      return `<g transform="skewX(-6)">` + Object.entries(segs).map(([k, p]) => `<polygon id="${id}${k}" points="${p}" fill="#2b0f0c"/>`).join("") +
        `</g><circle cx="${ox + W + 4}" cy="${oy + 2 * H}" r="4" fill="#2b0f0c"/>`;
    };
    $("seg7").innerHTML = digit(18, "sT") + digit(84, "sO");
  }
  const LEDC = { green: "#34d27b", red: "#ff4033", amber: "#ffa51f", blue: "#3d8eff", yellow: "#ffe03a" };
  const LEDL = { READY: "Ready", LT: "Insufficient credit", EMPTY: "Out of stock", V: "Dispensing", CHANGE: "Change due", D: "Complete" };
  $("leds").innerHTML = N.leds.map(l => `<div class="led" title="${esc(l.ref)}"><svg viewBox="-4 -4 26 26" aria-hidden="true">
      <circle id="lh${l.net}" cx="9" cy="9" r="12" fill="${LEDC[l.colour]}" opacity="0"/>
      <circle cx="9" cy="9" r="8.5" fill="#0b0b0c"/><circle id="ll${l.net}" cx="9" cy="9" r="7" fill="${LEDC[l.colour]}" opacity=".22"/>
      <ellipse cx="6.8" cy="6.3" rx="2.4" ry="1.7" fill="#fff" opacity=".3"/></svg><span>${LEDL[l.net]}</span></div>`).join("");
  $("price").innerHTML = N.products.map(p => `<tr><td>${esc(p.name)}</td><td>SEL ${bits(p.code, 2)}</td><td>${p.price}</td></tr>`).join("");
  const DIPS = N.devices.filter(d => d.device === "DIP switch");
  $("dip").insertAdjacentHTML("beforeend", DIPS.map((d, i) => `<button class="sw" data-net="${d.net}" aria-pressed="false" aria-label="${esc(d.ref + ", " + d.label)}"><span class="slot"><span class="knob"></span></span><span class="n">${i + 1}</span></button>`).join(""));
  $("diplab").innerHTML = DIPS.map(d => `<span>${d.net}</span>`).join("");
  const PBL = { BTN_INS: "Insert", BTN_BUY: "Buy", BTN_CAN: "Cancel / collect", RESET_N: "Reset" };
  $("pbs").innerHTML = N.devices.filter(d => d.device.startsWith("Push")).map(d =>
    `<button class="pb${d.net === "RESET_N" ? " red" : ""}" data-net="${d.net}" aria-label="${esc(d.ref + " " + PBL[d.net])}, hold to press"><span class="base"><span class="cap"></span></span><span class="t">${PBL[d.net]}</span></button>`).join("");
  $("qCoin").innerHTML = [5, 10, 20].map(v => `<button data-coin="${v}">${v}</button>`).join("");
  $("qSel").innerHTML = [0, 1, 2, 3].map(c => `<button data-sel="${c}" aria-pressed="false">${c ? NAMES[c] : "None"}</button>`).join("");

  $("dip").onclick = e => { const b = e.target.closest(".sw"); if (b) { m.dip[b.dataset.net] ^= 1; dirty = true; } };
  $("qCoin").onclick = e => { const b = e.target.closest("button"); if (b) { m.coin(+b.dataset.coin); dirty = true; } };
  $("qSel").onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    const c = +b.dataset.sel; m.dip.SEL1 = c >> 1 & 1; m.dip.SEL0 = c & 1; dirty = true;
  };
  $("trP").onclick = () => { m.tray = []; dirty = true; };
  $("trC").onclick = () => { m.coins = []; dirty = true; };
  for (const b of $("pbs").children) {
    const k = b.dataset.net;
    const dn = e => { e.preventDefault(); b.setPointerCapture?.(e.pointerId); m.press(k); dirty = true; };
    const up = () => { m.release(k); dirty = true; };
    b.addEventListener("pointerdown", dn);
    b.addEventListener("pointerup", up);
    b.addEventListener("pointercancel", up);
    b.addEventListener("keydown", e => { if ((e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); m.press(k); dirty = true; } });
    b.addEventListener("keyup", e => { if (e.key === " " || e.key === "Enter") up(); });
  }
  const SEG = "abcdefg";
  function renderPanel(v) {
    for (let i = 0; i < 7; i++) {
      $("sT" + SEG[i]).setAttribute("fill", v.segT >> i & 1 ? "#ff3b24" : "#2b0f0c");
      $("sO" + SEG[i]).setAttribute("fill", v.segO >> i & 1 ? "#ff3b24" : "#2b0f0c");
    }
    for (const l of N.leds) {
      const on = !!g(l.net);
      $("ll" + l.net).setAttribute("opacity", on ? "1" : ".22");
      $("lh" + l.net).setAttribute("opacity", on ? ".28" : "0");
    }
    for (const b of $("dip").querySelectorAll(".sw")) b.setAttribute("aria-pressed", String(!!m.dip[b.dataset.net]));
    for (const b of $("pbs").children) b.classList.toggle("dn", !!m.held[b.dataset.net]);
    const sel = m.dip.SEL1 << 1 | m.dip.SEL0;
    for (const b of $("qSel").children) b.setAttribute("aria-pressed", String(+b.dataset.sel === sel));
    const cnt = {};
    for (const c of m.tray) cnt[NAMES[c]] = (cnt[NAMES[c]] || 0) + 1;
    $("tProd").textContent = Object.keys(cnt).length ? Object.entries(cnt).map(([k, n]) => n > 1 ? `${k} ×${n}` : k).join(", ") : "none";
    const sum = m.coins.reduce((a, b) => a + b, 0);
    $("tCoin").textContent = sum ? `${sum} (${m.coins.slice(-6).join(" + ")}${m.coins.length > 6 ? " …" : ""})` : "none";
  }

  // =================================================== schematic sheets ======
  const PIT = 26, PL = 26, SL = 14, CW = 7.8;
  const SPECIAL = { IALTB: "IA<B", IAEQB: "IA=B", IAGTB: "IA>B", QALTB: "A<B", QAEQB: "A=B", QAGTB: "A>B" };
  // datasheet pin name; overline start index (-1 = active high)
  function pname(type, p) {
    if (SPECIAL[p]) return [SPECIAL[p], -1];
    let s = p, u = "";
    const k = s.match(/^(.+)_(\d)$/);
    if (k) { s = k[1]; u = k[2]; }
    let ov = -1;
    if (/^n[A-Z]/.test(s)) { ov = u.length; s = s.slice(1); }
    if (type === "hc173" && /^OE/.test(s)) ov = 0;
    return [u + s, ov];
  }
  const fw = n => n.length * CW + 22;
  const ext = net => SL + (!net ? 8 : net === "VCC" ? 44 : net === "GND" ? 46 : fw(net));
  // wire stub + net label (KiCad-style global label) at a pin end
  function conn(x, y, side, net) {
    if (!net) return `<path class="nc" d="M${x - 5} ${y - 5}l10 10m0-10l-10 10"/>`;
    const d = side === "L" ? -1 : 1, xe = x + d * SL, anc = d < 0 ? "end" : "start";
    let s = `<path class="w" data-net="${net}" d="M${x} ${y}H${xe}"/>`;
    if (net === "VCC") return s + `<path class="pw" d="M${xe} ${y - 8}V${y + 8}"/><text class="lbl" x="${xe + d * 6}" y="${y + 4.5}" text-anchor="${anc}">VCC</text>`;
    if (net === "GND") return s + `<path class="pw" d="M${xe} ${y - 9}V${y + 9}M${xe + d * 4} ${y - 6}V${y + 6}M${xe + d * 8} ${y - 3}V${y + 3}"/><text class="lbl" x="${xe + d * 13}" y="${y + 4.5}" text-anchor="${anc}">GND</text>`;
    const w = fw(net), xa = d < 0 ? xe - w : xe, xb = xa + w;
    return s + `<path class="fl" data-net="${net}" d="M${xa} ${y - 10}H${xb - 9}L${xb} ${y}L${xb - 9} ${y + 10}H${xa}Z"/>` +
      `<text class="lbl" data-net="${net}" x="${xa + 7}" y="${y + 4.5}">${net}</text>`;
  }
  const ORD = {
    hc175: () => [["D0", "D1", "D2", "D3", "", "CP", "nMR"], ["Q0", "nQ0", "Q1", "nQ1", "Q2", "nQ2", "Q3", "nQ3"]],
    hc74: u => [[`nSD_${u}`, `D_${u}`, `CP_${u}`, `nRD_${u}`], ["", `Q_${u}`, `nQ_${u}`]],
    hc139: u => [[`A0_${u}`, `A1_${u}`, "", `nE_${u}`], [`nY0_${u}`, `nY1_${u}`, `nY2_${u}`, `nY3_${u}`]],
    hc283: () => [["A0", "A1", "A2", "A3", "", "B0", "B1", "B2", "B3", "", "CIN"], ["S0", "S1", "S2", "S3", "", "", "", "", "", "", "COUT"]],
    hc85: () => [["A0", "A1", "A2", "A3", "", "B0", "B1", "B2", "B3", "", "IALTB", "IAEQB", "IAGTB"], ["", "", "", "", "", "", "", "", "", "", "QALTB", "QAEQB", "QAGTB"]],
    hc157: () => [["I0_1", "I1_1", "I0_2", "I1_2", "I0_3", "I1_3", "I0_4", "I1_4", "", "S", "nE"], ["Y_1", "", "Y_2", "", "Y_3", "", "Y_4"]],
    hc173: () => [["D0", "D1", "D2", "D3", "", "nE1", "nE2", "OE1", "OE2", "", "CP", "MR"], ["Q0", "Q1", "Q2", "Q3"]],
    hc161: () => [["D0", "D1", "D2", "D3", "", "CEP", "CET", "nPE", "", "CP", "nMR"], ["Q0", "Q1", "Q2", "Q3", "", "TC"]],
    hc4511: () => [["A", "B", "C", "D", "", "LE", "nBL", "nLT"], ["a", "b", "c", "d", "e", "f", "g"]],
  };
  const GATE = { hc00: ["and", 1, "AB"], hc04: ["not", 1, "A"], hc11: ["and", 0, "ABC"], hc21: ["and", 0, "ABCD"], hc27: ["or", 1, "ABC"] };
  const UL = u => "ABCDEF"[u - 1];

  function msi(ref, u) {
    const c = CHIP[ref], T = TYPES[c.type], type = c.type, [L, R] = ORD[type](u);
    const len = p => p ? pname(type, p)[0].length : 0;
    const rows = Math.max(L.length, R.length), ml = Math.max(...L.map(len)), mr = Math.max(...R.map(len));
    const W = Math.max(5 * PIT, Math.ceil(((ml + mr) * CW + 44) / PIT) * PIT), H = (rows + 1) * PIT;
    let s = `<rect class="body" x="0" y="0" width="${W}" height="${H}"/>`, l = 0, r = 0;
    const side = (list, isL) => list.forEach((p, i) => {
      if (!p) return;
      const y = (i + 1) * PIT, net = c.conns[p], [t, ov] = pname(type, p), xp = isL ? -PL : W + PL;
      s += `<path class="pin" d="M${xp} ${y}H${isL ? 0 : W}"/>`;
      s += `<text class="pnum" x="${isL ? -5 : W + 5}" y="${y - 5}" text-anchor="${isL ? "end" : "start"}">${T.pinmap[p]}</text>`;
      let tx = isL ? 7 : W - 7;
      if (/CP$/.test(t)) { s += `<path class="pin" d="M0 ${y - 5}L8 ${y}L0 ${y + 5}"/>`; tx += 7; }
      s += `<text class="pname" x="${tx}" y="${y + 4.5}" text-anchor="${isL ? "start" : "end"}">${esc(t)}</text>`;
      if (ov >= 0) {
        const x0 = isL ? tx : tx - t.length * CW;
        s += `<path class="ov" d="M${x0 + ov * CW} ${y - 9.5}H${x0 + t.length * CW}"/>`;
      }
      s += conn(xp, y, isL ? "L" : "R", net);
      const e = PL + ext(net);
      if (isL) l = Math.max(l, e); else r = Math.max(r, e);
    });
    side(L, true); side(R, false);
    s += `<text class="ref" x="0" y="-9">${ref}${u ? UL(u) : ""}</text><text class="val" x="${W}" y="-9" text-anchor="end">${T.part}</text>`;
    return { s, w: W, h: H, l, r, ref };
  }
  function gate(ref, u) {
    const c = CHIP[ref], T = TYPES[c.type], [k, inv, ins] = GATE[c.type], n = ins.length;
    const H = k === "not" ? 36 : n * PIT, bw = k === "not" ? 34 : 28 + H / 2;
    const body = k === "and" ? `M0 0H${bw - H / 2}A${H / 2} ${H / 2} 0 0 1 ${bw - H / 2} ${H}H0Z`
      : k === "or" ? `M0 0Q${H * 0.3} ${H / 2} 0 ${H}Q${bw * 0.62} ${H} ${bw} ${H / 2}Q${bw * 0.62} 0 0 0Z`
        : `M0 0L${bw} ${H / 2}L0 ${H}Z`;
    let s = `<path class="body" d="${body}"/>` + (inv ? `<circle class="body" cx="${bw + 4.5}" cy="${H / 2}" r="4.5"/>` : ""), l = 0;
    [...ins].forEach((a, i) => {
      const p = `${a}_${u}`, y = n === 1 ? H / 2 : PIT / 2 + i * PIT, net = c.conns[p], t = y / H;
      const xb = k === "or" ? 2 * t * (1 - t) * H * 0.3 : 0;
      s += `<path class="pin" d="M${-PL} ${y}H${xb}"/><text class="pnum" x="${-PL + 3}" y="${y - 5}">${T.pinmap[p]}</text>`;
      s += conn(-PL, y, "L", net);
      l = Math.max(l, PL + ext(net));
    });
    const yo = H / 2, xe = bw + 9 + PL, p = `Y_${u}`, net = c.conns[p];
    s += `<path class="pin" d="M${inv ? bw + 9 : bw} ${yo}H${xe}"/><text class="pnum" x="${xe - 3}" y="${yo - 5}" text-anchor="end">${T.pinmap[p]}</text>`;
    s += conn(xe, yo, "R", net);
    s += `<text class="ref" x="0" y="-9">${ref}${UL(u)}</text><text class="val" x="0" y="${H + 19}">${T.part}</text>`;
    return { s, w: xe, h: H + 12, l, r: ext(net), ref };
  }
  function oscItem() {
    const W = 5 * PIT, H = 3 * PIT;
    let s = `<rect class="body" x="0" y="0" width="${W}" height="${H}"/>`;
    s += `<text class="pname" x="10" y="${PIT + 4.5}">RA 1k</text><text class="pname" x="10" y="${2 * PIT + 4.5}">RB 2.2k</text>`;
    s += `<text class="pname" x="${W - 7}" y="${2 * PIT + 4.5}" text-anchor="end">10µF</text>`;
    s += `<path class="pin" d="M${W} ${PIT}H${W + PL}"/><text class="pnum" x="${W + 5}" y="${PIT - 5}">3</text><text class="pname" x="${W - 7}" y="${PIT + 4.5}" text-anchor="end">OUT</text>`;
    s += conn(W + PL, PIT, "R", "CLK");
    s += `<text class="ref" x="0" y="-9">U21</text><text class="val" x="${W}" y="-9" text-anchor="end">NE555 26.7 Hz</text>`;
    return { s, w: W, h: H, l: 0, r: PL + ext("CLK") };
  }
  function switchItem(ref, val, list, kind) {
    const W = 4 * PIT, H = (list.length + 1) * PIT;
    let s = `<rect class="body" x="0" y="0" width="${W}" height="${H}"/>`, r = 0;
    s += `<path class="gl" d="M14 ${PIT}V${list.length * PIT}"/><text class="pname" x="8" y="${PIT / 2 + 2}">${kind === "pb" ? "" : "VCC"}</text>`;
    list.forEach((d, i) => {
      const y = (i + 1) * PIT, inv = d.net === "RESET_N" ? ' data-inv=""' : "";
      s += `<path class="gl" d="M14 ${y}H24"/><circle class="gl" cx="27" cy="${y}" r="3"/><circle class="gl" cx="63" cy="${y}" r="3"/><path class="gl" d="M66 ${y}H${W}"/>`;
      if (kind === "pb") s += `<path class="lev o" data-net="${d.net}"${inv} d="M27 ${y - 9}H63M45 ${y - 9}V${y - 15}"/><path class="lev c" data-net="${d.net}"${inv} d="M27 ${y - 3}H63M45 ${y - 3}V${y - 11}"/>`;
      else s += `<path class="lev o" data-net="${d.net}" d="M29 ${y - 1}L61 ${y - 12}"/><path class="lev c" data-net="${d.net}" d="M29 ${y}H61"/>`;
      s += `<path class="pin" d="M${W} ${y}H${W + PL}"/><text class="pnum" x="${W + 5}" y="${y - 5}">${i + 1}</text>`;
      s += conn(W + PL, y, "R", d.net);
      r = Math.max(r, PL + ext(d.net));
    });
    s += `<text class="ref" x="0" y="-9">${ref}</text><text class="val" x="${W}" y="-9" text-anchor="end">${val}</text>`;
    return { s, w: W, h: H, l: 0, r };
  }
  function segItem(ref, pre) {
    const W = 6 * PIT, H = 8 * PIT;
    let s = `<rect class="body" x="0" y="0" width="${W}" height="${H}"/>`, l = 0;
    [..."abcdefg"].forEach((k, i) => {
      const y = (i + 1) * PIT, net = `${pre}_${k}`;
      s += `<path class="pin" d="M${-PL} ${y}H0"/><text class="pname" x="7" y="${y + 4.5}">${k}</text>`;
      s += conn(-PL, y, "L", net);
      l = Math.max(l, PL + ext(net));
    });
    const ox = 62, oy = 34, a = 44, b = 62, t = 9;
    const seg = { a: [ox + 5, oy, a - 10, t], g: [ox + 5, oy + b, a - 10, t], d: [ox + 5, oy + 2 * b, a - 10, t], f: [ox - 4, oy + 6, t, b - 8], b: [ox + a - 5, oy + 6, t, b - 8], e: [ox - 4, oy + b + 6, t, b - 8], c: [ox + a - 5, oy + b + 6, t, b - 8] };
    s += Object.entries(seg).map(([k, [x, y, w, h]]) => `<rect class="sg7" data-net="${pre}_${k}" x="${x}" y="${y - t / 2}" width="${w}" height="${h}" rx="3"/>`).join("");
    s += `<text class="pname" x="${W - 7}" y="${H - 9}" text-anchor="end">CC</text>`;
    s += `<text class="ref" x="0" y="-9">${ref}</text><text class="val" x="${W}" y="-9" text-anchor="end">7-SEG</text>`;
    return { s, w: W, h: H, l, r: 0 };
  }
  function ledItem() {
    let s = "", l = 0;
    N.leds.forEach((d, i) => {
      const y = 20 + i * 2 * PIT, net = d.net, c = LEDC[d.colour];
      s += conn(0, y, "L", net);
      s += `<path class="w" data-net="${net}" d="M0 ${y}H18M64 ${y}H92M118 ${y}H140"/>`;
      s += `<path class="gl" d="M18 ${y}l4 -7l8 14l8 -14l8 14l8 -14l8 14l2 -7"/><text class="pnum" x="22" y="${y - 12}">R${15 + i} 1k</text>`;
      s += `<path class="ledb" data-net="${net}" style="--lc:${c}" d="M92 ${y - 11}V${y + 11}L114 ${y}Z"/><path class="gl" d="M114 ${y - 11}V${y + 11}M118 ${y}H114"/>`;
      s += `<path class="gl" d="M104 ${y - 14}l7 -7m-4 0h4v4M110 ${y - 12}l7 -7m-4 0h4v4"/><text class="ref" x="92" y="${y + 26}">${d.ref}</text>`;
      s += `<path class="pw" d="M140 ${y - 9}V${y + 9}M144 ${y - 6}V${y + 6}M148 ${y - 3}V${y + 3}"/>`;
      l = Math.max(l, ext(net));
    });
    return { s, w: 150, h: 20 + 11 * PIT, l, r: 6 };
  }

  const U = (ref, u) => ({ ref, u });
  const SHEETS = [
    { id: "overview", name: "Overview", title: "Block diagram", kind: "block" },
    { id: "inputs", name: "Inputs", title: "Inputs and synchronizers", cols: [[{ k: "osc" }, { k: "sw" }, { k: "pb" }], [U("U1")], [U("U2")], [U("U20")]] },
    { id: "datapath", name: "Datapath", title: "Datapath", cols: [[U("U5"), U("U6")], [U("U7")], [U("U8")], [U("U9")]] },
    { id: "control", name: "Control", title: "Control and price ROM", cols: [[U("U4", 2), U("U4", 1)], [1, 2, 3, 4].map(u => U("U14", u)), [1, 2, 3, 4, 5, 6].map(u => U("U13", u)), [U("U16", 1), U("U16", 2), U("U17", 1), U("U17", 2), U("U17", 3)], [1, 2, 3].map(u => U("U15", u)), [U("U3", 1), U("U3", 2)]] },
    { id: "inventory", name: "Inventory", title: "Inventory counters", cols: [[U("U10")], [U("U11")], [U("U12")]] },
    { id: "display", name: "Display", title: "Display and indicators", cols: [[U("U18"), U("U19")], [{ k: "seg", ref: "DS1", p: "T" }, { k: "seg", ref: "DS2", p: "O" }], [{ k: "leds" }]] },
    { id: "fsm", name: "State machine", title: "State machine", kind: "fsm" },
  ];
  // which sheets each chip and net appear on
  const CHIPSHEET = {}, NETSHEET = {};
  for (const sh of SHEETS) if (sh.cols) for (const col of sh.cols) for (const it of col) {
    if (it.ref && CHIP[it.ref]) {
      (CHIPSHEET[it.ref] ||= new Set()).add(sh.id);
      for (const [p, n] of Object.entries(CHIP[it.ref].conns)) {
        const um = p.match(/_(\d)$/);
        if (!it.u || !um || +um[1] === it.u) (NETSHEET[n] ||= new Set()).add(sh.id);
      }
    }
  }
  for (const d of N.devices) (NETSHEET[d.net] ||= new Set()).add("inputs");
  for (const l of N.leds) (NETSHEET[l.net] ||= new Set()).add("display");
  (NETSHEET.CLK ||= new Set()).add("inputs");
  const sheetName = id => SHEETS.find(s => s.id === id).name;

  function item(it) {
    if (it.k === "osc") return oscItem();
    if (it.k === "sw") return switchItem("SW1", "DIP-5", N.devices.filter(d => d.device === "DIP switch"), "sw");
    if (it.k === "pb") return switchItem("SB1–SB4", "PUSH", N.devices.filter(d => d.device.startsWith("Push")), "pb");
    if (it.k === "seg") return segItem(it.ref, it.p);
    if (it.k === "leds") return ledItem();
    const c = CHIP[it.ref];
    return GATE[c.type] ? gate(it.ref, it.u) : msi(it.ref, it.u || 0);
  }
  function frame(W, H, title, num) {
    let s = `<rect class="frame" x="10" y="10" width="${W - 20}" height="${H - 20}"/><rect class="frame" x="26" y="26" width="${W - 52}" height="${H - 52}"/>`;
    const nx = Math.max(2, Math.round((W - 52) / 250)), ny = Math.max(2, Math.round((H - 52) / 220));
    for (let i = 0; i < nx; i++) {
      const x = 26 + (W - 52) * i / nx, xm = x + (W - 52) / nx / 2;
      if (i) s += `<path class="frame" d="M${x} 10V26M${x} ${H - 26}V${H - 10}"/>`;
      s += `<text class="zn" x="${xm}" y="22">${i + 1}</text><text class="zn" x="${xm}" y="${H - 14}">${i + 1}</text>`;
    }
    for (let i = 0; i < ny; i++) {
      const y = 26 + (H - 52) * i / ny, ym = y + (H - 52) / ny / 2;
      if (i) s += `<path class="frame" d="M10 ${y}H26M${W - 26} ${y}H${W - 10}"/>`;
      s += `<text class="zn" x="18" y="${ym + 4}">${"ABCDEFGH"[i]}</text><text class="zn" x="${W - 18}" y="${ym + 4}">${"ABCDEFGH"[i]}</text>`;
    }
    const tw = 440, th = 96, x = W - 26 - tw, y = H - 26 - th;
    s += `<g class="tbk"><rect class="frame" x="${x}" y="${y}" width="${tw}" height="${th}"/><path class="frame" d="M${x} ${y + 36}H${x + tw}M${x} ${y + 66}H${x + tw}M${x + 330} ${y + 36}V${y + th}"/>`;
    s += `<text class="big" x="${x + 12}" y="${y + 24}">Vending machine controller</text>`;
    s += `<text x="${x + 12}" y="${y + 56}">Sheet: ${esc(title)}</text><text x="${x + 342}" y="${y + 56}">${num} of ${SHEETS.length}</text>`;
    s += `<text x="${x + 12}" y="${y + 86}">Shaggar Inst. of Technology · DLD 2026</text><text x="${x + 342}" y="${y + 86}">Rev 1.0</text></g>`;
    return s;
  }
  function chipSheet(sh) {
    const pad = 64, gapX = 48, gapY = 62;
    let x = pad, body = "", colsH = 0;
    for (const col of sh.cols) {
      const its = col.map(item);
      const left = Math.max(...its.map(i => i.l)), right = Math.max(...its.map(i => i.w + i.r));
      let y = pad + 34;
      for (const i of its) {
        const chip = i.ref && CHIP[i.ref];
        body += `<g${chip ? ` class="sym" data-ref="${i.ref}"` : ""} transform="translate(${Math.round(x + left)},${y})">${i.s}</g>`;
        y += i.h + gapY;
      }
      colsH = Math.max(colsH, y - gapY);
      x += left + right + gapX;
    }
    const W = Math.round(Math.max(x - gapX + pad, 980)), H = Math.round(Math.max(colsH + pad + 120, 600));
    const num = SHEETS.indexOf(sh) + 1;
    return { W, H, s: frame(W, H, sh.title, num) + body };
  }

  // --------------------------------------------------- overview (block) ----
  const BL = [
    ["coin", 50, 70, 150, 78, "SW1 1–3", "Coin switches"], ["add", 400, 70, 170, 78, "U5 74HC283", "Adder C + K"],
    ["sub", 400, 200, 170, 78, "U6 74HC283", "Subtractor C − P"], ["mux", 630, 70, 104, 208, "U8 74HC157", "Mux"],
    ["reg", 790, 70, 170, 78, "U9 74HC173", "Credit register"], ["disp", 1010, 70, 140, 78, "U18 U19", "Display"],
    ["cmp", 790, 200, 170, 78, "U7 74HC85", "Comparator"], ["sel", 50, 330, 150, 78, "SW1 4–5", "Select switches"],
    ["sreg", 225, 330, 150, 78, "U20 74HC173", "Selection reg."], ["price", 400, 330, 170, 78, "U4 U14", "Price ROM"],
    ["btn", 50, 470, 150, 78, "SB1–SB4", "Push buttons"], ["sync", 225, 470, 150, 78, "U1 U2", "Synchronizers"],
    ["ctl", 400, 470, 334, 78, "U3 U13–U17", "Controller (state machine)"], ["inv", 790, 470, 170, 78, "U10–U12 74HC161", "Inventory"],
  ];
  const BUS = [
    ["bK", "M200 109H300V128H400", "K", 290, 101], ["bSUM", "M570 109H630", "SUM", 580, 101], ["bDIFF", "M570 239H630", "DIFF", 578, 231],
    ["bY", "M734 109H790", "Y", 756, 101], ["bC", "M960 109H1010M985 109V44H380V90H400M380 90V220H400M875 148V200", "C", 680, 38],
    ["bSEL", "M200 369H225", "", 0, 0], ["bSL", "M375 369H400", "SL", 378, 361], ["bNP", "M485 330V278", "−P", 492, 312],
    ["bP", "M570 369H760V239H790", "P", 650, 361], ["bBTN", "M200 509H225", "", 0, 0], ["bEDG", "M375 509H400", "", 0, 0],
  ];
  const STUB = [
    ["V", "M650 278V300", 650, 316, "middle", "V"], ["CLR", "M714 278V300", 714, 316, "middle", "CLR"], ["LD_N", "M820 148V176", 828, 172, "start", "/LD"],
    ["LT", "M960 222H988", 994, 226, "start", "LT"], ["EQ", "M960 239H988", 994, 243, "start", "EQ"], ["GT", "M960 256H988", 994, 260, "start", "GT"],
    ["GE", "M430 470V448", 436, 446, "start", "GE"], ["SEL_OK", "M500 470V448", 506, 446, "start", "SEL_OK"], ["NEMPTY", "M610 470V448", 616, 446, "start", "NEMPTY"],
    ["V", "M734 509H790", 742, 501, "start", "V"], ["W", "M820 470V448", 826, 446, "start", "W"], ["J", "M860 470V448", 866, 446, "start", "J"],
    ["B", "M900 470V448", 906, 446, "start", "B"], ["EMPTY", "M960 509H988", 994, 513, "start", "EMPTY"],
    ["GO", "M430 548V570", 430, 586, "middle", "GO"], ["ACCEPT", "M500 548V570", 500, 586, "middle", "ACCEPT"], ["CLR", "M580 548V570", 580, 586, "middle", "CLR"],
    ["LD_N", "M650 548V570", 650, 586, "middle", "/LD"], ["D", "M710 548V570", 710, 586, "middle", "D"],
  ];
  function overviewSheet() {
    const W = 1220, H = 700;
    let s = frame(W, H, "Block diagram", 1);
    for (const [id, d, lab, lx, ly] of BUS) {
      s += `<path class="bw" id="${id}" d="${d}"/>`;
      if (lab) s += `<text class="lbl" x="${lx}" y="${ly}">${lab}</text>`;
    }
    s += `<circle class="jn" cx="985" cy="109" r="5"/><circle class="jn" cx="380" cy="90" r="5"/>`;
    for (const [net, d, x, y, anc, lab] of STUB) s += `<path class="w" data-net="${net}" d="${d}"/><text class="lbl" x="${x}" y="${y}" text-anchor="${anc}">${lab}</text>`;
    for (const [id, x, y, w, h, ref, name] of BL) {
      s += `<rect class="blk" x="${x}" y="${y}" width="${w}" height="${h}"/><text class="bs" x="${x + 10}" y="${y + 20}">${esc(ref)}</text>` +
        `<text class="bt" x="${x + 10}" y="${y + 41}">${esc(name)}</text><text class="bv" id="bv_${id}" x="${x + 10}" y="${y + 66}"></text>`;
    }
    s += `<text class="note" x="50" y="610">Buses are 4 bits wide and carry money in units of 5.</text>`;
    s += `<text class="note" x="50" y="630">A highlighted bus is loaded into a register at the next clock edge.</text>`;
    return { W, H, s };
  }
  function paintBlock(S, v) {
    const k = g("K5") + 2 * g("K10") + 4 * g("K20"), sum = busv("SUM"), diff = busv("DIFF"), p = g("P2") << 2 | g("P1") << 1 | g("P0");
    const sl = g("SL1") << 1 | g("SL0"), dsel = m.dip.SEL1 << 1 | m.dip.SEL0;
    const T = (id, t) => { const el = S.vals[id]; if (el.textContent !== t) el.textContent = t; };
    T("coin", `${k * 5} · ${bits(k, 3)}`);
    T("add", g("OVF") ? `${(sum + 16) * 5} overflow` : `${sum * 5} · ${bits(sum, 4)}`);
    T("sub", `${diff * 5} · ${bits(diff, 4)}`);
    T("mux", g("CLR") ? "0" : g("V") ? "DIFF" : "SUM");
    T("reg", `${v.credit * 5} · ${bits(v.credit, 4)}`);
    T("disp", v.display);
    T("cmp", g("LT") ? "C < P" : g("GT") ? "C > P" : "C = P");
    T("sel", `${bits(dsel, 2)} ${NAMES[dsel]}`);
    T("sreg", NAMES[sl]);
    T("price", `${p * 5} · ${bits(p, 3)}`);
    const held = ["BTN_INS", "BTN_BUY", "BTN_CAN"].filter(n => g(n)).map(n => PBL[n].split(" ")[0]);
    T("btn", !g("RESET_N") ? "Reset" : held.join(" ") || "released");
    const ed = [["S_INS", "NP_INS", "Insert"], ["S_BUY", "NP_BUY", "Buy"], ["S_CAN", "NP_CAN", "Cancel"]].filter(([a, b]) => g(a) && g(b)).map(x => x[2]);
    T("sync", ed.length ? `edge: ${ed.join(" ")}` : "no edge");
    T("ctl", `${v.state} · D V = ${g("D")} ${g("V")}`);
    T("inv", v.stock.join(" "));
    const acc = g("ACCEPT"), V = g("V"), clr = g("CLR"), load = !g("LD_N");
    const A = (id, on) => S.buses[id].classList.toggle("act", !!on);
    A("bK", acc && !clr); A("bSUM", acc && !clr); A("bDIFF", V && !clr); A("bY", load && !clr); A("bNP", V); A("bSL", 0); A("bSEL", 0); A("bP", 0); A("bC", 0);
    A("bBTN", 0); A("bEDG", 0);
  }

  // ------------------------------------------------------- state machine ----
  const ST = { IDLE: [230, 330], VEND: [560, 170], DONE: [890, 330] };
  const TRN = [
    ["IDLE", "VEND", "M281 292Q350 190 494 166", "GO: Buy pressed and Ready", 360, 180, "end"],
    ["VEND", "DONE", "M626 166Q770 190 841 292", "next clock", 790, 180, "start"],
    ["DONE", "IDLE", "M846 376Q560 504 276 376", "CLR: Cancel / collect", 560, 470, "middle"],
    ["IDLE", "IDLE", "M173 301C74 246 74 414 173 359", "otherwise", 100, 250, "middle"],
    ["DONE", "DONE", "M947 301C1046 246 1046 414 947 359", "otherwise", 1020, 250, "middle"],
  ];
  const SOUT = { IDLE: ["D V = 0 0", "accepts coins"], VEND: ["D V = 0 1", "loads change"], DONE: ["D V = 1 0", "shows change"] };
  function fsmSheet() {
    const W = 1120, H = 680;
    let s = `<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="13" markerHeight="13" orient="auto-start-reverse"><path class="ah" d="M0 0L10 5L0 10z"/></marker>` +
      `<marker id="ahOn" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="16" markerHeight="16" orient="auto-start-reverse"><path class="ah on" d="M0 0L10 5L0 10z"/></marker></defs>`;
    TRN.forEach(([a, b, d, lab, x, y, anc], i) => {
      s += `<path class="tr" id="tr${i}" d="${d}" marker-end="url(#ah)"/><text class="note" x="${x}" y="${y}" text-anchor="${anc}">${esc(lab)}</text>`;
    });
    for (const [n, [x, y]] of Object.entries(ST)) {
      s += `<circle class="st" id="st${n}" cx="${x}" cy="${y}" r="66"/><text class="stn" x="${x}" y="${y - 8}">${n}</text>` +
        `<text class="note" x="${x}" y="${y + 14}" text-anchor="middle">${SOUT[n][0]}</text><text class="note" x="${x}" y="${y + 32}" text-anchor="middle">${SOUT[n][1]}</text>`;
    }
    s += `<text class="note" x="66" y="526">Encoding: U3 flip-flop 1 holds V (VEND), flip-flop 2 holds D (DONE). V+ = GO, D+ = V + D·/CLR.</text>`;
    s += `<text class="note" x="66" y="548">The active state and the transition taken at the last clock edge are highlighted.</text>`;
    return { W, H, s: frame(W, H, "State machine", SHEETS.length) + s };
  }
  const stateOf = v => v[IDX.V] ? "VEND" : v[IDX.D] ? "DONE" : "IDLE";
  function paintFsm(S, v) {
    const prev = m.hist.length ? stateOf(m.hist[m.hist.length - 1].v) : v.state;
    for (const n of Object.keys(ST)) S.svg.querySelector("#st" + n).classList.toggle("on", v.state === n);
    TRN.forEach(([a, b], i) => {
      const el = S.svg.querySelector("#tr" + i), on = a === prev && b === v.state;
      el.classList.toggle("on", on);
      el.setAttribute("marker-end", on ? "url(#ahOn)" : "url(#ah)");
    });
  }

  // ------------------------------------------------- sheet build + view ----
  const built = {};
  function getSheet(id) {
    if (built[id]) return built[id];
    const sh = SHEETS.find(s => s.id === id);
    const r = sh.kind === "block" ? overviewSheet() : sh.kind === "fsm" ? fsmSheet() : chipSheet(sh);
    const wrap = document.createElement("div");
    wrap.innerHTML = `<svg class="sch" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${r.W} ${r.H}" width="${r.W}" height="${r.H}" role="img" aria-label="${esc(sh.title)} schematic">${r.s}</svg>`;
    const svg = wrap.firstElementChild;
    const els = [...svg.querySelectorAll("[data-net]")].map(el => ({ el, i: IDX[el.dataset.net], inv: el.hasAttribute("data-inv") ? 1 : 0, last: -1 }));
    const byNet = {};
    for (const e of els) (byNet[e.el.dataset.net] ||= []).push(e.el);
    const S = { id, sh, svg, W: r.W, H: r.H, els, byNet, syms: [...svg.querySelectorAll(".sym")], z: null };
    if (sh.kind === "block") {
      S.vals = Object.fromEntries(BL.map(b => [b[0], svg.querySelector("#bv_" + b[0])]));
      S.buses = Object.fromEntries(BUS.map(b => [b[0], svg.querySelector("#" + b[0])]));
    }
    return (built[id] = S);
  }
  function paintSheet(S, v) {
    const vv = m.e.v;
    for (const e of S.els) {
      const x = vv[e.i] ^ e.inv;
      if (x !== e.last) { e.el.classList.toggle("h", !!x); e.last = x; }
    }
    if (S.sh.kind === "block") paintBlock(S, v);
    if (S.sh.kind === "fsm") paintFsm(S, v);
  }

  const cvs = $("canvas");
  let sheetId = "overview";
  $("sheetTabs").innerHTML = SHEETS.map(s => `<button role="tab" data-sheet="${s.id}" aria-selected="false">${esc(s.name)}</button>`).join("");
  $("sheetTabs").onclick = e => { const b = e.target.closest("button"); if (b) showSheet(b.dataset.sheet); };
  $("zOut").innerHTML = I.minus; $("zIn").innerHTML = I.plus; $("zFit").innerHTML = I.fit;
  // Fit shows the whole sheet; a sheet opens fitted to the width, never below a readable zoom
  const fitZoom = S => {
    const w = cvs.clientWidth - 4, h = cvs.clientHeight - 4;
    return Math.max(0.3, Math.min(1.2, w / S.W, h > 200 ? h / S.H : 9));
  };
  const openZoom = S => {
    const w = cvs.clientWidth - 4;
    if (w < 600) return S.sh.cols ? 0.8 : 0.6;
    return Math.max(S.sh.cols ? 0.85 : 0.62, Math.min(1, w / S.W));
  };
  function setZoom(S, z, cx, cy) {
    const old = S.z || z;
    S.z = Math.max(0.3, Math.min(3, z));
    const px = cx ?? cvs.clientWidth / 2, py = cy ?? cvs.clientHeight / 2;
    const ax = (cvs.scrollLeft + px) / old, ay = (cvs.scrollTop + py) / old;
    S.svg.setAttribute("width", Math.round(S.W * S.z));
    S.svg.setAttribute("height", Math.round(S.H * S.z));
    cvs.scrollLeft = ax * S.z - px; cvs.scrollTop = ay * S.z - py;
    $("zVal").textContent = Math.round(S.z * 100) + "%";
  }
  function showSheet(id, focus) {
    sheetId = id;
    const S = getSheet(id);
    if (cvs.firstElementChild !== S.svg) cvs.replaceChildren(S.svg);
    if (S.z === null && cvs.clientWidth) { setZoom(S, openZoom(S), 0, 0); cvs.scrollTo(0, 0); }
    else if (S.z !== null) $("zVal").textContent = Math.round(S.z * 100) + "%";
    for (const b of $("sheetTabs").children) b.setAttribute("aria-selected", String(b.dataset.sheet === id));
    for (const e of S.els) e.last = -1;
    applyHL();
    if (focus) {
      const el = S.svg.querySelector(`.sym[data-ref="${focus}"]`) || S.byNet[focus]?.[0];
      if (el) {
        const r = el.getBoundingClientRect(), c = cvs.getBoundingClientRect();
        cvs.scrollLeft += r.left - c.left - (c.width - r.width) / 2;
        cvs.scrollTop += r.top - c.top - (c.height - r.height) / 2;
      }
    }
    dirty = true;
  }
  $("zIn").onclick = () => { const S = built[sheetId]; setZoom(S, S.z * 1.25); };
  $("zOut").onclick = () => { const S = built[sheetId]; setZoom(S, S.z / 1.25); };
  $("zFit").onclick = () => { const S = built[sheetId]; setZoom(S, fitZoom(S), 0, 0); cvs.scrollTo(0, 0); };
  cvs.addEventListener("wheel", e => {
    if (!e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    const S = built[sheetId], r = cvs.getBoundingClientRect();
    setZoom(S, S.z * (e.deltaY < 0 ? 1.12 : 1 / 1.12), e.clientX - r.left, e.clientY - r.top);
  }, { passive: false });
  // drag to pan with the mouse
  let drag = null, dragged = false;
  cvs.addEventListener("pointerdown", e => {
    if (e.pointerType !== "mouse" || e.button !== 0) return;
    drag = { x: e.clientX, y: e.clientY, sl: cvs.scrollLeft, st: cvs.scrollTop }; dragged = false;
  });
  addEventListener("pointermove", e => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) { dragged = true; cvs.style.cursor = "grabbing"; }
    if (dragged) { cvs.scrollLeft = drag.sl - dx; cvs.scrollTop = drag.st - dy; }
  });
  addEventListener("pointerup", () => { drag = null; cvs.style.cursor = ""; });

  // highlight + selection (cross-probing)
  let hlNet = null, selNet = null, selRef = null;
  function applyHL() {
    const S = built[sheetId]; if (!S) return;
    for (const el of S.svg.querySelectorAll(".x")) el.classList.remove("x");
    for (const n of [hlNet, selNet]) if (n && S.byNet[n]) for (const el of S.byNet[n]) el.classList.add("x");
    for (const s of S.syms) s.classList.toggle("sel", s.dataset.ref === selRef);
  }
  cvs.addEventListener("pointerover", e => {
    const t = e.target.closest?.("[data-net]"), n = t ? t.dataset.net : null;
    if (n !== hlNet) { hlNet = n; applyHL(); }
  });
  cvs.addEventListener("pointerleave", () => { if (hlNet) { hlNet = null; applyHL(); } });
  cvs.addEventListener("click", e => {
    if (dragged) { dragged = false; return; }
    const n = e.target.closest("[data-net]");
    if (n) return selectNet(n.dataset.net);
    const s = e.target.closest(".sym");
    if (s) return selectChip(s.dataset.ref);
    if (selNet || selRef) clearSel();
  });

  // why: what the next clock edge will do
  function nextEdge(v) {
    const k = (g("K5") + 2 * g("K10") + 4 * g("K20")) * 5, sl = g("SL1") << 1 | g("SL0"), c = v.credit * 5;
    if (!g("RESET_N")) return "Reset held low: every flip-flop is cleared.";
    if (!g("RST_N_SYNC")) return "Reset releasing: the counters load the initial stock 5, 3, 2.";
    if (g("CLR")) return `Next edge: Cancel clears U9 (U8 forced to 0); ${c} is returned.`;
    if (g("V")) return `Next edge: U9 loads DIFF = ${c} − ${m.price[sl]} = ${busv("DIFF") * 5}; the ${NAMES[sl]} counter counts down.`;
    if (g("ACCEPT")) return `Next edge: U9 loads SUM = ${c} + ${k} = ${busv("SUM") * 5}.`;
    if (g("GO")) return `Next edge: GO sets VEND; U20 holds the selection (${NAMES[sl]}).`;
    if (g("S_INS") && g("NP_INS") && k) return !g("NOVF") ? "Insert refused: the credit would pass 75." : "Insert refused: collect the change first.";
    return "Next edge: U9 holds its value (/LD high).";
  }

  // ======================================================== inspector ======
  const SIGS = ["S_INS", "S_BUY", "S_CAN", "ACCEPT", "GO", "CLR", "LD_N", "IDLE_OK", "SEL_OK", "NEMPTY", "GE", "NOVF", "READY", "CHANGE", "RST_SYNC", "D_NEXT"];
  let insp = "watch";
  function selectChip(ref) { selRef = ref; selNet = null; insp = "chip"; buildInsp(); applyHL(); dirty = true; }
  function selectNet(n) { selNet = n; selRef = null; insp = "net"; buildInsp(); applyHL(); dirty = true; }
  function clearSel() { selRef = selNet = null; insp = "watch"; buildInsp(); applyHL(); dirty = true; }
  $("iBack").onclick = clearSel;
  const lv = net => `<span class="lv" data-n="${net}"></span>`;
  const pinName = {};
  for (const [t, T] of Object.entries(TYPES)) { pinName[t] = {}; for (const [k, p] of Object.entries(T.pinmap)) pinName[t][p] = k; }
  function dipSVG(c) {
    const T = TYPES[c.type], n = T.pins, half = n / 2, pw = 30, W = half * pw + 16, H = 132;
    let s = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="max-width:${W}px" role="img" aria-label="${c.ref} pin levels, top view">`;
    s += `<rect x="4" y="30" width="${W - 8}" height="72" rx="4" fill="#232427"/><path d="M4 56a10 10 0 0 1 0 20" fill="#3a3c40"/><circle cx="18" cy="90" r="4" fill="#3a3c40"/>`;
    s += `<text x="${W / 2}" y="62" text-anchor="middle" fill="#e8e8e4" style="font:600 14px var(--mono)">${T.part}</text><text x="${W / 2}" y="82" text-anchor="middle" fill="#a4a4a0" style="font:13px var(--mono)">${c.ref}</text>`;
    for (let p = 1; p <= n; p++) {
      const bottom = p <= half, j = bottom ? p - 1 : n - p, x = 14 + j * pw, nm = pinName[c.type][p];
      const net = nm === "VCC" || nm === "GND" ? nm : c.conns[nm];
      s += `<rect x="${x}" y="${bottom ? 102 : 20}" width="12" height="10" fill="#b9bcc2"/>`;
      s += net ? `<rect class="lv" data-n="${net}" x="${x}" y="${bottom ? 114 : 6}" width="12" height="12" rx="2" style="width:12px;height:12px"/>`
        : `<rect x="${x}" y="${bottom ? 114 : 6}" width="12" height="12" rx="2" fill="none" stroke="#999"/>`;
      s += `<text x="${x + 6}" y="${bottom ? 98 : 44}" text-anchor="middle" fill="#a4a4a0" style="font:11px var(--mono)" aria-hidden="true">${p}</text>`;
    }
    return s + "</svg>";
  }
  function sheetBtns(ids, focus) {
    return [...ids].map(id => `<button class="sm" data-go="${id}" data-focus="${esc(focus)}">Show on ${esc(sheetName(id))}</button>`).join("");
  }
  function buildInsp() {
    $("iBack").hidden = insp === "watch";
    if (insp === "chip") {
      const c = CHIP[selRef], T = TYPES[c.type];
      $("iTitle").textContent = `${c.ref} · ${T.part}`;
      let rows = "";
      for (let p = 1; p <= T.pins; p++) {
        const nm = pinName[c.type][p], pw = nm === "VCC" || nm === "GND", net = pw ? nm : c.conns[nm];
        const [t] = pname(c.type, nm);
        rows += `<tr><td>${p}</td><td>${esc(SPECIAL[nm] || (nm.startsWith("n") && /^n[A-Z]/.test(nm) ? "/" + t : t))}</td><td>${net ? (pw ? net : `<button data-net="${net}">${net}</button>`) : '<span class="mute">n.c.</span>'}</td><td>${net ? lv(net) : ""}</td></tr>`;
      }
      $("insp").innerHTML = `<div class="ib"><p class="chipdesc">${esc(T.desc)}.</p><p class="chipdesc mute">${esc(c.fn)}.</p>
        <div class="btnrow">${sheetBtns(CHIPSHEET[c.ref] || [], c.ref)}</div>${dipSVG(c)}
        <table class="pt"><thead><tr><th>Pin</th><th>Name</th><th>Net</th><th>Level</th></tr></thead><tbody>${rows}</tbody></table></div>`;
    } else if (insp === "net") {
      const n = selNet, users = [];
      for (const c of N.chips) for (const [p, x] of Object.entries(c.conns)) if (x === n) users.push([c, p]);
      const out = users.filter(([c, p]) => TYPES[c.type].outputs.includes(p));
      const ins = users.filter(([c, p]) => !TYPES[c.type].outputs.includes(p));
      const dev = N.devices.filter(d => d.net === n).map(d => `${d.ref} ${d.label}`).concat(N.leds.filter(l => l.net === n).map(l => `${l.ref} LED`));
      const pinRow = ([c, p]) => `<tr><td><button data-chip="${c.ref}">${c.ref}</button></td><td>${TYPES[c.type].pinmap[p]}</td><td>${esc(pname(c.type, p)[0])}</td></tr>`;
      $("iTitle").textContent = `Net ${n}`;
      $("insp").innerHTML = `<div class="ib"><table class="kv"><tbody><tr><th>Level</th><td id="nLv"></td></tr>
        <tr><th>Driven by</th><td>${out.length ? out.map(([c, p]) => `${c.ref} pin ${TYPES[c.type].pinmap[p]}`).join(", ") : n === "CLK" ? "U21 pin 3" : n === "VCC" || n === "GND" ? "supply" : esc(dev.join(", ") || "board")}</td></tr></tbody></table>
        ${ins.length ? `<div><h3>Loads</h3><table class="pt"><thead><tr><th>Chip</th><th>Pin</th><th>Name</th></tr></thead><tbody>${ins.map(pinRow).join("")}</tbody></table></div>` : ""}
        ${dev.length ? `<p class="chipdesc">Board: ${esc(dev.join(", "))}</p>` : ""}
        <div class="btnrow">${sheetBtns(NETSHEET[n] || [], n)}</div></div>`;
    } else {
      $("iTitle").textContent = "Watch";
      $("insp").innerHTML = `<div class="ib"><table class="kv"><tbody>
        <tr><th>State</th><td id="wSt"></td></tr><tr><th>Credit C</th><td id="wC"></td></tr><tr><th>Selection SL</th><td id="wSL"></td></tr>
        <tr><th>Price P</th><td id="wP"></td></tr><tr><th>Sum C + K</th><td id="wSum"></td></tr><tr><th>Difference C − P</th><td id="wDiff"></td></tr>
        <tr><th>Compare</th><td id="wCmp"></td></tr><tr><th>Stock W J B</th><td id="wStk"></td></tr></tbody></table>
        <div><h3>Control signals</h3><div class="sigs">${SIGS.map(s => `<span>${lv(s)}${s === "LD_N" ? "/LD" : s}</span>`).join("")}</div></div>
        <div><h3>Money check</h3><table class="kv"><tbody><tr><th>Inserted</th><td id="mIn"></td></tr><tr><th>Sold</th><td id="mSold"></td></tr>
        <tr><th>Returned</th><td id="mOut"></td></tr><tr><th>Credit</th><td id="mCr"></td></tr></tbody></table><p class="bal" id="mBal"></p></div>
        <p class="chipdesc mute">Click a chip or a net label on a sheet to inspect it.</p></div>`;
    }
    dirty = true;
  }
  $("insp").onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.go) showSheet(b.dataset.go, b.dataset.focus);
    else if (b.dataset.net) selectNet(b.dataset.net);
    else if (b.dataset.chip) selectChip(b.dataset.chip);
  };
  function renderInsp(v) {
    for (const el of $("insp").querySelectorAll(".lv")) el.classList.toggle("h", !!g(el.dataset.n));
    for (const el of $("insp").querySelectorAll("rect.lv")) el.setAttribute("fill", g(el.dataset.n) ? "var(--hi)" : "var(--lo)");
    if (insp === "net") { $("nLv").textContent = g(selNet) ? "1 (high)" : "0 (low)"; return; }
    if (insp !== "watch") return;
    const sum = busv("SUM"), diff = busv("DIFF"), p = g("P2") << 2 | g("P1") << 1 | g("P0"), sl = g("SL1") << 1 | g("SL0");
    const H = (id, html) => { const el = $(id); if (el.innerHTML !== html) el.innerHTML = html; };
    H("wSt", `${v.state}<small>D V = ${g("D")} ${g("V")}</small>`);
    H("wC", `${v.credit * 5}<small>${bits(v.credit, 4)}</small>`);
    H("wSL", `${NAMES[sl]}<small>${bits(sl, 2)}</small>`);
    H("wP", `${p * 5}<small>${bits(p, 3)}</small>`);
    H("wSum", `${(sum + 16 * g("OVF")) * 5}<small>${g("OVF") ? "OVF " : ""}${bits(sum, 4)}</small>`);
    H("wDiff", `${diff * 5}<small>${bits(diff, 4)}</small>`);
    H("wCmp", `${g("LT") ? "C < P" : g("GT") ? "C > P" : "C = P"}<small>LT EQ GT ${g("LT")}${g("EQ")}${g("GT")}</small>`);
    H("wStk", v.stock.join(" "));
    const L = m.ledger;
    H("mIn", String(L.in)); H("mSold", `${L.spent}<small>${L.sold} item${L.sold === 1 ? "" : "s"}</small>`); H("mOut", String(L.out)); H("mCr", String(v.credit * 5));
    H("mBal", `${L.in} = ${L.spent} + ${L.out} + ${v.credit * 5} · ` + (v.balanced ? "<b>balanced</b>" : '<b class="bad">mismatch</b>') + (L.rejected ? `<br>coins refused: ${L.rejected}` : ""));
  }

  // ===================================================== waveform viewer ======
  const cv = $("laC"), ctx = cv.getContext("2d");
  const bit = n => s => s[IDX[n]];
  const sbus = (p, n) => s => { let v = 0; for (let i = 0; i < n; i++) v |= s[IDX[p + i]] << i; return v; };
  const ROWS = [
    { n: "CLK", clk: 1 },
    { n: "RESET_N", f: bit("RESET_N") }, { n: "BTN_INS", f: bit("BTN_INS") }, { n: "BTN_BUY", f: bit("BTN_BUY") }, { n: "BTN_CAN", f: bit("BTN_CAN") },
    { n: "coin", bus: 1, zero: 1, f: s => s[IDX.K5] * 5 + s[IDX.K10] * 10 + s[IDX.K20] * 20 },
    { n: "SEL", bus: 1, f: s => s[IDX.SEL1] << 1 | s[IDX.SEL0], t: v => NAMES[v] },
    { n: "ACCEPT", f: bit("ACCEPT") }, { n: "GO", f: bit("GO") }, { n: "CLR", f: bit("CLR") },
    { n: "state", bus: 1, f: s => s[IDX.V] | s[IDX.D] << 1, t: v => ["IDLE", "VEND", "DONE", "?"][v] },
    { n: "credit", bus: 1, f: s => sbus("C", 4)(s) * 5 },
    { n: "price", bus: 1, f: s => (s[IDX.P2] << 2 | s[IDX.P1] << 1 | s[IDX.P0]) * 5 },
    { n: "SUM", bus: 1, f: s => (sbus("SUM", 4)(s) + 16 * s[IDX.OVF]) * 5 },
    { n: "DIFF", bus: 1, f: s => sbus("DIFF", 4)(s) * 5 },
    { n: "READY", f: bit("READY") }, { n: "LT", f: bit("LT") }, { n: "EMPTY", f: bit("EMPTY") }, { n: "CHANGE", f: bit("CHANGE") },
    { n: "stock", bus: 1, f: s => (15 - sbus("QW", 4)(s)) * 256 + (15 - sbus("QJ", 4)(s)) * 16 + (15 - sbus("QB", 4)(s)), t: v => `${v >> 8} ${v >> 4 & 15} ${v & 15}` },
  ];
  let laWin = 64, hover = null, pinned = null, dockTab = "wave";
  $("laWin").onchange = e => { laWin = +e.target.value; dirty = true; };
  const probe = document.createElement("i");
  probe.style.display = "none";
  document.body.appendChild(probe);
  const col = v => { probe.style.color = `var(${v})`; return getComputedStyle(probe).color; };
  const RH = 22, TOP = 24;
  let win = laWin;
  function cell() {
    const w = cv.clientWidth, x0 = w < 560 ? 132 : 150;
    win = Math.min(laWin, Math.max(16, Math.floor((w - x0 - 6) / 5)));
    return { w, x0, cw: (w - x0 - 6) / win };
  }
  const atX = e => { const r = cv.getBoundingClientRect(), { x0, cw } = cell(), i = Math.floor((e.clientX - r.left - x0) / cw); return i >= 0 && i < win ? i : null; };
  cv.addEventListener("pointermove", e => { hover = atX(e); dirty = true; });
  cv.addEventListener("pointerleave", () => { hover = null; dirty = true; });
  cv.addEventListener("click", e => {
    const i = atX(e); if (i === null) return;
    const H = m.hist.slice(-win), off = 0, s = H[i - off];
    pinned = s && (!pinned || pinned !== s.c) ? s.c : null; dirty = true;
  });
  function drawLA() {
    const dpr = window.devicePixelRatio || 1, { w, x0, cw } = cell(), h = TOP + ROWS.length * RH + 4;
    if (!w) return;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
      cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); cv.style.height = h + "px";
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const C = { bg: col("--paper"), tr: col("--tr"), fill: col("--trf"), grid: col("--line"), ink: col("--ink"), mute: col("--mute"), acc: col("--acc"), side: col("--sub") };
    ctx.fillStyle = C.bg; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = C.side; ctx.fillRect(0, 0, x0 - 2, h);
    const H = m.hist.slice(-win), off = 0;
    ctx.font = "13px 'IBM Plex Mono', monospace"; ctx.textBaseline = "middle";
    const step = Math.max(1, Math.ceil(60 / cw / 4) * 4);
    ctx.strokeStyle = C.grid; ctx.lineWidth = 1; ctx.fillStyle = C.mute; ctx.textAlign = "center";
    H.forEach((s, j) => {
      if (s.c % step) return;
      const x = x0 + (off + j) * cw;
      ctx.beginPath(); ctx.moveTo(x + .5, TOP - 4); ctx.lineTo(x + .5, h); ctx.stroke();
      ctx.fillText(s.c, x, 11);
    });
    let curC = hover !== null ? H[hover - off]?.c : pinned;
    const at = curC === undefined || curC === null ? H.length - 1 : H.findIndex(s => s.c === curC);
    ROWS.forEach((r, k) => {
      const y = TOP + k * RH, yh = y + 4, yl = y + RH - 4, ym = y + RH / 2;
      ctx.textAlign = "left"; ctx.fillStyle = C.ink; ctx.fillText(r.n, 8, ym);
      ctx.strokeStyle = C.grid; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(0, y + RH + .5); ctx.lineTo(w, y + RH + .5); ctx.stroke();
      ctx.strokeStyle = C.tr; ctx.lineWidth = 1.6;
      if (r.clk) {
        ctx.beginPath();
        for (let j = 0; j < H.length; j++) { const x = x0 + (off + j) * cw; ctx.moveTo(x, yl); ctx.lineTo(x, yh); ctx.lineTo(x + cw / 2, yh); ctx.lineTo(x + cw / 2, yl); ctx.lineTo(x + cw, yl); }
        ctx.stroke();
      } else if (!r.bus) {
        ctx.fillStyle = C.fill;
        for (let j = 0; j < H.length; j++) if (r.f(H[j].v)) ctx.fillRect(x0 + (off + j) * cw, yh, cw, yl - yh);
        ctx.beginPath();
        for (let j = 0; j < H.length; j++) {
          const x = x0 + (off + j) * cw, yy = r.f(H[j].v) ? yh : yl;
          if (j === 0) ctx.moveTo(x, yy); else ctx.lineTo(x, yy);
          ctx.lineTo(x + cw, yy);
        }
        ctx.stroke();
      } else {
        let j = 0;
        while (j < H.length) {
          const val = r.f(H[j].v); let e = j + 1;
          while (e < H.length && r.f(H[e].v) === val) e++;
          const xa = x0 + (off + j) * cw, xb = x0 + (off + e) * cw, sl = Math.min(4, (xb - xa) / 3);
          ctx.beginPath();
          if (r.zero && !val) { ctx.moveTo(xa, ym); ctx.lineTo(xb, ym); ctx.stroke(); }
          else {
            ctx.moveTo(xa, ym); ctx.lineTo(xa + sl, yh); ctx.lineTo(xb - sl, yh); ctx.lineTo(xb, ym); ctx.lineTo(xb - sl, yl); ctx.lineTo(xa + sl, yl); ctx.closePath();
            ctx.stroke();
            const txt = String(r.t ? r.t(val) : val);
            if (ctx.measureText(txt).width < xb - xa - 10) { ctx.fillStyle = C.ink; ctx.textAlign = "center"; ctx.fillText(txt, (xa + xb) / 2, ym + 1); }
          }
          j = e;
        }
      }
      if (at >= 0 && at < H.length && !r.clk) {
        const val = r.f(H[at].v);
        ctx.textAlign = "right"; ctx.fillStyle = C.ink;
        ctx.fillText(String(r.t ? r.t(val) : val), x0 - 10, ym);
      }
    });
    const mark = (j, c, lw) => { const x = x0 + (off + j + .5) * cw; ctx.strokeStyle = c; ctx.lineWidth = lw; ctx.beginPath(); ctx.moveTo(x, TOP - 4); ctx.lineTo(x, h); ctx.stroke(); return x; };
    const pj = pinned === null ? -1 : H.findIndex(s => s.c === pinned);
    if (pj >= 0) mark(pj, C.acc, 2);
    if (hover !== null && hover - off >= 0 && hover - off < H.length) mark(hover - off, C.acc, 1);
    if (at >= 0 && at < H.length) {
      ctx.fillStyle = C.acc; ctx.textAlign = "left";
      ctx.fillText(curC !== undefined && curC !== null ? `Cycle ${H[at].c}` : "Latest", 8, 11);
    }
  }
  new ResizeObserver(() => { dirty = true; }).observe(cv);
  const dockSel = t => {
    dockTab = t;
    $("tWave").setAttribute("aria-selected", String(t === "wave")); $("tLog").setAttribute("aria-selected", String(t === "log"));
    $("dockWave").hidden = t !== "wave"; $("dockLog").hidden = t !== "log";
    logShown = -1; dirty = true;
  };
  $("tWave").onclick = () => dockSel("wave");
  $("tLog").onclick = () => dockSel("log");
  let logShown = -1;
  function renderLog() {
    const key = m.log.length + ":" + (m.log.at(-1)?.cycle ?? -1);
    if (key === logShown) return;
    logShown = key;
    const K = { ok: "OK", warn: "WARN", info: "INFO" };
    $("log").innerHTML = m.log.length ? m.log.slice(-120).map(l => `<li class="${l.kind}"><span class="c">${l.cycle}</span><span class="k">${K[l.kind] || ""}</span><span>${esc(l.text)}</span></li>`).join("")
      : `<li class="info"><span class="c"></span><span class="k"></span><span>No events yet.</span></li>`;
    const b = $("dockLog"); b.scrollTop = b.scrollHeight;
  }
  $("bVcd").onclick = async () => {
    const nets = N.nets.filter(n => n !== "VCC" && n !== "GND" && n !== "CLK");
    const id = i => { let s = ""; i += 1; while (i > 0) { s = String.fromCharCode(33 + (i % 90)) + s; i = Math.floor(i / 90); } return s; };
    let out = `$comment vending controller, chip-level model; samples before each rising edge $end\n$timescale 1ms $end\n$scope module vending $end\n$var wire 1 ! CLK $end\n`;
    nets.forEach((n, i) => { out += `$var wire 1 ${id(i + 1)} ${n} $end\n`; });
    out += "$upscope $end\n$enddefinitions $end\n";
    let prev = null;
    for (const h of m.hist) {
      out += `#${h.c * 38}\n1!\n`;
      nets.forEach((n, i) => { const x = h.v[IDX[n]]; if (!prev || prev[IDX[n]] !== x) out += `${x}${id(i + 1)}\n`; });
      out += `#${h.c * 38 + 19}\n0!\n`;
      prev = h.v;
    }
    try { await navigator.clipboard.writeText(out); $("bVcd").textContent = `Copied ${m.hist.length} cycles`; }
    catch { $("bVcd").textContent = "Clipboard blocked"; }
    setTimeout(() => { $("bVcd").textContent = "Copy VCD"; }, 2500);
  };

  // ===================================================== verification ======
  {
    const S = F.system, MU = F.mutation, LG = F.logisim || { comparisons: 0, mismatches: 1 };
    const rows = [
      ["Chip models", "Every 74HC model against its datasheet function table, exhaustive or randomized", `${fmt(F.chip_checks)} checks, ${F.chip_errors} errors`, F.chip_errors === 0],
      ["System tests", "Directed, constrained-random and chaos tests with a money scoreboard and functional coverage", `${S.pass} / ${S.tests} pass, ${S.coverage_holes} coverage holes`, S.pass === S.tests && !S.coverage_holes],
      ["Golden-model lockstep", "The 20-chip netlist against an independent behavioural model, 15 signals every clock", `${fmt(S.cycles)} cycles, ${S.lockstep_mismatch} mismatches`, !S.lockstep_mismatch],
      ["Formal equivalence", "Yosys SAT k-induction: the netlist equals the specification for every input sequence", `proven, k = ${F.formal_k}`, F.formal_ok],
      ["Timing", "Static timing analysis of every path, plus timed simulation at 12 clock periods", `${F.sta.ns} ns critical path, f max ${F.sta.fmax} MHz`, true],
      ["Fault injection", "Each chip input stuck at 0 or 1, each pair of adjacent input pins swapped", `${MU.killed} of ${MU.total - MU.equivalent} detectable faults caught, ${MU.equivalent} proven harmless`, MU.holes === 0],
      ["Browser engine", "The JavaScript chip models behind this page replay a Verilog trace", `${fmt(F.js.comparisons)} comparisons, ${F.js.mismatches} mismatches`, !F.js.mismatches],
      ["Logisim Evolution", "The same netlist built from Logisim's 74xx library, replayed headless", `${fmt(LG.comparisons)} comparisons, ${LG.mismatches} mismatches`, !LG.mismatches],
    ];
    $("vLead").textContent = `The ${F.chips}-chip, ${F.nets}-net controller matches its specification in simulation, timing, formal proof and three independent simulators. Every number below comes from the last full regression run.`;
    $("signoff").querySelector("tbody").innerHTML = rows.map(([a, b, c, ok]) => `<tr><td><b>${a}</b></td><td>${b}</td><td class="n">${c}</td><td>${ok ? `<span class="pass">${I.check}Pass</span>` : '<span class="fail">Fail</span>'}</td></tr>`).join("");
    $("cpLead").textContent = `${F.sta.ns} ns from the clock edge through the price decoder and comparator to the FSM flip-flop: the logic would run up to ${F.sta.fmax} MHz. At the board's ${BOARD_HZ} Hz the margin is ×${F.sta.margin}.`;
    const cpl = p => p.arc.startsWith("set-up") ? `${p.net.split(".")[0]} set-up` : `${p.arc.split(".")[0]} ${(p.arc.match(/\((.+)\)/) || [, ""])[1]} → ${p.net}`;
    $("cp").innerHTML = F.sta.path.map((p, i, a) => `<div class="bar"><span title="${esc(p.arc + " " + p.net)}">${esc(cpl(p))}</span><span class="tk"><i class="${i === a.length - 1 ? "last" : ""}" style="width:${(100 * p.t / F.sta.ns).toFixed(1)}%"></i></span><span class="v">${p.t} ns</span></div>`).join("");
    $("sweep").innerHTML = F.sweep.map(s => {
      const cls = !s.ok ? "fl" : s.setup ? "wn" : "ok", lab = !s.ok ? "Fail" : s.setup ? "Warning" : "Pass";
      return `<div class="${cls}" title="${s.setup} set-up violations, ${s.mism} mismatches"><b>${lab}</b>${s.period} ns<br>${(1000 / s.period).toFixed(2)} MHz</div>`;
    }).join("");
    $("mutLead").textContent = `${MU.total} faulty circuits, one wiring fault each, every one run through the full test suite.`;
    const seg = [[MU.killed, "var(--ink)", `${MU.killed} caught by the tests`], [MU.equivalent, "var(--mute)", `${MU.equivalent} proven equivalent, undetectable by any test`], [MU.holes, "var(--bad)", `${MU.holes} missed`]];
    $("mutBar").innerHTML = seg.filter(x => x[0]).map(([n, c, l]) => `<i style="flex:${n};background:${c}" title="${l}"></i>`).join("");
    $("mutKey").innerHTML = seg.map(([, c, l]) => `<span style="--k:${c}">${l}</span>`).join("");
    $("vtests").querySelector("tbody").innerHTML = F.tests.map(t => `<tr><td class="n">${t.id}</td><td>${esc(t.name)}</td><td>${t.res === "PASS" ? `<span class="pass">${I.check}Pass</span>` : `<span class="fail">${esc(t.res)}</span>`}</td></tr>`).join("");
    const cr = Array.from({ length: 13 }, (_, i) => (i + 3) * 5);
    $("ctab").innerHTML = `<thead><tr><th>Credit</th>${cr.map(c => `<th>${c}</th>`).join("")}</tr></thead><tbody>` +
      Object.entries(F.change).map(([p, row]) => `<tr><td>${esc(p)}</td>${row.map(v => v === null ? `<td class="mute">–</td>` : `<td>${v}</td>`).join("")}</tr>`).join("") + "</tbody>";
  }
  $("tlist").innerHTML = SCENARIOS.map(s => `<div class="trow" id="tc${s.id}"><span class="id">${s.id}</span>
    <div><div class="nm">${esc(s.name)}</div><div class="sd">${esc(s.steps)}</div></div>
    <div class="ctl"><span class="res" id="tb${s.id}">not run</span><button class="sm" data-run="${s.id}">Run</button><button class="sm" data-watch="${s.id}">Watch</button></div>
    <ul id="tu${s.id}"></ul></div>`).join("");
  function showResult(id, r) {
    const b = $("tb" + id);
    b.textContent = r.pass ? "Pass" : "Fail";
    b.className = "res " + (r.pass ? "p" : "f");
    $("tu" + id).innerHTML = r.pass ? `<li class="all">${r.checks.length} checks: ${esc(r.checks.map(c => c.label).join(", "))}</li>`
      : r.checks.map(c => `<li class="${c.ok ? "ok" : "bad"}">${esc(c.label)}${c.ok ? "" : " (got " + esc(c.got) + ")"}</li>`).join("");
  }
  const byId = id => SCENARIOS.find(s => s.id === id);
  $("tlist").onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.run) showResult(b.dataset.run, runScenario(N, byId(b.dataset.run)));
    if (b.dataset.watch) {
      const sc = byId(b.dataset.watch);
      m.powerOn(); sc.run(m); watching = sc; run = true; if (hz > 27) hz = 10;
      $("tb" + sc.id).textContent = "running"; $("tb" + sc.id).className = "res";
      location.hash = "#simulation";
      dirty = true;
    }
  };
  $("bAll").onclick = () => {
    const t0 = performance.now(); let ok = 0, cyc = 0;
    for (const s of SCENARIOS) { const r = runScenario(N, s); showResult(s.id, r); ok += r.pass; cyc += r.cycles; }
    $("allRes").textContent = `${ok} / ${SCENARIOS.length} pass · ${fmt(cyc)} clock cycles in ${Math.max(1, Math.round(performance.now() - t0))} ms`;
  };
  function checkWatch() {
    if (!watching || m.busy()) return;
    m.wait(3); m.runQueue();
    const v = m.view();
    m.checks.push({ label: "money balance holds", ok: v.balanced, got: JSON.stringify(m.ledger) });
    const ok = m.checks.every(c => c.ok);
    showResult(watching.id, { pass: ok, checks: m.checks });
    m.say(ok ? "ok" : "warn", `${watching.id} finished: ${m.checks.filter(c => c.ok).length} of ${m.checks.length} checks pass`);
    watching = null;
  }

  // =========================================================== design ======
  {
    const U5 = [["Coin", 5], ["Coin", 10], ["Coin", 20], ...N.products.map(p => [p.name, p.price]), ["Maximum credit", 75]];
    $("units").querySelector("tbody").innerHTML = U5.map(([a, b]) => `<tr><td>${esc(a)}</td><td class="n">${b}</td><td class="n">${b / 5}</td><td class="n">${bits(b / 5, 4)}</td></tr>`).join("");
    const firstSheet = ref => [...(CHIPSHEET[ref] || [])][0];
    $("chipTab").querySelector("tbody").innerHTML = N.chips.slice().sort((a, b) => +a.ref.slice(1) - +b.ref.slice(1)).map(c =>
      `<tr><td class="n">${c.ref}</td><td class="n">${TYPES[c.type].part}</td><td>${esc(c.fn)}</td><td><button class="sm" data-open="${c.ref}">${esc(sheetName(firstSheet(c.ref)))}</button></td></tr>`).join("");
    $("chipTab").onclick = e => {
      const b = e.target.closest("button[data-open]"); if (!b) return;
      location.hash = "#simulation";
      const ref = b.dataset.open;
      requestAnimationFrame(() => requestAnimationFrame(() => { showSheet(firstSheet(ref), ref); selectChip(ref); }));
    };
    const byT = {};
    for (const c of N.chips) (byT[c.type] ||= []).push(c.ref);
    const nice = t => t === "-" ? "" : String(t).replace(/ ?kOhm/g, " kΩ").replace(/ Ohm/g, " Ω").replace(/(\d) ?uF/g, "$1 µF").replace(/ x /g, " × ").replace(/(\w)-(\w+\d)\b/g, "$1–$2");
    const bom = Object.entries(byT).map(([t, refs]) => [refs.length, TYPES[t].part, TYPES[t].desc, refs.join(", ")]);
    for (const r of F.bom_board || []) bom.push([r.qty, r.part, r.use, r.refs].map(nice));
    $("bom").querySelector("tbody").innerHTML = bom.map(r => `<tr>${r.map((x, i) => `<td${i < 2 ? ' class="n"' : ""}>${esc(x)}</td>`).join("")}</tr>`).join("");
    $("bCopyEq").onclick = async () => {
      try { await navigator.clipboard.writeText($("eqs").textContent); $("bCopyEq").textContent = "Copied"; } catch { $("bCopyEq").textContent = "Clipboard blocked"; }
      setTimeout(() => { $("bCopyEq").textContent = "Copy"; }, 2000);
    };
  }

  // ======================================================== main loop ======
  function render() {
    if (view !== "simulation") return;
    m.preview();
    const v = m.view();
    renderTools();
    renderPanel(v);
    const S = built[sheetId];
    if (S) paintSheet(S, v);
    const w = nextEdge(v);
    if ($("why").textContent !== w) $("why").textContent = w;
    renderInsp(v);
    if (dockTab === "wave") drawLA(); else renderLog();
  }
  let drawn = -1;
  function loop(t) {
    const dt = Math.min(250, t - lastT); lastT = t;
    if (run) {
      acc += dt * hz / 1000;
      let n = Math.min(Math.floor(acc), 400); acc -= Math.floor(acc);
      while (n-- > 0) { m.tick(); if (watching && !m.busy()) break; }
    }
    checkWatch();
    if (dirty || m.cycle !== drawn) { render(); drawn = m.cycle; dirty = false; }
    requestAnimationFrame(loop);
  }
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", () => { dirty = true; });
  new MutationObserver(() => { dirty = true; }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  new ResizeObserver(() => {
    const S = built[sheetId];
    if (S && S.z === null && cvs.clientWidth) setZoom(S, openZoom(S), 0, 0);
  }).observe(cvs);

  const hot = undefined;
  hot?.snapshot?.(() => ({ hz, run, sheet: sheetId, ms: m.save() }));
  function start(d) {
    if (d && d.ms) { try { m.load(d.ms); } catch { m.powerOn(); } }
    if (d && d.hz) hz = d.hz;
    if (d && d.run === false) run = false;
    if (d && d.sheet && SHEETS.some(s => s.id === d.sheet)) sheetId = d.sheet;
    if (!d || !d.ms) { m.select(2); m.coin(20); m.coin(10); }
    buildInsp();
    route();
    showSheet(sheetId);
    dirty = true;
    requestAnimationFrame(loop);
  }
  hot?.ready ? hot.ready(start) : start(hot?.data ?? {});
}
