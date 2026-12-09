// Petite boîte à outils d'animation partagée par les deux vidéos.
// Chaque vidéo définit window.DURATION et window.renderFrame(t) (t en secondes).
let W = window.CANVAS_W || 1080, H = window.CANVAS_H || 1920; const FPS = 30;
const canvas = document.getElementById('c');
canvas.width = W; canvas.height = H;
let ctx = canvas.getContext("2d");

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lerp = (a, b, k) => a + (b - a) * k;
const prog = (t, a, b) => clamp((t - a) / (b - a));
const E = {
  outCubic: k => 1 - Math.pow(1 - k, 3),
  inCubic: k => k * k * k,
  inOutCubic: k => (k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2),
  outExpo: k => (k === 1 ? 1 : 1 - Math.pow(2, -10 * k)),
  inExpo: k => (k === 0 ? 0 : Math.pow(2, 10 * k - 10)),
  outBack: k => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2); },
  outElastic: k => (k === 0 || k === 1 ? k : Math.pow(2, -10 * k) * Math.sin((k * 10 - .75) * (2 * Math.PI) / 3) + 1),
};
// apparition / disparition : 0 → 1 → 0
const env = (t, a, b, fin = .4, fout = .4) => Math.min(E.outCubic(prog(t, a, a + fin)), 1 - E.inCubic(prog(t, b - fout, b)));

// pseudo aléatoire déterministe (même rendu à chaque export)
function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }

function text(str, x, y, o = {}) {
  ctx.save();
  ctx.font = o.font || '700 60px Inter';
  ctx.fillStyle = o.color || '#fff';
  ctx.textAlign = o.align || 'center';
  ctx.textBaseline = o.baseline || 'middle';
  ctx.globalAlpha *= (o.alpha ?? 1);
  if (o.spacing) ctx.letterSpacing = o.spacing + 'px';
  if (o.shadow) { ctx.shadowColor = o.shadow; ctx.shadowBlur = o.blur ?? 30; }
  if (o.stroke) { ctx.lineWidth = o.lineWidth || 4; ctx.strokeStyle = o.stroke; ctx.strokeText(str, x, y); }
  else ctx.fillText(str, x, y);
  ctx.restore();
}
function measure(str, font, spacing = 0) { ctx.save(); ctx.font = font; ctx.letterSpacing = spacing + 'px'; const w = ctx.measureText(str).width; ctx.restore(); return w; }

function rr(x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); }

// mots qui montent un par un, avec masque
function wordsUp(words, x, y, t, start, o = {}) {
  const font = o.font, gap = o.gap ?? 22, stagger = o.stagger ?? .08, dur = o.dur ?? .55;
  const ws = words.map(w => measure(w, font, o.spacing || 0));
  const total = ws.reduce((a, b) => a + b, 0) + gap * (words.length - 1);
  let cx = o.align === 'left' ? x : x - total / 2;
  const size = parseInt(font.match(/(\d+)px/)[1]);
  words.forEach((w, i) => {
    const k = E.outExpo(prog(t, start + i * stagger, start + i * stagger + dur));
    ctx.save();
    ctx.beginPath(); ctx.rect(cx - 10, y - size * .9, ws[i] + 20, size * 1.6); ctx.clip();
    text(w, cx, y + (1 - k) * size * 1.3, { ...o, align: 'left', color: (o.colors && o.colors[i]) || o.color });
    ctx.restore();
    cx += ws[i] + gap;
  });
}

// grain de film pré-calculé
const grainTiles = [];
(function () {
  const r = rng(7);
  for (let n = 0; n < 6; n++) {
    const g = document.createElement('canvas'); g.width = 270; g.height = 480;
    const gc = g.getContext('2d'); const id = gc.createImageData(270, 480);
    for (let i = 0; i < id.data.length; i += 4) { const v = r() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; }
    gc.putImageData(id, 0, 0); grainTiles.push(g);
  }
})();
function grain(t, amount = .06) {
  ctx.save(); ctx.globalAlpha = amount; ctx.globalCompositeOperation = 'overlay';
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(grainTiles[Math.floor(t * FPS) % grainTiles.length], 0, 0, W, H);
  ctx.restore();
}
function vignette(strength = .55) {
  const g = ctx.createRadialGradient(W / 2, H / 2, H * .25, W / 2, H / 2, H * .75);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${strength})`);
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
}

// curseur de souris façon interface
function cursor(x, y, press = 0) {
  ctx.save(); ctx.translate(x, y); const s = 1.6 * (1 - press * .15); ctx.scale(s, s);
  ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 34); ctx.lineTo(9, 26); ctx.lineTo(15, 39); ctx.lineTo(21, 36); ctx.lineTo(15, 24); ctx.lineTo(26, 24); ctx.closePath();
  ctx.fillStyle = '#fff'; ctx.shadowColor = 'rgba(0,0,0,.5)'; ctx.shadowBlur = 12; ctx.fill();
  ctx.shadowBlur = 0; ctx.lineWidth = 2; ctx.strokeStyle = '#111'; ctx.stroke();
  ctx.restore();
}
function ripple(x, y, k, color = '255,255,255') {
  if (k <= 0 || k >= 1) return;
  ctx.save(); ctx.beginPath(); ctx.arc(x, y, 20 + 90 * E.outCubic(k), 0, Math.PI * 2);
  ctx.strokeStyle = `rgba(${color},${1 - k})`; ctx.lineWidth = 4; ctx.stroke(); ctx.restore();
}
function check(x, y, s, k, color = '#fff', lw = 8) {
  if (k <= 0) return;
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  const pts = [[-.5, 0], [-.15, .35], [.55, -.4]];
  const l1 = Math.hypot(.35, .35), l2 = Math.hypot(.7, .75), L = (l1 + l2) * k;
  ctx.beginPath(); ctx.moveTo(...pts[0]);
  if (L <= l1) ctx.lineTo(-.5 + .35 * L / l1, .35 * L / l1);
  else { ctx.lineTo(...pts[1]); const r = (L - l1) / l2; ctx.lineTo(-.15 + .7 * r, .35 - .75 * r); }
  ctx.lineWidth = lw / s; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = color; ctx.stroke();
  ctx.restore();
}

async function loadFonts(list) {
  await Promise.all(list.map(([fam, file, weight = '400', style = 'normal']) =>
    new FontFace(fam, `url(fonts/${file})`, { weight, style }).load().then(f => document.fonts.add(f))));
  await document.fonts.ready;
}

// aperçu dans un navigateur : lecture en boucle (ignorée pendant l'export)
function startPreview() {
  if (window.__EXPORT__) return;
  const t0 = performance.now();
  const loop = () => { const t = ((performance.now() - t0) / 1000) % window.DURATION; window.renderFrame(t); requestAnimationFrame(loop); };
  loop();
}
