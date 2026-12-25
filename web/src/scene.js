// The two breadboards in 3D, built part by part from web/board.json.
// Units are millimetres; the hole pitch is 2.54 mm as on the real board.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

export const PITCH = 2.54;
const S = PITCH / 22;                       // the build guide draws one pitch as 22 px
const YPX = { TP: 26, TM: 48, a: 92, b: 114, c: 136, d: 158, e: 180, f: 246, g: 268, h: 290, i: 312, j: 334, BM: 378, BP: 400 };
const MID = 213;                            // centre line of the board, between rows e and f
export const BOARD_W = 62 * PITCH + 17;
export const BOARD_D = 426 * S;
const GAP = 16;
export const BOARD_Z = { 1: -(BOARD_D + GAP) / 2, 2: (BOARD_D + GAP) / 2 };

export const COLORS = {
  desk: 0x1d4448, board: 0xf1eee6, chip: 0x1b1b1d, metal: 0xc9ccd1,
  orange: 0xe8582b, teal: 0x0f5257, brass: 0xf2b33d, ledOn: 0x3ddc84, ink: 0x1b1f24,
  high: 0xff6a2b, low: 0x40525a, none: 0xb7b2a8,
};

export const colX = c => (c - 32) * PITCH;
export const rowZ = (b, r) => BOARD_Z[b] + (YPX[r] - MID) * S;
export const holePos = ([b, r, c], y = 0) => new THREE.Vector3(colX(c), y, rowZ(b, r));

const mats = {};
function mat(key, make) { return mats[key] || (mats[key] = make()); }
const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0, ...o });
const metal = () => mat("metal", () => std(COLORS.metal, { metalness: 0.85, roughness: 0.32 }));

function canvasTex(wmm, hmm, ppm, draw, renderer) {
  const cv = document.createElement("canvas");
  cv.width = Math.round(wmm * ppm);
  cv.height = Math.round(hmm * ppm);
  const g = cv.getContext("2d");
  g.scale(ppm, ppm);
  draw(g);
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  return t;
}

const FONT = '"Avenir Next", "Segoe UI Variable", "Segoe UI", system-ui, sans-serif';

// ------------------------------------------------------------- breadboard --
function boardTexture(b, renderer) {
  const pw = BOARD_W - 1.2, pd = BOARD_D - 1.2;
  const X = c => colX(c) + pw / 2, Z = r => (YPX[r] - MID) * S + pd / 2, Zp = px => (px - MID) * S + pd / 2;
  return canvasTex(pw, pd, 20, g => {
    g.fillStyle = "#f6f3ec";
    g.fillRect(0, 0, pw, pd);
    // rail stripes: red beside +, blue beside -
    const stripe = (px, color) => { g.fillStyle = color; g.fillRect(X(1) - 1.2, Zp(px) - 0.22, X(63) - X(1) + 2.4, 0.44); };
    stripe(12, "#d6402f"); stripe(62, "#2f5fb3"); stripe(364, "#2f5fb3"); stripe(414, "#d6402f");
    // centre groove
    g.fillStyle = "#e7e2d8";
    g.fillRect(0, Zp(198), pw, Zp(228) - Zp(198));
    g.fillStyle = "#d3ccbe";
    g.fillRect(0, Zp(198), pw, 0.18);
    g.fillRect(0, Zp(228) - 0.18, pw, 0.18);
    // holes
    const hole = (x, z) => {
      g.fillStyle = "#57534b";
      g.fillRect(x - 0.68, z - 0.68, 1.36, 1.36);
      g.fillStyle = "#26241f";
      g.fillRect(x - 0.42, z - 0.42, 0.84, 0.84);
    };
    for (const r of "abcdefghij") for (let c = 1; c <= 63; c++) hole(X(c), Z(r));
    for (const r of ["TP", "TM", "BM", "BP"]) for (let c = 1; c <= 63; c++) hole(X(c), Z(r));
    // printed letters and numbers
    g.fillStyle = "#8b8578";
    g.textAlign = "center";
    g.textBaseline = "middle";
    g.font = `500 1.5px ${FONT}`;
    for (const r of "abcdefghij") { g.fillText(r, X(-0.6), Z(r)); g.fillText(r, X(64.6), Z(r)); }
    g.font = `500 1.3px ${FONT}`;
    for (const c of [1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60]) { g.fillText(String(c), X(c), Zp(74)); g.fillText(String(c), X(c), Zp(352)); }
    g.font = `700 2px ${FONT}`;
    g.fillStyle = "#d6402f";
    g.fillText("+", X(-0.6), Z("TP")); g.fillText("+", X(-0.6), Z("BP"));
    g.fillStyle = "#2f5fb3";
    g.fillText("\u2212", X(-0.6), Z("TM")); g.fillText("\u2212", X(-0.6), Z("BM"));
  }, renderer);
}

function addBoard(root, b, renderer) {
  const body = new THREE.Mesh(new RoundedBoxGeometry(BOARD_W, 8, BOARD_D, 2, 0.8),
    mat("board", () => std(COLORS.board, { roughness: 0.82 })));
  body.position.set(0, -4, BOARD_Z[b]);
  body.receiveShadow = true;
  root.add(body);
  const top = new THREE.Mesh(new THREE.PlaneGeometry(BOARD_W - 1.2, BOARD_D - 1.2),
    new THREE.MeshStandardMaterial({ map: boardTexture(b, renderer), roughness: 0.85 }));
  top.rotation.x = -Math.PI / 2;
  top.position.set(0, 0.01, BOARD_Z[b]);
  top.receiveShadow = true;
  root.add(top);
}

function addDeskLabel(root, b, title, sub, renderer) {
  const w = 34, h = 15;
  const t = canvasTex(w, h, 24, g => {
    g.fillStyle = "#f4efe6";
    g.textBaseline = "alphabetic";
    g.font = `600 2.6px ${FONT}`;
    g.globalAlpha = 0.6;
    g.fillText("BREADBOARD", 0.5, 4);
    g.globalAlpha = 1;
    g.font = `700 8px ${FONT}`;
    g.fillText(title, 0.2, 11.6);
    g.font = `500 2.4px ${FONT}`;
    g.globalAlpha = 0.75;
    g.fillText(sub, 6.4, 11.4);
  }, renderer);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: t, transparent: true }));
  m.rotation.x = -Math.PI / 2;
  m.position.set(BOARD_W / 2 + 5 + w / 2, -7.97, BOARD_Z[b] - BOARD_D / 2 + h / 2);
  root.add(m);
}

// -------------------------------------------------------------- parts -----
function chipTop(len, dep, mark, ref, renderer) {
  return canvasTex(len, dep, 40, g => {
    g.fillStyle = "#1d1d1f";
    g.fillRect(0, 0, len, dep);
    g.fillStyle = "#0d0d0e";
    g.beginPath(); g.arc(0, dep / 2, 0.9, -Math.PI / 2, Math.PI / 2); g.fill();
    g.beginPath(); g.arc(1.4, dep - 1.2, 0.38, 0, Math.PI * 2); g.fill();
    g.textAlign = "left";
    g.textBaseline = "middle";
    g.fillStyle = "#b9b6ae";
    g.font = `600 1.45px ${FONT}`;
    g.fillText(mark, 2.2, dep / 2 - 1.0);
    g.fillStyle = "#f2b33d";
    g.font = `700 1.9px ${FONT}`;
    g.fillText(ref, 2.2, dep / 2 + 1.3);
  }, renderer);
}

function addChip(group, ref, ch, def, renderer, pick) {
  const half = def.n / 2;
  const x0 = colX(ch.col), x1 = colX(ch.col + half - 1);
  const len = x1 - x0 + 2.6, dep = 6.2, hgt = 3.3, z = BOARD_Z[ch.board];
  const side = mat("chip", () => std(COLORS.chip, { roughness: 0.55 }));
  const topM = new THREE.MeshStandardMaterial({ map: chipTop(len, dep, ch.mark, ref, renderer), roughness: 0.5 });
  const body = new THREE.Mesh(new THREE.BoxGeometry(len, hgt, dep), [side, side, topM, side, side, side]);
  body.position.set((x0 + x1) / 2, 0.9 + hgt / 2, z);
  body.castShadow = body.receiveShadow = true;
  body.userData = { kind: "chip", ref };
  group.add(body);
  pick.push(body);
  const legs = new THREE.InstancedMesh(new THREE.BoxGeometry(0.5, 2.4, 0.26), metal(), def.n);
  const shoulders = new THREE.InstancedMesh(new THREE.BoxGeometry(0.62, 0.26, 0.9), metal(), def.n);
  const m = new THREE.Matrix4();
  for (let p = 1; p <= def.n; p++) {
    const bottom = p <= half;
    const x = colX(bottom ? ch.col + p - 1 : ch.col + def.n - p);
    const zz = z + (bottom ? 1 : -1) * 3.81;
    m.makeTranslation(x, 0.7, zz); legs.setMatrixAt(p - 1, m);
    m.makeTranslation(x, 1.75, z + (bottom ? 1 : -1) * 3.4); shoulders.setMatrixAt(p - 1, m);
  }
  legs.castShadow = shoulders.castShadow = true;
  group.add(legs, shoulders);
}

function leadPath(points, radius = 0.24) {
  const path = new THREE.CurvePath();
  for (let i = 0; i < points.length - 1; i++) path.add(new THREE.LineCurve3(points[i], points[i + 1]));
  const m = new THREE.Mesh(new THREE.TubeGeometry(path, points.length * 6, radius, 6, false), metal());
  m.castShadow = true;
  return m;
}

const BANDS = { "10k": ["#7a4a1f", "#111111", "#f07d00"], "1k": ["#7a4a1f", "#111111", "#e03127"], "330": ["#f07d00", "#f07d00", "#7a4a1f"] };

function addResistor(group, it, renderer, pick) {
  const a = holePos(it.a), b = holePos(it.b);
  const span = a.distanceTo(b), L = Math.min(6.3, Math.max(3.2, span - 2.2)), h = 3.4;
  const mid = a.clone().add(b).multiplyScalar(0.5);
  const dir = b.clone().sub(a).normalize();
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(1.0, L - 2.0, 6, 16),
    mat("resbody", () => std(0xe2cc9a, { roughness: 0.55 })));
  body.position.copy(mid).setY(h);
  body.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
  body.castShadow = true;
  body.userData = { kind: "res", info: it };
  group.add(body);
  pick.push(body);
  [...BANDS[it.value], "#c39a2c"].forEach((c, i) => {
    const band = new THREE.Mesh(new THREE.CylinderGeometry(1.04, 1.04, 0.42, 16), mat(`band${c}`, () => std(new THREE.Color(c), { roughness: 0.5 })));
    const t = i < 3 ? -L / 2 + 1.0 + i * 0.75 : L / 2 - 0.95;
    band.position.copy(mid).addScaledVector(dir, t).setY(h);
    band.quaternion.copy(body.quaternion);
    group.add(band);
  });
  const ea = mid.clone().addScaledVector(dir, -L / 2).setY(h), eb = mid.clone().addScaledVector(dir, L / 2).setY(h);
  group.add(leadPath([a.clone().setY(-0.5), a.clone().setY(h), ea]), leadPath([b.clone().setY(-0.5), b.clone().setY(h), eb]));
}

function addCap(group, it, pick) {
  const a = holePos(it.a), b = holePos(it.b);
  const mid = a.clone().add(b).multiplyScalar(0.5), h = 5.2;
  const dir = b.clone().sub(a).setY(0).normalize();
  const disc = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 2.5, 1.2, 24), mat("cap", () => std(0xc47a32, { roughness: 0.45 })));
  disc.position.copy(mid).setY(h);
  const perp = new THREE.Vector3(-dir.z, 0, dir.x);
  disc.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), perp);
  disc.castShadow = true;
  disc.userData = { kind: "cap", info: it };
  group.add(disc);
  pick.push(disc);
  const off = Math.min(1.2, a.distanceTo(b) / 2);
  group.add(leadPath([a.clone().setY(-0.5), a.clone().setY(1.6), mid.clone().addScaledVector(dir, -off).setY(h - 2)]),
    leadPath([b.clone().setY(-0.5), b.clone().setY(1.6), mid.clone().addScaledVector(dir, off).setY(h - 2)]));
}

let glowTex;
function glow() {
  if (glowTex) return glowTex;
  const cv = document.createElement("canvas");
  cv.width = cv.height = 128;
  const g = cv.getContext("2d");
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, "rgba(110,245,160,0.75)");
  gr.addColorStop(0.3, "rgba(61,220,132,0.28)");
  gr.addColorStop(1, "rgba(61,220,132,0)");
  g.fillStyle = gr;
  g.fillRect(0, 0, 128, 128);
  glowTex = new THREE.CanvasTexture(cv);
  glowTex.colorSpace = THREE.SRGBColorSpace;
  return glowTex;
}

function tag(text, w, renderer, light = false) {
  const t = canvasTex(w, 3.2, 40, g => {
    g.fillStyle = light ? "#fbf8f1" : "#1b1f24";
    g.beginPath(); g.roundRect(0, 0, w, 3.2, 0.7); g.fill();
    g.fillStyle = light ? "#1b1f24" : "#f4efe6";
    g.textAlign = "center"; g.textBaseline = "middle";
    g.font = `700 1.4px ${FONT}`;
    g.fillText(text, w / 2, 1.7);
  }, renderer);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, 3.2), new THREE.MeshBasicMaterial({ map: t, transparent: true }));
  m.rotation.x = -Math.PI / 2;
  return m;
}

function addLed(group, it, name, renderer, pick) {
  const a = holePos(it.a), b = holePos(it.b), x = a.x, z = (a.z + b.z) / 2;
  const m = new THREE.MeshStandardMaterial({ color: 0x2c6a3f, emissive: 0x22d36b, emissiveIntensity: 0,
    roughness: 0.22, transparent: true, opacity: 0.93 });
  const body = new THREE.Group();
  const cyl = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 2.5, 4.6, 28), m);
  cyl.position.y = 5.3;
  const dome = new THREE.Mesh(new THREE.SphereGeometry(2.5, 28, 14, 0, Math.PI * 2, 0, Math.PI / 2), m);
  dome.position.y = 7.6;
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(2.85, 2.85, 0.9, 28), m);
  rim.position.y = 3.2;
  for (const p of [cyl, dome, rim]) { p.castShadow = true; p.userData = { kind: "led", info: it, name }; pick.push(p); }
  body.add(cyl, dome, rim);
  body.position.set(x, 0, z);
  group.add(body);
  group.add(leadPath([a.clone().setY(-0.5), a.clone().setY(1.2), new THREE.Vector3(x - 0.6, 2.8, z)], 0.22),
    leadPath([b.clone().setY(-0.5), b.clone().setY(1.2), new THREE.Vector3(x + 0.6, 2.8, z)], 0.22));
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow(), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  sp.scale.set(13, 13, 1);
  sp.position.set(x, 6.4, z);
  sp.visible = false;
  group.add(sp);
  const label = tag(name, Math.max(5, name.length * 1.1 + 1.4), renderer);
  label.position.set(x, 0.03, rowZ(it.a[0], "h"));
  group.add(label);
  return { mat: m, sprite: sp };
}

const CAP_COLOR = { SW1: COLORS.teal, SW2: COLORS.teal, SW3: COLORS.teal, SW4: COLORS.brass, SW5: COLORS.brass, SW6: COLORS.brass, SW7: COLORS.orange };

function addButton(group, name, btn, renderer, pick) {
  const k = btn.col, x = colX(k + 1), z = BOARD_Z[1];
  const base = new THREE.Mesh(new THREE.BoxGeometry(6, 3.4, 6), mat("swbase", () => std(0x26282c, { roughness: 0.7 })));
  base.position.set(x, 1.9, z);
  const plate = new THREE.Mesh(new THREE.BoxGeometry(6.2, 0.3, 6.2), metal());
  plate.position.set(x, 3.7, z);
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(1.9, 1.95, 2, 28),
    std(CAP_COLOR[name], { roughness: 0.38 }));
  cap.position.set(x, 4.8, z);
  for (const p of [base, plate, cap]) { p.castShadow = true; p.userData = { kind: "button", name }; pick.push(p); }
  group.add(base, plate, cap);
  for (const c of [k, k + 2]) for (const r of ["e", "f"]) {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.55, 2.4, 0.3), metal());
    leg.position.copy(holePos([1, r, c], 0.7));
    group.add(leg);
  }
  const label = canvasTex(8.2, 5, 40, g => {
    g.fillStyle = "#fbf8f1";
    g.beginPath(); g.roundRect(0, 0, 8.2, 5, 0.7); g.fill();
    g.strokeStyle = "#d9d1c1"; g.lineWidth = 0.12; g.stroke();
    g.textAlign = "center"; g.textBaseline = "middle";
    g.fillStyle = "#1b1f24"; g.font = `700 1.65px ${FONT}`;
    g.fillText(name, 4.1, 1.75);
    g.fillStyle = "#6f6a60"; g.font = `600 1.25px ${FONT}`;
    g.fillText(btn.label, 4.1, 3.6);
  }, renderer);
  const lab = new THREE.Mesh(new THREE.PlaneGeometry(8.2, 5), new THREE.MeshBasicMaterial({ map: label, transparent: true }));
  lab.rotation.x = -Math.PI / 2;
  lab.position.set(x, 0.03, rowZ(1, "h") + 0.6);
  group.add(lab);
  return cap;
}

function addWire(group, it, i, pick) {
  const a = holePos(it.a), b = holePos(it.b);
  const len = a.distanceTo(b);
  const h = Math.min(16, 1.8 + len * 0.11) + ((i * 37) % 7) * 0.12;
  const curve = new THREE.CubicBezierCurve3(a.clone().setY(0.3), a.clone().setY(h), b.clone().setY(h), b.clone().setY(0.3));
  const color = new THREE.Color(it.color);
  const m = std(color, { roughness: 0.42 });
  const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, Math.max(14, Math.round(len / 2)), 0.42, 7, false), m);
  tube.castShadow = true;
  tube.userData = { kind: "wire", info: it, base: color.clone() };
  group.add(tube);
  pick.push(tube);
  for (const p of [a, b]) {
    const tip = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.45, 0.9, 10), metal());
    tip.position.copy(p).setY(0.45);
    group.add(tip);
  }
  return tube;
}

function addSupply(group, data, pick) {
  const x = -BOARD_W / 2 - 26, z = BOARD_Z[2] + 8;
  const box = new THREE.Mesh(new RoundedBoxGeometry(26, 10, 18, 2, 1.6), std(0x2a2d31, { roughness: 0.5 }));
  box.position.set(x, 5 - 8, z);
  box.castShadow = true;
  box.userData = { kind: "supply" };
  pick.push(box);
  const toggle = new THREE.Mesh(new THREE.BoxGeometry(5, 1.6, 7), std(COLORS.orange, { roughness: 0.4 }));
  toggle.position.set(x - 5, 2.8, z);
  toggle.castShadow = true;
  toggle.userData = { kind: "supply" };
  pick.push(toggle);
  group.add(box, toggle);
  const ends = [[data.supply.plus, 0xd6402f, x + 9, z - 4], [data.supply.minus, 0x222222, x + 9, z + 4]];
  for (const [h, color, sx, sz] of ends) {
    const p = holePos(h);
    const s = new THREE.Vector3(sx, 4.2, sz);
    const curve = new THREE.CubicBezierCurve3(s, s.clone().add(new THREE.Vector3(10, 6, 0)), p.clone().setY(9), p.clone().setY(0.3));
    const w = new THREE.Mesh(new THREE.TubeGeometry(curve, 40, 0.7, 8, false), std(color, { roughness: 0.45 }));
    w.castShadow = true;
    group.add(w);
    const post = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.6, 2.4, 16), std(color, { roughness: 0.3 }));
    post.position.set(sx, 3.2, sz);
    group.add(post);
  }
  return toggle;
}

// ---------------------------------------------------------------- build ---
export function buildScene(data, renderer) {
  const root = new THREE.Group();
  addBoard(root, 1, renderer);
  addBoard(root, 2, renderer);
  addDeskLabel(root, 1, "1", "buttons and memory", renderer);
  addDeskLabel(root, 2, "2", "adders and LEDs", renderer);
  const pick = [], steps = [], wires = [], leds = {}, caps = {};
  let supplyToggle = null;
  let wi = 0;
  data.steps.forEach((st, si) => {
    const g = new THREE.Group();
    for (const it of st.items) {
      if (it.k === "wire") wires.push(addWire(g, it, wi++, pick));
      else if (it.k === "res") addResistor(g, it, renderer, pick);
      else if (it.k === "cap") addCap(g, it, pick);
      else if (it.k === "chip") addChip(g, it.ref, data.chips[it.ref], data.chipdef[data.chips[it.ref].type], renderer, pick);
      else if (it.k === "button") caps[it.name] = addButton(g, it.name, data.buttons[it.name], renderer, pick);
      else if (it.k === "supply") supplyToggle = addSupply(g, data, pick);
      else if (it.k === "led") {
        const name = it.label.split(" LED")[0];
        leds[name] = addLed(g, it, name, renderer, pick);
      }
    }
    g.userData.step = si;
    steps.push(g);
    root.add(g);
  });
  return { root, pick, steps, wires, leds, caps, supplyToggle };
}
