"""Bande-son originale de la pub MAISON OLIVE (restaurant inventé, 13 s, 96 BPM), synthétisée avec numpy + bruitages libres (assets/sfx).
Guitare pincée et contrebasse façon bistrot ; chaque élément posé sur la table a son petit son."""
import numpy as np, wave, os

SR = 48000; DUR = 13.0; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(96)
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
B = 60 / 96
F = lambda f: (f - 1) / 24
def guit(n, d=1.2):
    # corde pincée (Karplus-Strong)
    f = midi(n); p = int(SR / f); buf = rng.uniform(-1, 1, p); out = np.zeros(int(d * SR))
    for i in range(len(out)):
        out[i] = buf[i % p]; buf[i % p] = .5 * (buf[i % p] + buf[(i + 1) % p]) * .996
    return filt(out, hi=4500) * fades(d, .002, .2)
def dbass(n, d):
    t = ta(d); f = midi(n); return (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3) * np.minimum(1, t / .01)
def clink(n=96, d=.8):
    t = ta(d); f = midi(n)
    return (np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * f * 2.76 * t) + .3 * np.sin(2 * np.pi * f * 5.4 * t)) * np.exp(-t * 6)
def thock(d=.25):
    t = ta(d); return np.sin(2 * np.pi * 180 * t * (1 + np.exp(-t * 50))) * np.exp(-t * 25) + filt(noise(d), hi=1500) * np.exp(-t * 40) * .4
def cloth(d=.5):
    t = ta(d); return filt(noise(d), lo=1500, hi=7000) * np.sin(np.pi * t / d) ** 2
def match(d=.6):
    t = ta(d); return filt(noise(d), lo=800, hi=6000) * np.exp(-t * 6) * (1 + 2 * np.exp(-t * 40))
def brush(): t = ta(.18); return filt(noise(.18), lo=3000, hi=9000) * np.exp(-t * 20)
# Am7 - D9 - Gmaj7 - Cmaj7 (valse lente en 4)
prog = [[45, 57, 64, 67, 72], [38, 54, 60, 64, 69], [43, 55, 62, 66, 71], [36, 55, 59, 64, 67]]
j = 0
while j * B < 12.0:
    t = .1 + j * B; c = prog[(j // 4) % 4]
    if j % 4 == 0: add(dbass(c[0], B * 1.8), t, .22)
    if j % 4 == 2: add(dbass(c[0] + 7, B * 1.8), t, .16)
    arp = c[1:] + [c[2] + 12]
    add(guit(arp[(j * 3) % len(arp)], 1.4), t, .13, pan=-.25); add(guit(arp[(j * 3 + 2) % len(arp)], 1.2), t + B / 2, .09, pan=.25)
    if t > F(60): add(brush(), t + B / 2, .05, pan=.4); add(brush(), t, .03, pan=-.4)
    j += 1
add(cloth(1.2), F(8), .15)
for f in (62, 68): add(thock(), F(f), .25); add(clink(91, .5), F(f), .05)
for f in (80, 84): add(cloth(.35), F(f) - .15, .08)
for f in (88, 92, 94, 98): add(clink(100, .4), F(f), .06, pan=rng.uniform(-.5, .5))
for k, f in enumerate((118, 123)): add(clink(98 + 3 * k, 1.4), F(f), .14, pan=.3 - .6 * k)
add(thock(), F(134), .2); add(match(), F(146), .2); add(crackle(.6, 40), F(147), .12)
t_ = ta(F(138) - F(113)); gl_ = np.zeros(len(t_))
for k in range(int(len(t_) / SR * 38)):
    i = rng.integers(0, len(t_) - 2400); fr = rng.uniform(350, 900); tt = np.arange(2400) / SR
    gl_[i:i + 2400] += np.sin(2 * np.pi * fr * (1 + 2 * tt) * tt) * np.exp(-tt * 50) * rng.uniform(.2, 1)
add((filt(noise(len(t_) / SR), lo=250, hi=2200) * .4 + gl_ * .5) * fades(len(t_) / SR, .08, .3), F(113), .2)
for k in range(8): add(brush(), F(238) + k * .09, .04, pan=rng.uniform(-.5, .5))
for k, f in enumerate((174, 180)): add(thock(.35), F(f), .28); add(clink(84 + k * 2, 1.2), F(f), .1)
add(guit(76, 2), F(220), .2); add(guit(79, 2), F(224), .18); add(guit(84, 2.5), F(228), .2)
add(pad([57, 64, 67, 72], 4.5, hi=2200, a=1.2, r=1.5), F(222), .14)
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
pk('whoosh-short', F(226), .12); pk('whoosh', F(250), .1); pk('chime', F(226), .12)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.3 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.2) / np.tanh(1.2) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
