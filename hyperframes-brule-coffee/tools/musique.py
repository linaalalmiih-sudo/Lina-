"""Bande-son originale de la pub BRÛLÉ (marque inventée, 15 s, 88 BPM), synthétisée avec numpy + bruitages libres (assets/sfx).
Chute / gobelet / ruban de caramel / plan serré / livre-menu et CTA."""
import numpy as np, wave, os

SR = 48000; DUR = 16.0; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(88)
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
B = 60 / 88
F = lambda f: (f - 1) / 24
def rhodes(notes, d, g=1.0):
    t = ta(d); s = np.zeros(len(t))
    for n in notes:
        f = midi(n); s += (np.sin(2 * np.pi * f * t + 1.2 * np.sin(2 * np.pi * f * t) * np.exp(-t * 3)) ) * np.exp(-t * 1.6)
    return s / len(notes) * np.minimum(1, t / .005) * fades(d, .005, .3)
def clink(n=96):
    t = ta(.5); f = midi(n)
    return (np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * f * 2.41 * t) + .4 * np.sin(2 * np.pi * f * 3.93 * t)) * np.exp(-t * 14)
def bass(n, d):
    t = ta(d); return np.tanh(1.3 * np.sin(2 * np.pi * midi(n) * t)) * np.exp(-t * 2.2) * np.minimum(1, t / .01)
def snare():
    t = ta(.25); return filt(noise(.25), lo=900, hi=6000) * np.exp(-t * 18) * .8 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * .4
def pour(d):
    t = ta(d); bl = np.zeros(len(t))
    for k in range(int(d * 45)):
        i = rng.integers(0, len(t) - 2400); fr = rng.uniform(500, 1400); tt = np.arange(2400) / SR
        bl[i:i + 2400] += np.sin(2 * np.pi * fr * (1 + 3 * tt) * tt) * np.exp(-tt * 60) * rng.uniform(.2, 1)
    return (filt(noise(d), lo=300, hi=2500) * .5 + bl * .6) * fades(d, .15, .4)
def swish(d=.35):
    t = ta(d); return filt(noise(d), lo=2000, hi=9000) * np.sin(np.pi * t / d) ** 2
# accords chauds : Fmaj9, Em7, Dm9, Cmaj9
chords = [[41, 64, 67, 69, 72], [40, 62, 67, 71, 74], [38, 60, 64, 65, 69], [36, 59, 64, 67, 71]]
add(pad([64, 67, 69, 72], 2.2, hi=1800, a=.6, r=.5), 0, .2)
for k, n in enumerate([84, 79, 88]): add(clink(n), F([20, 34, 46][k]), .12, pan=k - 1)
add(riser(.7), F(44) - .7, .12)
t0 = F(48); j = 0
while t0 + j * B < 14.9:
    t = t0 + j * B; c = chords[(j // 4) % 4]; last = t > F(300)
    if j % 4 == 0:
        add(rhodes(c[1:], 4 * B + .2), t, .22)
        add(bass(c[0] - 12 if not last else c[0], 4 * B), t, .26 if not last else .14)
    if not last:
        add(kick(), t, .3); add(hat(False), t + B / 2, .06, pan=.3); add(hat(False), t + B * .75, .03, pan=-.3)
        if j % 2 == 1: add(snare(), t, .14)
    else:
        add(hat(False), t + B / 2, .03, pan=.3)
    j += 1
add(boom(1.2, 46), F(60), .25)
for f in [70, 96, 120, 236, 252]: add(clink(rng.integers(86, 98)), F(f), .09, pan=rng.uniform(-.6, .6))
add(pour(F(178) - F(138)), F(138), .22)
add(boom(1.0, 55), F(150), .3)
for k in range(10): add(filt(noise(.06), lo=800, hi=4000) * env(.06, .001, .02), F(150) + k * .045, .1, pan=rng.uniform(-.7, .7))
add(swish(.5), F(214), .16)
add(swish(.4), F(302), .12); add(swish(.4), F(318), .1, pan=.2)  # pages
add(shimmer(2.0, 84), F(312), .16)
for k, n in enumerate([72, 76, 79, 84]): add(clink(n + 12), F(316) + k * .09, .05, pan=k / 2 - .75)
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
pk('whoosh', F(52), .2); pk('whoosh-short', F(140), .16); pk('whoosh', F(286), .22); pk('chime', F(312), .16)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.2 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.4) / np.tanh(1.4) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
