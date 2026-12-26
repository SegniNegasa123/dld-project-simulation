import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import data from "../board.json";
import { BoardSim, pinName } from "./engine.js";
import { buildScene, COLORS, BOARD_Z, PITCH, colX } from "./scene.js";
import { buildCabinet } from "./cabinet.js";

const $ = id => document.getElementById(id);
const sim = new BoardSim(data);

// which flip-flop remembers which button (chip : half)
const FF = { SW4: "U1:0", SW5: "U1:1", SW6: "U2:0", SW1: "U2:1", SW2: "U3:0", SW3: "U3:1" };
const ITEMS = { SW1: ["Water", 3], SW2: ["Juice", 5], SW3: ["Biscuit", 6] };
const KEYS = { w: "SW1", j: "SW2", b: "SW3", 1: "SW4", 2: "SW5", 3: "SW6", c: "SW7", Escape: "SW7" };

// ------------------------------------------------------------------ 3D -----
const canvas = $("view"), stage = $("stage");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.background = new THREE.Color(COLORS.desk);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.45;

scene.add(new THREE.HemisphereLight(0xfff6e8, 0x1d4448, 0.9));
const sun = new THREE.DirectionalLight(0xfff3e2, 2.1);
sun.position.set(-270, 720, 390);
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
Object.assign(sun.shadow.camera, { left: -360, right: 360, top: 420, bottom: -300, near: 200, far: 1700 });
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.25;
scene.add(sun);

const desk = new THREE.Mesh(new THREE.PlaneGeometry(2000, 2000), new THREE.ShadowMaterial({ opacity: 0.32 }));
desk.rotation.x = -Math.PI / 2;
desk.position.y = -8;
desk.receiveShadow = true;
scene.add(desk);

const camera = new THREE.PerspectiveCamera(30, 1, 5, 3000);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.zoomToCursor = true;
controls.minDistance = 40;
controls.maxDistance = 1900;
controls.maxPolarAngle = Math.PI * 0.46;

const world = buildScene(data, renderer);
scene.add(world.root);
const cab = buildCabinet(renderer);
scene.add(cab.root);

const VIEWS = {
  machine: { t: [0, 315, 0], p: [330, 485, 1400] },
  all: { t: [0, 0, 4], p: [0, 212, 192] },
  b1: { t: [0, 0, BOARD_Z[1]], p: [0, 150, BOARD_Z[1] + 92] },
  b2: { t: [0, 0, BOARD_Z[2]], p: [0, 150, BOARD_Z[2] + 92] },
  top: { t: [8, 0, 0], p: [8, 330, 0.01] },
};
let tween = null, dirty = true;
function viewFor(name) {
  const v = VIEWS[name], t = new THREE.Vector3(...v.t), p = new THREE.Vector3(...v.p);
  const aspect = canvas.clientWidth / Math.max(1, canvas.clientHeight);
  const want = name === "machine" ? 0.95 : name === "all" || name === "top" ? 1.5 : 1.75;
  if (aspect < want) p.sub(t).multiplyScalar(want / aspect).add(t);
  return { t, p };
}
function fly(name, dur, delay = 0) {
  const to = viewFor(name);
  tween = { from: null, to, start: performance.now() + delay, dur };
}
// the machine and the way inside: the door swings open, the cabinet fades away and
// the camera flies down to the breadboards (and back again)
let inside = false, anims = [];
const ease = k => k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
function animate(dur, fn, delay = 0) { anims.push({ start: performance.now() + delay, dur, fn }); dirty = true; }
function setInside(v, view = "all") {
  if (v === inside) return;
  inside = v;
  anims = [];
  const btn = $("inside");
  btn.textContent = v ? "Back to the machine" : "Look inside";
  btn.classList.toggle("back", v);
  const a0 = cab.door.rotation.y;
  if (v) {
    animate(800, e => { cab.door.rotation.y = a0 + (-1.9 - a0) * e; });
    animate(700, e => cab.setOpacity(1 - e), 550);
    fly(view, 1500, 250);
  } else {
    animate(700, e => cab.setOpacity(Math.max(0.002, e)), 250);
    animate(800, e => { cab.door.rotation.y = a0 * (1 - e); }, 800);
    fly("machine", 1400);
  }
  document.querySelectorAll(".views button").forEach(b => b.classList.toggle("on", b.dataset.view === (v ? view : "machine")));
}
function go(name, instant = false) {
  document.querySelectorAll(".views button").forEach(b => b.classList.toggle("on", b.dataset.view === name));
  if (instant) { const to = viewFor(name); camera.position.copy(to.p); controls.target.copy(to.t); dirty = true; return; }
  if (name === "machine") { if (inside) setInside(false); else fly("machine", 750); return; }
  if (!inside) { setInside(true, name); return; }
  fly(name, 750);
}

function resize() {
  const w = stage.clientWidth, h = stage.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  dirty = true;
}
new ResizeObserver(resize).observe(stage);
resize();
go("machine", true);
controls.addEventListener("change", () => { dirty = true; });

renderer.setAnimationLoop(now => {
  anims = anims.filter(a => {
    const k = Math.max(0, Math.min(1, (now - a.start) / a.dur));
    if (now >= a.start) a.fn(ease(k));
    return k < 1;
  });
  if (anims.length) dirty = true;
  if (cab.tick(now)) dirty = true;
  if (tween && now < tween.start) dirty = true;
  if (tween && now >= tween.start) {
    tween.from ||= { p: camera.position.clone(), t: controls.target.clone() };
    const k = Math.min(1, (now - tween.start) / tween.dur), e = ease(k);
    camera.position.lerpVectors(tween.from.p, tween.to.p, e);
    controls.target.lerpVectors(tween.from.t, tween.to.t, e);
    if (k === 1) tween = null;
    dirty = true;
  }
  if (controls.update()) dirty = true;
  if (dirty) { renderer.render(scene, camera); dirty = false; }
});

// --------------------------------------------------------------- state ----
let showLevels = false;
const LEVEL = { 1: new THREE.Color(COLORS.high), 0: new THREE.Color(COLORS.low), null: new THREE.Color(COLORS.none) };

function refresh() {
  const r = sim.result;
  for (const [name, led] of Object.entries(world.leds)) {
    const on = r.lit[name];
    led.mat.emissiveIntensity = on ? 0.75 : 0;
    led.mat.color.set(on ? 0x1fbf5f : 0x2c6a3f);
    led.sprite.visible = on;
  }
  for (const [name, cap] of Object.entries(world.caps)) cap.position.y = sim.pressed.has(name) ? 4.15 : 4.8;
  for (const w of world.wires) {
    const lv = r.hole(w.userData.info.a);
    w.material.color.copy(showLevels ? LEVEL[lv] : w.userData.base);
    w.material.emissive.copy(showLevels && lv === 1 ? LEVEL[1] : LEVEL[0]).multiplyScalar(showLevels && lv === 1 ? 0.35 : 0);
  }
  world.supplyToggle.rotation.z = sim.powered ? -0.35 : 0.35;
  panel(r);
  dirty = true;
}

function panel(r) {
  document.querySelectorAll("#leds li").forEach(li => li.classList.toggle("on", !!r.lit[li.dataset.led]));
  const on = k => r.live && r.ff(FF[k]) === 1;
  document.querySelectorAll(".key").forEach(b => {
    b.classList.toggle("down", sim.pressed.has(b.dataset.sw));
    b.classList.toggle("set", !!FF[b.dataset.sw] && on(b.dataset.sw));
  });
  const p = $("power");
  p.classList.toggle("on", sim.powered);
  p.setAttribute("aria-checked", String(sim.powered));
  $("powerText").textContent = !r.live ? (sim.powered ? "Supply not connected yet" : "Off") : "5 V on · memory cleared at switch-on";

  const m = (on("SW4") ? 1 : 0) + (on("SW5") ? 2 : 0) + (on("SW6") ? 4 : 0);
  const chosen = ["SW1", "SW2", "SW3"].filter(on);
  $("credit").textContent = `${m * 5} birr`;
  $("item").textContent = chosen.length === 0 ? "none" : chosen.map(k => `${ITEMS[k][0]} ${ITEMS[k][1] * 5}`).join(" + ");
  let say;
  if (!r.live) say = sim.powered ? "Connect the supply first (step 1)." : "The board is switched off.";
  else if (chosen.length > 1) say = "Two items are set. Press Cancel and choose one.";
  else if (!chosen.length) say = m ? `Credit ${m * 5} birr. Now choose an item.` : "Choose an item and insert coins.";
  else {
    const [name, p] = ITEMS[chosen[0]];
    if (r.lit.VEND) say = m > p ? `Paid. Your change is ${(m - p) * 5} birr.` : `Paid exactly. Take your ${name.toLowerCase()}.`;
    else say = `${name} costs ${p * 5} birr. Insert ${(p - m) * 5} birr more.`;
  }
  $("say").textContent = say;
  let line3;
  if (chosen.length > 1) line3 = "PRESS CANCEL";
  else if (!chosen.length) line3 = m ? "SELECT ITEM" : "INSERT COINS";
  else if (r.lit.VEND) line3 = m > ITEMS[chosen[0]][1] ? `CHANGE ${(m - ITEMS[chosen[0]][1]) * 5} BIRR` : "THANK YOU";
  else line3 = `ADD ${(ITEMS[chosen[0]][1] - m) * 5} BIRR`;
  cab.update(r.lit, r.live, sim.pressed, [`CREDIT ${m * 5} BIRR`, chosen.length === 1 ? `${ITEMS[chosen[0]][0].toUpperCase()} ${ITEMS[chosen[0]][1] * 5}` : "-- ----", line3],
    r.live && r.lit.VEND && chosen.length === 1 ? chosen[0] : null);
  const nb = (on("SW3") ? 1 : 0) + (on("SW2") ? 2 : 0) + (on("SW1") ? 4 : 0) + (chosen.length ? 8 : 0);
  const t8 = m + nb + 1, t9 = m + nb;
  $("math").innerHTML = r.live
    ? `U8 &nbsp;${m} + ${nb} + 1 = ${t8} → carry <b>${t8 >> 4}</b> (VEND)<br>U9 &nbsp;${m} + ${nb} + 0 = ${t9} → carry <b>${t9 >> 4}</b> (CHANGE)<br>credit + (15 − price) + carry-in`
    : "";
}

function press(name, down) {
  if (down === sim.pressed.has(name)) return;
  sim.press(name, down);
  refresh();
}

// --------------------------------------------------------------- input ----
document.querySelectorAll(".key").forEach(b => {
  const sw = b.dataset.sw;
  b.addEventListener("pointerdown", e => { e.preventDefault(); b.setPointerCapture(e.pointerId); press(sw, true); });
  const up = () => press(sw, false);
  b.addEventListener("pointerup", up);
  b.addEventListener("pointercancel", up);
  b.addEventListener("keydown", e => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); press(sw, true); } });
  b.addEventListener("keyup", e => { if (e.key === " " || e.key === "Enter") press(sw, false); });
});
window.addEventListener("keydown", e => {
  if (e.repeat || e.target.closest?.("input, button")) return;
  const sw = KEYS[e.key.length === 1 ? e.key.toLowerCase() : e.key];
  if (sw) press(sw, true);
});
window.addEventListener("keyup", e => {
  const sw = KEYS[e.key.length === 1 ? e.key.toLowerCase() : e.key];
  if (sw) press(sw, false);
});
$("inside").addEventListener("click", () => setInside(!inside));
$("power").addEventListener("click", () => { sim.setPower(!sim.powered); refresh(); });
$("levels").addEventListener("change", e => { showLevels = e.target.checked; $("legend").hidden = !showLevels; refresh(); });
document.querySelectorAll(".views button").forEach(b => b.addEventListener("click", () => go(b.dataset.view)));

function setStep(n) {
  world.steps.forEach((g, i) => { g.visible = i < n; });
  sim.setStep(n);
  $("stepNo").textContent = n ? `Step ${n} of ${data.steps.length}` : "Empty boards";
  $("stepTitle").textContent = n ? data.steps[n - 1].title : "Two empty breadboards";
  $("stepText").textContent = n ? data.steps[n - 1].text : "Slide right to add the parts in the order of the printed guide.";
  refresh();
}
$("step").addEventListener("input", e => setStep(Number(e.target.value)));

// hover and click in the 3D view
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
let held = null, hoverEvt = null;
function hit(e) {
  const rc = canvas.getBoundingClientRect();
  ndc.set(((e.clientX - rc.left) / rc.width) * 2 - 1, -((e.clientY - rc.top) / rc.height) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const hits = ray.intersectObjects([...world.pick, ...cab.pick].filter(o => o.parent && visible(o)), false);
  return hits[0] || null;
}
function visible(o) { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; }
const lvTag = v => v === null || v === undefined ? '<span class="lvl">not connected</span>'
  : `<span class="lvl${v ? " hi" : ""}">${v ? "1 · 5 V" : "0 · 0 V"}</span>`;

function describe(h) {
  const u = h.object.userData, r = sim.result;
  if (u.kind === "chip") {
    const ch = data.chips[u.ref], def = data.chipdef[ch.type], half = def.n / 2;
    const off = Math.max(0, Math.min(half - 1, Math.round((h.point.x - colX(ch.col)) / PITCH)));
    const pin = h.point.z > BOARD_Z[ch.board] ? off + 1 : def.n - off;
    return `<b>${u.ref} · ${ch.mark}</b>${ch.role}<br>Pin ${pin} · ${pinName(def, pin)} ${lvTag(r.pin(u.ref, pin))}`;
  }
  if (u.kind === "wire") return `<b>Wire</b>${u.info.label}<br>${lvTag(r.hole(u.info.a))}`;
  if (u.kind === "res") return `<b>${u.info.value.replace("k", " k")}Ω resistor</b>${u.info.label}`;
  if (u.kind === "cap") return `<b>Capacitor</b>${u.info.label}`;
  if (u.kind === "led") return `<b>${u.name} LED · ${r.lit[u.name] ? "on" : "off"}</b>${u.info.label}`;
  if (u.kind === "button") return `<b>${u.name} · ${data.buttons[u.name].label}</b>Press and hold to push the button`;
  if (u.kind === "supply") return `<b>5 V supply</b>Click to switch ${sim.powered ? "off" : "on"}`;
  if (u.kind === "door") return "<b>Look inside</b>Open the machine and see the two breadboards";
  return "";
}
function hover() {
  const e = hoverEvt;
  hoverEvt = null;
  const tip = $("tip");
  const h = e && hit(e);
  canvas.classList.toggle("press", !!h && ["button", "supply"].includes(h.object.userData.kind));
  if (!h) { tip.hidden = true; return; }
  const html = describe(h);
  if (!html) { tip.hidden = true; return; }
  tip.innerHTML = html;
  tip.hidden = false;
  const rc = stage.getBoundingClientRect();
  const x = e.clientX - rc.left + 16, y = e.clientY - rc.top + 16;
  tip.style.left = `${Math.min(x, rc.width - tip.offsetWidth - 10)}px`;
  tip.style.top = `${Math.min(y, rc.height - tip.offsetHeight - 10)}px`;
}
canvas.addEventListener("pointermove", e => { if (!hoverEvt) requestAnimationFrame(hover); hoverEvt = e; });
canvas.addEventListener("pointerleave", () => { $("tip").hidden = true; });
canvas.addEventListener("pointerdown", e => {
  const h = hit(e);
  if (!h) return;
  const u = h.object.userData;
  if (u.kind === "button") {
    held = u.name;
    controls.enabled = false;
    canvas.setPointerCapture(e.pointerId);
    press(held, true);
  } else if (u.kind === "door") {
    setInside(true);
  } else if (u.kind === "supply") {
    sim.setPower(!sim.powered);
    refresh();
  }
});
const release = () => { if (held) { press(held, false); held = null; controls.enabled = true; } };
canvas.addEventListener("pointerup", release);
canvas.addEventListener("pointercancel", release);

// ---------------------------------------------------------------- start ---
sim.setPower(true);
setStep(data.steps.length);
requestAnimationFrame(() => { $("loading").remove(); });

// small scripting hook, used to take the poster pictures
window.vendlogic = {
  view(p, t) { tween = null; camera.position.set(...p); controls.target.set(...t); controls.update(); dirty = true; },
  inside(v) {
    inside = v; anims = []; tween = null;
    cab.door.rotation.y = v ? -1.9 : 0; cab.setOpacity(v ? 0 : 1);
    $("inside").textContent = v ? "Back to the machine" : "Look inside"; $("inside").classList.toggle("back", v);
    dirty = true;
  },
  press(name, down) { press(name, down); },
  levels(v) { $("levels").checked = v; $("levels").dispatchEvent(new Event("change")); },
  state() { const r = sim.result; return { lit: r.lit, say: $("say").textContent }; },
};
