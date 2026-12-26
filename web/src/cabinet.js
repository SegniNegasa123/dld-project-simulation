// The vending machine cabinet that the two breadboards live in.
// Its buttons press the same switches as the board (SW1–SW7), its lamps copy the
// board's LEDs, and its front door swings open to show the breadboards inside.
// Units are millimetres, like the boards; the boards sit on the cabinet floor.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

const FONT = '"Avenir Next", "Segoe UI Variable", "Segoe UI", system-ui, sans-serif';
const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
const C = { teal: 0x0f5257, tealDark: 0x0b3d41, ink: 0x1b1f24, panel: 0x23272d, paper: 0xf4efe6, orange: 0xe8582b, brass: 0xf2b33d };
export const CAB = { W: 300, D: 190, H: 600 };
const X0 = -CAB.W / 2, ZF = CAB.D / 2;          // door hinge line (left front edge)

let renderer;
function tex(wpx, hpx, draw) {
  const cv = document.createElement("canvas");
  cv.width = wpx; cv.height = hpx;
  draw(cv.getContext("2d"), wpx, hpx);
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  return t;
}
const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0, ...o });
const plane = (w, h, mat) => new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
function rr(p, x, y, w, h, r) {
  p.moveTo(x + r, y); p.lineTo(x + w - r, y); p.quadraticCurveTo(x + w, y, x + w, y + r);
  p.lineTo(x + w, y + h - r); p.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  p.lineTo(x + r, y + h); p.quadraticCurveTo(x, y + h, x, y + h - r);
  p.lineTo(x, y + r); p.quadraticCurveTo(x, y, x + r, y);
  return p;
}
function label(g, text, x, y, size, color, weight = 700, align = "center", font = FONT) {
  g.fillStyle = color; g.textAlign = align; g.textBaseline = "middle";
  g.font = `${weight} ${size}px ${font}`;
  g.fillText(text, x, y);
}

// ------------------------------------------------------------ products ----
const PRODUCTS = {
  SW1: { name: "WATER", price: 15 }, SW2: { name: "JUICE", price: 25 }, SW3: { name: "BISCUIT", price: 30 },
};

function water() {
  const g = new THREE.Group();
  const glass = new THREE.MeshStandardMaterial({ color: 0xcfe9f7, transparent: true, opacity: 0.55, roughness: 0.08, metalness: 0.1 });
  const body = new THREE.Mesh(new THREE.CylinderGeometry(12, 12, 56, 24), glass); body.position.y = 28;
  const sh = new THREE.Mesh(new THREE.CylinderGeometry(5, 12, 12, 24), glass); sh.position.y = 62;
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(4.6, 4.6, 7, 16), glass); neck.position.y = 71.5;
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(5.2, 5.2, 5, 16), std(C.teal, { roughness: 0.35 })); cap.position.y = 77.5;
  const lt = water.tex || (water.tex = tex(512, 128, (g2, w, h) => {
    g2.fillStyle = "#f4efe6"; g2.fillRect(0, 0, w, h);
    g2.fillStyle = "#0f5257"; g2.fillRect(0, 0, w, 18); g2.fillRect(0, h - 18, w, 18);
    for (const x of [128, 384]) label(g2, "WATER", x, h / 2 + 2, 40, "#0f5257", 800);
  }));
  const band = new THREE.Mesh(new THREE.CylinderGeometry(12.3, 12.3, 20, 24, 1, true), std(0xffffff, { map: lt, roughness: 0.6 }));
  band.position.y = 30;
  g.add(body, sh, neck, cap, band);
  return g;
}
function boxProduct(w, h, d, color, text, sub, textColor) {
  const face = tex(256, Math.round(256 * h / w), (g, W, H) => {
    g.fillStyle = color; g.fillRect(0, 0, W, H);
    g.fillStyle = "rgba(255,255,255,0.9)"; g.beginPath(); g.arc(W / 2, H * 0.34, W * 0.2, 0, Math.PI * 2); g.fill();
    label(g, text, W / 2, H * 0.66, W * 0.17, textColor, 800);
    label(g, sub, W / 2, H * 0.8, W * 0.08, textColor, 600);
  });
  const side = std(new THREE.Color(color), { roughness: 0.45 });
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [side, side, side, side, std(0xffffff, { map: face, roughness: 0.45 }), side]);
  m.position.y = h / 2;
  const g = new THREE.Group();
  g.add(m);
  return g;
}
const juice = () => {
  const g = boxProduct(38, 66, 26, "#e8582b", "JUICE", "MANGO · 250 ml", "#ffffff");
  const straw = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, 12, 8), std(0xf4efe6)); straw.position.set(10, 71, 6);
  g.add(straw);
  return g;
};
const biscuit = () => boxProduct(54, 40, 15, "#f2b33d", "BISCUIT", "BUTTER · 100 g", "#1b1f24");
const MAKE = { SW1: water, SW2: juice, SW3: biscuit };

function coil(x, y, z0, z1) {
  const pts = [], turns = 5, r = 11.5;
  for (let i = 0; i <= turns * 32; i++) {
    const a = (i / 32) * Math.PI * 2;
    pts.push(new THREE.Vector3(x + Math.cos(a) * r, y + 13 + Math.sin(a) * r, z0 + (z1 - z0) * i / (turns * 32)));
  }
  return new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), turns * 48, 0.8, 6), std(0xc9ccd1, { metalness: 0.85, roughness: 0.3 }));
}

// ------------------------------------------------------------- cabinet ----
export function buildCabinet(r) {
  renderer = r;
  const root = new THREE.Group();
  const pick = [];
  const paint = std(0xece5d8, { roughness: 0.42, metalness: 0.08 });
  const liner = std(0xebe4d6, { roughness: 0.9 });
  const metal = std(0xc9ccd1, { metalness: 0.8, roughness: 0.35 });
  const add = (parent, m, kind = "cabinet") => { m.castShadow = true; m.receiveShadow = true; m.userData.kind ||= kind; parent.add(m); pick.push(m); return m; };

  // shell: sides, top, back
  const side = (x) => { const m = new THREE.Mesh(new RoundedBoxGeometry(8, CAB.H, CAB.D, 2, 2), paint); m.position.set(x, CAB.H / 2 - 8, 0); return m; };
  add(root, side(X0 + 4)); add(root, side(-X0 - 4));
  const topM = new THREE.Mesh(new RoundedBoxGeometry(CAB.W, 12, CAB.D, 2, 3), paint); topM.position.set(0, CAB.H - 14, 0); add(root, topM);
  const back = new THREE.Mesh(new THREE.BoxGeometry(CAB.W - 8, CAB.H - 12, 6), paint); back.position.set(0, CAB.H / 2 - 14, -CAB.D / 2 + 3); add(root, back);
  for (const sx of [X0 - 0.3, -X0 + 0.3]) {
    const stripe = new THREE.Mesh(new THREE.BoxGeometry(1, CAB.H - 40, 26), std(C.teal, { roughness: 0.4 }));
    stripe.position.set(sx, CAB.H / 2 - 4, CAB.D / 2 - 34); root.add(stripe);
    const stripe2 = new THREE.Mesh(new THREE.BoxGeometry(1, CAB.H - 40, 8), std(C.orange, { roughness: 0.4 }));
    stripe2.position.set(sx, CAB.H / 2 - 4, CAB.D / 2 - 56); root.add(stripe2);
  }
  // header light box on top
  const head = tex(1200, 160, (g, w, h) => {
    g.fillStyle = "#f4efe6"; g.fillRect(0, 0, w, h);
    g.fillStyle = "#e8582b"; g.fillRect(70, 52, 50, 50);
    g.fillStyle = "#0f5257"; g.fillRect(92, 74, 50, 50);
    label(g, "VendLogic", 170, 84, 70, "#1b1f24", 600, "left", '"Iowan Old Style", "Palatino Linotype", Georgia, serif');
    label(g, "EXACT CHANGE  ·  DRINKS  ·  SNACKS", w - 70, 86, 26, "#0f5257", 700, "right");
  });
  const sign = new THREE.Mesh(new RoundedBoxGeometry(CAB.W, 40, 22, 2, 3),
    [paint, paint, paint, paint, new THREE.MeshBasicMaterial({ map: head }), paint]);
  sign.position.set(0, CAB.H + 12, CAB.D / 2 - 11);
  add(root, sign);
  const signFace = plane(CAB.W - 8, 36, new THREE.MeshBasicMaterial({ map: head }));
  signFace.position.set(0, CAB.H + 12, CAB.D / 2 + 0.2);
  root.add(signFace);

  // interior: product bay behind the window
  const bay = new THREE.Group();
  root.add(bay);
  const floor = new THREE.Mesh(new THREE.BoxGeometry(210, 4, 176), liner); floor.position.set(-45, 148, -4); add(bay, floor);
  const div = new THREE.Mesh(new THREE.BoxGeometry(4, 430, 176), liner); div.position.set(58, 365, -4); add(bay, div);
  const bw = plane(200, 430, liner); bw.position.set(-45, 365, -CAB.D / 2 + 6.2); bay.add(bw);
  const slotsX = [-110, -45, 20];
  const shelves = { SW1: 410, SW2: 290, SW3: 170 };
  const front = {};
  for (const [sw, y] of Object.entries(shelves)) {
    const sh = new THREE.Mesh(new THREE.BoxGeometry(198, 2.4, 152), metal); sh.position.set(-45, y - 1.2, -8); add(bay, sh);
    const strip = tex(1024, 48, (g, w, h) => {
      g.fillStyle = "#1b1f24"; g.fillRect(0, 0, w, h);
      slotsX.forEach((sx, i) => {
        const cx = (sx + 144) / 198 * w;
        label(g, `${String.fromCharCode(65 + Object.keys(shelves).indexOf(sw))}${i + 1}  ${PRODUCTS[sw].name}`, cx - 8, h / 2 + 1, 22, "#f4efe6", 700, "right");
        label(g, `${PRODUCTS[sw].price} birr`, cx + 8, h / 2 + 1, 22, "#f2b33d", 700, "left");
      });
    });
    const st = plane(198, 9.3, new THREE.MeshBasicMaterial({ map: strip })); st.position.set(-45, y - 5, 68.5); bay.add(st);
    slotsX.forEach((sx, i) => {
      bay.add(coil(sx, y, -70, 40));
      for (const z of [-28, 26]) {
        const p = MAKE[sw](); p.position.set(sx, y, z); p.traverse(o => { if (o.isMesh) o.castShadow = true; }); bay.add(p);
        if (i === 0 && z === 26) front[sw] = p;
      }
    });
  }
  const bayLight = new THREE.PointLight(0xfff4e0, 1.1, 520, 0);
  bayLight.position.set(-45, 520, 50);
  root.add(bayLight);

  // front door, hinged on the left edge
  const door = new THREE.Group();
  door.position.set(X0, 0, ZF);
  root.add(door);
  const shape = rr(new THREE.Shape(), 0, -6, CAB.W, CAB.H - 8, 6);
  shape.holes.push(rr(new THREE.Path(), 12, 152, 188, 388, 5));        // window
  shape.holes.push(rr(new THREE.Path(), 32, 40, 138, 58, 5));          // delivery opening
  const slab = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: 6, bevelEnabled: true, bevelThickness: 1.2, bevelSize: 1.2, bevelSegments: 2, curveSegments: 6 }),
    std(C.ink, { roughness: 0.42, metalness: 0.35 }));
  add(door, slab);
  const glassM = new THREE.MeshStandardMaterial({ color: 0xffffff, transparent: true, opacity: 0.1, roughness: 0.04, metalness: 0.7, depthWrite: false });
  const glass = plane(190, 390, glassM); glass.position.set(106, 346, 3); add(door, glass);
  const trim = new THREE.Mesh(new THREE.BoxGeometry(192, 3, 3), std(C.orange, { roughness: 0.4 })); trim.position.set(106, 146, 7.6); door.add(trim);
  // delivery tray
  const dark = std(0x111316, { roughness: 0.8 });
  const tb = new THREE.Mesh(new THREE.BoxGeometry(136, 2, 26), dark); tb.position.set(101, 41, -12); add(door, tb);
  const tback = new THREE.Mesh(new THREE.BoxGeometry(136, 58, 2), dark); tback.position.set(101, 69, -25); add(door, tback);
  const ttop = new THREE.Mesh(new THREE.BoxGeometry(136, 2, 26), dark); ttop.position.set(101, 97, -12); add(door, ttop);
  const flapT = tex(512, 110, (g, w, h) => { g.fillStyle = "rgba(20,22,26,0.55)"; g.fillRect(0, 0, w, h); label(g, "PUSH", w / 2, h / 2, 40, "rgba(244,239,230,0.85)", 700); });
  const flap = plane(134, 28, new THREE.MeshStandardMaterial({ map: flapT, transparent: true, roughness: 0.2, metalness: 0.3 }));
  flap.position.set(101, 84, 2); flap.rotation.x = -0.25; add(door, flap);

  // control panel
  const PX = 250, PW = 76;
  const plateT = tex(456, 2340, (g, w, h) => {
    const s = w / PW, Y = y => (540 - y) * s, X = x => (x - (PX - PW / 2)) * s;
    g.fillStyle = "#23272d"; g.fillRect(0, 0, w, h);
    g.fillStyle = "rgba(255,255,255,0.025)";
    for (let i = 0; i < w; i += 3) g.fillRect(i, 0, 1, h);
    const head = (t, y) => label(g, t, w / 2, Y(y), 3.1 * s, "#a9b4b2", 700);
    head("CHOOSE YOUR ITEM", 474); head("INSERT COIN", 372); head("STATUS", 286); head("CHANGE DUE", 248); head("COIN RETURN", 205);
    g.fillStyle = "#0c0d0f"; g.beginPath(); g.roundRect(X(244), Y(366), 12 * s, 2.4 * s, 1 * s); g.fill();
    for (const [t, x, y] of [["VEND", 232, 257], ["CHANGE", 268, 257], ["5", 228, 224], ["10", 250, 224], ["20", 272, 224]]) label(g, t, X(x), Y(y), 3 * s, "#e7e1d6", 700);
    g.fillStyle = "#0c0d0f"; g.beginPath(); g.roundRect(X(234), Y(198), 32 * s, 16 * s, 3 * s); g.fill();
  });
  const plate = new THREE.Mesh(new RoundedBoxGeometry(PW, 390, 1.6, 2, 1), [std(C.panel), std(C.panel), std(C.panel), std(C.panel), std(0xffffff, { map: plateT, roughness: 0.55, metalness: 0.3 }), std(C.panel)]);
  plate.position.set(PX, 346, 8); add(door, plate);

  // display
  const dcv = document.createElement("canvas"); dcv.width = 512; dcv.height = 320;
  const dtex = new THREE.CanvasTexture(dcv); dtex.colorSpace = THREE.SRGBColorSpace;
  const bezel = new THREE.Mesh(new RoundedBoxGeometry(68, 44, 3, 2, 1.5), std(0x0c0d0f, { roughness: 0.3 })); bezel.position.set(PX, 507, 9.5); add(door, bezel);
  const screen = plane(62, 38, new THREE.MeshBasicMaterial({ map: dtex })); screen.position.set(PX, 507, 11.1); door.add(screen);
  let lastText = "";
  function display(lines) {
    const key = lines.join("|");
    if (key === lastText) return;
    lastText = key;
    const g = dcv.getContext("2d");
    g.fillStyle = "#08110e"; g.fillRect(0, 0, 512, 320);
    if (lines.length) {
      g.fillStyle = "rgba(125,255,176,0.06)"; for (let y = 0; y < 320; y += 4) g.fillRect(0, y, 512, 1);
      label(g, lines[0], 30, 74, 46, "#7dffb0", 700, "left", MONO);
      label(g, lines[1], 30, 158, 40, "#f2b33d", 700, "left", MONO);
      label(g, lines[2], 30, 246, 36, "#cfe9df", 600, "left", MONO);
    }
    dtex.needsUpdate = true;
  }

  // buttons
  const buttons = {};
  function rectButton(sw, y, color, left, right, rightColor) {
    const g = new THREE.Group();
    const body = new THREE.Mesh(new RoundedBoxGeometry(64, 22, 6, 3, 2.4), std(color, { roughness: 0.32, metalness: 0.1 }));
    const face = tex(640, 220, (c, w, h) => {
      label(c, left, 34, h / 2 + 4, 78, "#ffffff", 800, "left");
      if (right) label(c, right, w - 34, h / 2 + 4, 78, rightColor, 800, "right");
    });
    const f = plane(62, 21, new THREE.MeshBasicMaterial({ map: face, transparent: true })); f.position.z = 3.05;
    g.add(body, f);
    g.position.set(PX, y, 12);
    for (const m of [body, f]) { m.userData = { kind: "button", name: sw }; pick.push(m); }
    body.castShadow = true;
    door.add(g);
    buttons[sw] = g;
  }
  rectButton("SW1", 454, C.teal, "WATER", "15", "#f2b33d");
  rectButton("SW2", 426, C.teal, "JUICE", "25", "#f2b33d");
  rectButton("SW3", 398, C.teal, "BISCUIT", "30", "#f2b33d");
  rectButton("SW7", 306, C.orange, "CANCEL", "", "");
  [["SW4", "5", 228], ["SW5", "10", 250], ["SW6", "20", 272]].forEach(([sw, v, x]) => {
    const g = new THREE.Group();
    const body = new THREE.Mesh(new THREE.CylinderGeometry(9, 9.4, 6, 40), std(C.brass, { metalness: 0.75, roughness: 0.28 }));
    body.rotation.x = Math.PI / 2;
    const face = tex(256, 256, (c, w, h) => { label(c, v, w / 2, h / 2 + 6, v.length > 1 ? 112 : 132, "#1b1f24", 800); });
    const f = plane(15, 15, new THREE.MeshBasicMaterial({ map: face, transparent: true })); f.position.z = 3.05;
    g.add(body, f);
    g.position.set(x, 340, 12);
    for (const m of [body, f]) { m.userData = { kind: "button", name: sw }; pick.push(m); }
    body.castShadow = true;
    door.add(g);
    buttons[sw] = g;
  });

  // status lamps
  const lamps = {};
  [["VEND", 232, 266, 4.6, 0x3ddc84], ["CHANGE", 268, 266, 4.6, 0xf2b33d], ["5", 228, 233, 3.6, 0x3ddc84], ["10", 250, 233, 3.6, 0x3ddc84], ["20", 272, 233, 3.6, 0x3ddc84]]
    .forEach(([name, x, y, rad, col]) => {
      const m = new THREE.MeshStandardMaterial({ color: 0x2b302f, emissive: col, emissiveIntensity: 0, roughness: 0.25 });
      const ring = new THREE.Mesh(new THREE.CylinderGeometry(rad + 1.2, rad + 1.2, 2, 28), metal); ring.rotation.x = Math.PI / 2; ring.position.set(x, y, 9.6); door.add(ring);
      const dome = new THREE.Mesh(new THREE.SphereGeometry(rad, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), m);
      dome.rotation.x = Math.PI / 2; dome.position.set(x, y, 10.4); door.add(dome);
      lamps[name] = { m, col: new THREE.Color(col) };
    });
  const cup = new THREE.Mesh(new THREE.BoxGeometry(30, 14, 6), dark); cup.position.set(PX, 190, 5); door.add(cup);

  // service lock: click to look inside
  const svcT = tex(456, 400, (g, w, h) => {
    g.fillStyle = "#2c3138"; g.beginPath(); g.roundRect(0, 0, w, h, 30); g.fill();
    label(g, "LOOK INSIDE", w / 2, 300, 40, "#f4efe6", 800);
    label(g, "click to open", w / 2, 350, 28, "#a9b4b2", 600);
  });
  const svc = plane(72, 64, new THREE.MeshStandardMaterial({ map: svcT, roughness: 0.5, metalness: 0.2 }));
  svc.position.set(PX, 92, 7.5); svc.userData.kind = "door"; add(door, svc);
  const lock = new THREE.Mesh(new THREE.CylinderGeometry(7, 7, 4, 32), metal); lock.rotation.x = Math.PI / 2; lock.position.set(PX, 104, 9.5);
  lock.userData.kind = "door"; add(door, lock);
  const key = new THREE.Mesh(new THREE.BoxGeometry(1.6, 7, 1.5), std(C.ink)); key.position.set(PX, 104, 11.8); door.add(key);

  // vending: a product falls into the tray
  let dropped = null, anim = null;
  function vend(sw) {
    if (dropped || !MAKE[sw]) return;
    dropped = MAKE[sw]();
    const src = front[sw];
    src.visible = false;
    dropped.userData.src = src;
    const from = src.position.clone(), to = new THREE.Vector3(X0 + 101, 43, ZF - 12);
    dropped.position.copy(from);
    bay.add(dropped);
    anim = { from, to, start: performance.now() };
  }
  function reset() {
    if (!dropped) return;
    dropped.userData.src.visible = true;
    bay.remove(dropped);
    dropped = null; anim = null;
  }
  function tick(now) {
    if (!anim) return false;
    const t = Math.min(1, (now - anim.start) / 650);
    const p = dropped.position;
    p.x = anim.from.x + (anim.to.x - anim.from.x) * t;
    p.z = anim.from.z + (anim.to.z - anim.from.z) * t;
    p.y = anim.from.y + (anim.to.y - anim.from.y) * t * t;
    dropped.rotation.z = t * 1.35;
    if (t === 1) anim = null;
    return true;
  }

  function update(lit, live, pressed, lines, vendItem) {
    for (const [name, l] of Object.entries(lamps)) {
      const on = live && lit[name];
      l.m.emissiveIntensity = on ? 1.4 : 0;
      l.m.color.copy(on ? l.col : new THREE.Color(0x2b302f));
    }
    for (const [sw, g] of Object.entries(buttons)) g.position.z = pressed.has(sw) ? 9.6 : 12;
    display(live ? lines : []);
    if (vendItem) vend(vendItem); else reset();
  }

  // fade the whole cabinet (opening and closing)
  function setOpacity(o) {
    root.traverse(m => {
      if (!m.material) return;
      for (const mat of [].concat(m.material)) {
        mat.userData.base ||= { o: mat.opacity, t: mat.transparent, d: mat.depthWrite };
        const b = mat.userData.base;
        mat.opacity = b.o * o;
        mat.transparent = o < 1 ? true : b.t;
        mat.depthWrite = o < 1 ? o > 0.6 && b.d : b.d;
        mat.needsUpdate = true;
      }
    });
    bayLight.intensity = 1.1 * o;
    root.visible = o > 0.001;
  }

  return { root, door, pick, update, tick, setOpacity };
}
