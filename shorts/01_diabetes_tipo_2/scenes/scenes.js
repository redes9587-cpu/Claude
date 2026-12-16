/* Así se forma · Ep. 1: Diabetes tipo 2. One function per shot in shots.json: S(t, T, sh). t = seconds into the shot,
   T = its length, sh.beats.<name> = seconds into the shot where that beat's word is spoken. Facts from sources.md. */
const F = Flat, C = F.PAL, B = (sh, k) => sh.beats[k];
// the 7:8 X cut: per-shot framing where the default (zoom 0.74, lift 40) isn't right
window.FIT78 = { S_title: { zoom: 0.68, lift: -40 }, S_end: { zoom: 0.68, lift: -40 } };

// ---------------------------------------------------------------- backgrounds (top -> bottom)
const SKY = ["#1683f5", "#45b8ff", "#a8ecff"];
const BLOOD = ["#3d0828", "#8e1446", "#d93a63"];
const CELL = ["#100d4a", "#2e2399", "#6a44d6"];
const VIOLET = ["#2b1491", "#6a2ed8", "#b43fd6"];
const MAGENTA = ["#4a1aa8", "#9b2fc9", "#e0338f"];
const WARM = ["#ff7a1e", "#ffae2e", "#ffd94a"];
const TEAL = ["#0a3f8f", "#0f7fbf", "#16c2c8"];
const ROOM = ["#ff9d5c", "#ffc47e", "#ffe6b5"];
const DUSK = ["#16205e", "#2f3f9e", "#5a6fc9"];

// ---------------------------------------------------------------- the cast and shared pieces
const ME = { skin: C.skin2, hair: C.hair, hairStyle: "short", shirt: C.teal, pants: C.indigo, shoes: C.ink };
const RED = "#e8384f", GOLD = "#ffc934", SUGAR = "#ffffff";
const el = F.el;

/** The blood drop hero: a red drop with a face. */
const bloodDrop = (x, y, r, o = {}) => F.drop(x, y, r, Object.assign({ color: RED, face: true }, o));

/** A teaspoon, bowl centred at (x, y), handle to the right; sugar 0..1 grows a white mound in the bowl. */
function spoon(x, y, s, rot, sugar = 0, t = 0) {
  const steel = "#dfe3f5";
  let in_ = F.blob(F.P.rrect(40, -14, 250, 28, 14), steel, { k: 7, h: 3, dark: "#a9afd0" })
    + F.blob(F.P.ellipse(0, 0, 78, 50), steel, { k: 16, h: 5, dark: "#a9afd0" })
    + el("ellipse", { cx: 0, cy: -6, rx: 60, ry: 32, fill: "#c3c8e6" });
  if (sugar > 0) {
    const k = F.ease.back(Math.min(1, sugar), 2);
    in_ += F.at(0, -8, Math.max(0, k), 0, F.blob(F.P.smooth([[-62, 6], [-40, -30], [0, -48], [40, -30], [62, 6], [0, 14]]), SUGAR, { k: 10, h: 4, dark: "#dcdcf5" }));
    const R = F.rng(9);
    for (let i = 0; i < 7; i++) in_ += el("rect", { x: -40 + R() * 80, y: -40 + R() * 36 * k, width: 7, height: 7, fill: "#fff", opacity: 0.6 + 0.4 * Math.sin(t * 6 + i), transform: `rotate(45 ${-36 + R() * 72} ${-30})` });
  }
  return F.at(x, y, s, rot, in_);
}

/** A sugar cube (cheap: a few rects), centred at (x, y), side a. */
function cube2(x, y, a, rot = 0, op = 1) {
  return el("g", { transform: `translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${rot.toFixed(1)})`, opacity: op },
    el("rect", { x: -a / 2 + 4, y: -a / 2 + 6, width: a, height: a, rx: a * 0.18, fill: "#000", opacity: 0.18 })
    + el("rect", { x: -a / 2, y: -a / 2, width: a, height: a, rx: a * 0.18, fill: "#f4f1ff" })
    + el("rect", { x: -a / 2, y: -a / 2, width: a, height: a * 0.38, rx: a * 0.18, fill: "#ffffff" })
    + el("rect", { x: a * 0.12, y: -a / 2, width: a * 0.38, height: a, rx: a * 0.18, fill: "#d9d4f4", opacity: 0.8 }));
}

/** A red blood cell (a dimpled disc), cheap. */
function redCell(x, y, r, rot = 0, o = {}) {
  let s = el("ellipse", { cx: 0, cy: 0, rx: r, ry: r * 0.78, fill: "#ff4f63" }) + el("ellipse", { cx: 0, cy: 0, rx: r * 0.55, ry: r * 0.4, fill: "#c7203f" })
    + el("ellipse", { cx: -r * 0.42, cy: -r * 0.38, rx: r * 0.22, ry: r * 0.11, fill: "#ffb3bd", opacity: 0.8 });
  if (o.face) s = el("ellipse", { cx: 0, cy: 0, rx: r, ry: r * 0.78, fill: "#ff4f63" }) + el("ellipse", { cx: -r * 0.42, cy: -r * 0.42, rx: r * 0.22, ry: r * 0.11, fill: "#ffb3bd", opacity: 0.8 })
    + F.face(0, -r * 0.05, r / 110, { mood: o.mood || "happy", base: "#ff4f63", lid: "#ff4f63" });
  return F.at(x, y, 1, rot, s);
}

/** A stream of red cells flowing left to right through box [x, y, w, h]. */
function flow(n, box, t, seed = 3, speed = 160, faces = false) {
  const R = F.rng(seed), [x0, y0, w, h] = box; let s = "";
  for (let i = 0; i < n; i++) {
    const r = 46 + 26 * R(), sp = speed * (0.7 + 0.6 * R()), ph = R() * 6.28;
    const x = x0 + ((R() * w + sp * t) % w + w) % w, y = y0 + R() * h + 18 * Math.sin(t * 1.2 + ph);
    s += redCell(x, y, r, 20 * Math.sin(t * 0.8 + ph), { face: faces && i % 3 === 0, mood: faces });
  }
  return s;
}

/** Sugar cubes drifting inside box. */
function sugars(n, box, t, seed = 5, a = 34, glowP = 0) {
  const R = F.rng(seed), [x0, y0, w, h] = box; let s = "";
  for (let i = 0; i < n; i++) {
    const ph = R() * 6.28, x = x0 + R() * w + 22 * Math.sin(t * 0.9 + ph), y = y0 + R() * h + 18 * Math.cos(t * 0.7 + ph), sz = a * (0.8 + 0.4 * R());
    if (glowP > 0) s += F.glow(x, y, sz * 2.2 * glowP, "#fff6b0", 0.55);
    s += cube2(x, y, sz, 40 * Math.sin(t * 0.6 + ph));
  }
  return s;
}

/** The insulin key: a gold key with a face on its bow, bow centred at (x, y), the shaft pointing right. */
function key(x, y, s, rot = 0, o = {}) {
  let k = F.blob(F.P.rrect(40, -18, 230, 36, 14), GOLD, { k: 8, h: 4, dark: "#e0981a" })
    + F.blob(F.P.poly([[200, 10], [236, 10], [236, 62], [200, 62]]), GOLD, { k: 6, h: 3, dark: "#e0981a" })
    + F.blob(F.P.poly([[150, 10], [178, 10], [178, 46], [150, 46]]), GOLD, { k: 6, h: 3, dark: "#e0981a" })
    + F.circle(0, 0, 78, GOLD, { dark: "#e0981a", lite: "#fff3a8" });
  k += F.face(0, 2, 0.72, { mood: o.mood || "happy", look: o.look, blink: o.blink, base: GOLD, lid: GOLD });
  if (o.sweat) for (const [dx, dy] of [[-80, -60], [82, -50]]) k += F.drop(dx, dy + 14 * (o.t % 0.6), 12, { color: "#9fe6ff" });
  return F.at(x, y, s, rot, k);
}

/** A cell: a round body with a nucleus and a door with a lock on its left edge.
    o: {open 0..1, gunk 0..1, mood, color, door (true)} */
function cellBody(x, y, r, o = {}) {
  const col = o.color || "#9c7bff";
  let s = F.glow(0, 0, r * 1.35, "#c9b8ff", 0.25) + F.circle(0, 0, r, col, { dark: F.shade(col, -0.25), lite: F.shade(col, 0.4) })
    + el("circle", { cx: 0, cy: 0, r: r * 0.86, fill: F.shade(col, 0.12), opacity: 0.6 })
    + F.circle(r * 0.28, r * 0.18, r * 0.26, "#6a3fd0", { k: 10, h: 4 });
  if (o.mood) s += F.face(r * 0.22, -r * 0.38, r / 260, { mood: o.mood, base: col, lid: F.shade(col, 0.12) });
  if (o.door !== false) {
    const dx = -r, open = F.clamp(o.open || 0);
    s += el("rect", { x: dx - 50, y: -80, width: 100, height: 160, rx: 18, fill: "#24104f" });
    s += F.at(dx - 50, 0, 1, 0, F.g(F.blob(F.P.rrect(0, -80, 100, 160, 18), "#c46a2c", { k: 12, h: 4 })
      + el("circle", { cx: 50, cy: -6, r: 14, fill: "#3a1a0c" }) + el("rect", { x: 44, y: -6, width: 12, height: 32, fill: "#3a1a0c" }),
      { transform: `scale(${(1 - 0.85 * open).toFixed(3)} 1)` }));
    const gk = F.clamp(o.gunk || 0);
    if (gk > 0) {
      const R = F.rng(21);
      for (let i = 0; i < 9; i++) { const a = R() * 6.28, d = 20 + 50 * R(); s += F.at(dx + Math.cos(a) * d, -6 + Math.sin(a) * d * 1.4, gk * (0.6 + 0.6 * R()), 0, F.blob(F.P.circle(0, 0, 22), "#f2d14a", { k: 6, h: 3, dark: "#c9a52a" })); }
    }
  }
  return F.at(x, y, 1, 0, s);
}

/** The pancreas: a long peach-pink organ with a face. */
function pancreas(x, y, s, o = {}) {
  const col = "#ff9e8a", t = o.t || 0;
  const d = F.P.smooth([[-260, 20], [-230, -60], [-120, -90], [20, -70], [150, -60], [250, -40], [280, 10], [240, 50], [120, 40], [0, 60], [-140, 90], [-240, 80]]);
  let p = F.blob(d, col, { k: 22, h: 8, dark: "#e86f6a", lite: "#ffd2c4" });
  const R = F.rng(4);
  for (let i = 0; i < 10; i++) p += el("circle", { cx: -200 + R() * 400, cy: -40 + R() * 90, r: 8 + 6 * R(), fill: "#ffc0b0", opacity: 0.6 });
  p += F.face(-40, -10, 0.95, { mood: o.mood || "happy", look: o.look, blink: o.blink, base: col, lid: col });
  if (o.sweat) for (const [dx, dy] of [[-170, -90], [90, -100], [200, -70]]) p += F.drop(dx, dy + 30 * ((t * 1.4 + dx) % 1), 14, { color: "#9fe6ff" });
  return F.at(x, y, s, o.rot || 0, p);
}

/** A soda can with no brand: a coral can with a white wave. */
function sodaCan(x, y, s) {
  let c = F.shadow(0, 4, 110, 0.25) + F.blob(F.P.rrect(-95, -330, 190, 330, 34), C.coral, { k: 26, h: 8, dark: "#d6453f" })
    + F.blob(F.P.rrect(-82, -352, 164, 40, 16), "#d8dbef", { k: 8, h: 3 })
    + el("path", { d: "M-95 -190Q-40 -240 10 -190T95 -190V-140Q40 -190 -10 -140T-95 -140Z", fill: "#fff", opacity: 0.92 })
    + el("rect", { x: -60, y: -300, width: 18, height: 230, rx: 9, fill: "#fff", opacity: 0.35 });
  return F.at(x, y, s, 0, c);
}

/** A small generic person icon (cheap), feet at (x, y). */
function mini(x, y, s, col, o = {}) {
  const sk = o.skin || "#e8a87c";
  return F.at(x, y, s, 0, el("rect", { x: -38, y: -92, width: 76, height: 92, rx: 34, fill: col })
    + el("rect", { x: 6, y: -92, width: 32, height: 92, rx: 16, fill: F.shade(col, -0.18), opacity: 0.6 })
    + el("circle", { cx: 0, cy: -128, r: 30, fill: sk }) + el("circle", { cx: -9, cy: -138, r: 9, fill: "#fff", opacity: 0.35 }));
}

/** A plate seen from the side with food on it, centred at (x, y). */
function plate(x, y, s, food = true, foodCol = C.orange) {
  let p = el("ellipse", { cx: 0, cy: 10, rx: 150, ry: 34, fill: "#000", opacity: 0.12 }) + el("ellipse", { cx: 0, cy: 0, rx: 150, ry: 36, fill: "#f6f3ff" })
    + el("ellipse", { cx: 0, cy: -4, rx: 104, ry: 22, fill: "#dcd6f5" });
  if (food) p += F.blob(F.P.smooth([[-90, -6], [-60, -56], [0, -78], [60, -56], [90, -6], [0, 6]]), foodCol, { k: 12, h: 5 })
    + el("circle", { cx: -30, cy: -46, r: 14, fill: C.lime }) + el("circle", { cx: 34, cy: -40, r: 12, fill: C.yellow });
  return F.at(x, y, s, 0, p);
}

/** A green check in a circle. */
const check = (x, y, r, p) => p <= 0 ? "" : F.at(x, y, F.ease.back(Math.min(1, p), 2.2), 0,
  F.circle(0, 0, r, C.green, { dark: C.forest }) + el("path", { d: `M${-r * 0.45} ${r * 0.02}L${-r * 0.1} ${r * 0.36}L${r * 0.5} ${-r * 0.34}`, stroke: "#fff", "stroke-width": r * 0.22, "stroke-linecap": "round", "stroke-linejoin": "round", fill: "none" }));

/** A red octagon sign with ALTO. */
function stopSign(x, y, r, p) {
  if (p <= 0) return "";
  const pts = Array.from({ length: 8 }, (_, i) => { const a = Math.PI / 8 + i * Math.PI / 4; return [Math.cos(a) * r, Math.sin(a) * r]; });
  const in8 = pts.map(([a, b]) => [a * 0.86, b * 0.86]);
  return F.at(x, y, F.ease.back(Math.min(1, p), 2.2), (1 - Math.min(1, p)) * 20,
    el("rect", { x: -16, y: 0, width: 32, height: r * 2.2, fill: "#b9bed8" }) + F.blob(F.P.poly(pts), "#f2f2f2", { k: 10, h: 4 })
    + F.blob(F.P.poly(in8), "#e0283f", { k: 18, h: 6 }) + F.text("ALTO", 0, 6, { size: r * 0.52, fill: "#fff" }));
}

/** A calendar page showing a year number. */
function calendar(x, y, s, label, flipK = 0) {
  const sq = 1 - 0.85 * Math.sin(Math.PI * F.clamp(flipK));
  let c = F.shadow(0, 210, 190, 0.2) + F.blob(F.P.rrect(-190, -200, 380, 400, 32), "#ffffff", { k: 18, h: 5, dark: "#d9d6ee" })
    + el("path", { d: F.P.rrect(-190, -200, 380, 110, 32) + F.P.rrect(-190, -140, 380, 50, 0), fill: C.coral })
    + el("circle", { cx: -100, cy: -200, r: 16, fill: C.ink }) + el("circle", { cx: 100, cy: -200, r: 16, fill: C.ink })
    + F.g(F.text(label, 0, 60, { size: 96, fill: C.ink }), { transform: `scale(1 ${sq.toFixed(3)})` });
  return F.at(x, y, s, 0, c);
}

// ---------------------------------------------------------------- 0. portada: la gota y su cucharadita
function S_title(t, T, sh) {
  const c = F.drift(t, T, [540, 980, 1.0], [540, 960, 1.06]);
  const hold = F.pop(t, B(sh, "hold"), 0.45), sug = F.prog(t, B(sh, "sugar"), 0.4);
  return F.frame(c, () => [
    F.bokeh(9, [-300, 200, 1700, 1600], t, 6, "#ffffff", 0.06),
    F.spot(540, 980, 420, "#ffffff", 0.08), F.glow(540, 980, 560, "#ff9fd0", 0.35),
    bloodDrop(470, 1060 + F.bob(t, 10, 0.5), 230, { mood: sug > 0.5 ? "smug" : "happy", blink: (t % 2.6) < 0.12 ? 1 : 0 }),
    hold > 0 ? spoon(760, 1150 + F.bob(t, 8, 0.5, 1), 1.15 * hold, -28, sug, t) : "",
  ], () => F.title([{ text: "Tu sangre guarda", size: 84 * F.U }], F.W / 2, F.H * 0.085, t, { t0: B(sh, "title") })
       + F.title([{ text: "1 cucharadita de azúcar", size: 104 * F.U, fill: C.yellow }], F.W / 2, F.H * 0.085 + 92 * F.U, t, { t0: B(sh, "t2") }), MAGENTA);
}

// ---------------------------------------------------------------- 1. un refresco trae más de 10
function S_soda(t, T, sh) {
  const c = F.drift(t, T, [540, 940, 1.0], [540, 920, 1.05]);
  const t0 = B(sh, "spoons");
  return F.frame(F.shake(c, t, B(sh, "tag") + 0.3, 10), () => {
    const out = [F.bokeh(7, [-300, 300, 1700, 1500], t, 2), F.glow(300, 1000, 380, "#fff3b0", 0.4),
      sodaCan(300, 1300 + F.bob(t, 6, 0.6), 1.25 * F.pop(t, B(sh, "can"), 0.45))];
    for (let i = 0; i < 10; i++) {
      const p = F.pop(t, t0 + i * 0.09, 0.35);
      if (p > 0) out.push(spoon(700, 520 + i * 84, 0.62 * p, 0, 1, t + i));
    }
    out.push(F.tag("Más de 10", 540, 380, { p: F.pop(t, B(sh, "tag")), size: 92 }));
    return out;
  }, null, WARM);
}

// ---------------------------------------------------------------- 2. ¿a dónde se va todo ese azúcar?
function S_where(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [560, 940, 1.08]);
  const gl = F.prog(t, B(sh, "glow"), 0.5);
  return F.frame(c, () => [
    el("rect", { x: -900, y: 420, width: 2900, height: 30, fill: "#ff8aa5", opacity: 0.35 }), el("rect", { x: -900, y: 1380, width: 2900, height: 30, fill: "#ff8aa5", opacity: 0.35 }),
    F.bokeh(8, [-300, 400, 1700, 1100], t, 8, "#ffb3c6", 0.08),
    flow(11, [-300, 520, 1700, 820], t, 3, 150),
    sugars(14, [80, 560, 920, 760], t, 5, 40, gl),
    F.bubble("?", 560, 640, 540, 830, { p: F.pop(t, B(sh, "q")), size: 90 }),
  ], null, BLOOD);
}

// ---------------------------------------------------------------- 3. la insulina es una llave que abre tus células
function S_key(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 950, 1.05]);
  const kp = F.pop(t, B(sh, "key"), 0.4), go = F.prog(t, B(sh, "open") - 0.55, 0.55), op = F.prog(t, B(sh, "open"), 0.35), en = B(sh, "enter");
  const door = [700 - 300, 950];                                     // the cell's door, on its left edge
  const kx = F.lerp(170, door[0] - 250 * 0.62, go), ky = F.lerp(620, door[1] - 6, go);
  return F.frame(c, () => {
    const out = [F.bokeh(7, [-300, 300, 1700, 1500], t, 4, "#b9a8ff", 0.07), cellBody(700, 950, 300, { open: op, mood: op > 0.5 ? "happy" : "smile" })];
    if (t > en) {                                                    // sugar streams through the door
      for (let i = 0; i < 9; i++) {
        const k = (t - en) * 0.9 - i * 0.12; if (k < 0 || k > 1) continue;
        out.push(cube2(F.lerp(60, 720, k), 1180 - 230 * Math.sin(Math.PI * Math.min(1, k * 0.8)) + 14 * i % 40, 40, k * 200, 1 - Math.max(0, (k - 0.8) / 0.2)));
      }
    }
    out.push(kp > 0 ? key(kx, ky + F.bob(t, 6, 0.8), 0.62 * kp, go * 0, { mood: op > 0.3 ? "happy" : "smile" }) : "");
    out.push(F.pill("INSULINA", 260, 470, { p: F.pop(t, 0.12), bg: "#e0981a", size: 46 }));
    return out;
  }, null, CELL);
}

// ---------------------------------------------------------------- 4. si comes de más cada día
function S_eat(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 990, 1.06]);
  const steps = ["p1", "p2", "p3"].map((k) => F.pop(t, B(sh, k), 0.35));
  return F.frame(c, () => {
    const out = [F.bokeh(6, [-300, 300, 1700, 900], t, 3, "#ffffff", 0.1), F.person(700, 1280, 1.05, Object.assign({}, ME, { mood: steps[2] > 0.5 ? "o" : "happy", look: [-1, 0.3], arms: [[30, 70], [30, 70]] }))];
    out.push(F.blob(F.P.rrect(-200, 1080, 1480, 60, 20), "#b06a3a", { k: 14, h: 5 }), el("rect", { x: -200, y: 1130, width: 1480, height: 900, fill: "#8a4f2a" }));
    let n = 0;
    steps.forEach((p, i) => { for (let j = 0; j < 2 + i; j++) { if (p > 0) out.push(plate(330 + (n % 2 ? 30 : -30) * (i ? 1 : 0), 1060 - n * 42, 0.8 * p, true, [C.orange, C.amber, C.coral][(n + i) % 3])); n++; } });
    return out;
  }, null, ROOM);
}

// ---------------------------------------------------------------- 5. las cerraduras se van atascando
function S_lock(t, T, sh) {
  const c = F.shake(F.drift(t, T, [540, 900, 1.0], [540, 880, 1.08]), t, B(sh, "jam"), 16);
  const gk = F.prog(t, B(sh, "gunk"), 0.9), jam = t > B(sh, "jam");
  const wig = jam ? 8 * Math.sin(t * 40) * Math.exp(-(t - B(sh, "jam")) * 2.5) : 0;
  return F.frame(c, () => {
    const out = [F.bokeh(6, [-300, 300, 1700, 1500], t, 9, "#b9a8ff", 0.07)];
    out.push(F.blob(F.P.rrect(330, 520, 420, 700, 40), "#c46a2c", { k: 30, h: 8 }), el("rect", { x: 370, y: 560, width: 340, height: 620, rx: 26, fill: "#a85820", opacity: 0.55 }));
    out.push(F.circle(540, 830, 70, "#3a1a0c", { k: 10, h: 3 }), el("rect", { x: 515, y: 830, width: 50, height: 120, rx: 10, fill: "#3a1a0c" }));
    out.push(F.face(540, 680, 1.2, { mood: jam ? "worried" : "flat", base: "#c46a2c", lid: "#c46a2c" }));
    const R = F.rng(21);
    for (let i = 0; i < 14; i++) { const a = R() * 6.28, d = 60 + 90 * R(); out.push(F.at(540 + Math.cos(a) * d, 860 + Math.sin(a) * d * 1.2, gk * (0.7 + 0.7 * R()), 0, F.blob(F.P.circle(0, 0, 30), "#f2d14a", { k: 8, h: 3, dark: "#c9a52a" }))); }
    out.push(key(140 + wig, 880, 0.95, wig * 0.6, { mood: jam ? "worried" : "smile", sweat: jam, t }));
    out.push(F.tag("Resistencia a la insulina", 540, 400, { p: F.pop(t, B(sh, "jam") + 0.35), size: 46 }));
    return out;
  }, null, CELL);
}

// ---------------------------------------------------------------- 6. tu páncreas fabrica más llaves
function S_pancreas(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 950, 1.05]);
  const k0 = B(sh, "keys"), fast = B(sh, "fast");
  return F.frame(c, () => {
    const out = [F.bokeh(7, [-300, 300, 1700, 1500], t, 5), F.glow(470, 760, 420, "#bff6ff", 0.25)];
    out.push(pancreas(470, 760 + F.bob(t, 6, 1.2), 1.15, { mood: t > fast ? "grit" : "happy", t, sweat: t > fast + 0.5 }));
    out.push(F.blob(F.P.rrect(-300, 1150, 1700, 60, 30), "#5b6488", { k: 10, h: 4 }));
    let d = ""; for (let x = -300 + ((t * (t > fast ? 520 : 260)) % 80); x < 1400; x += 80) d += `M${x.toFixed(1)} 1160v40`;
    out.push(el("path", { d, stroke: "#8892bb", "stroke-width": 8 }));
    out.push(el("path", { d: "M640 880Q720 980 700 1090", stroke: "#ffbca8", "stroke-width": 46, fill: "none", "stroke-linecap": "round" }));
    for (let i = 0; i < 30; i++) {
      const ti = k0 + (i < 5 ? i * 0.45 : 5 * 0.45 + (i - 5) * 0.18);
      if (t < ti) continue;
      const sp = ti > fast ? 520 : 300, x = 700 + (t - ti) * sp;
      if (x > 1250) continue;
      out.push(key(x, 1100, 0.32, 0, { mood: "happy" }));
    }
    out.push(F.pill("PÁNCREAS", 470, 470, { p: F.pop(t, 0.1), bg: "#e8586a", size: 46 }));
    return out;
  }, null, TEAL);
}

// ---------------------------------------------------------------- 7. durante años, sin que lo notes
function S_years(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 940, 1.04]);
  const f0 = B(sh, "flip"), n = t < f0 ? 1 : Math.min(9, 1 + Math.floor((t - f0) / 0.18)), fk = t < f0 ? 0 : ((t - f0) / 0.18) % 1;
  return F.frame(c, () => [
    F.sun(880, 420, 60, { t }), F.hills(1240),
    calendar(540, 680, 1.0, "AÑO " + n, n < 9 ? fk : 0),
    F.person(540, 1400, 0.85, Object.assign({}, ME, { mood: "happy", blink: (t % 2) < 0.1 ? 1 : 0, arms: [[20, 10], [20, 10]] })),
    F.text("♪", 700 + F.bob(t, 10, 0.8), 960 - (t * 60) % 120, { size: 70, fill: "#fff" }),
    F.bubble("¡Todo bien!", 760, 940, 610, 1030, { p: F.pop(t, B(sh, "you")), size: 42 }),
  ], null, SKY);
}

// ---------------------------------------------------------------- 8. hasta que no alcanza
function S_tired(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.04], [540, 960, 1.0]);
  const d0 = B(sh, "drop"), fall = t < d0 ? 0 : Math.min(1, (t - d0) / 0.45);
  const ky = F.lerp(1000, 1270, F.ease.in(fall)) - (fall >= 1 ? 30 * Math.abs(Math.sin((t - d0 - 0.45) * 9)) * Math.exp(-(t - d0) * 4) : 0);
  return F.frame(c, () => [
    F.bokeh(6, [-300, 300, 1700, 1500], t, 5, "#ffffff", 0.05),
    pancreas(500, 780 + F.bob(t, 4, 0.4), 1.15, { mood: "sleepy", t, sweat: true }),
    F.text("Z", 820, 560 - (t * 40) % 80, { size: 64, fill: "#fff", opacity: 0.8 }), F.text("z", 880, 480 - (t * 40) % 80, { size: 46, fill: "#fff", opacity: 0.7 }),
    F.blob(F.P.rrect(-300, 1310, 1700, 60, 30), "#5b6488", { k: 10, h: 4 }),
    key(640, ky, 0.36, fall * 120, { mood: "o" }),
  ], null, ["#0a2d66", "#0c5a8f", "#138b9a"]);
}

// ---------------------------------------------------------------- 9. el azúcar se queda afuera, en tu sangre
function S_outside(t, T, sh) {
  const c = F.drift(t, T, [540, 900, 1.0], [540, 940, 1.04]);
  const p0 = B(sh, "pile"), outP = F.prog(t, B(sh, "out"), 0.3);
  return F.frame(c, () => {
    const out = [F.bokeh(6, [-300, 300, 1700, 1500], t, 8, "#ffb3c6", 0.08), cellBody(560, 620, 250, { open: 0, gunk: 1, mood: "worried" })];
    out.push(flow(8, [-300, 980, 1700, 380], t, 7, 120));
    const R = F.rng(13), n = t < p0 ? 6 : Math.min(60, 6 + Math.floor((t - p0) * 26));
    for (let i = 0; i < n; i++) { const x = 60 + R() * 960, y = 960 + R() * 400; out.push(cube2(x, y + F.bob(t, 6, 0.6, i), 38, R() * 90)); }
    out.push(F.arrow([[300, 880], [180, 1000]], { p: outP, color: C.yellow, w: 22 }), F.arrow([[820, 880], [940, 1000]], { p: outP, color: C.yellow, w: 22 }));
    return out;
  }, null, BLOOD);
}

// ---------------------------------------------------------------- 10. eso es la diabetes tipo 2
function S_diabetes(t, T, sh) {
  const c = F.shake(F.drift(t, T, [540, 960, 1.06], [540, 960, 1.0]), t, B(sh, "tag") + 0.25, 12);
  return F.frame(c, () => [
    F.glow(540, 900, 600, "#ffd6e2", 0.25),
    flow(9, [-300, 650, 1700, 700], t, 9, 90, "worried"),
    sugars(40, [40, 500, 1000, 900], t, 17, 36),
    F.tag("Diabetes", 540, 560, { p: F.pop(t, B(sh, "tag")), size: 110, rot: -5 }),
    F.tag("tipo 2", 600, 720, { p: F.pop(t, B(sh, "two")), size: 84, rot: 4, bg: "#ffffff" }),
  ], null, ["#2a0420", "#6e0f38", "#b8284f"]);
}

// ---------------------------------------------------------------- 11. 589 millones de adultos
function S_world(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 940, 1.05]);
  const k = F.ease.out(F.prog(t, B(sh, "count"), 1.4));
  const cols = [C.coral, C.teal, C.amber, C.sky, C.pink, C.lime];
  return F.frame(c, () => {
    const out = [F.bokeh(7, [-300, 300, 1700, 1500], t, 2)];
    const R = F.rng(31), total = 77, shown = Math.floor(total * Math.max(0.12, k));
    let i = 0;
    for (let row = 0; row < 7; row++) for (let col = 0; col < 11; col++) {
      if (i++ >= shown) continue;
      const x = 95 + col * 89 + (row % 2) * 30, y = 700 + row * 100;
      out.push(mini(x, y + F.bob(t, 3, 0.7, i), 0.42, cols[Math.floor(R() * cols.length)], { skin: [C.skin, C.skin2, C.skin3][i % 3] }));
    }
    out.push(F.counter(Math.round(589 * k), 540, 470, { p: F.pop(t, B(sh, "count")), size: 96, unit: "millones", border: C.magenta }));
    out.push(F.pill("ADULTOS CON DIABETES", 540, 610, { p: F.pop(t, B(sh, "adults")), bg: C.magenta, size: 40 }));
    return out;
  }, null, VIOLET);
}

// ---------------------------------------------------------------- 12. 4 de cada 10 no lo saben
function S_unaware(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 950, 1.04]);
  const fp = F.prog(t, B(sh, "four"), 0.3), qp = B(sh, "q");
  const lit = [1, 3, 5, 8];
  return F.frame(c, () => {
    const out = [F.bokeh(6, [-300, 300, 1700, 1500], t, 7)];
    for (let i = 0; i < 10; i++) {
      const row = Math.floor(i / 5), col = i % 5, x = 160 + col * 190, y = 980 + row * 330, on = lit.includes(i);
      if (on && fp > 0) out.push(F.glow(x, y - 90, 140, "#fff6a0", 0.6 * fp));
      out.push(mini(x, y + F.bob(t, 4, 0.6, i), 0.95, on ? F.mix(C.violet, C.amber, fp) : C.violet));
      if (on) out.push(F.bubble("?", x + 40, y - 260, x + 10, y - 170, { p: F.pop(t, qp + lit.indexOf(i) * 0.08), size: 52 }));
    }
    out.push(F.tag("No lo saben", 540, 420, { p: F.pop(t, qp + 0.35), size: 86 }));
    return out;
  }, null, DUSK);
}

// ---------------------------------------------------------------- 13. la buena noticia: se puede frenar
function S_good(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 960, 1.06]);
  const sp = F.prog(t, B(sh, "sun"), 0.6);
  return F.frame(F.shake(c, t, B(sh, "stop") + 0.2, 10), () => [
    F.rays(540, 980, 120, 1300, 14, "#fff8c8", t * 12, 0.35 * Math.max(0.3, sp)),
    F.glow(540, 980, 520, "#fffbe0", 0.5),
    key(470, 1150 + F.bob(t, 10, 0.7), 1.05, -8, { mood: "happy", blink: (t % 2.2) < 0.1 ? 1 : 0 }),
    stopSign(540, 560, 190, F.pop(t, B(sh, "stop"), 0.45)),
  ], null, WARM);
}

// ---------------------------------------------------------------- 14. un gran estudio con personas en riesgo
function S_study(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 940, 1.05]);
  const bp = F.pop(t, B(sh, "board"), 0.45), r0 = B(sh, "row");
  return F.frame(c, () => {
    const out = [F.bokeh(6, [-300, 300, 1700, 1500], t, 3, "#ffffff", 0.1)];
    if (bp > 0) out.push(F.at(540, 640, bp, -3, F.blob(F.P.rrect(-230, -260, 460, 520, 30), "#c98a52", { k: 20, h: 6 })
      + F.blob(F.P.rrect(-195, -215, 390, 450, 16), "#ffffff", { k: 12, h: 4, dark: "#e2ddf5" })
      + F.blob(F.P.rrect(-80, -290, 160, 70, 20), "#8f99b8", { k: 8, h: 3 })
      + el("path", { d: "M-150 -120H150M-150 -40H150M-150 40H90M-150 120H130", stroke: "#b9b2dd", "stroke-width": 16, "stroke-linecap": "round" })
      + el("path", { d: "M-150 190L-70 150L10 170L150 90", stroke: C.coral, "stroke-width": 14, fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" })));
    for (let i = 0; i < 6; i++) {
      const p = F.pop(t, r0 + i * 0.07, 0.35);
      if (p > 0) out.push(mini(120 + i * 168, 1290, 0.75 * p, [C.coral, C.teal, C.amber, C.sky, C.pink, C.lime][i], { skin: [C.skin, C.skin2, C.skin3][i % 3] }));
    }
    out.push(F.tag("Personas en riesgo", 540, 1060, { p: F.pop(t, B(sh, "risk")), size: 60 }));
    return out;
  }, null, ["#5a3fd0", "#8a6ff0", "#c5b6ff"]);
}

// ---------------------------------------------------------------- 15. bajar algo de peso y moverse media hora, 5 días por semana
function S_habits(t, T, sh) {
  const c = F.drift(t, T, [380, 960, 1.0], [760, 950, 1.03]);
  const sw = Math.sin(t * 7);
  const days = B(sh, "days");
  return F.frame(c, () => [
    F.hills(1180),
    F.person(c.x, 1400 + Math.abs(sw) * -8, 0.85, Object.assign({}, ME, { mood: "happy", lean: 3, arms: [[18 + 26 * sw, 20], [18 - 26 * sw, 20]] })),
  ], () => [
    F.screen(0.22, 0.17, F.g([F.blob(F.P.rrect(-110, -60, 220, 130, 30), "#ffffff", { k: 12, h: 4, dark: "#ddd8f2" }), F.text("kg", 0, -14, { size: 54, fill: C.ink }),
      F.arrow([[0, 40], [0, 120]], { p: F.prog(t, B(sh, "kg") + 0.15, 0.4), color: C.green, w: 22 })], { transform: `scale(${F.pop(t, B(sh, "kg")).toFixed(3)})` })),
    F.screen(0.52, 0.17, F.g([F.stopwatch(0, 0, 80, 1800 * F.prog(t, B(sh, "clock"), 1.2) / 60 % 60), F.pill("30 min", 0, 140, { bg: C.coral, size: 40 })],
      { transform: `scale(${F.pop(t, B(sh, "clock")).toFixed(3)})` })),
    F.screen(0.8, 0.17, F.g(["L", "M", "M", "J", "V"].map((d, i) => F.g([
      F.blob(F.P.circle(0, i * 64 - 120, 28), "#ffffff", { k: 6, h: 2 }), F.text(d, 0, i * 64 - 118, { size: 30, fill: C.ink }),
      check(46, i * 64 - 120, 20, F.prog(t, days + 0.1 + i * 0.14, 0.25))])), { transform: `scale(${F.pop(t, days - 0.15).toFixed(3)})` })),
  ], SKY);
}

// ---------------------------------------------------------------- 16. bajó el riesgo un 58 %
function S_risk(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 940, 1.05]);
  const k = F.ease.back(F.prog(t, B(sh, "fall"), 0.8), 1.4), h0 = 620, h1 = F.lerp(h0, h0 * 0.42, k);
  return F.frame(F.shake(c, t, B(sh, "tag") + 0.2, 10), () => [
    F.bokeh(6, [-300, 300, 1700, 1500], t, 2),
    el("rect", { x: 100, y: 1280, width: 880, height: 8, rx: 4, fill: "#fff", opacity: 0.6 }),
    F.blob(F.P.rrect(200, 1280 - h0, 260, h0, 24), C.coral, { k: 20, h: 6 }),
    F.blob(F.P.rrect(620, 1280 - h1, 260, h1, 24), C.green, { k: 20, h: 6 }),
    F.text("Sin cambios", 330, 1340, { size: 44 }), F.text("Con hábitos", 750, 1340, { size: 44 }),
    F.arrow([[750, 1280 - h0 + 20], [750, 1280 - h1 - 60]], { p: F.prog(t, B(sh, "fall"), 0.8), color: "#ffffff", w: 18 }),
    F.tag("−58 %", 750, 1280 - h1 - 160, { p: F.pop(t, B(sh, "tag")), size: 100, raw: true }),
  ], null, VIOLET);
}

// ---------------------------------------------------------------- 17. camina 2 a 5 minutos después de comer
function S_walkmeal(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [600, 950, 1.03]);
  const sw = Math.sin(t * 7), w0 = B(sh, "watch");
  return F.frame(c, () => [
    F.sun(900, 420, 56, { t }), F.hills(1180, { seed: 8 }),
    plate(260, 1300, 0.95 * F.pop(t, B(sh, "plate")), false),
    F.arrow([[380, 1240], [500, 1180], [600, 1220]], { p: F.prog(t, B(sh, "plate") + 0.25, 0.5), color: C.yellow, w: 18 }),
    F.person(720 + t * 20, 1400 + Math.abs(sw) * -8, 0.82, Object.assign({}, ME, { mood: "happy", lean: 3, arms: [[18 + 26 * sw, 20], [18 - 26 * sw, 20]] })),
    F.at(300, 640, F.pop(t, w0), 0, F.stopwatch(0, 0, 120, t > w0 ? (t - w0) * 40 : 0)),
    F.pill("2 a 5 min", 300, 850, { p: F.pop(t, w0 + 0.3), bg: C.coral, size: 50 }),
  ], null, SKY);
}

// ---------------------------------------------------------------- 18. tus músculos abren la puerta sin usar la llave
function S_muscle(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 950, 1.05]);
  const fl = F.prog(t, B(sh, "flex"), 0.4), op = F.prog(t, B(sh, "open"), 0.4), o0 = B(sh, "open");
  const bulge = 1 + 0.08 * fl * (1 + 0.3 * Math.sin(t * 5));
  return F.frame(c, () => {
    const out = [F.bokeh(6, [-300, 300, 1700, 1500], t, 11, "#ffc2d4", 0.07)];
    let m = F.blob(F.P.rrect(-400, -220, 800, 440, 200), "#ff6f8e", { k: 30, h: 10, dark: "#d94a72" });
    for (let i = -3; i <= 3; i++) m += el("path", { d: `M${i * 100} -190Q${i * 100 + 30} 0 ${i * 100} 190`, stroke: "#ffb0c2", "stroke-width": 14, fill: "none", opacity: 0.55 });
    m += F.face(-160, -40, 1.2, { mood: op > 0.5 ? "happy" : "grit", base: "#ff6f8e", lid: "#ff6f8e" });
    m += el("rect", { x: 120, y: -230, width: 140, height: 70, rx: 16, fill: "#4a0d2a" });
    m += F.at(120, -230, 1, 0, F.g(F.blob(F.P.rrect(0, 0, 140, 70, 16), "#c46a2c", { k: 8, h: 3 }), { transform: `scale(${(1 - 0.85 * op).toFixed(3)} 1)` }));
    out.push(F.at(540, 1000, 1, 0, F.g(m, { transform: `scale(1 ${bulge.toFixed(3)})` })));
    if (t > o0) for (let i = 0; i < 8; i++) {
      const k = (t - o0) * 0.9 - i * 0.14; if (k < 0 || k > 1) continue;
      out.push(cube2(730 + 30 * Math.sin(i * 2), F.lerp(380, 800, k), 40, k * 180, 1 - Math.max(0, (k - 0.8) / 0.2)));
    }
    const kp = F.pop(t, B(sh, "key"), 0.4);
    if (kp > 0) out.push(key(220, 520, 0.55 * kp, -10, { mood: "shock" }));
    out.push(F.pill("MÚSCULO", 400, 1340, { p: F.pop(t, 0.12), bg: "#d94a72", size: 46 }));
    return out;
  }, null, ["#3a0a35", "#7a1650", "#c93a6e"]);
}

// ---------------------------------------------------------------- 19. casi la mitad entró en remisión, con su médico
function S_remission(t, T, sh) {
  const c = F.drift(t, T, [540, 960, 1.0], [540, 950, 1.04]);
  const h0 = B(sh, "half"), sl = F.prog(t, B(sh, "slim"), 0.5);
  return F.frame(c, () => {
    const out = [F.bokeh(6, [-300, 300, 1700, 1500], t, 4, "#ffffff", 0.1)];
    for (let i = 0; i < 10; i++) {
      const row = Math.floor(i / 5), col = i % 5, x = 120 + col * 150, y = 880 + row * 300, ok = i % 2 === 0;
      const sx = ok ? 1 - 0.18 * sl : 1;
      const ip = F.pop(t, 0.5 + i * 0.13, 0.4);
      if (ip <= 0) continue;
      out.push(F.g(mini(0, 0, 0.8 * ip, ok ? C.green : "#8f86c9"), { transform: `translate(${x} ${(y + F.bob(t, 10, 0.9, i)).toFixed(1)}) scale(${sx.toFixed(3)} 1)` }));
      if (ok) out.push(check(x + 44, y - 150, 30, F.prog(t, h0 + (i / 2) * 0.12, 0.3)));
    }
    const dp = F.pop(t, B(sh, "doc"), 0.45);
    if (dp > 0) out.push(F.person(905, 1400, 0.62 * dp, { skin: C.skin3, hair: C.hair, hairStyle: "bob", shirt: "#ffffff", pants: "#5d6aa8", mood: "smile", arms: [[25, 30], [25, 30]],
      hold: (hx, hy) => F.el("path", { d: `M-40 -330Q-60 -250 ${hx - 10} ${hy - 30}`, stroke: "#5d6aa8", "stroke-width": 10, fill: "none" }) }));
    out.push(F.tag("Remisión", 540, 430, { p: F.pop(t, B(sh, "tag")), size: 100 }));
    return out;
  }, null, SKY);
}

// ---------------------------------------------------------------- 20. cierre: tu sangre solo necesita 1 cucharadita. Lo demás, lo decides tú
function S_end(t, T, sh) {
  const c = F.drift(t, T, [540, 980, 1.06], [540, 960, 1.0]);
  const yp = F.pop(t, B(sh, "you"), 0.45), sg = F.prog(t, B(sh, "spoon"), 0.4);
  return F.frame(c, () => [
    F.bokeh(9, [-300, 200, 1700, 1600], t, 6, "#ffffff", 0.06), F.glow(500, 980, 560, "#ff9fd0", 0.35),
    bloodDrop(400, 1010 + F.bob(t, 10, 0.5), 200, { mood: yp > 0.5 ? "happy" : "smile", look: yp > 0.5 ? [1, 0] : [0, 0], blink: (t % 2.6) < 0.12 ? 1 : 0 }),
    spoon(640, 1110 + F.bob(t, 8, 0.5, 1), 1.0, -28, 0.4 + 0.6 * sg, t),
    yp > 0 ? F.person(915, 1400, 0.68 * yp, Object.assign({}, ME, { mood: "happy", arms: [[120, -40], [15, 10]] })) : "",
  ], null, MAGENTA);
}
