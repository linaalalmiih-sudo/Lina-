"""Bande-son originale de la pub ÉCLAT (marque inventée, 14 s, 70 BPM), synthétisée avec numpy + bruitages libres (assets/sfx).
Goutte / impact / ondes / ingrédients / flacon / CTA diagnostic."""
import numpy as np, wave, os

SR = 48000; DUR = 14.0; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(70)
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
B = 60 / 70
F = lambda f: (f - 1) / 24
def plink(n, d=1.2):
    t = ta(d); f = midi(n) * (1 + .5 * np.exp(-t * 80)); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 5) * np.minimum(1, t / .002)
def bloop(d=.5):
    t = ta(d); f = 420 + 900 * (1 - np.exp(-t * 18)); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
def piano(n, d=2.5):
    t = ta(d); f = midi(n); s = sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (1.2 + h)) / h for h in (1, 2, 3))
    return s * np.minimum(1, t / .004) * fades(d, .004, .4)
# Dmaj9 - Bm9 - Gmaj9 - A6/9
chords = [[50, 66, 69, 73, 76], [47, 62, 66, 69, 73], [43, 62, 66, 69, 71], [45, 61, 64, 66, 71]]
for k, ch in enumerate(chords * 2):
    t = .2 + k * 2 * B
    if t > 13: break
    add(pad(ch[1:], 2 * B + 1.2, hi=2200, a=.8, r=1.0), t, .14 if t < 8.5 else .2)
    add(sub(ch[0], 2 * B, 1.5), t, .12 if t > 2.8 else 0)
mel = [(0.4, 78), (1.3, 81), (2.0, 76), (4.0, 81), (4.9, 83), (5.6, 85), (6.4, 81), (8.6, 85), (9.3, 88), (10.0, 86), (11.0, 81), (11.7, 85)]
for t, n in mel: add(piano(n), t, .1, pan=rng.uniform(-.3, .3))
add(plink(93, .6), F(38), .05)
add(riser(1.0), F(70) - 1.0, .06)
add(plink(86), F(70), .22); add(bloop(), F(70) + .01, .12); add(boom(1.6, 48), F(70), .14)
add(plink(98, .5), F(81), .06); add(plink(91, .6), F(104), .1)
for k in range(9): add(plink(88 + [0, 4, 7, 11, 12, 16, 19, 23, 24][k], .8), F(122) + k * .34, .05, pan=rng.uniform(-.7, .7))
add(shimmer(2.6, 84), F(118), .1)
add(riser(1.4), F(206) - .4, .1); add(boom(2.4, 40), F(236), .2)
add(boom(1.4, 52), F(210), .22); add(bloop(.6), F(210), .1)
for k in range(12): add(plink(rng.integers(90, 100), .3), F(214) + k * .05, .035, pan=rng.uniform(-.8, .8))
add(shimmer(2.2, 86), F(236), .1)
for k in range(10): add(plink(rng.integers(86, 96), .4), F(72) + k * .03, .03, pan=rng.uniform(-.7, .7))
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
pk('whoosh-short', F(52), .08); pk('sparkle', F(236), .1); pk('chime', 10.9, .14)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.4 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.2) / np.tanh(1.2) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
