"""Texture d'impression du tube Mirror 72H (d'après le vrai tube, glossbyk.com).
Produit tex/tube_col.png (couleur, sRGB) et tex/tube_rm.png (R = métal, G = rugosité), en coordonnées (θ, t) du
maillage du tube : u = (θ + π/2) / 2π (face avant = θ ∈ ]0, π[, au centre de la texture), v = t (0 = épaule au-dessus du bouchon, 1 = soudure).
L'impression est dessinée « à plat » puis enroulée par longueur d'arc, comme un vrai manchon imprimé.
Usage : python3 tube_tex.py <police_500.ttf> <police_300.ttf>"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

F500, F300 = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(OUT, exist_ok=True)
TH = 1.7                      # longueur du corps (unités Blender) — doit suivre logo3d.py
def rx(t): return 0.29 + 0.125 * t
def rz(t): return 0.27 * (1 - t) ** 0.85 + 0.014
H = 4096; W = 4096            # texture finale (v, u)
P = H / TH                    # pixels par unité, identique en largeur (à plat)
FW = int(2.2 * P)             # image à plat : s ∈ [-1.1, 1.1]
cx = FW / 2

# ---- dessin à plat (calques séparés : couleur, masque argent, masque or, étiquette)
lab = Image.new('L', (FW, H), 0); silver = Image.new('L', (FW, H), 0); gold = Image.new('L', (FW, H), 0)
def y_of(t): return (1 - t) * H
# étiquette rectangulaire plus foncée
LW = 0.35 * P
ImageDraw.Draw(lab).rounded_rectangle((cx - LW, y_of(0.945), cx + LW, y_of(0.035)), radius=int(0.012 * P), fill=255)

def line(layer, text, font, cap_h, t, width=None, spacing=0.0):
    """Écrit `text` centré à la hauteur t, hauteur de capitale cap_h (unités), largeur cible width (unités)."""
    size = int(cap_h * P / 0.70)
    f = ImageFont.truetype(font, size)
    # mesure avec interlettrage
    ws = [f.getlength(ch) for ch in text]; sp = spacing * size
    total = sum(ws) + sp * (len(text) - 1)
    img = Image.new('L', (int(total) + 40, int(size * 1.6)), 0); d = ImageDraw.Draw(img); x = 20
    for ch, w in zip(text, ws):
        d.text((x, size * 0.2), ch, font=f, fill=255); x += w + sp
    img = img.crop(img.getbbox())
    if width:
        img = img.resize((int(width * P), img.height), Image.LANCZOS)
    layer.paste(Image.new('L', img.size, 255), (int(cx - img.width / 2), int(y_of(t) - img.height / 2)), img)

line(silver, 'GLOSS BY K', F300, 0.068, 0.865, width=0.57, spacing=0.12)
line(silver, 'MIRROR 72h', F300, 0.07, 0.635, width=0.575, spacing=0.06)
line(silver, 'ANTI-FRISOTTIS · ANTI-HUMIDITÉ', F500, 0.024, 0.528, width=0.56, spacing=0.05)
line(silver, 'Leave-in · Sans rinçage', F300, 0.024, 0.496, width=0.42, spacing=0.08)
d = ImageDraw.Draw(silver)                               # filet fin avec un point au centre
yl = y_of(0.474); d.line((cx - 0.24 * P, yl, cx + 0.24 * P, yl), fill=255, width=4); d.ellipse((cx - 9, yl - 9, cx + 9, yl + 9), fill=255)
line(silver, 'PROTECTION THERMIQUE', F500, 0.023, 0.448, width=0.42, spacing=0.06)
line(silver, "JUSQU'À 230°C", F500, 0.023, 0.42, width=0.27, spacing=0.06)
line(gold, 'MICRO - PERLES', F300, 0.022, 0.248, width=0.29, spacing=0.06)
line(gold, "D'AMLA & BIOTINE", F300, 0.022, 0.222, width=0.31, spacing=0.06)
line(silver, '100 ml', F300, 0.024, 0.095, width=0.14, spacing=0.04)

lab = np.asarray(lab, np.float32) / 255; silver = np.asarray(silver, np.float32) / 255; gold = np.asarray(gold, np.float32) / 255

# ---- enroulement : pour chaque ligne t, longueur d'arc s(θ) depuis le centre avant (θ = π/2), θ ∈ [0, π]
NU = W // 2
th = (np.arange(NU) + 0.5) / NU * math.pi                  # colonnes de la face avant
BODY = np.array([0.30, 0.165, 0.14]); LAB = np.array([0.15, 0.085, 0.075]); Q = W // 4
col = np.tile(BODY, (H, W, 1)).astype(np.float32); met = np.full((H, W), 0.85, np.float32); rou = np.full((H, W), 0.3, np.float32)
SIL = np.array([0.93, 0.91, 0.9]); GLD = np.array([0.86, 0.66, 0.36])
for r in range(H):
    t = 1 - (r + 0.5) / H
    a, b = rx(t), rz(t)
    ds = np.sqrt((a * np.sin(th)) ** 2 + (b * np.cos(th)) ** 2) * (math.pi / NU)
    s = np.cumsum(ds) - ds / 2; s -= np.interp(math.pi / 2, th, s)   # s = 0 au centre avant, croît vers la gauche
    xs = np.clip((cx - s * P).astype(np.int32), 0, FW - 1)
    L_, S_, G_ = lab[r, xs], silver[r, xs], gold[r, xs]
    c = BODY[None] * (1 - L_[:, None]) + LAB[None] * L_[:, None]
    c = c * (1 - S_[:, None]) + SIL[None] * S_[:, None]
    c = c * (1 - G_[:, None]) + GLD[None] * G_[:, None]
    m = 0.85 * (1 - L_) + 0.6 * L_; m = m * (1 - S_) + 0.55 * S_; m = m * (1 - G_) + 1.0 * G_
    ro = 0.3 * (1 - L_) + 0.36 * L_; ro = ro * (1 - S_) + 0.32 * S_; ro = ro * (1 - G_) + 0.28 * G_
    # u = (θ + π/2) / 2π : la face avant (θ ∈ ]0, π[) occupe u ∈ [0.25, 0.75] ; couture au dos (θ = -π/2)
    col[r, Q:Q + NU] = c; met[r, Q:Q + NU] = m; rou[r, Q:Q + NU] = ro
Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'tube_col.png'))
rm = np.stack([met, rou, np.zeros_like(met)], -1)
Image.fromarray((rm * 255).astype(np.uint8)).save(os.path.join(OUT, 'tube_rm.png'))
Image.fromarray((np.clip(col[::4, Q:Q + NU:4][:, ::-1], 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'preview_front.png'))
print('ok')
