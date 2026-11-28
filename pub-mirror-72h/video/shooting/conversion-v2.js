/* « Le shooting » version conversion (44 s, scène sol LED) : accroche problème, shooting, routine, réplique, avant/après, preuve, clap, carton. */
'use strict';
const T_END = 41.07;
const ST_L = [
  [4.5, 6.8, 'Allez, on se dépêche ! On tourne dans 10 secondes !'],
  [8.3, 11.1, 'Attends, attends… je dois leur dire un truc.'],
  [11.4, 12.75, 'Leur dire quoi ?!'],
  [15.7, 18.3, 'Il est enfin disponible : le duo iconique !'],
  [18.45, 21.1, 'Glaze & Gaze… et Mirror 72H !'],
  [21.65, 25.2, "Si t'en as marre que tes cheveux gonflent, que l'humidité ruine ton brushing…"],
  [25.3, 27.75, 'Il te faut ce duo. Absolument.'],
  [36.89, 38.59, "Coupez ! C'est dans la boîte !"],
];
const PK = new Image(); PK.src = '../assets/packshot-satin.jpg';
const OR = '#d8b46a', CREME = '#f4ead8', CHOC = '#2c170f';
function sousTitre(c, t) {
  for (const [a, b, s] of ST_L) {
    if (t < a || t > b) continue;
    const al = clamp(Math.min((t - a) / .15, (b - t) / .15));
    c.save(); c.font = '700 44px Montserrat'; const lines = wrap(c, s, 900), lh = 60, y0 = 1420 - (lines.length - 1) * lh / 2;
    c.globalAlpha = al; c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round';
    lines.forEach((l, i) => { c.lineWidth = 10; c.strokeStyle = 'rgba(20,10,6,.85)'; c.strokeText(l, 540, y0 + i * lh); c.fillStyle = '#fff'; c.fillText(l, 540, y0 + i * lh); });
    c.restore();
  }
}
// gros texte qui claque, contour sombre
function claque(c, t, s, a, b, y, o = {}) {
  if (t < a || t > b) return;
  const k = eBack(seg(t, a, a + .16)), al = clamp((b - t) / .12), size = o.size || 96;
  c.save(); c.globalAlpha = al; c.translate(540, y); const sc = lerp(1.5, 1, clamp(k)); c.scale(sc, sc);
  c.font = `800 ${size}px Montserrat, 'Noto Color Emoji'`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round';
  if (o.pastille) {
    const w = c.measureText(s).width + 56, h = size * 1.35;
    c.fillStyle = o.pastille; c.beginPath(); c.roundRect(-w / 2, -h / 2, w, h, 16); c.fill();
    c.fillStyle = o.col || CHOC; c.fillText(s, 0, 4);
  } else {
    c.lineWidth = size * .14; c.strokeStyle = 'rgba(20,10,6,.85)'; c.strokeText(s, 0, 0); c.fillStyle = o.col || '#fff'; c.fillText(s, 0, 0);
  }
  c.restore();
}
function petit(c, t, s, a, b, y, o = {}) {
  if (t < a || t > b) return;
  const al = clamp(Math.min((t - a) / .2, (b - t) / .15));
  c.save(); c.globalAlpha = al * (o.al || 1); c.font = `${o.w || 600} ${o.size || 26}px Montserrat`; c.textAlign = 'center'; c.textBaseline = 'middle';
  c.shadowColor = 'rgba(0,0,0,.7)'; c.shadowBlur = 10; c.fillStyle = o.col || '#fff'; c.fillText(s, 540, y); c.restore();
}
// carte d'étape de la routine
function etape(c, t, a, b, y, num, titre, detail) {
  if (t < a || t > b) return;
  const k = eOut(seg(t, a, a + .35)), al = clamp((b - t) / .2);
  c.save(); c.globalAlpha = al * k; c.translate(lerp(-80, 0, k), 0);
  c.fillStyle = 'rgba(44,23,15,.82)'; c.beginPath(); c.roundRect(90, y, 900, 170, 28); c.fill();
  c.strokeStyle = OR; c.lineWidth = 2; c.stroke();
  c.fillStyle = OR; c.beginPath(); c.arc(175, y + 85, 46, 0, 7); c.fill();
  c.fillStyle = CHOC; c.font = '800 48px Montserrat'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(num, 175, y + 88);
  c.textAlign = 'left'; c.fillStyle = '#fff'; c.font = '800 46px Montserrat'; c.fillText(titre, 250, y + 62);
  c.fillStyle = CREME; c.font = '500 32px Montserrat'; c.fillText(detail, 250, y + 118);
  c.restore();
}
function cvDraw(t) {
  const c = ctx; c.setTransform(DPR, 0, 0, DPR, 0, 0); c.clearRect(0, 0, W, H);
  // 1. accroche problème (0 – 3,5)
  claque(c, t, '1H DE BRUSHING.', 0.1, 3.45, 1250, { size: 92 });
  claque(c, t, '2 MIN DEHORS. 💀', 1.0, 3.45, 1380, { size: 92, pastille: CREME, col: CHOC });
  petit(c, t, "Ça t'est déjà arrivé ?", 1.9, 3.45, 1510, { size: 40, w: 700 });
  sousTitre(c, t);
  // 3. la routine (18,5 – 22,5)
  claque(c, t, 'LA ROUTINE', 27.88, 30.8, 1110, { size: 70, pastille: OR, col: CHOC });
  etape(c, t, 27.95, 30.8, 1200, '1', 'Glaze & Gaze 🥭', 'Après le shampoing · 5 min · rincer');
  etape(c, t, 28.9, 30.8, 1400, '2', 'Mirror 72H', 'Sur cheveux essorés · puis brushing');
  // 5. avant / après (30,3 – 32,3)
  if (t >= 30.83 && t < 32.83) {
    claque(c, t, 'AVANT', 30.86, 32.8, 110, { size: 64, pastille: 'rgba(20,10,6,.8)', col: '#fff' });
    claque(c, t, 'APRÈS ✨', 31.2, 32.8, 1070, { size: 64, pastille: OR, col: CHOC });
    c.fillStyle = OR; c.fillRect(0, 957, W, 6);
    petit(c, t, 'Visuel avant/après à titre illustratif', 30.86, 32.8, 1880, { size: 24, al: .85 });
  }
  // 6. la preuve (32,3 – 36,3)
  claque(c, t, 'PLUIE. HUMIDITÉ.', 32.9, 36.8, 1300, { size: 86 });
  claque(c, t, 'BRUSHING INTACT.', 34.0, 36.8, 1430, { size: 86, pastille: CREME, col: CHOC });
  claque(c, t, "JUSQU'À 72H*", 35.0, 36.8, 1560, { size: 80, col: '#f3dfae' });
  petit(c, t, '*Selon le type de cheveux, le coiffage et la météo.', 32.9, 36.8, 1860, { size: 24, al: .9 });
  // 8. carton final (40,5 – 43,5)
  if (t >= T_END) {
    const k = clamp((t - T_END) / .4), d = t - T_END;
    const g = c.createRadialGradient(540, 820, 60, 540, 960, 1300); g.addColorStop(0, '#4a2a1c'); g.addColorStop(.6, CHOC); g.addColorStop(1, '#140a06');
    c.globalAlpha = k; c.fillStyle = g; c.fillRect(0, 0, W, H);
    if (PK.complete && PK.naturalWidth) { c.save(); c.beginPath(); c.roundRect(270, 300, 540, 740, 270); c.clip();
      const s = Math.max(540 / PK.width, 740 / PK.height) * (1.05 + .04 * seg(d, 0, 3)); c.drawImage(PK, 540 - PK.width * s / 2, 670 - PK.height * s * .5, PK.width * s, PK.height * s); c.restore();
      c.strokeStyle = OR; c.lineWidth = 3; c.beginPath(); c.roundRect(270, 300, 540, 740, 270); c.stroke(); }
    const f = (txt, y, size, col, dl, it) => { c.save(); c.globalAlpha = k * clamp((d - dl) / .4); c.textAlign = 'center'; c.textBaseline = 'middle';
      c.font = `${it ? 'italic ' : ''}500 ${size}px "Playfair Display"`; c.fillStyle = col; c.fillText(txt, 540, y); c.restore(); };
    f('Le Duo Iconic', 1140, 76, '#f3dfae', .1);
    f('Glaze & Gaze + Mirror 72H', 1222, 44, CREME, .3, true);
    // bouton d'appel à l'action
    c.save(); const kb = eBack(seg(d, .6, .95)); c.globalAlpha = k * clamp((d - .6) / .2); c.translate(540, 1370); c.scale(kb, kb);
    c.fillStyle = OR; c.beginPath(); c.roundRect(-330, -58, 660, 116, 58); c.fill();
    c.fillStyle = CHOC; c.font = '800 40px Montserrat'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('PRÉCOMMANDE LE DUO', 0, 3); c.restore();
    petit(c, t, 'Seulement 50 duos disponibles', T_END + .9, 99, 1480, { size: 32, col: CREME, w: 600 });
    c.save(); c.globalAlpha = k * clamp((d - 1.1) / .4); c.textAlign = 'center'; c.font = '600 36px Montserrat'; c.letterSpacing = '8px'; c.fillStyle = OR; c.fillText('GLOSSBYK.COM', 545, 1580); c.restore();
    petit(c, t, '*Selon le type de cheveux, le coiffage et la météo.', T_END + .3, 99, 1860, { size: 22, al: .7, col: CREME });
    if (logo.complete && logo.naturalWidth) { c.save(); c.globalAlpha = k; c.drawImage(logo, 480, 130, 120, 120); c.restore(); }
  }
}
window.DUREE = 44.07;
window.draw = cvDraw;
window.pret = (async () => { await window.pret; if (!PK.complete) await new Promise(r => { PK.onload = r; PK.onerror = r; }); await document.fonts.load('italic 500 40px "Playfair Display"', 'A'); await document.fonts.load('800 40px Montserrat', 'A'); cvDraw(0); return true; })();
