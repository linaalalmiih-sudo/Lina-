/* Compte communauté : « le pire moment cheveux ». Textes posés sur le clip Higgsfield (6 s) + 2 s d'arrêt sur image. */
'use strict';
function bulle(c, t, s, a, b, y, o = {}) {
  if (t < a || t > b) return;
  const k = eBack(seg(t, a, a + .18)), al = clamp((b - t) / .12), size = o.size || 52;
  c.save(); c.globalAlpha = al; c.translate(540, y); const sc = lerp(1.25, 1, clamp(k)); c.scale(sc, sc);
  c.font = `700 ${size}px Montserrat, 'Noto Color Emoji'`; c.textAlign = 'center'; c.textBaseline = 'middle';
  const lines = wrap(c, s, 860), lh = size * 1.32, h = lines.length * lh + 34, w = Math.max(...lines.map(l => c.measureText(l).width)) + 64;
  c.fillStyle = o.bg || '#fff'; c.beginPath(); c.roundRect(-w / 2, -h / 2, w, h, 24); c.fill();
  c.fillStyle = o.col || '#111'; lines.forEach((l, i) => c.fillText(l, 0, -h / 2 + 17 + lh * (i + .5) + 2));
  c.restore();
}
function cmDraw(t) {
  const c = ctx; c.setTransform(DPR, 0, 0, DPR, 0, 0); c.clearRect(0, 0, W, H);
  bulle(c, t, 'Moi, 20h, prête pour mon date ✨', 0.15, 1.98, 330);
  bulle(c, t, 'Moi, 20h01 :', 2.05, 7.0, 330);
  if (t >= 7.05) { // arrêt sur image : léger voile + question
    c.fillStyle = `rgba(0,0,0,${.35 * clamp((t - 7.05) / .3)})`; c.fillRect(0, 0, W, H);
    bulle(c, t, 'Racontez-moi votre pire moment cheveux… je commence 😭👇', 7.15, 99, 1380, { size: 54 });
  }
}
window.DUREE = 9.0;
window.draw = cmDraw;
window.pret = (async () => { await window.pret; await document.fonts.load('700 52px Montserrat', 'A'); cmDraw(0); return true; })();
