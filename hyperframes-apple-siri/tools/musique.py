"""Bande-son originale du concept Siri x Final Cut Pro (15 s, 120 BPM) : beat minimal, bruitages d'interface synchronisés."""
import numpy as np, wave, os

SR = 48000; DUR = 15.6; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(1515)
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
def blip(f0, f1, d=.12):
    t = ta(d); f = f0 + (f1 - f0) * (t / d) ** .7
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, .002, d / 3)
def key_click():
    d = .035; t = ta(d)
    return (filt(noise(d), lo=1800, hi=9000) * np.exp(-t * 180) + np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 220) * .4)
def snare():
    d = .22; t = ta(d)
    return filt(noise(d), lo=900, hi=8000) * np.exp(-t * 20) * .8 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * .5
B = 60 / 120
prog = [[45, 64, 69, 72, 76], [41, 65, 69, 72, 77], [43, 62, 67, 71, 74], [40, 64, 67, 71, 76]]
j = 0
while j * B < 11.9:
    t = j * B; c = prog[(j // 4) % 4]
    if j % 4 == 0:
        add(pad(c[1:], B * 4.2, hi=2400, a=.3, r=.6), t, .07)
    if t >= 3.9:
        if j % 2 == 0: add(kick(), t, .3)
        else: add(snare(), t, .12)
        add(sub(c[0], B * .9, 5), t, .22)
        add(hat(), t + B / 2, .045, pan=.25); add(hat(), t + B * .25, .02, pan=-.25)
    if t < 3.9 and j % 2 == 0: add(pluck(c[2 + (j // 2) % 3] + 12, .6), t + B * .5, .05, pan=.2)
    j += 1
# --- bruitages synchronisés
add(blip(500, 1400, .14), .55, .16)
add(whoosh(.5), .62, .12); add(whoosh(.6), .95, .12, pan=.2)
add(shimmer(1.2, 84), 1.05, .05)
for i in range(4): add(key_click(), 2.5 + i * .05, .1)
add(blip(900, 1300, .08), 2.88, .08)
add(riser(.5), 2.75, .12)
add(boom(1.2, 40), 3.22, .35)
add(whoosh(.45, False), 3.9, .14)
for i in range(35): add(key_click(), 4.2 + i * .026, .09 if i % 3 else .12, pan=(-.2 if i % 2 else .2))
add(whoosh(.6), 5.2, .16, pan=-.3)
add(blip(700, 1100, .09), 5.86, .14)
add(tick(), 6.22, .14); add(tick(False), 6.33, .1)
add(whoosh(.5, False), 6.7, .12, pan=.3)
add(tick(), 7.42, .2); add(blip(1200, 800, .06), 7.43, .1)
add(whoosh(.5), 7.56, .16)
add(blip(400, 1600, .18), 8.3, .18); add(shimmer(1.0, 88), 8.34, .06)
add(whoosh(.3, False), 8.72, .1)
add(blip(300, 900, .2), 9.0, .2); add(blip(900, 1250, .12), 9.22, .14)        # émoticône "boing"
add(blip(1500, 2100, .06), 9.6, .12)                                           # clin d'œil
add(riser(.9), 9.15, .18)
add(boom(1.6, 36), 10.05, .45)
for i in range(6): add(tick(i % 2 == 0), 10.45 + i * .07, .08)
add(whoosh(.5), 11.55, .14)
add(shimmer(1.6, 86), 11.95, .07)
add(pad([57, 64, 69, 72, 76, 81], 2.8, hi=2000, a=.05, r=1.8), 12.25, .12)
add(sub(33, 2.5, 1.2), 12.3, .4)
for i, n in enumerate([76, 81, 84, 88]): add(bell(n, 1.8), 12.7 + i * .09, .04, pan=(-.3 + i * .2))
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
pk('whoosh-cinematic', 3.25, .12)
pk('impact-bass-2', 12.3, .3)
pk('sparkle', 11.98, .08); pk('chime', 12.75, .07)
pk('whoosh-short', 8.32, .08)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.2 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.2) / np.tanh(1.2) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
