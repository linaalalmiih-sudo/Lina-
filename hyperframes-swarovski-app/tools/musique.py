"""Bande-son originale du concept « appli » cristal (27 s, 100 BPM), synthétisée avec numpy + bruitages libres (assets/sfx).
Intro / recherche / profil / plan vidéo / message / produit 3D / boutique / écrin / final : un raccord sur chaque coupe."""
import numpy as np, wave, os

SR = 48000; DUR = 27.0; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(1895)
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
def glass(n, d=2.6):
    t = ta(d); f = midi(n)
    s = np.sin(2*np.pi*f*t) + .5*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*4) + .3*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*9)
    return s * env(d, .002, .9)
CUTS = [2.3, 4.7, 7.5, 11.1, 13.9, 17.3, 19.7, 23.3, 24.6]
# 0 → 2.3 : intro, éclat + logo
add(pad([61, 68, 73, 76], 2.8, hi=2400, a=.3, r=.6), 0, .3)
add(shimmer(2.0, 85), 0.8, .22)
add(boom(1.8, 34), 0.8, .45)
for k, n in enumerate([85, 92, 97, 100]): add(glass(n, 1.8), 0.85 + k * .08, .06, pan=(k / 2 - .75))
add(riser(1.0), 1.3, .2)
# 2.3 → 23.3 : groove (100 BPM), accords tous les 4 temps
chords = [[49, 61, 64, 68, 73], [45, 57, 61, 64, 69], [52, 64, 68, 71, 76], [47, 59, 63, 66, 71]]
j = 0
while 2.3 + j * B < 23.25:
    t0 = 2.3 + j * B; c = chords[(j // 4) % 4]
    if j % 4 == 0:
        add(pad(c[1:], 4 * B + .3, hi=2000, a=.08, r=.3), t0, .2)
        add(sub(c[0] - 12, 4 * B, 1.2), t0, .3)
    add(kick(), t0, .36 if j % 2 == 0 else .26)
    add(hat(False), t0 + B / 2, .06, pan=.25)
    if j % 2 == 1: add(filt(noise(.18), lo=1200, hi=7000) * env(.18, .001, .05), t0, .12, pan=-.1)  # clap
    add(glass(c[1 + j % 4] + 24, 1.0), t0 + (B / 2 if j % 3 == 2 else 0), .045, pan=(-.35 if j % 2 else .35))
    j += 1
# frappe clavier
for k in range(9): add(tick(k % 2 == 0), 3.0 + k * .07, .12, pan=.2)
add(tick(True), 4.3, .25); add(tick(False), 6.75, .2)
# bulles de message
for at, n in [(11.35, 88), (11.6, 92), (12.3, 97)]: add(pluck(n, .6), at, .25)
# puces produit
for k, at in enumerate([15.0, 15.3, 15.6]): add(glass(92 + k * 5, 1.2), at, .1)
# boutique qui sort du sol
add(boom(1.2, 40), 17.55, .3)
add(riser(1.25), 23.3, .3)
# 24.6 : final
add(boom(2.6, 30), 24.6, .7)
add(pad([49, 61, 68, 73, 76, 80], 2.6, hi=3000, a=.05, r=1.4), 24.6, .36)
add(shimmer(2.4, 85), 24.62, .25)
for k, n in enumerate([73, 80, 85, 88, 92, 97]): add(glass(n, 2.4), 24.65 + k * .08, .065, pan=(k / 3 - .8))
SFX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'sfx')
def real(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(SFX, name + '.mp3'), '-f', 's16le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<i2').reshape(-1, 2) / 32768.0
def place(name, peak_at, g, peak_in_file, cut=None):
    a = real(name)
    if cut: a = a[:int(cut * SR)] * np.minimum(1, (cut - np.arange(int(cut * SR))[:, None] / SR) / 0.15)
    i = int((peak_at - peak_in_file) * SR)
    if i < 0: a = a[-i:]; i = 0
    j = min(N, i + len(a)); L[i:j] += a[:j - i, 0] * g; R[i:j] += a[:j - i, 1] * g
PEAK = {'whoosh-cinematic': 2.5, 'whoosh': .16, 'whoosh-short': .16, 'impact-bass-1': .07, 'impact-bass-2': .12, 'riser': 2.46, 'sparkle': .03, 'chime': .42}
pk = lambda n, at, g, cut=None: place(n, at, g, PEAK[n], cut)
pk('chime', 0.85, .25); pk('sparkle', 1.0, .12)
pk('whoosh', 2.0, .22)
for at in [4.7, 11.1, 13.9, 17.3, 19.7]: pk('whoosh-short', at, .22)
pk('whoosh-cinematic', 7.5, .2); pk('sparkle', 7.6, .1)
pk('sparkle', 12.35, .1); pk('sparkle', 14.4, .12); pk('sparkle', 20.4, .1)
pk('impact-bass-1', 13.9, .2); pk('impact-bass-2', 24.6, .45); pk('chime', 24.65, .3)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.6 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.5) / np.tanh(1.5) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
