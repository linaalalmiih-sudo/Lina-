"""Musique originale et bruitages de la pub « Comment Gloss by K… » (durée calée sur la voix, 104 BPM). Tout est synthétisé avec numpy.
La musique baisse sous la voix off (instants VO identiques à src/pub/timeline.ts).
Sortie : public/audio/musique.wav (stéréo 48 kHz)."""
import numpy as np, wave, os, json

SR = 48000

BPM = 104
B = 60 / BPM
N = None
rng = np.random.default_rng(72)
ICI = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT_WAV', os.path.join(ICI, '..', 'public', 'audio', 'musique-story.wav'))

_v = json.load(open(os.environ.get('VO_JSON', os.path.join(ICI, '..', 'src', 'story', 'vo.json'))))
VO_D = {f'{int(k):02d}': _v[k]['d'] for k in _v}
VO = [0.4]  # same rule as src/story/Story.tsx: lines follow each other with a 0.3 s gap
for k in sorted(VO_D)[:-1]: VO.append(VO[-1] + VO_D[k] + 0.3)
DUR = VO[-1] + VO_D['10'] + 0.3 + 3.2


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

N = int(SR * DUR)
L = np.zeros(N); R = np.zeros(N)
D = 62; A = 57; Bm = 59; G = 55
prog = [(D, [62, 66, 69, 73]), (Bm, [59, 62, 66, 69]), (G, [55, 59, 62, 66]), (A, [57, 61, 64, 69])]
bar = 4 * B; t = 0.0; i = 0; arp = [0, 7, 12, 16, 12, 7]
while t < DUR:
    root, notes = prog[i % 4]
    add(pad(notes, bar + .3, 1.1), t, .9, -.3)
    for b in range(4):
        tb = t + b * B
        if tb >= DUR - 1.2: break
        full = t >= VO[2]
        add(kick(1.0), tb, .8 if (full or b % 2 == 0) else 0)
        if full and b % 2 == 1: add(clap(), tb, .8, .1)
        add(bass(root - 12, B * .9), tb, .8)
        for h in range(2): add(hat(h == 1 and full), tb + h * B / 2, .6, .4)
        if t >= VO[4]:
            for a in range(2): add(bell(notes[0] + 12 + arp[(b * 2 + a) % 6], .5, .03), tb + a * B / 2, 1, .25 * (-1) ** a)
    t += bar; i += 1
for c in VO[1:]: add(whoosh(.4), c - .4, 1, 0)
for c in VO: add(pop(), c + .05, .8)
add(hit(), VO[4] + 4.0, .5)
for j, n in enumerate([74, 78, 81, 86]): add(bell(n, 1.4, .1), VO[4] + 5.2 + j * .07, 1, (j - 1.5) / 3)
for j, n in enumerate([62, 66, 69, 74, 78]): add(bell(n, 2.2, .09), VO[9] + 3.6 + j * .09, 1, (j - 2) / 3)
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
