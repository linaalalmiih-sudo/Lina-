"""Bande-son originale du survol de la villa (14 s, 104 BPM), synthétisée avec numpy + bruitages libres.
Ambiance d'été : nappes chaudes, guitare légère, oiseaux, clapotis, vent au passage du drone."""
import numpy as np, wave, os

SR = 48000; DUR = 14.0; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(3728)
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
B = 60 / 104
F = lambda f: (f - 1) / 24
def epiano(n, d=1.8):
    t = ta(d); f = midi(n)
    return (np.sin(2 * np.pi * f * t + 1.0 * np.sin(2 * np.pi * f * 14 * t) * np.exp(-t * 9)) + .25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 1.6) * np.minimum(1, t / .004)
def bird(at, g):
    d = rng.uniform(.08, .16); t = ta(d); f0 = rng.uniform(2600, 4200)
    f = f0 + rng.uniform(600, 1500) * np.sin(np.pi * t / d) * rng.choice((-1, 1))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 2
    add(s, at, g, pan=rng.uniform(-.7, .7))
def lap(d=.7):
    t = ta(d); return filt(noise(d), lo=200, hi=1600) * (np.sin(np.pi * t / d) ** 3) * (1 + .5 * np.sin(2 * np.pi * 5 * t))
prog = [[48, 60, 64, 67, 71], [45, 57, 60, 64, 67], [41, 57, 60, 64, 69], [43, 55, 59, 62, 67]]
j = 0
while j * B < 13.2:
    t = .05 + j * B; c = prog[(j // 4) % 4]
    if j % 4 == 0:
        for k, nn in enumerate(c[1:]): add(epiano(nn, 2.4), t + k * .014, .06, pan=(k - 1.5) * .25)
        add(sub(c[0], B * 3.6, 1.4), t, .22)
    if j % 2 == 1: add(epiano(c[2 + (j // 2) % 3] + 12, .8), t + B / 2, .03, pan=.35)
    if t > 3.4:
        add(kick(), t, .26 if j % 2 == 0 else .15)
        add(hat(), t + B / 2, .045, pan=.3)
        if j % 4 == 3: add(hat(True), t + B * .75, .03, pan=-.3)
    j += 1
add(pad([60, 64, 67, 71, 74], 14.0, hi=1600, a=2.0, r=2.5), 0, .06)
# oiseaux, eau, vent
for k in range(26):
    at = rng.uniform(.2, 13.4); [bird(at + i * rng.uniform(.12, .2), .05) for i in range(rng.integers(1, 4))]
for k in range(9): add(lap(rng.uniform(.5, .9)), F(170) + k * .45, .08, pan=rng.uniform(-.4, .4))
w_ = filt(noise(14.0), lo=150, hi=900); tt = ta(14.0)
add(w_ * (.25 + .2 * np.sin(2 * np.pi * tt / 7)) * fades(14.0, 1.5, 2), 0, .1)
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
pk('whoosh-cinematic', F(120), .1); pk('whoosh', F(185), .1); pk('whoosh', F(255), .09); pk('whoosh-short', F(300), .08)
pk('chime', F(320), .08)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.5 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.2) / np.tanh(1.2) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
