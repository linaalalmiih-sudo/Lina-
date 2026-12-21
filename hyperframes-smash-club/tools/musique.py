"""Bande-son originale de la pub SMASH CLUB (marque inventée, 14 s, 112 BPM), synthétisée avec numpy + bruitages libres (assets/sfx).
Chaque ingrédient qui tombe = un impact sur la grille ; pain du haut = gros drop ; carte de fin."""
import numpy as np, wave, os

SR = 48000; DUR = 14.0; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(112)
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
B = 60 / 112
F = lambda f: (f - 1) / 24
def bass(n, d):
    t = ta(d); return np.tanh(2.2 * np.sin(2 * np.pi * midi(n) * t)) * np.exp(-t * 3) * np.minimum(1, t / .004)
def snare():
    t = ta(.25); return filt(noise(.25), lo=1200, hi=8000) * np.exp(-t * 16) * .9 + np.sin(2 * np.pi * 200 * t) * np.exp(-t * 28) * .5
def clap():
    t = ta(.2); s = np.zeros(len(t))
    for k in range(3): i = int(k * .011 * SR); s[i:] += filt(noise(.2 - k * .011), lo=900, hi=5000)[:len(s) - i] * np.exp(-t[:len(s) - i] * 22)
    return s * .6
def stab(notes, d=.22):
    t = ta(d); s = sum(np.sign(np.sin(2 * np.pi * midi(n) * t)) * .5 + np.sin(2 * np.pi * midi(n) * t) for n in notes)
    return filt(s / len(notes), hi=3200) * np.exp(-t * 9) * np.minimum(1, t / .003)
def thud(f0=70):
    t = ta(.4); ph = 2 * np.pi * np.cumsum(f0 * (1 + 2.5 * np.exp(-t * 40))) / SR
    return np.sin(ph) * np.exp(-t * 9) + filt(noise(.4), hi=900) * np.exp(-t * 30) * .5
def tap():
    t = ta(.06); return np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 90) + filt(noise(.06), lo=3000) * np.exp(-t * 120) * .3
def pop(n):
    t = ta(.18); f = midi(n) * (1 + 1.2 * np.exp(-t * 60)); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 18)
# grille : Em - C - G - D, funk serré
prog = [[40, 64, 67, 71], [36, 64, 67, 72], [43, 62, 67, 71], [38, 62, 66, 69]]
LAND = [14, 38, 60, 82, 104, 124, 142, 156, 180]
t0 = F(14); j = 0
add(riser(.6), 0, .1)
while t0 + j * B / 2 < 13.6:
    t = t0 + j * B / 2; beat = j // 2; bar = beat // 4; c = prog[bar % 4]; end = t >= 11.4
    if not end:
        if j % 2 == 0: add(kick(), t, .32 if beat % 2 == 0 else .2)
        if j % 4 == 2: add(clap(), t, .2); add(snare(), t, .1)
        add(hat(j % 4 == 3), t, .05 if j % 2 else .035, pan=.25 if j % 2 else -.25)
        if j % 8 in (0, 3, 6): add(bass(c[0] - 12 if j % 8 else c[0], B * .45), t, .3)
        if t > F(180) and j % 4 in (1, 3): add(stab(c[1:]), t, .08, pan=.2 if j % 8 < 4 else -.2)
    j += 1
for k, f in enumerate(LAND):
    add(tap(), F(f) - .6, .25, pan=.3); add(pop(76 + k), F(f) - .58, .12)
    add(thud(60 + k * 3), F(f), .38 if k else .3)
add(boom(1.6, 40), F(180), .3)
add(stab([64, 67, 71, 76], .6), F(180), .2)
add(tap(), 10.0, .3); add(pop(88), 10.02, .15)
add(boom(1.8, 44), 11.4, .3); add(stab([64, 67, 71, 76], 1.2), 11.4, .22); add(shimmer(1.8, 88), 11.45, .12)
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
pk('impact-bass-2', F(180), .25); pk('sparkle', F(182), .12); pk('whoosh', 11.25, .2); pk('chime', 11.6, .16)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.0 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.5) / np.tanh(1.5) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
