"""Bande-son originale GLOSS BY K — Bouclier (21,6 s, 109 BPM), synthétisée avec numpy + bruitages libres.
Pop beauté lumineuse : kick souple, claps, cloches dorées, whoosh à chaque coupe, impact sur le logo 3D."""
import numpy as np, wave, os

SR = 48000; DUR = 21.6; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7272)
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
B = 60 / 109
prog = [[41, 65, 69, 72, 76], [38, 62, 65, 69, 74], [34, 62, 65, 70, 74], [36, 64, 67, 72, 76]]
j = 0; T0 = 0.35
while T0 + j * B < 15.3:
    t = T0 + j * B; c = prog[(j // 4) % 4]
    if j % 4 == 0:
        add(pad(c[1:], B * 4.2, hi=2600, a=.25, r=.8), t, .07)
        add(sub(c[0], B * 3.2, 1.1), t, .3)
    if t > 1.3:
        add(kick(), t, .3 if j % 2 == 0 else .18)
        if j % 2 == 1: add(filt(noise(.16), lo=1400, hi=8000) * env(.16, .002, .045), t, .14, pan=.1)
        for h in range(2): add(hat(h == 1), t + B / 2 * h + B / 4, .04, pan=.3)
    add(pluck(c[2 + j % 3] + 12, .5), t + B * .5, .05, pan=-.35)
    if j % 2 == 0: add(bell(c[1 + (j // 2) % 4] + 24, 1.2, .8), t, .028, pan=.35)
    j += 1
add(riser(1.2), 0.0, .12)
def pop(at, g=.16):
    d = .11; t = ta(d); f = 700 + 900 * (t / d)
    add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 34) * np.minimum(1, t / .002), at, g)
for at in (5.85, 7.0, 8.2): pop(at, .15)           # tags PLUIE / VAPEUR / AVERSE
for i in range(4): add(tick(i % 2 == 0), 3.67 + i * .13, .2)   # cases 2x2
for i in range(3): add(tick(), 10.27 + i * .12, .2)
add(shimmer(1.4, 84), 5.3, .05)
# lancer du produit -> impact logo
add(riser(1.7), 13.65, .2)
add(boom(3.0, 30), 15.35, .55)
add(pad([65, 69, 72, 76, 81], 6.0, hi=1800, a=.2, r=2.6), 15.4, .1)
add(sub(41, 3.5, .7), 15.4, .4)
add(shimmer(2.2, 89), 17.85, .06)
for i, n in enumerate([77, 81, 84, 89]): add(bell(n, 2.0), 18.3 + i * .12, .03, pan=(-.3 + i * .2))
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
for at in (1.45, 2.55, 3.65, 5.25, 6.45, 7.65, 8.85, 10.25, 11.45, 12.95): pk('whoosh-short', at, .1)
pk('whoosh', 13.75, .16)                       # le tube part vers la caméra
pk('impact-bass-1', 15.35, .3); pk('impact-bass-2', 16.6, .14)   # flash + atterrissage du tube 3D
pk('sparkle', 17.9, .09); pk('chime', 18.35, .07)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.6 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.2) / np.tanh(1.2) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
