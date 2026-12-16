// Escena del episodio 1. Todos los tiempos están en segundos del audio original (voz.mp3).
const W = 1080, H = 1920;
const canvas = document.getElementById('c');
canvas.width = W; canvas.height = H;
const ctx = canvas.getContext('2d');

const countries = topojson.feature(WORLD, WORLD.objects.countries).features.filter(f => f.properties.name !== 'Maldives');
const norway = countries.filter(f => f.properties.name === 'Norway');
const others = countries.filter(f => f.properties.name !== 'Norway');
const graticule = d3.geoGraticule10();
const proj = d3.geoOrthographic().clipAngle(90).precision(0.3);
const path = d3.geoPath(proj, ctx);

const LYB = [15.65, 78.22];   // Longyearbyen
const TROMSO = [18.96, 69.65]; // continente

const SUBS = [
  [0.16, 1.55, 'Si vivieras aquí,'], [1.6, 3.45, 'no te dejarían nacer…'], [3.5, 4.8, 'ni morir.'],
  [5.0, 6.5, 'Estás en Longyearbyen,'], [6.5, 7.35, 'Noruega.'],
  [7.4, 9.4, 'El pueblo de más de mil habitantes'], [9.45, 11.2, 'más al norte del planeta.'],
  [11.3, 12.18, '¿A ti te deprime'], [12.18, 13.65, 'que oscurezca a las seis?'],
  [13.7, 15.48, 'Aquí, desde finales de octubre'], [15.48, 16.92, 'hasta mediados de febrero,'],
  [16.92, 18.45, 'el sol no sale.'], [18.5, 19.65, 'Ni una vez.'],
  [19.7, 20.84, 'Si sales del pueblo,'], [20.84, 21.8, 'tienes que ir protegido'], [21.8, 23.2, 'contra osos polares.'],
  [23.22, 24.9, 'Mucha gente lleva rifle.'],
  [24.98, 26.0, '¿Tienes gato?'], [26.0, 27.58, 'Aquí no podrías tenerlo:'], [27.58, 28.52, 'están prohibidos'], [28.52, 29.95, 'para proteger a las aves.'],
  [30.0, 31.26, 'Y lo más raro…'], [31.3, 32.6, 'si vas a dar a luz,'], [32.6, 33.8, 'te mandan al continente'], [33.8, 35.25, 'semanas antes.'],
  [35.3, 37.15, 'Y desde 1950'], [37.2, 39.03, 'no se entierra a nadie aquí,'], [39.05, 40.12, 'porque el hielo no deja'], [40.12, 41.9, 'que los cuerpos se descompongan.'],
  [42.0, 43.16, '¿Tú aguantarías?'], [43.16, 44.7, 'Comenta sí o no…'], [44.72, 46.4, 'porque si vivieras aquí…'],
];

// ---------- utilidades ----------
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, k) => a + (b - a) * k;
const easeOut = k => 1 - Math.pow(1 - k, 3);
const easeInOut = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
const prog = (t, a, b) => clamp((t - a) / (b - a));
const win = (t, a, b, f = 0.35) => Math.min(prog(t, a, a + f), 1 - prog(t, b - f, b)); // aparece/desaparece
const pop = k => k <= 0 ? 0 : k >= 1 ? 1 : 1 + 2.2 * Math.pow(k - 1, 3) + 1.2 * Math.pow(k - 1, 2); // rebote

function roundRect(x, y, w, h, r) {
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}
function text(str, x, y, size, opts = {}) {
  ctx.save();
  ctx.font = `${opts.weight || 900} ${size}px "Inter Display", Inter, "Noto Color Emoji", sans-serif`;
  ctx.textAlign = opts.align || 'center'; ctx.textBaseline = 'middle';
  ctx.globalAlpha = opts.alpha ?? 1;
  if (opts.stroke) { ctx.lineJoin = 'round'; ctx.lineWidth = opts.stroke; ctx.strokeStyle = opts.strokeColor || '#000'; ctx.strokeText(str, x, y); }
  ctx.fillStyle = opts.color || '#fff'; ctx.fillText(str, x, y);
  ctx.restore();
}
function chip(str, x, y, size, bg, fg, alpha, scale = 1) {
  if (alpha <= 0) return;
  ctx.save(); ctx.globalAlpha = alpha; ctx.translate(x, y); ctx.scale(scale, scale);
  ctx.font = `900 ${size}px "Inter Display", Inter, "Noto Color Emoji", sans-serif`;
  const w = ctx.measureText(str).width + size * 1.1, h = size * 1.6;
  roundRect(-w / 2, -h / 2, w, h, h * 0.28); ctx.fillStyle = bg; ctx.fill();
  ctx.fillStyle = fg; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(str, 0, size * 0.04);
  ctx.restore();
}
const P = ll => proj(ll);

// ---------- cámara ----------
function camera(t) {
  // devuelve [lon, lat, escala, giro extra]
  const target = [LYB[0], 74.5];
  const zoomIn = 9200, globe = 470, mid = 2300;
  if (t < 4.7) { // giro de entrada que frena
    const k = easeOut(prog(t, 0, 4.4));
    return [lerp(LYB[0] - 540, LYB[0], k), lerp(25, LYB[1] - 3, k), globe, 0];
  }
  if (t < 30.2) { // zoom a Svalbard
    const k = easeInOut(prog(t, 4.7, 7.4));
    return [LYB[0], lerp(LYB[1] - 3, LYB[1] - 0.15, k), globe * Math.pow(zoomIn / globe, k), 0];
  }
  if (t < 35.3) { // alejar hasta ver el continente
    const k = easeInOut(prog(t, 30.2, 31.6));
    return [lerp(LYB[0], target[0], k), lerp(LYB[1] - 0.15, target[1], k), zoomIn * Math.pow(mid / zoomIn, k), 0];
  }
  if (t < 42) { // volver a Svalbard
    const k = easeInOut(prog(t, 35.3, 36.5));
    return [lerp(target[0], LYB[0], k), lerp(target[1], LYB[1] - 0.15, k), mid * Math.pow(zoomIn / mid, k), 0];
  }
  // salida: alejar y acelerar el giro hasta el estado exacto del fotograma 0 (bucle sin salto)
  const TEND = 47.6;
  const k = easeInOut(prog(t, 42, 44.2));
  const u = prog(t, 43, TEND);
  const spin = Math.pow(u, 3) * 540;
  const lat = lerp(LYB[1] - 0.15, 25, easeInOut(prog(t, 42.5, TEND)));
  return [LYB[0] - spin, lat, zoomIn * Math.pow(globe / zoomIn, k), 0];
}

// ---------- capas ----------
function drawMap(t) {
  const [lon, lat, s] = camera(t);
  proj.rotate([-lon, -lat]).scale(s).translate([W / 2, H * 0.47]);
  // fondo
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, '#050b16'); g.addColorStop(1, '#0a1626');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  // estrellas
  ctx.fillStyle = '#ffffff';
  for (let i = 0; i < 90; i++) {
    const x = (i * 397.13) % W, y = (i * 733.71) % H, a = 0.25 + 0.35 * Math.sin(t * 2 + i);
    ctx.globalAlpha = a; ctx.fillRect(x, y, 2, 2);
  }
  ctx.globalAlpha = 1;
  // brillo del globo
  if (s < 2000) {
    const r = s, c = proj.translate();
    const halo = ctx.createRadialGradient(c[0], c[1], r * 0.9, c[0], c[1], r * 1.25);
    halo.addColorStop(0, 'rgba(90,170,255,0.35)'); halo.addColorStop(1, 'rgba(90,170,255,0)');
    ctx.fillStyle = halo; ctx.fillRect(0, 0, W, H);
  }
  // océano
  ctx.beginPath(); path({ type: 'Sphere' });
  const oc = ctx.createRadialGradient(W * 0.4, H * 0.4, 50, W / 2, H * 0.47, Math.max(s, 900));
  oc.addColorStop(0, '#1d4f7a'); oc.addColorStop(1, '#0d2a45');
  ctx.fillStyle = oc; ctx.fill();
  // retícula
  ctx.beginPath(); path(graticule); ctx.strokeStyle = 'rgba(160,210,255,0.10)'; ctx.lineWidth = 1.5; ctx.stroke();
  // países
  ctx.beginPath(); others.forEach(f => path(f)); ctx.fillStyle = '#5f7f93'; ctx.fill();
  ctx.strokeStyle = 'rgba(10,25,40,0.6)'; ctx.lineWidth = 1; ctx.stroke();
  // Noruega resaltada
  const hl = prog(t, 3.2, 4.6) * (1 - prog(t, 45.6, 47.2));
  ctx.beginPath(); norway.forEach(f => path(f));
  ctx.fillStyle = `rgb(${lerp(95, 236, hl)},${lerp(127, 242, hl)},${lerp(147, 246, hl)})`; ctx.fill();
  ctx.strokeStyle = `rgba(255,200,80,${0.9 * hl})`; ctx.lineWidth = 3; ctx.stroke();
}

function drawPin(t, alpha) {
  if (alpha <= 0) return;
  const p = P(LYB); if (!p) return;
  ctx.save(); ctx.globalAlpha = alpha;
  for (let i = 0; i < 2; i++) { // pulso
    const k = ((t * 0.9 + i * 0.5) % 1);
    ctx.beginPath(); ctx.arc(p[0], p[1], 18 + k * 70, 0, 7);
    ctx.strokeStyle = `rgba(255,70,70,${1 - k})`; ctx.lineWidth = 5; ctx.stroke();
  }
  ctx.beginPath(); ctx.arc(p[0], p[1], 18, 0, 7); ctx.fillStyle = '#ff3b3b'; ctx.fill();
  ctx.lineWidth = 6; ctx.strokeStyle = '#fff'; ctx.stroke();
  ctx.restore();
}

function drawNight(t) {
  const a = win(t, 11.4, 19.75, 0.8) * 0.72;
  if (a <= 0) return;
  ctx.fillStyle = `rgba(2,4,14,${a})`; ctx.fillRect(0, 0, W, H);
  // aurora suave
  ctx.save(); ctx.globalAlpha = a * 0.6;
  for (let i = 0; i < 3; i++) {
    const gr = ctx.createLinearGradient(0, 200, 0, 700);
    gr.addColorStop(0, 'rgba(60,255,170,0)'); gr.addColorStop(0.5, 'rgba(60,255,170,0.35)'); gr.addColorStop(1, 'rgba(60,255,170,0)');
    ctx.fillStyle = gr; ctx.beginPath(); ctx.moveTo(0, 400);
    for (let x = 0; x <= W; x += 30) ctx.lineTo(x, 380 + i * 60 + 70 * Math.sin(x / 160 + t * 0.8 + i));
    ctx.lineTo(W, 760); ctx.lineTo(0, 760); ctx.closePath(); ctx.fill();
  }
  ctx.restore();
}

function drawIce(t) {
  const a = win(t, 35.4, 42.1, 0.6);
  if (a <= 0) return;
  ctx.fillStyle = `rgba(170,215,255,${0.28 * a})`; ctx.fillRect(0, 0, W, H);
  // escarcha en los bordes
  const g = ctx.createRadialGradient(W / 2, H / 2, 400, W / 2, H / 2, 1150);
  g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(1, `rgba(235,248,255,${0.75 * a})`);
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
}

function drawBears(t) {
  const a = win(t, 19.7, 25.0, 0.4);
  if (a <= 0) return;
  const p = P(LYB); if (!p) return;
  ctx.save(); ctx.globalAlpha = a;
  ctx.setLineDash([22, 16]); ctx.lineDashOffset = -t * 40;
  ctx.beginPath(); ctx.arc(p[0], p[1], 150, 0, 7); ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 6; ctx.stroke();
  ctx.setLineDash([]);
  text('PUEBLO', p[0], p[1] + 190, 40, { stroke: 10, alpha: a });
  const bears = [[-1.9, 330], [0.4, 360], [2.6, 300], [1.4, 420]];
  bears.forEach(([ang, r], i) => {
    const appear = pop(prog(t, 20.2 + i * 0.35, 20.7 + i * 0.35));
    const aa = ang + Math.sin(t * 0.7 + i) * 0.15;
    const x = p[0] + Math.cos(aa) * r, y = p[1] + Math.sin(aa) * r * 0.8;
    ctx.save(); ctx.translate(x, y); ctx.scale(appear, appear);
    text('🐻‍❄️', 0, 0, 110, {});
    ctx.restore();
  });
  ctx.restore();
}

function drawCat(t) {
  const a = win(t, 25.0, 30.0, 0.3);
  if (a <= 0) return;
  const s = pop(prog(t, 25.0, 25.5));
  ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * 0.47); ctx.scale(s, s);
  ctx.beginPath(); ctx.arc(0, 0, 230, 0, 7); ctx.fillStyle = 'rgba(255,255,255,0.92)'; ctx.fill();
  text('🐈', 0, 10, 250, {});
  const ban = prog(t, 27.6, 28.0);
  if (ban > 0) {
    ctx.globalAlpha = a * ban;
    ctx.beginPath(); ctx.arc(0, 0, 230, 0, 7); ctx.lineWidth = 34; ctx.strokeStyle = '#ff2d2d'; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-163, -163); ctx.lineTo(163, 163); ctx.stroke();
  }
  ctx.restore();
  if (t > 28.5) {
    const b = pop(prog(t, 28.5, 28.9)) * a;
    ctx.save(); ctx.translate(W / 2 + 250, H * 0.47 - 230); ctx.scale(b, b); text('🐦', 0, 0, 120, {}); ctx.restore();
  }
}

function drawArc(t) {
  const a = win(t, 31.2, 35.3, 0.3);
  if (a <= 0) return;
  const p0 = P(LYB), p1 = P(TROMSO); if (!p0 || !p1) return;
  const k = easeInOut(prog(t, 32.6, 33.9));
  const cx = (p0[0] + p1[0]) / 2 + 260, cy = (p0[1] + p1[1]) / 2;
  ctx.save(); ctx.globalAlpha = a;
  ctx.beginPath(); ctx.moveTo(p0[0], p0[1]);
  const N = 40;
  for (let i = 1; i <= N * k; i++) {
    const u = i / N;
    ctx.lineTo((1 - u) * (1 - u) * p0[0] + 2 * (1 - u) * u * cx + u * u * p1[0], (1 - u) * (1 - u) * p0[1] + 2 * (1 - u) * u * cy + u * u * p1[1]);
  }
  ctx.strokeStyle = '#ffcf4a'; ctx.lineWidth = 10; ctx.setLineDash([26, 18]); ctx.stroke(); ctx.setLineDash([]);
  if (k > 0) {
    const u = k;
    const x = (1 - u) * (1 - u) * p0[0] + 2 * (1 - u) * u * cx + u * u * p1[0], y = (1 - u) * (1 - u) * p0[1] + 2 * (1 - u) * u * cy + u * u * p1[1];
    text('✈️', x, y, 90, {});
  }
  const bb = pop(prog(t, 31.4, 31.9));
  ctx.save(); ctx.translate(p0[0] - 120, p0[1] - 30); ctx.scale(bb, bb); text('🤰', 0, 0, 120, {}); ctx.restore();
  if (k >= 1) { ctx.beginPath(); ctx.arc(p1[0], p1[1], 16, 0, 7); ctx.fillStyle = '#ffcf4a'; ctx.fill(); }
  ctx.restore();
}

function drawGraves(t) {
  const a = win(t, 37.2, 42.1, 0.4);
  if (a <= 0) return;
  const xs = [-300, -100, 100, 300];
  xs.forEach((dx, i) => {
    const s = pop(prog(t, 37.3 + i * 0.25, 37.8 + i * 0.25));
    ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2 + dx, H * 0.6); ctx.scale(s, s);
    text('🪦', 0, 0, 140, {});
    ctx.restore();
  });
  const f = pop(prog(t, 39.3, 39.8));
  ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * 0.6 - 190); ctx.scale(f, f); text('❄️', 0, 0, 120, {}); ctx.restore();
}

function drawCards(t) {
  const top = 330;
  // gancho
  const h = t < 4.8 ? 1 - prog(t, 4.55, 4.8) : 0;
  if (h > 0) {
    text('SI VIVIERAS AQUÍ…', W / 2, top - 70, 58, { alpha: h, color: '#ffcf4a', stroke: 12 });
    const s1 = pop(prog(t, 1.65, 2.05));
    ctx.save(); ctx.translate(W / 2, top + 40); ctx.scale(s1, s1);
    text('NO TE DEJARÍAN', 0, 0, 92, { alpha: h, stroke: 16 }); ctx.restore();
    const s2 = pop(prog(t, 2.5, 2.9));
    ctx.save(); ctx.translate(W / 2, top + 145); ctx.scale(s2, s2);
    text('NACER', 0, 0, 130, { alpha: h, stroke: 18, color: '#ff4d4d' }); ctx.restore();
    const s3 = pop(prog(t, 3.6, 4.0));
    ctx.save(); ctx.translate(W / 2, top + 270); ctx.scale(s3, s3);
    text('…NI MORIR', 0, 0, 92, { alpha: h, stroke: 14, color: '#ff4d4d' }); ctx.restore();
  }
  // ubicación
  const l = win(t, 5.4, 11.25, 0.3);
  if (l > 0) {
    const p = P(LYB);
    if (p) text('LONGYEARBYEN', p[0], p[1] - 90, 58, { alpha: l, stroke: 14 });
    chip('🇳🇴 NORUEGA', W / 2, top - 40, 54, '#ffffff', '#0b1f33', win(t, 6.5, 11.25, 0.3), pop(prog(t, 6.5, 6.85)));
    chip('78° NORTE', W / 2 - 200, top + 90, 50, '#ffcf4a', '#111', win(t, 9.5, 11.25, 0.3), pop(prog(t, 9.5, 9.85)));
    chip('+1.000 hab.', W / 2 + 210, top + 90, 50, '#ffffff', '#111', win(t, 7.6, 11.25, 0.3), pop(prog(t, 8.5, 8.85)));
  }
  // noche polar
  const n = win(t, 11.4, 19.75, 0.3);
  if (n > 0) {
    chip('🕕 ¿A las 6?', W / 2, top - 40, 54, '#ffffff', '#111', win(t, 11.4, 13.75, 0.25), pop(prog(t, 12.3, 12.7)));
    chip('OCTUBRE → FEBRERO', W / 2, top - 40, 54, '#ffffff', '#111', win(t, 13.75, 19.75, 0.25), pop(prog(t, 14.4, 14.8)));
    if (t > 16.9) {
      const s = pop(prog(t, 16.95, 17.4));
      ctx.save(); ctx.translate(W / 2, top + 150); ctx.scale(s, s);
      text('☀️', -200, 0, 130, { alpha: n });
      ctx.globalAlpha = n; ctx.strokeStyle = '#ff2d2d'; ctx.lineWidth = 16; ctx.beginPath(); ctx.moveTo(-270, -70); ctx.lineTo(-130, 70); ctx.stroke();
      text('0 DÍAS', 90, 0, 120, { alpha: n, stroke: 18, color: '#ffcf4a' });
      ctx.restore();
    }
  }
  // osos
  chip('🐻‍❄️ OSOS POLARES', W / 2, top - 40, 54, '#ffffff', '#111', win(t, 21.8, 25.0, 0.25), pop(prog(t, 21.85, 22.2)));
  chip('PROTECCIÓN OBLIGATORIA', W / 2, top + 80, 46, '#ff3b3b', '#fff', win(t, 21.0, 25.0, 0.25), pop(prog(t, 21.1, 21.45)));
  // gato
  chip('PROHIBIDOS', W / 2, top + 20, 70, '#ff2d2d', '#fff', win(t, 27.65, 30.0, 0.25), pop(prog(t, 27.65, 28.05)));
  chip('¿TIENES GATO?', W / 2, top + 20, 64, '#ffffff', '#111', win(t, 25.0, 27.6, 0.2), pop(prog(t, 25.05, 25.4)));
  // giro
  chip('LO MÁS RARO…', W / 2, top - 40, 58, '#ffcf4a', '#111', win(t, 30.05, 35.3, 0.25), pop(prog(t, 30.1, 30.5)));
  chip('AL CONTINENTE', W / 2, top + 80, 54, '#ffffff', '#111', win(t, 32.7, 35.3, 0.25), pop(prog(t, 32.75, 33.1)));
  chip('SEMANAS ANTES', W / 2, top + 190, 54, '#ff3b3b', '#fff', win(t, 33.85, 35.3, 0.25), pop(prog(t, 33.9, 34.25)));
  // cementerio
  const c = win(t, 35.4, 42.0, 0.3);
  if (c > 0) {
    const s = pop(prog(t, 35.85, 36.35));
    ctx.save(); ctx.translate(W / 2, top + 30); ctx.scale(s, s);
    text('DESDE 1950', 0, 0, 120, { alpha: c, stroke: 18, color: '#ffffff', strokeColor: '#0b2a4a' }); ctx.restore();
    chip('NO SE ENTIERRA A NADIE', W / 2, top + 160, 48, '#0b2a4a', '#fff', win(t, 37.3, 42.0, 0.25), pop(prog(t, 37.35, 37.7)));
  }
  // cierre
  const hdr = prog(t, 44.9, 45.3);
  if (hdr > 0) text('SI VIVIERAS AQUÍ…', W / 2, top - 70, 58, { alpha: hdr, color: '#ffcf4a', stroke: 12 });
  const o = win(t, 42.1, 45.0, 0.25);
  if (o > 0) {
    const s = pop(prog(t, 42.1, 42.5));
    ctx.save(); ctx.translate(W / 2, top + 20); ctx.scale(s, s);
    text('¿AGUANTARÍAS?', 0, 0, 100, { alpha: o, stroke: 18, color: '#ffcf4a' }); ctx.restore();
    const s2 = pop(prog(t, 43.3, 43.7));
    ctx.save(); ctx.translate(W / 2, top + 150); ctx.scale(s2, s2);
    chip('SÍ', -150, 0, 76, '#1fbf6a', '#fff', o); chip('NO', 150, 0, 76, '#ff3b3b', '#fff', o);
    ctx.restore();
  }
}

function wrapLines(str, size, maxW) {
  ctx.font = `900 ${size}px "Inter Display", Inter, sans-serif`;
  const words = str.split(' '); const lines = []; let cur = '';
  for (const w of words) { const test = cur ? cur + ' ' + w : w; if (ctx.measureText(test).width > maxW && cur) { lines.push(cur); cur = w; } else cur = test; }
  if (cur) lines.push(cur); return lines;
}
function drawSubs(t) {
  const sub = SUBS.find(([a, b]) => t >= a && t < b);
  if (!sub) return;
  const k = pop(prog(t, sub[0], sub[0] + 0.18));
  const size = 76;
  const lines = wrapLines(sub[2].toUpperCase(), size, W - 140);
  ctx.save(); ctx.translate(W / 2, H * 0.78); ctx.scale(k, k);
  lines.forEach((ln, i) => text(ln, 0, (i - (lines.length - 1) / 2) * size * 1.15, size, { stroke: 16, color: '#ffffff' }));
  ctx.restore();
}

function render(t) {
  drawMap(t);
  drawNight(t);
  drawIce(t);
  drawPin(t, win(t, 5.3, 25.0, 0.3) + win(t, 30.2, 37.2, 0.3));
  drawBears(t);
  drawArc(t);
  drawCat(t);
  drawGraves(t);
  drawCards(t);
  drawSubs(t);
}
window.render = render;
