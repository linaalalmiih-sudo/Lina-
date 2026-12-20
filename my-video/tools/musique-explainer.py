"""Musique originale et bruitages de la pub explicative GlossbyK (42,5 s, 100 BPM). Tout est synthétisé avec numpy.
La musique baisse sous la voix off (instants VO identiques à src/pub/timeline.ts).
Sortie : public/audio/musique.wav (stéréo 48 kHz)."""
import numpy as np, wave, os, json

SR = 48000
DUR = 42.5
N = int(SR * DUR)
BPM = 100
B = 60 / BPM
rng = np.random.default_rng(72)
ICI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ICI, '..', 'public', 'audio', 'musique-explainer.wav')
VO = [0.4, 3.4, 6.3, 11.9, 17.5, 21.5, 24.3, 29.7, 35.8]  # = src/explainer/timeline.ts
VO_D = json.load(open(os.path.join(ICI, '..', 'src', 'explainer', 'vo.json')))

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

# ---------- music : light, warm, groovy ----------
D = 62; A = 57; Bm = 59; G = 55; E = 52; Fs = 54
prog_light = [(D, [62, 66, 69, 73]), (Bm, [59, 62, 66, 69]), (G, [55, 59, 62, 66]), (A, [57, 61, 64, 69])]
prog_q = [(Bm, [59, 62, 66]), (G, [55, 59, 62]), (E, [52, 55, 59]), (Fs, [54, 58, 61])]
bar = 4 * B
t = 0.0; i = 0
arp = [0, 7, 12, 16, 12, 7]
while t < DUR:
    why = 6.0 <= t < 11.6
    root, notes = (prog_q if why else prog_light)[i % 4]
    add(pad(notes, bar + .3, .7 if why else 1.1), t, 1.0, -.3)
    add(pad([n + 12 for n in notes[:2]], bar + .3, .8), t, .45, .3)
    for b in range(4):
        tb = t + b * B
        if tb >= DUR - 1.0: break
        full = t >= 11.6 and not (35.2 <= t < 36.2)
        add(kick(1.0), tb, .85 if (full or b % 2 == 0) and t >= .4 else 0)
        if full and b % 2 == 1: add(clap(), tb, .9, .1)
        if t >= 3.4:
            add(bass(root - 12, B * .9), tb, .9)
            if full: add(bass(root - 12, B * .4), tb + B / 2, .5)
        for h in range(2):
            add(hat(h == 1 and full), tb + h * B / 2, .7 if t > .4 else .25, .4)
        if t >= 17.2 and t < 35:
            for a in range(2):
                add(bell(notes[0] + 12 + arp[(b * 2 + a) % 6], .5, .035), tb + a * B / 2, 1, .25 * (-1) ** a)
    t += bar; i += 1

# ---------- sound effects ----------
for c in (6.0, 11.6, 17.2, 29.4, 35.2):
    add(whoosh(.45), c - .45, 1, 0)
add(pop(), 0.6); add(pop(), 0.75); add(pop(), 0.9)
add(whoosh(.3, False, .3), 2.3, 1, .2); add(hit(), 2.45, .5)
add(whoosh(.5, True, .2), 3.3, 1, -.3)
r = hp(lp(noise(2.6), 6000), 1500) * .06
r *= np.minimum(1, ta(2.6) / .4) * np.minimum(1, (2.6 - ta(2.6)) / .5)
add(r, 3.6, 1, -.2)
for j in range(14): add(tick(), 4.1 + j * .09)
add(pop(), 6.25); add(bell(69, 1.2, .14), 6.3)
for j in range(14): add(pop(), 7.8 + j * .18, .35, ((j % 3) - 1) / 2)
add(hit(), 12.0, .6)
add(whoosh(1.4, True, .25), 13.6)
for j, n in enumerate([74, 78, 81, 86]): add(bell(n, 1.2, .08), 15.0 + j * .07, 1, (j - 1.5) / 3)
add(pop(), 15.0); add(pop(), 15.2)
for c in (17.7, 21.6, 24.4): add(pop(), c); add(whoosh(.35, True, .2), c - .35)
for c in (20.9, 23.9, 28.6): add(bell(81, 1.0, .12), c)
for j in range(16): add(tick(), 25.5 + j * .1)
rain = hp(lp(noise(5.0), 7000), 1800) * .05
rain *= np.minimum(1, ta(5.0) / .6) * np.minimum(1, (5.0 - ta(5.0)) / .6)
add(rain, 30.6, 1, -.1)
for j in range(18): add(tick(), 31.0 + j * .1)
add(bell(86, 1.6, .14), 32.8)
add(hit(), 35.4, .7)
for j, n in enumerate([62, 66, 69, 74, 78]): add(bell(n, 2.2, .09), 35.5 + j * .09, 1, (j - 2) / 3)
add(pop(), 38.5)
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
