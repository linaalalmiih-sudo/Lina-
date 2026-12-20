"""Musique originale et bruitages de la pub GlossbyK (24,5 s, 110 BPM). Tout est synthétisé avec numpy.
La musique baisse sous la voix off (instants VO identiques à src/pub/timeline.ts).
Sortie : public/audio/musique.wav (stéréo 48 kHz)."""
import numpy as np, wave, os, json

SR = 48000
DUR = 24.5
N = int(SR * DUR)
BPM = 110
B = 60 / BPM
rng = np.random.default_rng(72)
ICI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ICI, '..', 'public', 'audio', 'musique.wav')
VO = [0.3, 3.5, 6.2, 9.9, 13.9, 18.7]
VO_D = json.load(open(os.path.join(ICI, '..', 'src', 'pub', 'vo.json')))

L = np.zeros(N); R = np.zeros(N)
def ta(d): return np.arange(int(d * SR)) / SR
def add(sig, at, g=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N or i + len(sig) <= 0: return
    j = min(N, i + len(sig))
    L[i:j] += sig[:j - i] * g * (1 - max(0, pan))
    R[i:j] += sig[:j - i] * g * (1 + min(0, pan))
def midi(n): return 440 * 2 ** ((n - 69) / 12)
def lp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (f / fc) ** 4), len(x))
def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (fc / np.maximum(f, 1)) ** 4), len(x))
def noise(d): return rng.standard_normal(int(d * SR))

# ---------- instruments ----------
def kick(g=1):
    t = ta(.4); f = 45 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) * g
def clap():
    t = ta(.25); return hp(noise(.25), 900) * np.exp(-t * 22) * .35
def hat(o=False):
    t = ta(.3 if o else .06); return hp(noise(len(t) / SR), 7000) * np.exp(-t * (12 if o else 70)) * .18
def pad(notes, d, bright=1.0):
    t = ta(d); s = np.zeros(len(t))
    for n in notes:
        for det in (-.07, .07):
            s += np.sign(np.sin(2 * np.pi * midi(n + det) * t)) * .5 + np.sin(2 * np.pi * midi(n + det) * t)
    s = lp(s, 900 * bright)
    env = np.minimum(1, t / .4) * np.minimum(1, (d - t) / .5)
    return s * env * .035
def bass(n, d):
    t = ta(d); s = np.sin(2 * np.pi * midi(n) * t) + .3 * np.sin(4 * np.pi * midi(n) * t)
    return s * np.minimum(1, t / .01) * np.exp(-t * 2.2) * .28
def bell(n, d=1.2, g=.12):
    t = ta(d); f = midi(n)
    s = np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 4)
    return s * np.exp(-t * 3) * g
def whoosh(d=.5, up=True, g=.35):
    t = ta(d); x = noise(d)
    env = (t / d) ** 2 if up else (1 - t / d) ** 2
    return hp(lp(x, 4000), 300) * env * g
def tick(): t = ta(.03); return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 200) * .12
def pop(): t = ta(.12); f = 300 + 900 * np.exp(-t * 40); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30) * .25
def hit():
    t = ta(1.2); s = kick(1.4)
    s = np.concatenate([s, np.zeros(len(t) - len(s))]) + lp(noise(1.2), 200) * np.exp(-t * 3) * .5
    return s
def thunder():
    t = ta(2.5); return lp(noise(2.5), 140) * (np.exp(-t * 1.5) * (1 + .6 * np.sin(t * 9))) * .9

# ---------- music ----------
D = 62; A = 57; Bm = 59; G = 55; Fs = 54; E = 52
prog_major = [(D, [62, 66, 69, 73]), (Bm, [59, 62, 66, 69]), (G, [55, 59, 62, 66]), (A, [57, 61, 64, 69])]
prog_storm = [(Bm, [59, 62, 66]), (G, [55, 59, 62]), (E, [52, 55, 59]), (Fs, [54, 58, 61])]
bar = 4 * B
t = 0.0; i = 0
while t < DUR:
    storm = 3.4 <= t < 9.8
    groove = t >= 9.8
    root, notes = (prog_storm if storm else prog_major)[i % 4]
    add(pad(notes, bar + .3, .6 if storm else 1.2), t, 1.0, -.3)
    add(pad([n + 12 for n in notes[:2]], bar + .3, .8), t, .5, .3)
    for b in range(4):
        tb = t + b * B
        if tb >= DUR - .8: break
        if t >= 1.0:
            add(kick(1.1 if storm else 1.0), tb, .9 if (storm or groove) or b % 2 == 0 else 0)
        if groove or storm:
            if b % 2 == 1: add(clap(), tb, 1, .1)
            add(bass(root - 24 + 12, B * .9), tb, 1)
            add(bass(root - 24 + 12, B * .4), tb + B / 2, .6)
        for h in range(2):
            add(hat(h == 1 and groove), tb + h * B / 2, .8 if t > .5 else .3, .4)
    t += bar; i += 1

# ---------- sound effects ----------
for c in (3.4, 6.1, 9.8, 13.8, 18.5):
    add(whoosh(.45), c - .45, 1, 0)
for j in range(12): add(tick(), .4 + j * .1)
add(bell(81, 1.4, .18), 1.6); add(pop(), 2.1)
r = hp(lp(noise(6.6), 6000), 1500) * .08
r *= np.minimum(1, ta(6.6) / .5) * np.minimum(1, (6.6 - ta(6.6)) / .6)
add(r, 3.4, 1, -.2); add(r[::-1], 3.4, .7, .2)
add(thunder(), 5.9, .7)
add(hit(), 6.3, .8); add(hit(), 7.1, .8)
add(whoosh(.4, True, .25), 8.0, 1, .3)
add(pop(), 9.8)
for j, n in enumerate([74, 78, 81, 86]): add(bell(n, 1.0, .08), 10.8 + j * .07, 1, (j - 1.5) / 3)
for c in (12.3, 12.6, 12.9): add(pop(), c)
for c in (16.1, 16.7, 17.1): add(pop(), c)
for j in range(11): add(tick(), 17.0 + j * .1)
add(bell(81, 1.4, .18), 18.1)
add(whoosh(.6, True, .4), 17.9)
for j, n in enumerate([62, 66, 69, 74, 78]): add(bell(n, 2.0, .09), 20.1 + j * .09, 1, (j - 2) / 3)
add(pop(), 22.7)

# ---------- duck under the voice, fade out ----------
tt = np.arange(N) / SR
duck = np.ones(N)
for s, k in zip(VO, sorted(VO_D)):
    e = s + VO_D[k]
    m = (tt > s - .1) & (tt < e + .1)
    duck[m] = .45
duck = np.convolve(duck, np.ones(4800) / 4800, mode='same')
fade = np.minimum(1, (DUR - tt) / 1.2)
L *= duck * fade; R *= duck * fade
st = np.stack([L, R], 1)
st /= np.max(np.abs(st)) / .6
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype('<i2').tobytes())
print('ok', OUT)
