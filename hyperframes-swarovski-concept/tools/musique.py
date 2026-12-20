"""Bande-son originale du concept cristal (21 s, 90 BPM), synthétisée avec numpy + bruitages libres (assets/sfx).
0-4 s : nappe cristalline, cloches de verre.  4 / 8 / 12 / 16 s : raccords.  12 s : explosion de cristaux.  16,8 s : révélation, accord final."""
import numpy as np, wave, os

SR = 48000; DUR = 21.0; N = int(DUR * SR)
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
B = 60 / 90
def glass(n, d=2.6):
    t = ta(d); f = midi(n)
    s = np.sin(2*np.pi*f*t) + .5*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*4) + .3*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*9)
    return s * env(d, .002, .9)
# 0 → 4 : intro
add(pad([61, 68, 73, 76], 4.4, hi=2400, a=1.2, r=.6), 0, .32)
add(shimmer(3.0, 85), 0.2, .18)
for k, n in enumerate([85, 92, 97, 88, 85, 92, 97, 100]):
    add(glass(n, 2.0), 0.4 + k * B / 2, .07, pan=(-.4 if k % 2 else .4))
add(riser(1.6), 2.45, .25)
# 4 → 12 : plans vidéo, pulsation feutrée
chords = [[49, 61, 64, 68, 73], [45, 57, 61, 64, 69], [52, 64, 68, 71, 76], [47, 59, 63, 66, 71]]
for c in range(4):
    add(pad(chords[c][1:], 2 * 4 * B / 2 + .3, hi=2200, a=.25, r=.4), 4 + c * 2.0, .26)
    add(sub(chords[c][0] - 12, 1.6, 1.4), 4 + c * 2.0, .32)
j = 0
while 4 + j * B / 2 < 11.9:
    tt0 = 4 + j * B / 2
    if j >= 6 and j % 2 == 0: add(kick(), tt0, .32)
    if j >= 6: add(hat(j % 4 == 3), tt0 + (B / 4 if j % 2 else 0), .05, pan=.25)
    c = chords[min(3, int((tt0 - 4) / 2.0))]
    add(glass(c[1 + j % 4] + 24, 1.4), tt0, .05, pan=(-.35 if j % 2 else .35))
    j += 1
add(riser(1.8), 10.2, .35)
# 12 : explosion
add(boom(3.0, 30), 12.0, .85)
add(shimmer(2.6, 88), 12.02, .3)
add(crackle(3.0, 60), 12.05, .07)
add(pad([45, 57, 64, 69, 73], 4.2, hi=2600, a=.2, r=.8), 12.0, .3)
j = 0
while 12 + j * B / 2 < 15.6:
    tt0 = 12 + j * B / 2
    if j % 2 == 0: add(kick(), tt0, .34)
    add(hat(j % 4 == 3), tt0 + (B / 4 if j % 2 else 0), .05, pan=-.2)
    add(glass([81, 85, 88, 93][j % 4] + 12, 1.2), tt0, .05, pan=(.3 if j % 2 else -.3))
    j += 1
# 16 → 21 : révélation
add(pad([49, 61, 68, 73, 76, 80], 5.0, hi=3000, a=.4, r=1.8), 16.0, .38)
add(sub(37, 3.0, .9), 16.0, .35)
for k, n in enumerate([73, 80, 85, 88, 92, 97]):
    add(glass(n, 3.2), 16.8 + k * .09, .07, pan=(k / 3 - .8))
add(shimmer(3.2, 85), 16.85, .25)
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
pk('sparkle', 1.0, .12)
pk('whoosh-cinematic', 4.0, .25); pk('impact-bass-1', 4.0, .3); pk('chime', 4.05, .22)
pk('whoosh', 7.95, .2); pk('sparkle', 8.3, .1)
pk('riser', 11.95, .2, cut=2.5); pk('impact-bass-2', 12.0, .5)
pk('whoosh', 15.95, .22)
pk('chime', 16.8, .35); pk('sparkle', 17.0, .14)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.8 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.5) / np.tanh(1.5) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
