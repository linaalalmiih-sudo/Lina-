"""Bande-son originale MIRROR 72H Dubaï (37,6 s) : chaleur, mode hijaz, décollage, poursuite, Burj, écran, packshot."""
import numpy as np, wave, os

SR = 48000; DUR = 30.4; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(2072)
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

import subprocess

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
import subprocess
def heat(d):   # souffle chaud + grésillement
    s = filt(noise(d), lo=2500, hi=9000) * .25 + filt(noise(d), lo=60, hi=400) * .6
    return s * fades(d, 1.0, 1.5)
def drone(n, d):
    t = ta(d); f = midi(n)
    s = np.sin(2*np.pi*f*t) + .5*np.sin(2*np.pi*f*2.003*t) + .25*np.sin(2*np.pi*f*3.01*t)
    return filt(s, hi=900) * fades(d, 1.5, 2.0)
# 0-7.5 : plan A, Dubaï au crépuscule, chaleur ; le tube arrive (2.3 s) puis décolle vers le Burj (5 s)
add(heat(18.5), 0, .2); add(drone(38, 18.6), 0, .15); add(drone(45, 18.6), 0, .06, pan=.3)
for i, (t0, n) in enumerate([(0.4, 69), (1.0, 70), (1.5, 66), (3.9, 67), (4.4, 63), (4.9, 62)]):
    add(pluck(n + 12, 1.2), t0, .07, pan=(-.35 if i % 2 else .35))
pk('whoosh', 2.4, .18); add(shimmer(1.8, 81), 3.3, .07)
add(riser(1.6), 4.1, .16); pk('whoosh-cinematic', 6.0, .16)
# 7.5-18.5 : plan B, montée le long du Burj, l'écran s'allume (11.3 s), questions, plongée dans l'écran (18.5 s)
B = 60 / 100; T0 = 7.5
add(boom(2.4, 31), T0, .5); pk('impact-bass-1', T0, .28)
prog = [[38, 62, 66, 69], [39, 63, 67, 70], [36, 60, 63, 67], [38, 62, 66, 69]]
j = 0
while T0 + j * B < 17.3:
    t = T0 + j * B; c = prog[(j // 8) % 4]
    if j % 8 == 0: add(pad(c[1:], B * 8.2, hi=1500, a=.4, r=1.0), t, .07)
    if j % 2 == 0: add(sub(c[0], B * 1.6, 3.5), t, .3)
    add(kick(), t, .3 if j % 2 == 0 else .2)
    if j % 4 == 2: add(filt(noise(.25), lo=1500, hi=7000) * env(.25, .002, .09), t, .16)
    add(hat(), t + B / 2, .04, pan=.25)
    if j % 2 == 1: add(pluck([62, 63, 66, 67, 69, 70, 72, 74][(j * 3) % 8] + 12, .5), t + B * .25, .045, pan=-.3)
    j += 1
for t in (11.33, 11.45, 11.6): add(tick(True), t, .2)                       # l'écran clignote
add(shimmer(2.0, 84), 11.4, .07)
for k, t in enumerate([12.0, 13.15, 14.3]): add(sub(38 + k, .5, 6), t + .55, .25); pk('whoosh-short', t + .55, .1)   # barrés
add(boom(1.6, 40), 15.5, .4)                                                # NOT TODAY.
add(riser(2.0), 16.4, .24); pk('whoosh-cinematic', 18.3, .22)
add(boom(3.2, 30), 18.45, .7); pk('impact-bass-2', 18.45, .35); add(shimmer(2.6, 86), 18.5, .1)
# 18.5-24 : cheveux au ralenti
add(pad([62, 66, 69, 74, 78], 5.6, hi=2200, a=.6, r=2.0), 18.6, .12); add(sub(38, 5.4, .8), 18.6, .25)
for i, n in enumerate([74, 78, 81]): add(bell(n, 2.6), 19.6 + i * 1.2, .03, pan=(-.3 + i * .3))
add(riser(1.2), 22.8, .14)
# 24-30.4 : packshot
add(boom(3.6, 29), 24.05, .6); pk('impact-bass-1', 24.05, .3); pk('sparkle', 25.3, .1); pk('chime', 26.9, .07)
add(pad([50, 57, 62, 66, 69, 74], 6.0, hi=1600, a=.4, r=3.0), 24.05, .1)
for i, n in enumerate([74, 78, 81, 86]): add(bell(n, 2.6), 26.7 + i * .15, .035, pan=(-.3 + i * .2))
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.8 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.2) / np.tanh(1.2) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
