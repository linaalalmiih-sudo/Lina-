"""Bande-son originale de la pub ESCALE (location d'appartements, marque inventée, 13 s, 100 BPM), synthétisée avec numpy + bruitages libres (assets/sfx).
Nappes chaudes façon lo-fi house ; la clé, la porte, chaque meuble et chaque lampe ont leur son."""
import numpy as np, wave, os

SR = 48000; DUR = 13.0; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(100)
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
def fades(d, a, r): t = ta(d); return np.minimum(1, t / a) * np.clip((d - t) / r, 0, 1)

# ---------------- instruments
def pad(notes, d, hi=1800, a=1.0, r=1.2):
    t = ta(d); s = np.zeros(len(t))
    for n in notes:
        for det in (-0.08, 0.0, 0.08):
            ph = det * 13 + n
            s += np.sin(2 * np.pi * midi(n + det) * t + ph) + 0.25 * np.sin(4 * np.pi * midi(n + det) * t + ph)
    return filt(s / (len(notes) * 3), hi=hi) * fades(d, a, r)
def bell(n, d=2.2, br=1.0):
    t = ta(d); f = midi(n)
    s = np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * 3) + .2 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 6) * br
    return s * env(d, .003, .7)
def pluck(n, d=.9):
    t = ta(d); f = midi(n); s = np.zeros(len(t))
    for h in range(1, 7): s += np.sin(2 * np.pi * f * h * t) * np.exp(-t * (3 + h * 2.2)) / h
    return s * np.minimum(1, t / .002)
def sub(n, d=.55, decay=4.5):
    t = ta(d); return np.sin(2 * np.pi * midi(n) * t) * np.exp(-t * decay) * np.minimum(1, t / .01)
def kick():
    t = ta(.45); f = 45 + 110 * np.exp(-t * 30)
    return np.tanh(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) * 1.5)
def hat(o=False):
    d = .2 if o else .05; return filt(noise(d), lo=7500) * env(d, .001, .06 if o else .012)
def whoosh(d=.9, up=True):
    n = noise(d); t = ta(d); k = t / d if up else 1 - t / d
    s = filt(n, lo=250, hi=2000) * (1 - k) + filt(n, lo=2000, hi=9500) * k
    return s * np.sin(np.pi * t / d) ** 2
def boom(d=2.6, f0=32):
    t = ta(d); f = f0 + 75 * np.exp(-t * 7)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.4) + filt(noise(d), hi=420) * np.exp(-t * 5) * .6
def riser(d):
    t = ta(d); f = 180 + 2200 * (t / d) ** 2.3
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * .2 + filt(noise(d), lo=2200) * .55) * (t / d) ** 2.4
def shimmer(d=1.6, base=84):
    t = ta(d); s = np.zeros(len(t))
    for i, n in enumerate([0, 7, 12, 16, 19, 24]):
        s += np.sin(2 * np.pi * midi(base + n) * t) * np.exp(-t * (2 + i * .5)) * np.minimum(1, t / (.02 + i * .04))
    return s / 4
def tick(hi=True):
    t = ta(.03); return np.sin(2 * np.pi * (3200 if hi else 2400) * t) * np.exp(-t * 260) + filt(noise(.03), lo=4000) * np.exp(-t * 300) * .5
def sizzle(d):
    t = ta(d); n = filt(noise(d), lo=3000, hi=12000) * (0.55 + 0.45 * filt(noise(d), hi=8) * 3)
    return n * fades(d, .25, .4)
def crackle(d, dens=30):
    s = np.zeros(int(d * SR))
    for _ in range(int(d * dens)):
        i = rng.integers(0, len(s) - 600); s[i:i + 600] += filt(noise(600 / SR), lo=1500) * np.exp(-np.arange(600) / 60) * rng.random()
    return s



import subprocess
B = 60 / 100
F = lambda f: (f - 1) / 24
def epiano(n, d=1.6):
    t = ta(d); f = midi(n)
    return (np.sin(2 * np.pi * f * t + 1.2 * np.sin(2 * np.pi * f * 14 * t) * np.exp(-t * 9)) + .25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 1.8) * np.minimum(1, t / .004)
def click(f0=2400, d=.06):
    t = ta(d); return np.sin(2 * np.pi * f0 * t) * np.exp(-t * 120) + filt(noise(d), lo=2000) * np.exp(-t * 200) * .5
def thock(d=.25):
    t = ta(d); return np.sin(2 * np.pi * 150 * t * (1 + np.exp(-t * 50))) * np.exp(-t * 22) + filt(noise(d), hi=1500) * np.exp(-t * 40) * .4
def cloth(d=.5):
    t = ta(d); return filt(noise(d), lo=1200, hi=7000) * np.sin(np.pi * t / d) ** 2
def creak(d=1.0):
    t = ta(d); f = 210 + 90 * np.sin(2 * np.pi * .7 * t) + 40 * t
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (rng.uniform(.6, 1, len(t)) > .5)
    return filt(s.astype(float), lo=300, hi=2500) * np.sin(np.pi * t / d) ** 2 * .5
def pillow(): t = ta(.3); return filt(noise(.3), hi=600) * np.exp(-t * 18) + np.sin(2 * np.pi * 90 * t) * np.exp(-t * 20) * .6
# Fmaj9 - Em7 - Dm9 - Cmaj7, en accords d'epiano légers
prog = [[41, 57, 60, 64, 67], [40, 55, 59, 62, 67], [38, 53, 57, 60, 64], [36, 55, 59, 62, 64]]
j = 0
while j * B < 12.2:
    t = .05 + j * B; c = prog[(j // 4) % 4]
    if j % 4 == 0:
        for k, nn in enumerate(c[1:]): add(epiano(nn, 2.2), t + k * .012, .07, pan=(k - 1.5) * .2)
        add(sub(c[0] + 12, B * 3.5, 1.6), t, .2)
    if j % 4 == 2:
        for k, nn in enumerate(c[2:]): add(epiano(nn + 12, 1.0), t + B / 2, .035, pan=.3)
    if t > F(64):
        add(kick(), t, .3 if j % 2 == 0 else .18)
        add(hat(), t + B / 2, .05, pan=.3)
        if j % 2: add(hat(True), t + B * .75, .025, pan=-.3)
    j += 1
add(pad([53, 60, 64, 69], 3.0, hi=1400, a=1.5, r=1.0), 0, .05)
# la clé
add(click(3200), F(12), .25); add(click(2600), F(13), .15)
for k in range(5): add(click(1800 + 300 * k, .04), F(20) + k * .045, .14)
add(click(1400, .1), F(30), .35); add(thock(.15), F(30), .15)
add(click(1100, .08), F(34), .25)
add(creak(1.2), F(38), .25); add(cloth(1.0), F(40), .06)
pk_list = []
# tapis qui se déroule, meubles qui apparaissent
add(cloth(1.1), F(66), .14)
for f in (84, 100, 110, 112, 128): add(thock(), F(f), .2)
for k in range(3): add(pillow(), F(104 + 4 * k), .35)
add(click(2000), F(114), .1); add(click(1700), F(118), .12)
add(click(900, .05), F(126), .3); add(click(900, .05), F(135), .3)
add(cloth(1.4), F(150), .18); add(cloth(1.2), F(160), .12)
add(pad([60, 64, 67, 72, 76], 5.0, hi=2600, a=1.2, r=2.0), F(160), .12)
add(thock(.3), F(204), .2)
for f in (208, 213, 215, 218): add(pillow(), F(f), .3)
for f in (222, 225): add(pillow(), F(f), .2)
add(click(800, .05), F(220), .25)
add(epiano(76, 2), F(230), .1); add(epiano(79, 2), F(234), .09); add(epiano(84, 2.5), F(240), .1)
SFX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'sfx')
def real(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(SFX, name + '.mp3'), '-f', 's16le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<i2').reshape(-1, 2) / 32768.0
def place(name, peak_at, g, peak_in_file):
    a = real(name); i = int((peak_at - peak_in_file) * SR)
    if i < 0: a = a[-i:]; i = 0
    j = min(N, i + len(a)); L[i:j] += a[:j - i, 0] * g; R[i:j] += a[:j - i, 1] * g
PEAK = {'whoosh-cinematic': 2.5, 'whoosh': .16, 'whoosh-short': .16, 'impact-bass-1': .07, 'impact-bass-2': .12, 'riser': 2.46, 'sparkle': .03, 'chime': .42}
pk = lambda n, at, g: place(n, at, g, PEAK[n])
pk('whoosh', F(64), .12); pk('whoosh-short', F(96), .08); pk('sparkle', F(136), .08)
pk('whoosh-cinematic', F(184), .12); pk('chime', F(186), .1); pk('sparkle', F(230), .1); pk('chime', F(244), .1)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.3 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.2) / np.tanh(1.2) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
