"""Bande-son originale MIRROR 72H Dubaï (37,6 s) : chaleur, mode hijaz, décollage, poursuite, Burj, écran, packshot."""
import numpy as np, wave, os

SR = 48000; DUR = 37.6; N = int(DUR * SR)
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
def heat(d):   # grésillement de chaleur + souffle chaud
    s = filt(noise(d), lo=2500, hi=9000) * .25 + filt(noise(d), lo=60, hi=400) * .6
    return s * fades(d, 1.0, 1.5)
def drone(n, d):
    t = ta(d); f = midi(n)
    s = np.sin(2*np.pi*f*t) + .5*np.sin(2*np.pi*f*2.003*t) + .25*np.sin(2*np.pi*f*3.01*t)
    return filt(s, hi=900) * fades(d, 1.5, 2.0)
add(heat(26.0), 0, .22); add(drone(38, 26.5), 0, .16); add(drone(45, 26.5), 0, .07, pan=.3)
HIJ = [62, 63, 66, 67, 69, 70, 72, 74]
for i, (t0, n) in enumerate([(0.6, 69), (1.4, 70), (2.0, 66), (2.9, 67), (3.6, 63), (4.3, 62)]):
    add(pluck(n + 12, 1.2), t0, .07, pan=(-.35 if i % 2 else .35))
pk('whoosh', 1.85, .16); pk('whoosh-short', 3.75, .14); pk('whoosh-short', 5.3, .1)
add(shimmer(2.0, 81), 5.0, .07)                                   # le tube apparaît
add(riser(1.8), 6.1, .2); pk('riser', 7.9, .14)                   # décollage
B = 60 / 100; T0 = 7.9
add(boom(2.4, 31), T0, .55); pk('impact-bass-1', T0, .3)
prog = [[38, 62, 66, 69], [39, 63, 67, 70], [36, 60, 63, 67], [38, 62, 66, 69]]
j = 0
while T0 + j * B < 25.6:
    t = T0 + j * B; c = prog[(j // 8) % 4]
    if j % 8 == 0: add(pad(c[1:], B * 8.2, hi=1500, a=.4, r=1.0), t, .07)
    if j % 2 == 0: add(sub(c[0], B * 1.6, 3.5), t, .32)
    add(kick(), t, .3 if j % 2 == 0 else .2)
    if j % 4 == 2: add(filt(noise(.25), lo=1500, hi=7000) * env(.25, .002, .09), t, .16)
    add(hat(), t + B / 2, .04, pan=.25)
    if j % 2 == 1: add(pluck(HIJ[(j * 3) % 8] + 12, .5), t + B * .25, .045, pan=-.3)
    j += 1
pk('whoosh-cinematic', 10.6, .16)                                 # frôlement de la tour de verre
add(riser(2.4), 11.8, .12); pk('whoosh', 14.2, .14)               # orbite 360°
pk('whoosh-short', 15.0, .16); add(whoosh(1.2, up=False), 15.0, .2)  # plongée
add(whoosh(1.0, up=True), 16.9, .22)                              # remontée
add(boom(3.0, 29), 19.0, .55); add(pad([50, 57, 62, 66, 69], 6.5, hi=1700, a=.5, r=2.0), 19.0, .1)   # le Burj
for k, t in enumerate([20.4, 21.6, 22.8]): add(tick(True), t, .25); add(sub(38 + k, .5, 6), t, .25)
add(boom(1.6, 40), 24.0, .4)                                      # NOT TODAY.
add(riser(1.6), 24.1, .22); pk('whoosh-cinematic', 25.6, .2)
add(boom(3.2, 30), 25.68, .7); pk('impact-bass-2', 25.68, .35); add(shimmer(2.6, 86), 25.7, .1)   # le tube entre dans l'écran
add(pad([62, 66, 69, 74, 78], 5.6, hi=2200, a=.6, r=2.0), 25.9, .12); add(sub(38, 5.4, .8), 25.9, .25)   # cheveux au ralenti
for i, n in enumerate([74, 78, 81]): add(bell(n, 2.6), 27.0 + i * 1.2, .03, pan=(-.3 + i * .3))
add(riser(1.2), 30.2, .14)
add(boom(3.6, 29), 31.4, .6); pk('impact-bass-1', 31.4, .3); pk('sparkle', 32.6, .1); pk('chime', 34.2, .07)   # packshot
add(pad([50, 57, 62, 66, 69, 74], 6.0, hi=1600, a=.4, r=3.0), 31.4, .1)
for i, n in enumerate([74, 78, 81, 86]): add(bell(n, 2.6), 34.0 + i * .15, .035, pan=(-.3 + i * .2))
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
