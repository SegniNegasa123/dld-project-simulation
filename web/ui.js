{
  // ==========================================================================
  //  Front-end for the chip-level vending controller simulator
  // ==========================================================================
  const $ = id => document.getElementById(id);
  const N = NETLIST, F = FACTS;
  const { Machine, SCENARIOS, runScenario } = window.VendingMachine;
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = n => Number(n).toLocaleString("en-US");
  const bits = (v, n) => v.toString(2).padStart(n, "0");

  let m = new Machine(N);
  let run = true, hz = 10, acc = 0, lastT = performance.now(), dirty = true, watching = null;
  const g = n => m.e.get(n);
  const busv = (p, n = 4) => { let v = 0; for (let i = 0; i < n; i++) v |= g(p + i) << i; return v; };

  // -------------------------------------------------------------- icons ----
  const ICON = {
    1: '<svg viewBox="0 0 46 52" aria-hidden="true"><rect x="18" y="1" width="10" height="6" rx="1.5" fill="#3d8bff"/><path d="M17 7h12v5l5 6v29a3 3 0 0 1-3 3H15a3 3 0 0 1-3-3V18l5-6z" fill="#cfeaff"/><rect x="12" y="25" width="22" height="12" fill="#3d8bff"/><path d="M16 22v22" stroke="#fff" stroke-width="2" opacity=".7"/></svg>',
    2: '<svg viewBox="0 0 46 52" aria-hidden="true"><rect x="27" y="0" width="3" height="11" rx="1" fill="#e8ecea"/><path d="M11 15l6-9h12l6 9v34H11z" fill="#ff9f1c"/><path d="M11 15h24" stroke="#b85f00" stroke-width="2"/><circle cx="23" cy="33" r="8" fill="#ffd166"/><circle cx="23" cy="33" r="3" fill="#ff9f1c"/></svg>',
    3: '<svg viewBox="0 0 46 52" aria-hidden="true"><path d="M4 12h38v30H4z" fill="#d39552"/><path d="M4 12l3-3 3 3 3-3 3 3 3-3 3 3 3-3 3 3 3-3 3 3 3-3 3 3v0M4 42l3 3 3-3 3 3 3-3 3 3 3-3 3 3 3-3 3 3 3-3 3 3 3-3" fill="#d39552"/><g fill="#8a5a2b"><circle cx="13" cy="21" r="2"/><circle cx="23" cy="21" r="2"/><circle cx="33" cy="21" r="2"/><circle cx="18" cy="31" r="2"/><circle cx="28" cy="31" r="2"/></g></svg>',
  };

  // ------------------------------------------------------- 7-seg display ----
  {
    const t = 9, W = 40, H = 40, h = t / 2;
    const hs = (x, y, L) => `${x},${y} ${x + h},${y - h} ${x + L - h},${y - h} ${x + L},${y} ${x + L - h},${y + h} ${x + h},${y + h}`;
    const vs = (x, y, L) => `${x},${y} ${x + h},${y + h} ${x + h},${y + L - h} ${x},${y + L} ${x - h},${y + L - h} ${x - h},${y + h}`;
    const digit = (ox, id) => {
      const oy = 6, segs = {
        a: hs(ox + 2, oy, W - 4), b: vs(ox + W, oy + 2, H - 4), c: vs(ox + W, oy + H + 2, H - 4),
        d: hs(ox + 2, oy + 2 * H, W - 4), e: vs(ox, oy + H + 2, H - 4), f: vs(ox, oy + 2, H - 4), g: hs(ox + 2, oy + H, W - 4),
      };
      return Object.entries(segs).map(([k, p]) => `<polygon id="${id}${k}" points="${p}" fill="var(--segoff)"/>`).join("");
    };
    $("seg7").setAttribute("viewBox", "0 0 124 94");
    $("seg7").innerHTML = digit(14, "sT") + digit(74, "sO");
  }

  // ---------------------------------------------------- static panels ----
  const LEDC = { green: "#35d07f", red: "#ff453a", amber: "#ffb020", blue: "#4d94ff", yellow: "#ffe14d" };
  const LEDL = { READY: "Ready", LT: "Insufficient", EMPTY: "Out of stock", V: "Dispense", CHANGE: "Change", D: "Complete" };
  $("leds").innerHTML = N.leds.map(l => `<div class="led" id="led${l.net}" title="${esc(l.ref + ": " + l.label)}" style="--c:${LEDC[l.colour]}"><i></i><span>${LEDL[l.net]}</span></div>`).join("");
  $("shelf").innerHTML = N.products.map(p => `<button class="slot" data-p="${p.code}" aria-label="Select ${esc(p.name)}">${ICON[p.code]}<b>${esc(p.name)}</b><span class="pr">${p.price}</span><span class="pips">${"<i></i>".repeat(p.stock)}</span><span class="code">SEL ${bits(p.code, 2)}</span></button>`).join("");

  const PILLS = [["S_INS", "S_INS"], ["ACCEPT", "ACCEPT"], ["S_BUY", "S_BUY"], ["GO", "GO"], ["S_CAN", "S_CAN"], ["CLR", "CLR"],
    ["LD_N", "/LD", 0], ["IDLE_OK", "IDLE_OK"], ["SEL_OK", "SEL_OK"], ["NEMPTY", "NEMPTY"], ["GE", "GE"], ["OVF", "OVF"],
    ["NBORROW", "NBORROW"], ["D_NEXT", "D_NEXT"], ["RST_SYNC", "RST_SYNC"]];
  $("pills").innerHTML = PILLS.map(([n, l]) => `<span class="pill" id="pl${n}">${l}</span>`).join("");

  const DIPS = N.devices.filter(d => d.device === "DIP switch");
  $("dip").innerHTML = DIPS.map(d => `<button class="sw" data-net="${d.net}" aria-label="${esc(d.ref + " " + d.label)}" aria-pressed="false"><span>${d.net}</span></button>`).join("");
  $("diplab").innerHTML = DIPS.map(d => `<span>${d.net}</span>`).join("");
  const PBS = N.devices.filter(d => d.device.startsWith("Push"));
  const PBL = { BTN_INS: "INSERT", BTN_BUY: "BUY", BTN_CAN: "CANCEL", RESET_N: "RESET" };
  $("pbs").innerHTML = PBS.map(d => `<button class="pb" data-net="${d.net}" aria-label="${esc(d.ref + " " + d.label + ", hold to press")}"><i></i><span>${d.ref}<br>${PBL[d.net]}</span></button>`).join("");

  const SPEEDS = [[2, "2 Hz"], [10, "10 Hz"], [27, "27 Hz real"], [200, "200 Hz"]];
  $("speed").innerHTML = SPEEDS.map(([v, l]) => `<button data-hz="${v}" aria-pressed="false">${l}</button>`).join("");

  // ------------------------------------------------------------ events ----
  document.querySelectorAll(".coin").forEach(b => b.onclick = () => { m.coin(+b.dataset.coin); dirty = true; });
  $("shelf").onclick = e => {
    const b = e.target.closest(".slot"); if (!b) return;
    const c = +b.dataset.p; m.dip.SEL1 = c >> 1 & 1; m.dip.SEL0 = c & 1; dirty = true;
  };
  $("bBuy").onclick = () => { m.buy(); dirty = true; };
  $("bCan").onclick = () => { m.cancel(); dirty = true; };
  $("bRst").onclick = () => { m.reset(); dirty = true; };
  $("pTray").onclick = () => { m.tray = []; dirty = true; };
  $("cTray").onclick = () => { m.coins = []; dirty = true; };
  $("dip").onclick = e => { const b = e.target.closest(".sw"); if (!b) return; m.dip[b.dataset.net] ^= 1; dirty = true; };
  for (const b of document.querySelectorAll(".pb")) {
    const k = b.dataset.net;
    const dn = e => { e.preventDefault(); b.setPointerCapture?.(e.pointerId); m.press(k); dirty = true; };
    const up = () => { m.release(k); dirty = true; };
    b.addEventListener("pointerdown", dn);
    b.addEventListener("pointerup", up);
    b.addEventListener("pointercancel", up);
    b.addEventListener("keydown", e => { if ((e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); m.press(k); dirty = true; } });
    b.addEventListener("keyup", e => { if (e.key === " " || e.key === "Enter") up(); });
  }
  $("bRun").onclick = () => { run = !run; dirty = true; };
  $("bStep").onclick = () => { run = false; m.tick(); dirty = true; };
  $("speed").onclick = e => { const b = e.target.closest("button"); if (!b) return; hz = +b.dataset.hz; dirty = true; };

  // --------------------------------------------------- render: machine ----
  const SEGBITS = "abcdefg";
  const NAMES = m.names;
  function renderMachine(v) {
    for (let i = 0; i < 7; i++) {
      $("sT" + SEGBITS[i]).setAttribute("fill", v.segT >> i & 1 ? "var(--seg)" : "var(--segoff)");
      $("sO" + SEGBITS[i]).setAttribute("fill", v.segO >> i & 1 ? "var(--seg)" : "var(--segoff)");
    }
    for (const l of N.leds) $("led" + l.net).classList.toggle("on", !!g(l.net));
    const dsel = m.dip.SEL1 << 1 | m.dip.SEL0;
    for (const b of $("shelf").children) {
      const c = +b.dataset.p, s = v.stock[c - 1];
      b.classList.toggle("sel", c === dsel);
      b.classList.toggle("out", s === 0);
      b.querySelector(".pr").textContent = s === 0 ? "sold out" : m.price[c];
      [...b.querySelector(".pips").children].forEach((x, i) => x.classList.toggle("f", i < s));
    }
    $("pTray").lastElementChild.innerHTML = m.tray.slice(-8).map(c => ICON[c]).join("");
    $("cTray").lastElementChild.innerHTML = m.coins.slice(-10).map(c => `<span class="tc${c === 5 ? " c5" : ""}">${c}</span>`).join("");
    const L = m.last;
    $("msg").textContent = L ? L.text : "Ready. Pick a product, insert coins, press BUY.";
    $("msg").className = "msg" + (L && L.kind === "warn" ? " warn" : "");
  }

  // ------------------------------------------------- render: datapath ----
  function setW(id, on) { $(id).classList.toggle("on", !!on); }
  function renderLogic(v) {
    const k = g("K5") * 5 + g("K10") * 10 + g("K20") * 20, sl = g("SL1") << 1 | g("SL0");
    const sum = busv("SUM"), diff = busv("DIFF"), p = g("P2") << 2 | g("P1") << 1 | g("P0");
    const c = v.credit;
    $("vK").textContent = `${k} · ${g("K20")}${g("K10")}${g("K5")}`;
    $("vSel").textContent = `${NAMES[sl]} · ${bits(sl, 2)}`;
    $("vSt").textContent = v.state;
    $("vSum").textContent = g("OVF") ? `${(sum + 16) * 5} OVF` : `${sum * 5} · ${bits(sum, 4)}`;
    $("vP").textContent = `${p * 5} · ${bits(p, 3)}`;
    $("vDiff").textContent = `${diff * 5} · ${bits(diff, 4)}`;
    $("vCmp").textContent = g("LT") ? "C < P" : g("GT") ? "C > P" : "C = P";
    $("vMux").textContent = g("CLR") ? "0" : g("V") ? "DIFF" : "SUM";
    $("vC").textContent = c * 5;
    $("vStock").textContent = v.stock.join(" ");
    $("vDisp").textContent = v.display;
    const acc = g("ACCEPT"), V = g("V"), clr = g("CLR");
    setW("wK", acc); setW("wSUM", acc && !clr); setW("wSL", V); setW("wNP", V); setW("wDIFF", V && !clr); setW("wY", !g("LD_N")); setW("wP", 0); setW("wC", 0);
    let why;
    if (!g("RESET_N")) why = "RESET held low: flip-flops cleared asynchronously";
    else if (!g("RST_N_SYNC")) why = "Reset synchronizer active: counters load the initial stock 5 / 3 / 2";
    else if (clr) why = `Next edge: CANCEL clears U9 (U8 /E high forces 0); ${c * 5} goes back to the customer`;
    else if (V) why = `Next edge: U9 loads DIFF = ${c * 5} − ${m.price[sl]} = ${diff * 5}; ${NAMES[sl]} counter counts down`;
    else if (acc) why = `Next edge: U9 loads SUM = ${c * 5} + ${k} = ${sum * 5}`;
    else if (g("GO")) why = `Next edge: GO sets VEND; U20 holds the selection (${NAMES[sl]})`;
    else if (g("S_INS") && g("NP_INS") && k) why = g("OVF") || !g("NOVF") ? "INSERT refused: credit would pass 75" : "INSERT refused: not in IDLE";
    else why = "Next edge: U9 holds (/LD high)";
    $("why").textContent = why;
    for (const s of ["IDLE", "VEND", "DONE"]) $("s" + s).classList.toggle("on", v.state === s);
    for (const [n, , act = 1] of PILLS) $("pl" + n).classList.toggle("on", g(n) === act);
    const L = m.ledger;
    $("ledger").innerHTML = [["Inserted", L.in], ["Sold", L.spent], ["Returned", L.out], ["Credit", c * 5]]
      .map(([a, b]) => `<div><b>${b}</b><span>${a}</span></div>`).join("");
    $("bal").innerHTML = `${L.in} = ${L.spent} + ${L.out} + ${c * 5} → ` + (v.balanced ? "<b>balanced</b>" : "<b style='color:#ff8a7a'>mismatch</b>") +
      (L.rejected ? ` · coins refused ${L.rejected}` : "");
    $("log").innerHTML = m.log.slice(-40).reverse().map(l => `<li class="${l.kind}">c${l.cycle} ${esc(l.text)}</li>`).join("");
    for (const b of $("dip").children) b.setAttribute("aria-pressed", String(!!m.dip[b.dataset.net]));
    for (const b of $("pbs").children) b.classList.toggle("dn", !!m.held[b.dataset.net]);
  }

  function renderClock() {
    $("bRun").textContent = run ? "Pause" : "Run";
    $("cyc").textContent = fmt(m.cycle);
    for (const b of $("speed").children) b.setAttribute("aria-pressed", String(+b.dataset.hz === hz));
    const q = m.q.filter(x => !x.chk).length;
    $("qinfo").textContent = run ? `${(m.cycle / 26.7).toFixed(1)} s at 26.7 Hz` + (q ? ` · ${q} queued` : "")
      : q ? `${q} cycles queued, press Step or Run` : "clock paused";
  }

  // ------------------------------------------------- logic analyzer ----
  const cv = $("laC"), ctx = cv.getContext("2d");
  const ix = n => m.e.idx[n];
  const bit = n => s => s[ix(n)];
  const sbus = (p, n) => s => { let v = 0; for (let i = 0; i < n; i++) v |= s[ix(p + i)] << i; return v; };
  const ROWS = [
    { n: "CLK", clk: 1 },
    { n: "RESET_N", f: bit("RESET_N") }, { n: "BTN_INS", f: bit("BTN_INS") }, { n: "BTN_BUY", f: bit("BTN_BUY") }, { n: "BTN_CAN", f: bit("BTN_CAN") },
    { n: "coin", bus: 1, zero: 1, f: s => s[ix("K5")] * 5 + s[ix("K10")] * 10 + s[ix("K20")] * 20 },
    { n: "SEL", bus: 1, f: s => s[ix("SEL1")] << 1 | s[ix("SEL0")], t: v => NAMES[v] },
    { n: "ACCEPT", f: bit("ACCEPT") }, { n: "GO", f: bit("GO") }, { n: "CLR", f: bit("CLR") },
    { n: "state", bus: 1, f: s => s[ix("V")] | s[ix("D")] << 1, t: v => ["IDLE", "VEND", "DONE", "?"][v] },
    { n: "credit", bus: 1, f: s => sbus("C", 4)(s) * 5 },
    { n: "price", bus: 1, f: s => (s[ix("P2")] << 2 | s[ix("P1")] << 1 | s[ix("P0")]) * 5 },
    { n: "SUM", bus: 1, f: s => (sbus("SUM", 4)(s) + 16 * s[ix("OVF")]) * 5 },
    { n: "DIFF", bus: 1, f: s => sbus("DIFF", 4)(s) * 5 },
    { n: "READY", f: bit("READY") }, { n: "LT", f: bit("LT") }, { n: "EMPTY", f: bit("EMPTY") }, { n: "CHANGE", f: bit("CHANGE") },
    { n: "stock", bus: 1, f: s => (15 - sbus("QW", 4)(s)) * 256 + (15 - sbus("QJ", 4)(s)) * 16 + (15 - sbus("QB", 4)(s)), t: v => `${v >> 8} ${v >> 4 & 15} ${v & 15}` },
  ];
  let laWin = 64, hover = null, laVisible = true, chipsVisible = false;
  $("laWin").onchange = e => { laWin = +e.target.value; dirty = true; };
  const probe = document.createElement("i");
  probe.style.display = "none";
  document.body.appendChild(probe);
  const col = v => { probe.style.color = `var(${v})`; return getComputedStyle(probe).color; };
  const RH = 24, TOP = 24;
  let win = laWin;
  function cell() {
    const w = cv.clientWidth, x0 = w < 560 ? 134 : 154;
    win = Math.min(laWin, Math.max(16, Math.floor((w - x0 - 6) / 5)));
    return { w, x0, cw: (w - x0 - 6) / win };
  }
  cv.addEventListener("pointermove", e => {
    const r = cv.getBoundingClientRect(), { x0, cw } = cell();
    const i = Math.floor((e.clientX - r.left - x0) / cw);
    hover = i >= 0 && i < win ? i : null; dirty = true;
  });
  cv.addEventListener("pointerleave", () => { hover = null; dirty = true; });
  function drawLA() {
    const dpr = window.devicePixelRatio || 1, { w, x0, cw } = cell(), h = TOP + ROWS.length * RH + 4;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
      cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); cv.style.height = h + "px";
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const C = { tr: col("--trace"), fill: col("--tracefill"), grid: col("--grid"), ink: col("--ink"), mute: col("--mute"), card: col("--card"), acc: col("--accent") };
    ctx.fillStyle = C.card; ctx.fillRect(0, 0, w, h);
    const H = m.hist.slice(-win), off = win - H.length;
    ctx.font = "13px 'IBM Plex Mono', monospace"; ctx.textBaseline = "middle";
    // grid + cycle axis
    const step = Math.max(1, Math.ceil(56 / cw / 4) * 4);
    ctx.strokeStyle = C.grid; ctx.lineWidth = 1; ctx.fillStyle = C.mute; ctx.textAlign = "center";
    H.forEach((s, j) => {
      if (s.c % step) return;
      const x = x0 + (off + j) * cw;
      ctx.beginPath(); ctx.moveTo(x + .5, TOP - 4); ctx.lineTo(x + .5, h); ctx.stroke();
      ctx.fillText(s.c, x, 10);
    });
    const at = hover !== null ? hover - off : H.length - 1;
    ROWS.forEach((r, k) => {
      const y = TOP + k * RH, yh = y + 5, yl = y + RH - 5, ym = y + RH / 2;
      ctx.textAlign = "left"; ctx.fillStyle = C.ink; ctx.fillText(r.n, 4, ym);
      ctx.strokeStyle = C.grid; ctx.beginPath(); ctx.moveTo(0, y + RH + .5); ctx.lineTo(w, y + RH + .5); ctx.stroke();
      ctx.strokeStyle = C.tr; ctx.lineWidth = 2;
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
            ctx.fillStyle = C.fill; ctx.fill(); ctx.stroke();
            const txt = String(r.t ? r.t(val) : val);
            if (ctx.measureText(txt).width < xb - xa - 10) { ctx.fillStyle = C.ink; ctx.textAlign = "center"; ctx.fillText(txt, (xa + xb) / 2, ym + 1); }
          }
          j = e;
        }
      }
      if (at >= 0 && at < H.length && !r.clk) {
        const val = r.f(H[at].v);
        ctx.textAlign = "right"; ctx.fillStyle = C.ink;
        ctx.fillText(String(r.t ? r.t(val) : val), x0 - 8, ym);
      }
    });
    if (hover !== null && at >= 0 && at < H.length) {
      const x = x0 + (hover + .5) * cw;
      ctx.strokeStyle = C.acc; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(x, TOP - 4); ctx.lineTo(x, h); ctx.stroke();
      ctx.fillStyle = C.acc; ctx.textAlign = "center"; ctx.fillText("c" + H[at].c, Math.min(Math.max(x, x0 + 20), w - 24), 10);
    }
    ctx.fillStyle = C.mute; ctx.textAlign = "right"; ctx.fillText(hover !== null ? "at cursor" : "latest", x0 - 8, 10);
  }
  new ResizeObserver(() => { dirty = true; }).observe(cv);
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.target === cv) laVisible = e.isIntersecting; else chipsVisible = e.isIntersecting; dirty = true;
  }));
  io.observe(cv);

  $("bVcd").onclick = async () => {
    const nets = N.nets.filter(n => n !== "VCC" && n !== "GND" && n !== "CLK");
    const id = i => { let s = ""; i += 1; while (i > 0) { s = String.fromCharCode(33 + (i % 90)) + s; i = Math.floor(i / 90); } return s; };
    let out = `$comment vending controller, chip-level JS model; samples taken before each rising edge $end\n$timescale 1ms $end\n$scope module vending $end\n$var wire 1 ! CLK $end\n`;
    nets.forEach((n, i) => { out += `$var wire 1 ${id(i + 1)} ${n} $end\n`; });
    out += "$upscope $end\n$enddefinitions $end\n";
    let prev = null;
    for (const h of m.hist) {
      out += `#${h.c * 40}\n1!\n`;
      nets.forEach((n, i) => { const x = h.v[ix(n)]; if (!prev || prev[ix(n)] !== x) out += `${x}${id(i + 1)}\n`; });
      out += `#${h.c * 40 + 20}\n0!\n`;
      prev = h.v;
    }
    try { await navigator.clipboard.writeText(out); $("bVcd").textContent = `Copied ${m.hist.length} cycles`; }
    catch { $("bVcd").textContent = "Clipboard blocked"; }
    setTimeout(() => { $("bVcd").textContent = "Copy as VCD"; }, 2500);
  };

  // ------------------------------------------------------ scenarios ----
  $("tlist").innerHTML = SCENARIOS.map(s => `<div class="tcard" id="tc${s.id}"><span class="id">${s.id}</span>
    <div><div class="nm">${esc(s.name)}</div><div class="st">${esc(s.steps)}</div></div>
    <div class="tbtns"><span class="badge" id="tb${s.id}">not run</span><button data-run="${s.id}">Run</button><button data-watch="${s.id}">Watch</button></div>
    <ul id="tu${s.id}"></ul></div>`).join("");
  function showResult(id, r) {
    const b = $("tb" + id);
    b.textContent = r.pass ? "PASS" : "FAIL";
    b.className = "badge " + (r.pass ? "pass" : "fail");
    $("tu" + id).innerHTML = r.checks.map(c => `<li class="${c.ok ? "ok" : "bad"}">${esc(c.label)}${c.ok ? "" : " (got " + esc(c.got) + ")"}</li>`).join("");
  }
  const byId = id => SCENARIOS.find(s => s.id === id);
  $("tlist").onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.run) showResult(b.dataset.run, runScenario(N, byId(b.dataset.run)));
    if (b.dataset.watch) {
      const sc = byId(b.dataset.watch);
      m.powerOn(); sc.run(m); watching = sc; run = true; if (hz > 25) hz = 10;
      $("tb" + sc.id).textContent = "running"; $("tb" + sc.id).className = "badge";
      document.getElementById("sim").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
      dirty = true;
    }
  };
  $("bAll").onclick = () => {
    const t0 = performance.now(); let ok = 0, cyc = 0;
    for (const s of SCENARIOS) { const r = runScenario(N, s); showResult(s.id, r); ok += r.pass; cyc += r.cycles; }
    $("allRes").textContent = `${ok} / ${SCENARIOS.length} passed · ${fmt(cyc)} clock cycles in ${Math.max(1, Math.round(performance.now() - t0))} ms`;
  };
  function checkWatch() {
    if (!watching || m.busy()) return;
    m.wait(3); m.runQueue();
    const v = m.view();
    m.checks.push({ label: "money balance holds", ok: v.balanced, got: JSON.stringify(m.ledger) });
    showResult(watching.id, { pass: m.checks.every(c => c.ok), checks: m.checks });
    m.say(m.checks.every(c => c.ok) ? "ok" : "warn", `${watching.id} finished: ${m.checks.filter(c => c.ok).length} / ${m.checks.length} checks pass`);
    watching = null;
  }

  // ------------------------------------------------------- chip board ----
  const NETUSE = {};
  for (const c of N.chips) for (const [p, n] of Object.entries(c.conns)) (NETUSE[n] ||= []).push(`${c.ref}.${p}`);
  for (const l of N.leds) (NETUSE[l.net] ||= []).push(`LED ${l.ref}`);
  for (const d of N.devices) (NETUSE[d.net] ||= []).push(d.ref);
  const BLOCKS = [["input", "Input conditioning", "synchronizers, edge detectors, reset sync, selection register"],
    ["control", "Control", "state register and decoders"], ["datapath", "Datapath", "adder, subtractor, comparator, mux, credit register"],
    ["inventory", "Inventory", "one down-counter per product"], ["glue", "Glue logic", "every gate on these five chips is used"], ["display", "Display", "BCD to 7-segment drivers"]];
  const pinEls = {};
  let selChip = "U5";
  function chipSVG(c) {
    const T = N.types[c.type], n = T.pins, half = n / 2, pw = 17, W = half * pw + 14, Hh = 96;
    const name = {}; for (const [k, p] of Object.entries(T.pinmap)) name[p] = k;
    let s = `<svg width="${W}" height="${Hh}" viewBox="0 0 ${W} ${Hh}" aria-hidden="true"><rect class="body" x="3" y="16" width="${W - 6}" height="64" rx="4"/><path d="M3 41a7 7 0 0 1 0 14" fill="#3a3f42"/>`;
    s += `<text x="14" y="42">${c.ref}</text><text class="pt" x="14" y="62">${T.part}</text>`;
    const els = [];
    for (let p = 1; p <= n; p++) {
      const bottom = p <= half, j = bottom ? p - 1 : n - p, x = 10 + j * pw, y = bottom ? 80 : 4;
      const nm = name[p], net = nm === "VCC" ? "VCC" : nm === "GND" ? "GND" : c.conns[nm];
      s += `<rect class="pin${net ? "" : " nc"}" id="pin${c.ref}_${p}" x="${x}" y="${y}" width="10" height="12" rx="1"><title>pin ${p} ${nm}${net ? " = " + net : " (not connected)"}</title></rect>`;
      if (net) els.push([p, net]);
    }
    pinEls[c.ref] = els;
    return s + "</svg>";
  }
  $("blocks").innerHTML = BLOCKS.map(([b, t, d]) => `<div class="blk"><h3>${t}<small>${d}</small></h3><div class="chiprow">` +
    N.chips.filter(c => c.block === b).map(c => `<button class="chipc" data-ref="${c.ref}" aria-pressed="false" aria-label="${c.ref} ${N.types[c.type].part}">${chipSVG(c)}</button>`).join("") + "</div></div>").join("");
  $("blocks").onclick = e => { const b = e.target.closest(".chipc"); if (!b) return; selChip = b.dataset.ref; buildDetail(); dirty = true; };
  io.observe($("chips"));
  function buildDetail() {
    const c = N.chips.find(x => x.ref === selChip), T = N.types[c.type];
    for (const b of $("blocks").querySelectorAll(".chipc")) b.setAttribute("aria-pressed", String(b.dataset.ref === selChip));
    const name = {}; for (const [k, p] of Object.entries(T.pinmap)) name[p] = k;
    const outs = new Set(T.outputs);
    let rows = "";
    for (let p = 1; p <= T.pins; p++) {
      const nm = name[p], pw = nm === "VCC" || nm === "GND", net = pw ? nm : c.conns[nm];
      const others = net && !pw ? (NETUSE[net] || []).filter(u => u !== `${c.ref}.${nm}`).join(", ") : "";
      rows += `<tr><td class="mono">${p}</td><td class="mono">${nm}</td><td class="mono">${net || "n.c."}</td><td>${pw ? "power" : outs.has(nm) ? "output" : "input"}</td><td>${net ? `<span class="lv" id="dl${p}"></span>` : ""}</td><td class="mono">${esc(others)}</td></tr>`;
    }
    $("detail").innerHTML = `<h3>${c.ref} · ${T.part}</h3><p class="muted">${esc(T.desc)}. ${esc(c.fn)}.</p>
      <div class="scroll"><table class="stack"><thead><tr><th>Pin</th><th>Name</th><th>Net</th><th>Direction</th><th>Level</th><th>Also on this net</th></tr></thead><tbody>${rows}</tbody></table></div>`;
  }
  buildDetail();
  let pinsDrawn = false;
  function renderChips() {
    if (chipsVisible || !pinsDrawn) for (const [ref, els] of Object.entries(pinEls))
      for (const [p, net] of els) document.getElementById(`pin${ref}_${p}`).classList.toggle("h", !!g(net));
    const c = N.chips.find(x => x.ref === selChip), T = N.types[c.type];
    for (const [nm, p] of Object.entries(T.pinmap)) {
      const el = document.getElementById("dl" + p); if (!el) continue;
      const net = nm === "VCC" || nm === "GND" ? nm : c.conns[nm], x = g(net);
      el.textContent = x ? "H" : "L"; el.classList.toggle("h", !!x);
    }
    pinsDrawn = true;
  }

  // -------------------------------------------------- verification ----
  {
    const S = F.system, MU = F.mutation, score = MU ? Math.round(100 * MU.killed / (MU.total - MU.equivalent)) : 0;
    const K = [
      [fmt(F.chip_checks), `chip-model checks, ${F.chip_errors} errors`],
      [`${S.pass} / ${S.tests}`, "system tests pass, including random and chaos runs"],
      [fmt(S.cycles), `clock cycles compared against the golden model, ${S.lockstep_mismatch} mismatches`],
      [`k = ${F.formal_k}`, "formal proof: netlist equals specification for every input sequence"],
      [`<em>${score}%</em>`, MU ? `mutation score: ${MU.killed} of ${MU.total - MU.equivalent} detectable wiring faults caught` : ""],
      [`${F.sta.fmax} MHz`, `maximum clock (${F.sta.ns} ns critical path); the board runs at 26.7 Hz`],
      [fmt(F.js.comparisons), `JavaScript vs Verilog comparisons, ${F.js.mismatches} mismatches`],
      ...(F.logisim ? [[fmt(F.logisim.cycles), `cycles replayed through the Logisim Evolution circuit, ${F.logisim.mismatches} mismatches`]] : []),
    ];
    $("kpis").innerHTML = K.map(([a, b]) => `<div class="kpi"><b>${a}</b><span>${b}</span></div>`).join("");
    const LAD = [
      ["Chip models unit-tested", `Exhaustive for the combinational chips, randomized for the registers and counters: ${fmt(F.chip_checks)} checks.`],
      ["Lockstep against a golden model", `The structural 20-chip netlist and an independent behavioural specification run side by side; 15 signals compared every cycle for ${fmt(S.cycles)} cycles.`],
      ["Directed, random and chaos tests", `${S.tests} tests (${F.tests.slice(0, 3).map(t => t.id).join(", ")}…) with a money-conservation scoreboard and functional coverage: ${S.coverage_holes} holes.`],
      ["Timing", `Worst-case 74HC propagation delays and set-up checks in simulation, plus static timing analysis of every path.`],
      ["Formal equivalence", `Yosys SAT k-induction proves the netlist and the specification can never differ, for any input sequence, from power-on onward.`],
      ["Mutation testing", MU ? `${MU.total} injected wiring faults (stuck pins, swapped adjacent pins). ${MU.killed} caught; the other ${MU.equivalent} proven harmless by formal check. Real test holes: ${MU.holes}.` : ""],
      ["This page's engine", `A ${fmt(F.js.cycles)}-cycle Verilog trace is replayed through the JavaScript chip models: ${F.js.mismatches} mismatches.`],
      ...(F.logisim ? [["Logisim Evolution circuit", `The same chips from Logisim's own 74xx library, wired from the same netlist, replay the trace headless: ${fmt(F.logisim.comparisons)} comparisons, ${F.logisim.mismatches} mismatches.`]] : []),
    ];
    $("ladder").innerHTML = LAD.map(([a, b]) => `<li><div><b>${a}</b><span>${esc(b)}</span></div></li>`).join("");
    $("cpHint").textContent = `${F.sta.ns} ns from the clock edge, through the price decoder and comparator, to the GO input of the FSM flip-flop: f_max = ${F.sta.fmax} MHz. At the board's 26.7 Hz the timing margin is ×${F.sta.margin}.`;
    $("cp").innerHTML = F.sta.path.map(p => `<div class="bar"><span class="l" title="${esc(p.arc)}">${esc(p.arc.split(".")[0] + " " + (p.net || "set-up"))}</span><span class="tr"><i style="width:${(100 * p.t / F.sta.ns).toFixed(1)}%"></i></span><span class="n">${p.t} ns</span></div>`).join("");
    $("sweep").innerHTML = F.sweep.map(s => {
      const cls = !s.ok ? "fl" : s.setup ? "wn" : "ok", lab = !s.ok ? "FAIL" : s.setup ? "WARN" : "PASS";
      return `<div class="${cls}" title="${s.setup} set-up violations, ${s.mism} lockstep mismatches"><b>${s.period} ns</b>${(1000 / s.period).toFixed(2)} MHz<br>${lab}</div>`;
    }).join("");
    if (MU) {
      $("mutHint").textContent = `${MU.total} faults injected one at a time, each followed by the full test suite.`;
      const seg = [[MU.killed, "var(--trace)", `${MU.killed} caught by the tests`], [MU.equivalent, "var(--lo)", `${MU.equivalent} proven equivalent (undetectable)`], [MU.holes, "var(--accent)", `${MU.holes} missed`]];
      $("mutBar").innerHTML = seg.filter(x => x[0]).map(([n, c, l]) => `<i style="flex:${n};background:${c}" title="${l}"></i>`).join("");
      $("mutKey").innerHTML = seg.map(([, c, l]) => `<span style="--k:${c}">${l}</span>`).join("");
    }
    const cr = Array.from({ length: 13 }, (_, i) => (i + 3) * 5);
    $("ctab").innerHTML = `<thead><tr><th>Credit</th>${cr.map(c => `<th>${c}</th>`).join("")}</tr></thead><tbody>` +
      Object.entries(F.change).map(([p, row]) => `<tr><td>${esc(p)}</td>${row.map(v => v === null ? `<td class="muted">–</td>` :
        `<td style="background:color-mix(in srgb,var(--trace) ${Math.round(8 + 50 * v / 60)}%,transparent)">${v}</td>`).join("")}</tr>`).join("") + "</tbody>";
    const U = [["Coin", 5], ["Coin", 10], ["Coin", 20], ...N.products.map(p => [p.name, p.price]), ["Maximum credit", 75]];
    $("units").querySelector("tbody").innerHTML = U.map(([a, b]) => `<tr><td>${esc(a)}</td><td class="mono">${b}</td><td class="mono">${b / 5}</td><td class="mono">${bits(b / 5, 4)}</td></tr>`).join("");
    const byT = {};
    for (const c of N.chips) (byT[c.type] ||= []).push(c);
    const bom = Object.entries(byT).map(([t, cs]) => [cs.length, N.types[t].part, N.types[t].desc, cs.map(c => c.ref).join(", ")]);
    const nice = t => t === "-" ? "" : String(t).replace(/ ?kOhm/g, " kΩ").replace(/ Ohm/g, " Ω").replace(/(\d) ?uF/g, "$1 µF").replace(/ x /g, " × ").replace(/(\w)-(\w+\d)\b/g, "$1–$2");
    for (const r of F.bom_board || []) bom.push([r.qty, r.part, r.use, r.refs].map(nice));
    $("bom").querySelector("tbody").innerHTML = bom.map(r => `<tr>${r.map((x, i) => `<td${i < 2 ? ' class="mono"' : ""}>${esc(x)}</td>`).join("")}</tr>`).join("");
    $("bCopyEq").onclick = async () => {
      try { await navigator.clipboard.writeText($("eqs").textContent); $("bCopyEq").textContent = "Copied"; } catch { $("bCopyEq").textContent = "Blocked"; }
      setTimeout(() => { $("bCopyEq").textContent = "Copy"; }, 2000);
    };
  }

  // ------------------------------------------------------- main loop ----
  function render() {
    m.preview();
    const v = m.view();
    renderMachine(v);
    renderLogic(v);
    renderClock();
    renderChips();
    if (laVisible) drawLA();
  }
  let drawn = -1;
  function frame(t) {
    const dt = Math.min(250, t - lastT); lastT = t;
    if (run) {
      acc += dt * hz / 1000;
      let n = Math.min(Math.floor(acc), 400); acc -= Math.floor(acc);
      while (n-- > 0) { m.tick(); if (watching && !m.busy()) break; }
    }
    checkWatch();
    if (dirty || m.cycle !== drawn) { render(); drawn = m.cycle; dirty = false; }
    requestAnimationFrame(frame);
  }
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", () => { dirty = true; });
  new MutationObserver(() => { dirty = true; }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

  const hot = window.claude?.hot;
  hot?.snapshot?.(() => ({ hz, run, ms: m.save() }));
  function start(d) {
    if (d && d.ms) { try { m.load(d.ms); } catch { m.powerOn(); } }
    if (d && d.hz) hz = d.hz;
    if (d && d.run === false) run = false;
    dirty = true;
    requestAnimationFrame(frame);
  }
  hot?.ready ? hot.ready(start) : start(hot?.data ?? {});
}
