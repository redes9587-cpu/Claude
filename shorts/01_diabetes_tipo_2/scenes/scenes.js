/* diabetes_tipo_2: one function per shot in shots.json, S(t, T, sh). t = seconds into the shot, T = its length,
   sh.beats.<name> = seconds into the shot where that beat's word is spoken. Facts from sources.md. */
const F = Flat, C = F.PAL, B = (sh, k) => sh.beats[k];
// the 7:8 X cut: per-shot framing where the default (zoom 0.74, lift 40) isn't right
window.FIT78 = {};

const SKY = ["#1683f5", "#45b8ff", "#a8ecff"], NIGHT = ["#0d0a3a", "#1d1677", "#3a2bb0"], MAGENTA = ["#4a1aa8", "#9b2fc9", "#e0338f"];

// ---------------------------------------------------------------- the title card: the hero object + the title, from 0.0 s
function S_title(t, T, sh) {
  const c = F.drift(t, T, [540, 980, 1.0], [540, 960, 1.07]);       // every shot moves: a slow push-in
  return F.frame(c, () => [
    F.sun(900, 600, 70, { t }), F.hills(1560),
    F.cloud(540, 860 + F.bob(t, 10, 0.5), 1.25, { t, face: true, mood: "happy" }),   // replace with this Short's hero object
  ], () => F.title([{ text: "Tu sangre guarda", size: 86 * F.U }], F.W / 2, F.H * 0.085, t, { t0: B(sh, "title") })
       + F.title([{ text: "1 cucharadita de azúcar", size: 124 * F.U, fill: C.yellow }], F.W / 2, F.H * 0.085 + 96 * F.U, t, { t0: B(sh, "t2") }), SKY);
}

// ---------------------------------------------------------------- a magnifier into the small scale, a label on its word
function S_inset(t, T, sh) {
  const c = F.drift(t, T, [540, 940, 1.0], [540, 920, 1.05]);
  return F.frame(c, () => [
    F.bokeh(8, [-300, 0, 1700, 1900], t, 6),
    F.cloud(230, 1290, 0.5, { t, glow: false }),
    F.inset(540, 800, 340, () => [F.drop(0, 40, 90, { face: true, mood: "smile" })], { p: F.pop(t, B(sh, "inset"), 0.5), from: [300, 1220], bg: "#1d1677" }),
    F.tag("Una etiqueta", 540, 1250, { p: F.pop(t, B(sh, "label")), size: 64 }),
  ], null, NIGHT);
}

// ---------------------------------------------------------------- a comparison: a balance tipping on its word, a big number
function S_compare(t, T, sh) {
  const tip = F.prog(t, B(sh, "tip"), 0.7);
  const c = F.shake(F.drift(t, T, [540, 1000, 0.95], [540, 980, 1.0]), t, B(sh, "tip") + 0.45, 12);
  return F.frame(c, () => [
    F.balance(540, 1400, 22 * F.ease.back(tip, 2.0), (x, y) => F.drop(x, y - 45, 34), (x, y) => F.circle(x, y - 120, 110, C.lilac)),
    F.tag("1000×", 540, 360, { p: F.pop(t, B(sh, "num")), size: 110, rot: -6 }),
  ], null, MAGENTA);
}
