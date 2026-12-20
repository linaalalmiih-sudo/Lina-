"""Bande-son originale du film 3D GLOSS BY K (28 s), synthétisée avec numpy.
- 0 → ~4,8 s : intro originale « fanfare de pom-pom girls » (stomp-stomp-clap, caisse claire de défilé,
  stabs de cuivres synthétiques), énergique, puis elle s'efface.
- ensuite : nappe cinématique chaude, pluie, impact, souffles et scintillements calés sur l'image.
Sortie : assets/audio/musique.wav (stéréo 48 kHz)."""
import numpy as np, wave, os

SR = 48000; DUR = 28.0; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(2026)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'audio', 'musique.wav')


def ta(d): return np.arange(int(d * SR)) / SR
def add(sig, at, g=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N or i + len(sig) <= 0: return
    if i < 0: sig = sig[-i:]; i = 0
    j = min(N, i + len(sig))
    L[i:j] += sig[:j - i] * g * (1 - max(0, pan)); R[i:j] += sig[:j - i] * g * (1 + min(0, pan))
def midi(n): return 440 * 2 ** ((n - 69) / 12)
def filt(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    if hi: X = X / (1 + (f / hi) ** 4)
    if lo: X = X / (1 + (lo / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X, len(x))
def noise(d): return rng.standard_normal(int(d * SR))
def env(d, a=0.005, r=0.2): t = ta(d); return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)

# ---------------- intro : fanfare originale (96 BPM) ----------------
B = 60 / 96
def stomp():
    t = ta(.5); f = 42 + 95 * np.exp(-t * 26)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6)
    thud = filt(noise(.5), hi=900) * np.exp(-t * 30) * .6
    return np.tanh((body + thud) * 1.6)
def clap():
    d = .3; s = np.zeros(int(d * SR))
    for k, off in enumerate([0, .009, .019, .027]):
        n = filt(noise(d), lo=1000, hi=6500) * env(d, .001, .012 if k < 3 else .09)
        i = int(off * SR); s[i:] += n[:len(s) - i]
    return s
def snare(g=1):
    t = ta(.22); tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 28)
    return (filt(noise(.22), lo=1800, hi=9000) * np.exp(-t * 18) * .9 + tone * .5) * g
def brass(n, d):
    t = ta(d); s = np.zeros(len(t))
    for h in range(1, 9):
        s += np.sin(2 * np.pi * midi(n) * h * t * (1 + 0.0015 * np.sin(2 * np.pi * 5.5 * t))) / h ** 1.1
    a = np.minimum(1, t / .025) * np.exp(-t * 3.5)
    return filt(np.tanh(s * 1.4), hi=3800) * a
intro_end = 4.8
k = 0
while k * B / 2 < intro_end:
    at = k * B / 2; beat = k % 8
    if beat in (0, 2, 4): add(stomp(), at, .9)             # stomp, stomp …
    if beat in (1, 5): add(clap(), at + B / 2 * 0.0, .55)   # … clap
    if beat == 6: add(clap(), at, .55)
    # caisse claire de défilé : doubles croches + roulement
    for j in range(2):
        add(snare(.28 if j else .4), at + j * B / 4, 1, pan=.25)
    k += 1
for at in [0.0, 1.25, 2.5, 3.75]:  # stabs de cuivres (motif original)
    for n, off, d in [(62, 0, .22), (65, .31, .22), (67, .62, .5)]:
        add(brass(n, d), at + off, .22, pan=-.2); add(brass(n + 7, d), at + off, .12, pan=.2)
# roulement final puis tout s'efface (fondu appliqué plus bas)
for j in range(16): add(snare(.18 + j * .02), 3.9 + j * 0.05, 1)
# l'intro est isolée puis s'efface progressivement (3,6 → 5,0 s)
IL, IR = L.copy(), R.copy(); L[:] = 0; R[:] = 0
tt = np.arange(N) / SR; fo = np.clip((5.0 - tt) / 1.4, 0, 1) ** 1.5
IL *= fo; IR *= fo

# ---------------- nappe cinématique ----------------
def pad(notes, d, hi=1500):
    t = ta(d); s = np.zeros(len(t))
    for n in notes:
        for det in (-0.07, 0.0, 0.07):
            s += np.sin(2 * np.pi * midi(n + det) * t + det * 11)
    a = np.minimum(1, t / 1.2) * np.minimum(1, (d - t) / 1.2)
    return filt(s / (len(notes) * 3), hi=hi) * a
chords = [(3.8, 4.4, [45, 52, 57, 60, 64]), (8.0, 5.2, [41, 48, 53, 57, 64]), (13.0, 4.2, [48, 55, 60, 64, 67]),
          (17.0, 4.3, [43, 50, 55, 59, 62]), (21.2, 6.8, [45, 52, 57, 61, 64])]
for at, d, notes in chords: add(pad(notes, d), at, .28)
# basse sourde qui pulse doucement pendant le couloir des bénéfices
for i in range(int((21.2 - 13.0) / (60 / 112))):
    at = 13.0 + i * 60 / 112; t = ta(.5); f = midi(33 if at < 17 else 31)
    add(np.sin(2 * np.pi * f * t) * np.exp(-t * 5), at, .22)
    add(filt(noise(.05), lo=7000) * env(.05, .001, .015), at + 30 / 112, .07, pan=.35)
# pluie
d = 8.4; rain = filt(noise(d), lo=800, hi=9000) * (0.6 + 0.4 * filt(noise(d), hi=3))
ea = np.minimum(1, ta(d) / .8) * np.minimum(1, (d - ta(d)) / .5)
add(rain * ea, 0.0, .06)
# gouttes isolées
for i in range(40):
    at = 0.3 + i * 0.19 + rng.random() * 0.1; t = ta(.06); f = 1800 + rng.random() * 2200
    add(np.sin(2 * np.pi * f * t * (1 - t * 4)) * np.exp(-t * 90), at, .05, pan=rng.random() - .5)

# ---------------- bruitages ----------------
def whoosh(d=.9):
    n = noise(d); t = ta(d); k = t / d
    s = filt(n, lo=300, hi=2200) * (1 - k) + filt(n, lo=2200, hi=9000) * k
    return s * np.sin(np.pi * t / d) ** 2
def boom():
    t = ta(2.2); f = 30 + 70 * np.exp(-t * 6)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6) + filt(noise(2.2), hi=500) * np.exp(-t * 4) * .5
def riser(d):
    t = ta(d); f = 200 + 1800 * (t / d) ** 2
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * .25 + filt(noise(d), lo=2500) * .6) * (t / d) ** 2.2
def shimmer(d=1.6, base=84):
    t = ta(d); s = np.zeros(len(t))
    for i, n in enumerate([0, 7, 12, 16, 19, 24]):
        s += np.sin(2 * np.pi * midi(base + n) * t) * np.exp(-t * (2 + i * .5)) * np.minimum(1, t / (.02 + i * .04))
    return s / 4
def ding(n):
    t = ta(1.8); f = midi(n)
    return (np.sin(2 * np.pi * f * t) + .45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 5)) * env(1.8, .002, .6)

add(whoosh(1.0), 3.55, .45)            # la caméra traverse « 87 % »
add(shimmer(1.4, 79), 3.85, .18)       # désagrégation dorée
add(riser(1.4), 6.6, .3)               # le tube arrive
add(whoosh(.8), 7.2, .55, pan=.3)
add(boom(), 8.0, .6)                   # onde de choc
add(shimmer(2.0, 84), 8.15, .22)       # mèches qui deviennent lisses
add(whoosh(.9), 7.4, .3)
add(shimmer(1.2, 88), 9.2, .14)        # « lisses »
add(whoosh(1.0), 11.9, .35)            # désagrégation + départ couloir
for i in range(4):                     # chaque bénéfice
    at = 13.4 + i * 2.05
    add(whoosh(.7), at - .1, .32, pan=(-.5 if i % 2 == 0 else .5))
    add(ding(76 + [0, 3, 5, 7][i]), at + .2, .12, pan=(-.4 if i % 2 == 0 else .4))
add(riser(1.8), 20.6, .25)
add(boom(), 22.35, .35)
add(shimmer(2.4, 84), 22.4, .25)       # la poussière forme GLOSS BY K
add(ding(81), 23.6, .2); add(ding(88), 23.65, .14)
add(shimmer(1.6, 91), 25.2, .12)

# ---------------- mixage ----------------
L += IL * 1.0; R += IR * 1.0
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.5 * SR); fade[-nf:] = np.linspace(1, 0, nf)
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.5) / np.tanh(1.5) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
