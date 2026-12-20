"""Musique + bruitages de la pub 3D GLOSS BY K (25,5 s, 112 BPM), synthétisés avec numpy.
Les instants des effets suivent index.html / assets/scene.js.
Sortie : assets/audio/musique.wav (stéréo 48 kHz)."""
import numpy as np, wave, os

SR = 48000
DUR = 25.5
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(72)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'audio', 'musique.wav')
BPM = 112; B = 60 / BPM


def ta(d): return np.arange(int(d * SR)) / SR
def add(sig, at, g=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N: return
    j = min(N, i + len(sig))
    L[i:j] += sig[:j - i] * g * (1 - max(0, pan))
    R[i:j] += sig[:j - i] * g * (1 + min(0, pan))
def midi(n): return 440 * 2 ** ((n - 69) / 12)
def filt(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    if hi: X = X / (1 + (f / hi) ** 4)
    if lo: X = X / (1 + (lo / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X, len(x))
def noise(d): return rng.standard_normal(int(d * SR))
def env(d, a=0.01, r=0.3):
    t = ta(d); e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r); return e

# ---------- instruments ----------
def kick():
    t = ta(.45); f = 48 + 120 * np.exp(-t * 32)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
def hat(): return filt(noise(.06), lo=7000) * env(.06, .001, .015)
def clap(): return filt(noise(.25), lo=900, hi=5000) * env(.25, .002, .06)
def pluck(n, d=.5):
    t = ta(d); f = midi(n)
    return (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .1 * np.sin(6 * np.pi * f * t)) * env(d, .004, .16)
def pad(notes, d):
    t = ta(d); s = np.zeros(len(t))
    for n in notes:
        for det in (-0.08, 0.0, 0.08):
            s += np.sin(2 * np.pi * midi(n + det) * t + det * 9)
    a = np.minimum(1, t / .6) * np.minimum(1, (d - t) / .6)
    return filt(s / (len(notes) * 3), hi=1800) * a
def whoosh(d=.7, up=True):
    n = noise(d); t = ta(d)
    k = t / d if up else 1 - t / d
    lo = filt(n, lo=300, hi=2500); hi = filt(n, lo=2500, hi=9000)
    s = lo * (1 - k) + hi * k
    return s * np.sin(np.pi * t / d) ** 2
def riser(d):
    t = ta(d); f = 300 + 1500 * (t / d) ** 2
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * .3 + filt(noise(d), lo=3000) * .5) * (t / d) ** 2
def ding(n):
    t = ta(1.4); f = midi(n)
    return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)) * env(1.4, .002, .45)
def pop():
    t = ta(.18); f = 300 + 900 * np.exp(-t * 40)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(.18, .001, .05)
def tick(): return filt(noise(.03), lo=2500, hi=8000) * env(.03, .0005, .006)

# ---------- musique ----------
prog = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 66]]  # Am9 Fmaj7 Cmaj7 G
bar = 4 * B
nb = int(DUR / bar) + 1
for b in range(nb):
    add(pad(prog[b % 4], bar + .4), b * bar, .16)
arp = [0, 2, 3, 1, 2, 3, 0, 2]
for b in range(nb):
    ch = prog[b % 4]
    for i in range(8):
        at = b * bar + i * B / 2
        if at > 24.3: break
        g = .055 if at < 4.6 else .08
        add(pluck(ch[arp[i]] + 12, .45), at, g, pan=.3 if i % 2 else -.3)
# beat à partir de l'apparition du tube
t0 = 4.6
k = 0
while t0 + k * B / 2 < 24.4:
    at = t0 + k * B / 2
    calm = 15.8 <= at < 21.55
    if k % 2 == 0: add(kick(), at, .55 if not calm else .25)
    if k % 4 == 2 and not calm: add(clap(), at, .22)
    add(hat(), at + B / 4, .12 if not calm else .06, pan=.4)
    k += 1
# basse
for b in range(nb):
    at = b * bar
    if at < 4.6 or at > 24.4: continue
    t = ta(bar); f = midi(prog[b % 4][0] - 24)
    add(np.tanh(2 * np.sin(2 * np.pi * f * t)) * np.minimum(1, t / .02) * np.exp(-t * .9), at, .14)

# ---------- bruitages ----------
# crayon qui gratte (0.25 → 3.75)
d = 3.5; sc = filt(noise(d), lo=1800, hi=7000)
grain = 0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 9 * ta(d)))
add(sc * grain * np.minimum(1, ta(d) / .1) * np.minimum(1, (d - ta(d)) / .2), .25, .05)
add(riser(1.0), 3.6, .25)
for at, g in [(4.35, .5), (6.55, .55), (11.45, .5), (15.45, .55), (21.35, .45)]:
    add(whoosh(.8), at, g)
add(pop(), 4.78, .5); add(pop(), 4.9, .35); add(pop(), 5.0, .3)
add(ding(84), 5.18, .25); add(ding(91), 5.26, .15)
for at in [7.6, 8.15, 9.0, 12.95, 13.55, 14.15, 14.75, 16.25, 17.5, 18.75]:
    add(pop(), at, .28)
    for j in range(6): add(tick(), at + j * .035, .12)
add(ding(76), 20.1, .3); add(ding(83), 20.15, .2); add(ding(88), 21.8, .25)

# ---------- master ----------
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.2 * SR); fade[-nf:] = np.linspace(1, 0, nf)
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.4) / np.tanh(1.4) * .89
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT, DUR)
