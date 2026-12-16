/* Así se forma · Ep. 2: Piedras en los riñones. One function per shot in shots.json: S(t, T, sh). t = seconds into the shot,
   T = its length, sh.beats.<name> = seconds into the shot where that beat's word is spoken. Facts from sources.md. */
const F = Flat, C = F.PAL, B = (sh, k) => sh.beats[k];
// the 7:8 X cut: per-shot framing where the default (zoom 0.74, lift 40) isn't right
window.FIT78 = { S_title: { zoom: 0.68, lift: -40 }, S_end: { zoom: 0.68, lift: -40 } };
const el = F.el;

// ---------------------------------------------------------------- backgrounds (top -> bottom)
const SKY = ["#1683f5", "#45b8ff", "#a8ecff"];
const BLOOD = ["#3d0828", "#8e1446", "#d93a63"];
const VIOLET = ["#2b1491", "#6a2ed8", "#b43fd6"];
const PLUM = ["#2a0f5e", "#5b1f9e", "#c43d8e"];
const WARM = ["#ff7a1e", "#ffae2e", "#ffd94a"];
const TEAL = ["#0a3f8f", "#0f7fbf", "#16c2c8"];
const ROOM = ["#ff9d5c", "#ffc47e", "#ffe6b5"];
const DUSK = ["#16205e", "#2f3f9e", "#5a6fc9"];
const PEE = ["#6b4a0f", "#b8860b", "#f0c94d"];
const GUT = ["#4a0c2c", "#99285a", "#f07aa2"];
const ALERT = ["#7a1414", "#d1402f", "#ff9b5a"];
const LEAF = ["#0f4d2e", "#1f8a4c", "#8fe39a"];
const LILAC = ["#5a3fd0", "#8a6ff0", "#c5b6ff"];

// ---------------------------------------------------------------- the cast and shared pieces
const ME = { skin: C.skin2, hair: C.hair, hairStyle: "short", shirt: C.teal, pants: C.indigo, shoes: C.ink };
const KID = "#ec6f86", STONE = "#d8b46a", CA = "#f7f5ff", OXA = "#a77bff", WATER = "#4fc3ff", PEE1 = "#ffe680", PEE2 = "#d99a1c";

/** The kidney hero: a pink bean with a face, centre at (x, y); s = 1 is about 330 wide, 400 tall. */
function kidney(x, y, s, o = {}) {
  const col = o.color || KID;
  const d = F.P.smooth([[0, -200], [110, -175], [150, -90], [95, 0], [150, 90], [110, 175], [0, 200], [-125, 150], [-165, 0], [-125, -150]]);
  let k = F.glow(0, 0, 320, "#ffc2cf", 0.22) + F.blob(d, col, { k: 26, h: 9, dark: "#c4455c", lite: "#ffc0cc" });
  k += el("path", { d: "M-122 -95Q-145 0 -122 95", stroke: "#ffc0cc", "stroke-width": 16, fill: "none", "stroke-linecap": "round", opacity: 0.55 });
  k += F.face(-30, -10, 1.15, { mood: o.mood || "happy", look: o.look, blink: o.blink, base: col, lid: col });
  return F.at(x, y, s, o.rot || 0, k);
}

/** A kidney stone: a lumpy yellow-brown pebble of radius r. o: {seed, face, mood, color} */
function pebble(x, y, r, rot = 0, o = {}) {
  const col = o.color || STONE, R = F.rng(o.seed || 7), n = 9, pts = [];
  for (let i = 0; i < n; i++) { const a = i / n * 6.283, rr = r * (0.82 + 0.3 * R()); pts.push([Math.cos(a) * rr, Math.sin(a) * rr * 0.86]); }
  let s = F.blob(F.P.smooth(pts, true, 0.8), col, { k: r * 0.25, h: r * 0.08, dark: "#a8823e", lite: "#f6e2a8" });
  const R2 = F.rng((o.seed || 7) + 3);
  for (let i = 0; i < 5; i++) s += el("circle", { cx: (R2() - 0.5) * r * 1.1, cy: (R2() - 0.5) * r * 0.9, r: r * 0.08, fill: "#a8823e", opacity: 0.45 });
  if (o.face) s += F.face(0, 0, r / 120, { mood: o.mood || "smug", look: o.look, base: col, lid: col });
  return F.at(x, y, 1, rot, s);
}

/** A calcium bit (a white ball) and an oxalate bit (a purple 4-point star). p = pop scale. */
const caBall = (x, y, r, p = 1, o = {}) => p <= 0 ? "" : F.at(x, y, p, 0, F.circle(0, 0, r, CA, { dark: "#c9c4ea", lite: "#ffffff" })
  + (o.face ? F.face(0, 0, r / 90, { mood: o.mood || "happy", base: CA, lid: CA }) : ""));
function oxa(x, y, r, rot = 0, p = 1) {
  if (p <= 0) return "";
  const pts = []; for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, rr = i % 2 ? r * 0.48 : r; pts.push([Math.cos(a) * rr, Math.sin(a) * rr]); }
  return F.at(x, y, p, rot, F.blob(F.P.poly(pts), OXA, { k: r * 0.3, h: r * 0.1, dark: "#7a4fe0" }));
}

/** A drinking glass, base centre at (x, y), s = 1 is 190 wide and 250 tall; fill 0..1. o: {liq, face, mood, blink} */
function glass(x, y, s, fill = 1, o = {}) {
  const W0 = 95, W1 = 75, H = 250, liq = o.liq || WATER, f = F.clamp(fill), top = -H * f, wt = F.lerp(W1, W0, f);
  let g = F.shadow(0, 4, 100, 0.18);
  if (f > 0.01) g += el("path", { d: `M${-W1 + 8} -6L${(-wt + 8).toFixed(1)} ${top.toFixed(1)}L${(wt - 8).toFixed(1)} ${top.toFixed(1)}L${W1 - 8} -6Z`, fill: liq, opacity: 0.92 })
    + el("ellipse", { cx: 0, cy: top, rx: wt - 8, ry: 10, fill: F.shade(liq, 0.3) });
  g += el("path", { d: `M${-W0} ${-H}L${-W1} 0L${W1} 0L${W0} ${-H}`, fill: "#ffffff", "fill-opacity": 0.16, stroke: "#ffffff", "stroke-width": 9, "stroke-linejoin": "round", "stroke-linecap": "round" });
  g += el("rect", { x: -W0 + 20, y: -H + 22, width: 14, height: H - 70, rx: 7, fill: "#fff", opacity: 0.45 });
  if (o.face) g += F.face(0, -H * 0.4, 0.9, { mood: o.mood || "happy", blink: o.blink, base: liq, lid: liq });
  return F.at(x, y, s, o.rot || 0, g);
}

/** A plain 2-litre water bottle (no brand), base centre at (x, y). */
function bottle(x, y, s, label = "2 L") {
  const b = "#8fdcff";
  return F.at(x, y, s, 0, F.shadow(0, 4, 72, 0.18)
    + F.blob(F.P.rrect(-62, -300, 124, 300, 42), b, { k: 14, h: 5, dark: "#3fa9e0", lite: "#d4f4ff" })
    + F.blob(F.P.rrect(-30, -362, 60, 76, 18), b, { k: 8, h: 3, dark: "#3fa9e0" })
    + F.blob(F.P.rrect(-36, -394, 72, 40, 12), "#2f7fd8", { k: 6, h: 3 })
    + el("rect", { x: -62, y: -190, width: 124, height: 70, fill: "#ffffff" }) + F.text(label, 0, -146, { size: 44, fill: C.ink }));
}

/** A salt shaker, base centre at (x, y). */
function salt(x, y, s) {
  const holes = [[-30, -262], [0, -268], [30, -262], [-15, -244], [15, -244]].map(([a, b]) => el("circle", { cx: a, cy: b, r: 7, fill: "#4a5278" })).join("");
  return F.at(x, y, s, 0, F.shadow(0, 4, 80, 0.18) + F.blob(F.P.rrect(-70, -230, 140, 230, 40), "#f4f6ff", { k: 16, h: 5, dark: "#cfd3ea" })
    + F.blob(F.P.rrect(-74, -290, 148, 76, 34), "#9aa3c7", { k: 10, h: 4 }) + holes + F.text("SAL", 0, -100, { size: 44, fill: "#4a5278" }));
}

/** A wedge of cheese, base centre at (x, y). */
function cheese(x, y, s, o = {}) {
  const holes = [[-60, -30, 14], [20, -48, 18], [85, -30, 10], [55, -78, 8]].map(([a, b, r]) => el("circle", { cx: a, cy: b, r, fill: "#e0a91a" })).join("");
  return F.at(x, y, s, 0, F.shadow(0, 4, 130, 0.18) + F.blob(F.P.poly([[-130, 0], [130, 0], [130, -110], [-130, -40]]), "#ffd23f", { k: 12, h: 5, dark: "#e0a91a" })
    + F.blob(F.P.poly([[-130, -40], [130, -110], [146, -120], [-108, -58]]), "#ffe680", { k: 6, h: 2 }) + holes
    + (o.face ? F.face(-30, -44, 0.62, { mood: o.mood || "happy", base: "#ffd23f", lid: "#ffd23f" }) : ""));
}

/** A steak, centre at (x, y). */
function meat(x, y, s) {
  return F.at(x, y, s, 0, F.shadow(0, 60, 130, 0.18) + F.blob(F.P.smooth([[-140, -10], [-90, -80], [30, -90], [140, -50], [150, 20], [60, 70], [-80, 60]]), "#c8474a", { k: 16, h: 6, dark: "#9a2e36" })
    + el("path", { d: "M-100 -40Q0 -70 110 -30", stroke: "#ffe3dc", "stroke-width": 16, fill: "none", "stroke-linecap": "round" }));
}

/** The bladder: a pink balloon with a face, centre at (x, y). */
function bladder(x, y, s, o = {}) {
  const c = "#f59ab0";
  return F.at(x, y, s, 0, F.blob(F.P.smooth([[-120, -60], [-40, -110], [40, -110], [120, -60], [130, 40], [60, 110], [-60, 110], [-130, 40]]), c, { k: 18, h: 6, dark: "#d9718c", lite: "#ffd0dc" })
    + F.face(0, 6, 0.8, { mood: o.mood || "smile", base: c, lid: c }));
}

/** A sprig of chanca piedra (Phyllanthus): a stem with branches of tiny paired leaves and little round seeds under them. Base at (x, y). */
function plant(x, y, s, t = 0, grow = 1) {
  if (grow <= 0) return "";
  const g = Math.min(1, grow), sway = 3 * Math.sin(t * 1.3);
  let p = el("path", { d: "M0 0Q-20 -200 10 -420", stroke: "#3f9b4a", "stroke-width": 14, fill: "none", "stroke-linecap": "round" });
  [[-8, -110, -1], [-6, -200, 1], [0, -290, -1], [6, -370, 1]].forEach(([bx, by, side], i) => {
    const L = 180 - i * 22, ex = bx + side * L, ey = by - 24;
    p += el("path", { d: `M${bx} ${by}Q${bx + side * L * 0.5} ${by - 46} ${ex} ${ey}`, stroke: "#3f9b4a", "stroke-width": 7, fill: "none", "stroke-linecap": "round" });
    for (let j = 1; j <= 6; j++) {
      const u = j / 7, lx = F.lerp(bx, ex, u), ly = by - 46 * 2 * u * (1 - u) - 24 * u * u;
      for (const sd of [-1, 1]) p += el("ellipse", { cx: lx.toFixed(1), cy: (ly + sd * 17).toFixed(1), rx: 17, ry: 9, fill: j % 2 ? "#5cc46a" : "#4bb35a", transform: `rotate(${side * 18} ${lx.toFixed(1)} ${(ly + sd * 17).toFixed(1)})` });
      if (j % 2 === 0) p += el("circle", { cx: lx.toFixed(1), cy: (ly + 30).toFixed(1), r: 6, fill: "#c3ea78" });
    }
  });
  p += el("path", { d: "M10 -420q-30 -30 -10 -60q30 20 10 60z", fill: "#5cc46a" });
  return F.at(x, y, s * F.ease.back(g, 1.6), sway, p);
}

/** Your doctor: a person in a white coat with a stethoscope. */
const doctor = (x, y, s, o = {}) => F.person(x, y, s, Object.assign({ skin: C.skin3, hair: C.hair, hairStyle: "bob", shirt: "#ffffff", pants: "#5d6aa8", mood: "smile", arms: [[25, 30], [25, 30]],
  hold: (hx, hy) => F.el("path", { d: `M-40 -330Q-60 -250 ${hx - 10} ${hy - 30}`, stroke: "#5d6aa8", "stroke-width": 10, fill: "none" }) }, o));

/** A small generic person icon (cheap), feet at (x, y). */
function mini(x, y, s, col, o = {}) {
  const sk = o.skin || "#e8a87c";
  return F.at(x, y, s, 0, el("rect", { x: -38, y: -92, width: 76, height: 92, rx: 34, fill: col })
    + el("rect", { x: 6, y: -92, width: 32, height: 92, rx: 16, fill: F.shade(col, -0.18), opacity: 0.6 })
    + el("circle", { cx: 0, cy: -128, r: 30, fill: sk }) + el("circle", { cx: -9, cy: -138, r: 9, fill: "#fff", opacity: 0.35 }));
}

/** A green check in a circle. */
const check = (x, y, r, p) => p <= 0 ? "" : F.at(x, y, F.ease.back(Math.min(1, p), 2.2), 0,
  F.circle(0, 0, r, C.green, { dark: C.forest }) + el("path", { d: `M${-r * 0.45} ${r * 0.02}L${-r * 0.1} ${r * 0.36}L${r * 0.5} ${-r * 0.34}`, stroke: "#fff", "stroke-width": r * 0.22, "stroke-linecap": "round", "stroke-linejoin": "round", fill: "none" }));

/** A red X. */
const cross = (x, y, r, p) => p <= 0 ? "" : F.at(x, y, F.ease.back(Math.min(1, p), 2.2), 0,
  el("path", { d: `M${-r} ${-r}L${r} ${r}M${r} ${-r}L${-r} ${r}`, stroke: "#ff3b4f", "stroke-width": r * 0.34, "stroke-linecap": "round" }));

/** A burst of pain: red zigzags around (x, y). */
function zaps(x, y, s, p, t) {
  if (p <= 0) return "";
  let z = "";
  for (let i = 0; i < 5; i++) {
    const a = -1.2 + i * 0.6, w = 1 + 0.12 * Math.sin(t * 18 + i);
    z += F.at(Math.cos(a) * 70, Math.sin(a) * 70, w, a * 57.3, el("path", { d: "M0 0L26 -14L18 8L46 -4", stroke: "#ff3b4f", "stroke-width": 11, fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" }));
  }
  return F.at(x, y, s * F.ease.back(Math.min(1, p), 2), 0, z);
}

/** A calendar page showing a label. */
function calendar(x, y, s, label) {
  return F.at(x, y, s, 0, F.shadow(0, 210, 190, 0.2) + F.blob(F.P.rrect(-190, -200, 380, 400, 32), "#ffffff", { k: 18, h: 5, dark: "#d9d6ee" })
    + el("path", { d: F.P.rrect(-190, -200, 380, 110, 32) + F.P.rrect(-190, -140, 380, 50, 0), fill: C.coral })
    + el("circle", { cx: -100, cy: -200, r: 16, fill: C.ink }) + el("circle", { cx: 100, cy: -200, r: 16, fill: C.ink })
    + F.text(label, 0, 60, { size: 88, fill: C.ink }));
}

/** Two bars (a before/after): heights in units of the first bar, values written on top. */
function bars(t, k, a, b) {
  const h0 = 600, h1 = F.lerp(h0, h0 * b.v / a.v, k);
  return [
    el("rect", { x: 100, y: 1280, width: 880, height: 8, rx: 4, fill: "#fff", opacity: 0.6 }),
    F.blob(F.P.rrect(200, 1280 - h0, 260, h0, 24), a.col, { k: 20, h: 6 }),
    F.blob(F.P.rrect(620, 1280 - h1, 260, h1, 24), b.col, { k: 20, h: 6 }),
    F.text(a.num, 330, 1280 - h0 + 66, { size: 44 }), F.text(b.num, 750, 1280 - h1 + 66, { size: 44, opacity: F.clamp(k * 2) }),
    F.text(a.lab, 330, 1340, { size: 44 }), F.text(b.lab, 750, 1340, { size: 44 }),
  ];
}

// ---------------------------------------------------------------- 0. portada: tus riñones pueden fabricar piedras
function S_title(t, T, sh) {
  const c = F.drift(t, T, [540, 980, 1.0], [540, 990, 1.08]);
  const s0 = B(sh, "stones"), lk = t > B(sh, "look");
  return F.frame(c, () => {
    const out = [F.bokeh(9, [-300, 200, 1700, 1600], t, 6, "#ffffff", 0.06), F.spot(540, 1000, 440, "#ffffff", 0.08)];
    const kid = kidney(540, 980 + F.bob(t, 10, 0.5), 1.45, { mood: lk ? "o" : (t > s0 ? "shock" : "happy"), look: lk ? [0.6, 0.8] : [0, 0], blink: (t % 2.6) < 0.12 ? 1 : 0 });
    [[-1, 230, 1330, 52, 3], [1, 860, 1300, 64, 5], [1, 700, 1380, 40, 9]].forEach(([sd, x1, y1, r, seed], i) => {
      const k = F.prog(t, s0 + i * 0.12, 0.6); if (k <= 0) return;
      const x = F.lerp(540 + 120 * sd, x1, k), y = F.lerp(1180, y1, k) - 260 * Math.sin(Math.PI * k);
      out.push(pebble(x, y, r * F.ease.back(Math.min(1, k * 2), 2), k * 300 * sd, { seed, face: i === 1, mood: "smug" }));
    });
    out.splice(2, 0, kid);
    return out;
  }, () => F.title([{ text: "Tus riñones", size: 84 * F.U }], F.W / 2, F.H * 0.085, t, { t0: B(sh, "title") })
       + F.title([{ text: "pueden fabricar piedras", size: 96 * F.U, fill: C.yellow }], F.W / 2, F.H * 0.085 + 92 * F.U, t, { t0: B(sh, "t2") }), PLUM);
}

// ---------------------------------------------------------------- 1. filtran tu sangre y hacen la orina
function S_filter(t, T, sh) {
  const c = F.drift(t, T, [540, 920, 1.0], [540, 930, 1.06]);
  const u0 = B(sh, "urine");
  return F.frame(c, () => {
    const out = [F.bokeh(6, [-300, 300, 1700, 1500], t, 8, "#ffb3c6", 0.08)];
    out.push(el("path", { d: "M-120 520Q160 560 330 800", stroke: "#ff8aa5", "stroke-width": 110, fill: "none", "stroke-linecap": "round" }),
      el("path", { d: "M-120 520Q160 560 330 800", stroke: "#b81e46", "stroke-width": 80, fill: "none", "stroke-linecap": "round" }));
    for (let i = 0; i < 6; i++) {                                   // blood cells flowing into the kidney
      const k = (t * 0.45 + i / 6) % 1, x = (1 - k) * (1 - k) * -120 + 2 * k * (1 - k) * 160 + k * k * 330, y = (1 - k) * (1 - k) * 520 + 2 * k * (1 - k) * 560 + k * k * 800;
      out.push(el("ellipse", { cx: x.toFixed(1), cy: y.toFixed(1), rx: 30, ry: 22, fill: "#ff4f63", transform: `rotate(${(30 + k * 30).toFixed(0)} ${x.toFixed(1)} ${y.toFixed(1)})` }),
        el("ellipse", { cx: x.toFixed(1), cy: y.toFixed(1), rx: 15, ry: 10, fill: "#c7203f" }));
    }
    out.push(el("path", { d: "M560 1120Q560 1200 600 1260", stroke: "#f59ab0", "stroke-width": 44, fill: "none", "stroke-linecap": "round" }));
    out.push(kidney(560, 880 + F.bob(t, 6, 0.6), 1.25, { mood: t > u0 ? "happy" : "smile", blink: (t % 2.4) < 0.1 ? 1 : 0 }));
    if (t > u0) for (let i = 0; i < 6; i++) {                       // drops of urine dripping out
      const k = ((t - u0) * 1.3 - i * 0.28); if (k < 0) continue;
      const kk = k % 1.68; if (kk > 1) continue;
      out.push(F.drop(610, 1270 + kk * 150, 22 * (1 - 0.3 * kk), { color: "#ffd84a" }));
    }
    out.push(F.pill("SANGRE", 230, 430, { p: F.pop(t, B(sh, "blood")), bg: "#d8284a", size: 46 }));
    out.push(F.pill("ORINA", 820, 1300, { p: F.pop(t, u0 + 0.1), bg: "#d99a1c", size: 46 }));
    return out;
  }, null, BLOOD);
}

// ---------------------------------------------------------------- 2. si tomas poca agua, la orina se concentra
function S_dry(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [560, 950, 1.05]);
  const gl = 1 - 0.85 * F.prog(t, B(sh, "glass"), 0.9), dk = F.prog(t, B(sh, "dark"), 0.7), vp = F.pop(t, B(sh, "vial"), 0.4);
  return F.frame(F.shake(c, t, B(sh, "dark") + 0.2, 8), () => {
    const out = [F.sun(860, 380, 80, { t, face: true, mood: "smug" }), F.glow(860, 380, 380, "#fff6b0", 0.35)];
    out.push(el("rect", { x: -300, y: 1400, width: 1700, height: 900, fill: "#c98a52" }));
    out.push(F.person(340, 1400, 0.9, Object.assign({}, ME, { mood: gl < 0.4 ? "worried" : "smile", arms: [[18, 8], [30, 120]], hold: (hx, hy) => glass(hx, hy + 60, 0.42, gl) })));
    for (const [dx, dy] of [[-70, -440], [70, -460]]) out.push(F.drop(340 + dx, 1400 + dy + 26 * ((t * 1.2 + dx) % 1), 12, { color: "#9fe6ff" }));
    if (vp > 0) {
      out.push(glass(800, 1320, 1.05 * vp, 0.75, { liq: F.mix(PEE1, PEE2, dk) }));
      const R = F.rng(4), n = Math.floor(4 + 18 * dk);
      for (let i = 0; i < n; i++) out.push(el("circle", { cx: 800 - 60 + R() * 120, cy: 1320 - 30 - R() * 150 + F.bob(t, 4, 0.7, i), r: 7, fill: i % 2 ? CA : OXA, opacity: 0.9 * vp }));
    }
    out.push(F.pill("ORINA", 800, 1010, { p: F.pop(t, B(sh, "vial") + 0.1), bg: "#d99a1c", size: 44 }));
    out.push(F.tag("Concentrada", 640, 640, { p: F.pop(t, B(sh, "dark") + 0.15), size: 64, rot: -4 }));
    return out;
  }, null, WARM);
}

// ---------------------------------------------------------------- 3. el calcio y el oxalato se juntan en cristales
function S_minerals(t, T, sh) {
  const c = F.drift(t, T, [540, 900, 1.0], [540, 900, 1.04]);
  const cp = F.pop(t, B(sh, "ca"), 0.4), op = F.pop(t, B(sh, "ox"), 0.4), j = F.ease.inout ? F.ease.inout(F.prog(t, B(sh, "join"), 0.9)) : F.prog(t, B(sh, "join"), 0.9);
  return F.frame(c, () => {
    const R = F.rng(12), inner = [];
    for (let i = 0; i < 16; i++) {
      const isCa = i % 2 === 0, a0 = R() * 6.28, d0 = 110 + 180 * R(), ph = R() * 6.28;
      const fx = Math.cos(a0) * d0 + 18 * Math.sin(t * 0.9 + ph), fy = Math.sin(a0) * d0 + 14 * Math.cos(t * 0.8 + ph);
      const ca = i / 16 * 6.28, cd = i < 8 ? 46 : 92, cx = Math.cos(ca * (i < 8 ? 1 : 1)) * cd, cy = Math.sin(ca) * cd;
      const x = F.lerp(fx, cx, j), y = F.lerp(fy, cy, j);
      inner.push(isCa ? caBall(x, y, 30, Math.max(0.55, cp)) : oxa(x, y, 38, t * 40 + i * 30, Math.max(0.55, op)));
    }
    if (j > 0.9) inner.unshift(F.glow(0, 0, 220, "#ffffff", 0.5 * (j - 0.9) * 10));
    return [F.bokeh(6, [-300, 300, 1700, 1500], t, 3, "#fff3c0", 0.08),
      F.inset(540, 840, 380, inner, { p: F.pop(t, 0.05, 0.5), ring: "#ffffff", bg: "#f3cf55" }),
      F.pill("CALCIO", 300, 400, { p: cp, bg: "#7d86b8", size: 50 }),
      F.pill("OXALATO", 780, 400, { p: op, bg: "#7a4fe0", size: 50 }),
      F.tag("Cristales", 540, 1290, { p: F.pop(t, B(sh, "join") + 0.6), size: 64, rot: -3 })];
  }, null, PEE);
}

// ---------------------------------------------------------------- 4. cristal sobre cristal van creciendo
function S_grow(t, T, sh) {
  const c = F.drift(t, T, [540, 900, 1.12], [540, 900, 0.96]);
  const c1 = B(sh, "c1"), g0 = B(sh, "grow");
  const r = 50 + 70 * F.prog(t, c1, 0.6) + 110 * F.prog(t, g0, 1.4);
  return F.frame(c, () => {
    const out = [F.bokeh(7, [-300, 300, 1700, 1500], t, 5, "#fff3c0", 0.08), F.glow(540, 900, r * 2, "#fff6c8", 0.4)];
    for (let i = 0; i < 10; i++) {                                   // little crystals flying in and sticking
      const k = ((t * 0.8 + i / 10) % 1), a = i * 2.4, d = F.lerp(560, r, F.ease.in(k));
      out.push(i % 2 ? caBall(540 + Math.cos(a) * d, 900 + Math.sin(a) * d, 20, 1 - k * 0.6) : oxa(540 + Math.cos(a) * d, 900 + Math.sin(a) * d, 26, t * 90 + i * 40, 1 - k * 0.6));
    }
    out.push(pebble(540, 900, r * 1.12, t * 8, { seed: 11, color: "#c9a45c" }), pebble(540, 900, r, t * 8, { seed: 5, face: r > 150, mood: "smug" }));
    return out;
  }, null, PEE);
}

// ---------------------------------------------------------------- 5. de grano de arena a chícharo
function S_size(t, T, sh) {
  const c = F.drift(t, T, [540, 940, 1.0], [540, 940, 1.04]);
  const sp = F.pop(t, B(sh, "sand"), 0.45), pp = F.pop(t, B(sh, "pea"), 0.45);
  return F.frame(c, () => [
    F.bokeh(6, [-300, 300, 1700, 1500], t, 2, "#ffffff", 0.1),
    el("rect", { x: -300, y: 1230, width: 1700, height: 900, fill: "#e8cf9a" }), el("rect", { x: -300, y: 1230, width: 1700, height: 16, fill: "#f6e3bb" }),
    pebble(270, 1218, 9, 0, { seed: 2 }),
    F.inset(270, 740, 200, [pebble(0, 0, 90, t * 10, { seed: 2, face: true, mood: "smile" })], { p: sp, ring: "#ffffff", bg: "#fdf0cf", from: [270, 1210] }),
    F.pill("GRANO DE ARENA", 270, 470, { p: sp, bg: "#b9853f", size: 40 }),
    pp > 0 ? F.at(590, 1100, pp, 0, F.circle(0, 0, 115, "#7ccf4a", { dark: "#4f9e2c", lite: "#c8f59a" }) + F.face(0, 4, 1.0, { mood: "happy", base: "#7ccf4a", lid: "#7ccf4a" })) : "",
    pp > 0 ? pebble(840, 1104, 118 * pp, -t * 6, { seed: 6, face: true, mood: "smug" }) : "",
    F.pill("CHÍCHARO", 590, 910, { p: F.pop(t, B(sh, "pea") + 0.1), bg: "#4f9e2c", size: 46 }),
  ], null, ["#3a6ea5", "#7fb3e0", "#d8ecff"]);
}

// ---------------------------------------------------------------- 6. cuando una baja por el tubo hacia la vejiga, puede doler muchísimo
function S_ureter(t, T, sh) {
  const c = F.shake(F.drift(t, T, [540, 900, 1.02], [540, 980, 1.0]), t, B(sh, "pain"), 22);
  const g0 = B(sh, "go"), k = F.ease.inout ? F.ease.inout(F.prog(t, g0, 2.6)) : F.prog(t, g0, 2.6), pain = t > B(sh, "pain");
  const P0 = [540, 700], P1 = [380, 880], P2 = [700, 1020], P3 = [540, 1170];
  const bz = (u, i) => (1 - u) ** 3 * P0[i] + 3 * (1 - u) ** 2 * u * P1[i] + 3 * (1 - u) * u * u * P2[i] + u ** 3 * P3[i];
  const sx = bz(k, 0), sy = bz(k, 1);
  const tube = `M${P0[0]} ${P0[1]}C${P1[0]} ${P1[1]} ${P2[0]} ${P2[1]} ${P3[0]} ${P3[1]}`;
  return F.frame(c, () => [
    F.bokeh(6, [-300, 300, 1700, 1500], t, 9, "#b9a8ff", 0.07),
    el("path", { d: tube, stroke: "#d9718c", "stroke-width": 50, fill: "none", "stroke-linecap": "round" }),
    el("path", { d: tube, stroke: "#f59ab0", "stroke-width": 32, fill: "none", "stroke-linecap": "round" }),
    kidney(540, 560 + F.bob(t, 5, 0.6), 0.75, { mood: pain ? "shock" : (t > g0 ? "worried" : "smile") }),
    bladder(540, 1270, 0.95, { mood: pain ? "shock" : "smile" }),
    t > g0 - 0.3 ? F.circle(sx, sy, 44, "#d9718c", { k: 8, h: 3 }) : "",
    t > g0 - 0.3 ? pebble(sx, sy, 34, t * 200, { seed: 6 }) : "",
    zaps(sx, sy, 1.3, F.prog(t, B(sh, "pain"), 0.25), t),
    F.pill("TUBO", 800, 880, { p: F.pop(t, B(sh, "tube")), bg: "#d9718c", size: 44 }),
    F.pill("VEJIGA", 830, 1270, { p: F.pop(t, B(sh, "bladder")), bg: "#d9718c", size: 44 }),
  ], null, DUSK);
}

// ---------------------------------------------------------------- 7. dolor fuerte en el costado o sangre en la orina: ve al médico
function S_pain(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [560, 950, 1.04]);
  const sd = t > B(sh, "side"), dp = F.prog(t, B(sh, "doc"), 0.6);
  return F.frame(F.shake(c, t, B(sh, "pain") + 0.1, 10), () => [
    F.bokeh(6, [-300, 300, 1700, 900], t, 3, "#ffffff", 0.1),
    F.person(360, 1400, 0.95, Object.assign({}, ME, { mood: sd ? "grit" : "worried", lean: sd ? 6 : 0, arms: [[15, 10], [30, 100]] })),
    zaps(450, 1200, 1.0, F.prog(t, B(sh, "side"), 0.25), t),
    F.pop(t, B(sh, "blood")) > 0 ? F.at(700, 560 + F.bob(t, 6, 0.8), F.pop(t, B(sh, "blood")), 0, F.drop(0, 0, 52, { color: "#e8384f" })) : "",
    glass(880, 660, 0.6 * F.pop(t, B(sh, "urine")), 0.7, { liq: "#f08a7a" }),
    dp > 0 ? doctor(F.lerp(1250, 820, F.ease.out(dp)), 1400, 0.85, { mood: "happy", look: [-1, 0] }) : "",
    F.tag("Dolor fuerte", 540, 380, { p: F.pop(t, B(sh, "pain")), size: 70, rot: -3 }),
  ], null, ROOM);
}

// ---------------------------------------------------------------- 8. la buena noticia: lo más importante es gratis: el agua
function S_good(t, T, sh) {
  const c = F.drift(t, T, [540, 980, 1.0], [540, 980, 1.06]);
  const sp = F.prog(t, B(sh, "news"), 0.6), fl = 0.15 + 0.75 * F.prog(t, B(sh, "water"), 0.9), bump = 1 + 0.12 * Math.exp(-Math.max(0, t - B(sh, "imp")) * 5) * (t > B(sh, "imp") ? 1 : 0);
  return F.frame(F.shake(c, t, B(sh, "free") + 0.2, 8), () => [
    F.rays(540, 1000, 120, 1300, 14, "#fff8c8", t * 12, 0.35 * Math.max(0.3, sp)),
    F.glow(540, 1000, 520, "#fffbe0", 0.5),
    glass(540, 1330 + F.bob(t, 8, 0.7), 1.6 * bump, fl, { face: true, mood: fl > 0.6 ? "happy" : "smile", blink: (t % 2.2) < 0.1 ? 1 : 0 }),
    t > B(sh, "water") ? F.drop(540, 640 + ((t - B(sh, "water")) * 900) % 300, 26, { color: WATER }) : "",
    F.pill("LO MÁS IMPORTANTE", 540, 420, { p: F.pop(t, B(sh, "imp")), bg: "#2f7fd8", size: 48 }),
    F.tag("¡Gratis!", 760, 600, { p: F.pop(t, B(sh, "free")), size: 84, rot: 6 }),
  ], null, WARM);
}

// ---------------------------------------------------------------- 9. un estudio de 5 años: 2 litros de agua al día
function S_study(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 940, 1.05]);
  const yp = F.pop(t, B(sh, "years"), 0.45), g0 = B(sh, "group"), bp = F.pop(t, B(sh, "bottles"), 0.45);
  return F.frame(c, () => {
    const out = [F.bokeh(6, [-300, 300, 1700, 1500], t, 3, "#ffffff", 0.1)];
    if (yp > 0) out.push(F.at(300, 660, yp * 0.85, -4, calendar(0, 0, 1, "5 AÑOS")));
    if (bp > 0) out.push(bottle(720, 940 + F.bob(t, 6, 0.7), 0.9 * bp), bottle(890, 950 + F.bob(t, 6, 0.7, 1), 0.9 * bp));
    for (let i = 0; i < 6; i++) {
      const p = F.pop(t, g0 + i * 0.07, 0.35);
      if (p > 0) out.push(mini(140 + i * 160, 1330, 0.75 * p, [C.coral, C.teal, C.amber, C.sky, C.pink, C.lime][i], { skin: [C.skin, C.skin2, C.skin3][i % 3] }));
    }
    out.push(F.pill("UN ESTUDIO", 540, 360, { p: F.pop(t, B(sh, "board")), bg: "#3b2a9e", size: 48 }));
    out.push(F.tag("Al día", 805, 1040, { p: F.pop(t, B(sh, "day")), size: 56, rot: -4 }));
    return out;
  }, null, LILAC);
}

// ---------------------------------------------------------------- 10. tuvieron menos de la mitad de recaídas
function S_result(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 940, 1.05]);
  const k = F.ease.back(F.prog(t, B(sh, "fall"), 0.8), 1.4);
  return F.frame(F.shake(c, t, B(sh, "tag") + 0.2, 10), () => [
    F.bokeh(6, [-300, 300, 1700, 1500], t, 2),
    ...bars(t, k, { v: 27, col: C.coral, num: "27 de 100", lab: "Sin cambios" }, { v: 12, col: WATER, num: "12 de 99", lab: "Con 2 L de agua" }),
    F.pill("RECAÍDAS EN 5 AÑOS", 540, 360, { p: F.pop(t, B(sh, "rec")), bg: "#3b2a9e", size: 44 }),
    F.tag("Menos de la mitad", 620, 540, { p: F.pop(t, B(sh, "tag")), size: 60, rot: -4 }),
  ], null, VIOLET);
}

// ---------------------------------------------------------------- 11. pero ojo, un dato al revés: no dejes el calcio
function S_twist(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 960, 1.05]);
  const fl = F.prog(t, B(sh, "flip"), 0.7), mp = F.pop(t, B(sh, "milk"), 0.45);
  return F.frame(F.shake(c, t, B(sh, "ojo") + 0.1, 10), () => [
    F.bokeh(6, [-300, 300, 1700, 1500], t, 4, "#ffffff", 0.08),
    F.tag("¡Ojo!", 540, 420, { p: F.pop(t, B(sh, "ojo")), size: 120, rot: -5 }),
    F.arrow([[260, 760], [540, 600], [820, 760]], { p: fl, color: "#ffffff", w: 24 }),
    F.arrow([[820, 860], [540, 1010], [260, 860]], { p: F.prog(t, B(sh, "flip") + 0.3, 0.6), color: "#ffffff", w: 24 }),
    mp > 0 ? glass(400, 1350 + F.bob(t, 6, 0.8), 1.25 * mp, 0.85, { liq: "#fbf8ff", face: true, mood: "happy" }) : "",
    mp > 0 ? cheese(720, 1330 + F.bob(t, 6, 0.8, 1), 1.2 * mp, { face: true }) : "",
    F.tag("No dejes el calcio", 540, 1080, { p: F.pop(t, B(sh, "tag")), size: 58, rot: 3, bg: "#ffffff" }),
  ], null, ALERT);
}

// ---------------------------------------------------------------- 12. el calcio de la comida atrapa al oxalato en tu intestino
function S_gut(t, T, sh) {
  const c = F.drift(t, T, [540, 920, 1.0], [540, 930, 1.05]);
  const f0 = B(sh, "food"), gr = F.ease.out(F.prog(t, B(sh, "grab"), 0.8));
  return F.frame(c, () => {
    const out = [];
    let top = "M-300 300", bot = "M-300 1500";
    for (let x = -300; x <= 1400; x += 90) { top += `Q${x + 45} ${420 + 20 * Math.sin(t * 2 + x)} ${x + 90} 300`; bot += `Q${x + 45} ${1380 + 20 * Math.sin(t * 2 + x * 1.3)} ${x + 90} 1500`; }
    out.push(el("path", { d: top + "V-300H-300Z", fill: "#c23d6e" }), el("path", { d: bot + "V2300H-300Z", fill: "#c23d6e" }));
    const pairs = [[240, 700], [560, 620], [850, 760], [360, 1060], [700, 1020]];
    pairs.forEach(([x, y], i) => {
      const bx = x + 20 * Math.sin(t * 1.1 + i), by = y + 16 * Math.cos(t * 0.9 + i);
      const op = F.prog(t, f0 + i * 0.1, 0.5);
      const ox0 = bx + 150, oy0 = by - 260 + 260 * F.ease.out(op);
      const ox = F.lerp(ox0, bx + 52, gr), oy = F.lerp(oy0, by - 6, gr);
      out.push(caBall(bx, by, 46, 1, { face: true, mood: gr > 0.5 ? "happy" : "smile" }));
      if (op > 0) out.push(oxa(ox, oy, 40, t * 50 * (1 - gr) + i * 20, Math.min(1, op * 1.5)));
    });
    out.push(F.pill("CALCIO", 240, 560, { p: F.pop(t, 0.1), bg: "#7d86b8", size: 44 }));
    out.push(F.pill("OXALATO", 850, 560, { p: F.pop(t, f0 + 0.1), bg: "#7a4fe0", size: 44 }));
    out.push(F.tag("Intestino", 540, 1250, { p: F.pop(t, B(sh, "gut")), size: 62, rot: -3 }));
    return out;
  }, null, GUT);
}

// ---------------------------------------------------------------- 13. antes de llegar al riñón
function S_safe(t, T, sh) {
  const c = F.drift(t, T, [540, 940, 1.0], [540, 930, 1.04]);
  const e0 = B(sh, "exit"), kp = F.pop(t, B(sh, "kid"), 0.45);
  return F.frame(c, () => {
    const out = [F.bokeh(6, [-300, 300, 1700, 1500], t, 7, "#ffffff", 0.08)];
    out.push(kidney(760, 640 + F.bob(t, 8, 0.6), 0.9, { mood: kp > 0.5 ? "happy" : "smile", look: [-0.6, 0.6] }));
    out.push(F.arrow([[120, 1000], [480, 1120], [900, 1260]], { p: F.prog(t, e0, 0.6), color: "#ffffff", w: 22 }));
    for (let i = 0; i < 4; i++) {
      const x0 = 160 + i * 110, y0 = 960 + F.bob(t, 6, 0.8, i), k = F.ease.in(Math.min(1, Math.max(0, (t - e0) * 0.7 - i * 0.1)));
      const xx = F.lerp(x0, 1250, k), yy = F.lerp(y0, 1300, k);
      out.push(caBall(xx, yy, 34, 1, { face: true, mood: "happy" }), oxa(xx + 40, yy - 4, 30, i * 30, 1));
    }
    out.push(check(900, 470, 56, kp));
    out.push(F.pill("RIÑÓN", 760, 900, { p: F.pop(t, B(sh, "kid") - 0.1), bg: "#d9718c", size: 44 }));
    return out;
  }, null, TEAL);
}

// ---------------------------------------------------------------- 14. otro estudio: calcio normal, menos sal, menos carne
function S_diet(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 950, 1.04]);
  const mp = F.pop(t, B(sh, "milk"), 0.45), sp = F.pop(t, B(sh, "salt"), 0.45), ep = F.pop(t, B(sh, "meat"), 0.45);
  const ms = 1 - 0.35 * F.prog(t, B(sh, "meat") + 0.3, 0.5), ss = 1 - 0.3 * F.prog(t, B(sh, "salt") + 0.3, 0.5);
  return F.frame(c, () => [
    F.bokeh(6, [-300, 300, 1700, 900], t, 5, "#ffffff", 0.1),
    F.blob(F.P.rrect(-200, 1180, 1480, 60, 20), "#b06a3a", { k: 14, h: 5 }), el("rect", { x: -200, y: 1230, width: 1480, height: 900, fill: "#8a4f2a" }),
    mp > 0 ? glass(180, 1180, 0.95 * mp, 0.85, { liq: "#fbf8ff", face: true }) : "", mp > 0 ? cheese(330, 1180, 0.7 * mp) : "",
    sp > 0 ? salt(560, 1180, 0.95 * sp * ss) : "",
    ep > 0 ? meat(850, 1130, 1.0 * ep * ms) : "",
    F.pill("CALCIO NORMAL", 290, 860, { p: F.pop(t, B(sh, "milk") + 0.1), bg: C.green, size: 40 }),
    F.pill("MENOS SAL", 560, 720, { p: F.pop(t, B(sh, "salt") + 0.1), bg: "#4a5278", size: 40 }),
    F.pill("MENOS CARNE", 850, 940, { p: F.pop(t, B(sh, "meat") + 0.1), bg: "#9a2e36", size: 40 }),
    F.pill("OTRO ESTUDIO", 540, 380, { p: F.pop(t, B(sh, "board")), bg: "#3b2a9e", size: 48 }),
  ], null, ["#1d6b4f", "#2fa36f", "#a6f0c6"]);
}

// ---------------------------------------------------------------- 15. casi la mitad de recaídas que quitar el calcio
function S_result2(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 940, 1.05]);
  const k = F.ease.back(F.prog(t, B(sh, "fall"), 0.8), 1.4);
  return F.frame(F.shake(c, t, B(sh, "tag") + 0.2, 10), () => [
    F.bokeh(6, [-300, 300, 1700, 1500], t, 2),
    ...bars(t, k, { v: 38, col: C.coral, num: "38 %", lab: "Quitar el calcio" }, { v: 20, col: C.green, num: "20 %", lab: "Calcio normal" }),
    glass(330, 600, 0.6, 0.85, { liq: "#fbf8ff" }), cross(330, 530, 70, F.pop(t, B(sh, "x"), 0.4)),
    F.pill("RECAÍDAS EN 5 AÑOS", 540, 350, { p: F.pop(t, B(sh, "rec")), bg: "#3b2a9e", size: 44 }),
    F.tag("Casi la mitad", 750, 850, { p: F.pop(t, B(sh, "tag")), size: 60, rot: -4 }),
  ], null, VIOLET);
}

// ---------------------------------------------------------------- 16. ¿y la chanca piedra? estudios pequeños, parece ayudar, falta prueba
function S_plant(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [560, 950, 1.04]);
  const pg = F.prog(t, B(sh, "plant") - 0.2, 0.8), s0 = B(sh, "small"), pr = F.pop(t, B(sh, "proof"), 0.45);
  return F.frame(c, () => {
    const out = [F.bokeh(7, [-300, 300, 1700, 1500], t, 6, "#ffffff", 0.08), F.glow(360, 1000, 420, "#d8ffd0", 0.25)];
    out.push(el("ellipse", { cx: 360, cy: 1400, rx: 220, ry: 40, fill: "#0b3a22", opacity: 0.4 }));
    out.push(plant(360, 1400, 1.5, t, pg));
    for (let i = 0; i < 3; i++) { const p = F.pop(t, s0 + i * 0.08, 0.35); if (p > 0) out.push(mini(740 + i * 90, 1100, 0.5 * p, [C.coral, C.teal, C.amber][i])); }
    out.push(F.pill("ESTUDIOS PEQUEÑOS", 830, 1170, { p: F.pop(t, s0 + 0.2), bg: "#1f6b3a", size: 34 }));
    out.push(check(930, 850, 44, F.pop(t, B(sh, "help"), 0.4)));
    out.push(F.inset(800, 560, 130, [F.text("?", 0, 34, { size: 140, fill: C.ink })], { p: pr, ring: "#ffffff", bg: "#fff6c8" }));
    out.push(F.pill("CHANCA PIEDRA", 360, 560, { p: F.pop(t, B(sh, "plant") + 0.3), bg: "#2f8a4c", size: 46 }));
    out.push(F.tag("Falta prueba", 760, 360, { p: F.pop(t, B(sh, "proof") + 0.15), size: 64, rot: -4 }));
    return out;
  }, null, LEAF);
}

// ---------------------------------------------------------------- 17. úsala con tu médico, no en lugar de él
function S_together(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 950, 1.04]);
  const dp = F.prog(t, B(sh, "doc"), 0.6), np = F.pop(t, B(sh, "no"), 0.45), ok = F.pop(t, B(sh, "ok"), 0.45);
  return F.frame(c, () => [
    F.sun(880, 380, 56, { t }), F.hills(1240, { seed: 4 }),
    F.person(330, 1400, 0.9, Object.assign({}, ME, { mood: "happy", arms: [[18, 8], [40, 100]], hold: (hx, hy) => plant(hx, hy + 20, 0.32, t, 1) })),
    dp > 0 ? doctor(F.lerp(1250, 760, F.ease.out(dp)), 1400, 0.9, { mood: "happy", look: [-1, 0] }) : "",
    np > 0 ? F.at(545, 640, np, 0, F.arrow([[-110, -30], [110, -30]], { p: 1, color: "#ffffff", w: 18 }) + F.arrow([[110, 50], [-110, 50]], { p: 1, color: "#ffffff", w: 18 })) : "",
    cross(545, 650, 90, F.pop(t, B(sh, "no") + 0.2, 0.4)),
    check(545, 920, 56, ok),
  ], null, SKY);
}

// ---------------------------------------------------------------- 18. se forman gota a gota; se previenen vaso a vaso
function S_end(t, T, sh) {
  const c = F.drift(t, T, [540, 980, 1.06], [540, 960, 1.0]);
  const f0 = B(sh, "form"), d0 = B(sh, "drip");
  const r = (30 + 40 * F.prog(t, f0, 0.5) + 30 * F.prog(t, d0, 1.0)) * (1 - 0.55 * F.prog(t, B(sh, "prev"), 1.6));
  return F.frame(c, () => {
    const out = [F.bokeh(9, [-300, 200, 1700, 1600], t, 6, "#ffffff", 0.06)];
    out.push(kidney(540, 560 + F.bob(t, 8, 0.5), 0.85, { mood: t > B(sh, "glass") ? "happy" : "smile", blink: (t % 2.6) < 0.12 ? 1 : 0 }));
    out.push(pebble(270, 1230, r, t * 6, { seed: 5, face: r > 45, mood: t > B(sh, "prev") + 0.4 ? "worried" : "smug" }));
    if (t > d0) for (let i = 0; i < 3; i++) { const k = ((t - d0) * 1.1 + i / 3) % 1; out.push(F.drop(270, F.lerp(880, 1230 - r, k), 18, { color: PEE1 })); }
    [["prev", 600], ["glass", 780], ["glass2", 960]].forEach(([b, x], i) => {
      const p = F.pop(t, B(sh, b), 0.4);
      if (p > 0) out.push(glass(x, 1330 + F.bob(t, 6, 0.8, i), 0.8 * p, 0.85, { face: i === 2, mood: "happy" }));
    });
    return out;
  }, null, PLUM);
}
