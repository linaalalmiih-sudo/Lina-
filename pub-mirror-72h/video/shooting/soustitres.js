/* Sous-titres et carton final du film « Le shooting » (calque transparent posé sur les clips Higgsfield). 33 s. */
'use strict';
const ST_L = [
  [1.0, 3.3, 'Allez, on se dépêche ! On tourne dans 10 secondes !'],
  [4.8, 7.6, 'Attends, attends… je dois leur dire un truc.'],
  [7.9, 9.2, 'Leur dire quoi ?!'],
  [9.4, 15.0, 'Il est enfin disponible : le duo iconique ! Glaze & Gaze… et Mirror 72H !'],
  [19.0, 25.8, "Si t'en as marre que tes cheveux gonflent, que l'humidité ruine ton brushing… il te faut ce duo. Absolument."],
  [25.9, 27.6, "Coupez ! C'est dans la boîte !"],
];
const PK = new Image(); PK.src = '../assets/packshot-satin.jpg';
function stDraw(t) {
  const c = ctx; c.setTransform(DPR, 0, 0, DPR, 0, 0); c.clearRect(0, 0, W, H);
  if (t < 30) for (const [a, b, s] of ST_L) {
    if (t < a || t > b) continue;
    const al = clamp(Math.min((t - a) / .15, (b - t) / .15));
    c.save(); c.font = '700 44px Montserrat'; const lines = wrap(c, s, 900), lh = 60, y0 = 1420 - (lines.length - 1) * lh / 2;
    c.globalAlpha = al; c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round';
    lines.forEach((l, i) => { c.lineWidth = 10; c.strokeStyle = 'rgba(20,10,6,.85)'; c.strokeText(l, 540, y0 + i * lh); c.fillStyle = '#fff'; c.fillText(l, 540, y0 + i * lh); });
    c.restore();
  }
  if (t >= 30) { // carton final
    const k = clamp((t - 30) / .4);
    const g = c.createRadialGradient(540, 820, 60, 540, 960, 1300); g.addColorStop(0, '#4a2a1c'); g.addColorStop(.6, '#2c170f'); g.addColorStop(1, '#140a06');
    c.globalAlpha = k; c.fillStyle = g; c.fillRect(0, 0, W, H);
    if (PK.complete && PK.naturalWidth) { c.save(); c.beginPath(); c.roundRect(240, 320, 600, 820, 300); c.clip();
      const s = Math.max(600 / PK.width, 820 / PK.height) * (1.05 + .04 * seg(t, 30, 33)); c.drawImage(PK, 540 - PK.width * s / 2, 730 - PK.height * s * .5, PK.width * s, PK.height * s); c.restore();
      c.strokeStyle = '#d8b46a'; c.lineWidth = 3; c.beginPath(); c.roundRect(240, 320, 600, 820, 300); c.stroke(); }
    const f = (txt, y, size, col, d, it) => { c.save(); c.globalAlpha = k * clamp((t - 30 - d) / .4); c.textAlign = 'center'; c.textBaseline = 'middle';
      c.font = `${it ? 'italic ' : ''}500 ${size}px "Playfair Display"`; c.fillStyle = col; c.fillText(txt, 540, y); c.restore(); };
    f('Le Duo Iconic', 1260, 76, '#f3dfae', .2);
    f('Glaze & Gaze + Mirror 72H', 1345, 44, '#f4ead8', .4, true);
    f("La météo n'a plus le dernier mot.", 1440, 40, '#f4ead8', .7, true);
    c.save(); c.globalAlpha = k * clamp((t - 31) / .4); c.textAlign = 'center'; c.font = '600 36px Montserrat'; c.letterSpacing = '8px'; c.fillStyle = '#d8b46a'; c.fillText('GLOSSBYK.COM', 545, 1560); c.restore();
    if (logo.complete && logo.naturalWidth) { c.save(); c.globalAlpha = k; c.drawImage(logo, 470, 150, 140, 140); c.restore(); }
  }
}
window.draw = stDraw;
window.pret = (async () => { await window.pret; if (!PK.complete) await new Promise(r => { PK.onload = r; PK.onerror = r; }); await document.fonts.load('italic 500 40px "Playfair Display"', 'A'); stDraw(0); return true; })();
