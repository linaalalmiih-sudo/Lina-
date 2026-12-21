"""Bande-son originale du film burger 3D (14,6 s, 110 BPM), synthétisée avec numpy + bruitages libres (assets/sfx).
Apparition / explosion / traversée / retour dans la boîte / couvercle / écriture."""
import numpy as np, wave, os

SR = 48000; DUR = 14.6; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(42)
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
B = 60 / 110
F = lambda f: (f - 1) / 24          # image Blender -> secondes
def pop(n=84, d=.18):
    t = ta(d); f = midi(n) * (1 + 1.6 * np.exp(-t * 55))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 20)
def bass(n, d=.4):
    t = ta(d); f = midi(n); s = np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) * np.exp(-t * 8)
    return np.tanh(1.6 * s) * np.exp(-t * 5) * np.minimum(1, t / .004)
def clap():
    return filt(noise(.16), lo=1000, hi=7000) * env(.16, .001, .045)
def thud():
    t = ta(.3); f = 70 + 120 * np.exp(-t * 40)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14) + filt(noise(.3), lo=200, hi=1500) * np.exp(-t * 30) * .5
def scribble(d):
    t = ta(d); m = 0.3 + 0.7 * np.abs(np.sin(2 * np.pi * 6 * t + 2 * np.sin(2 * np.pi * 1.1 * t)))
    return filt(noise(d), lo=1500, hi=6500) * m * fades(d, .04, .15)
# accords joyeux : C, Am, F, G
chords = [[48, 64, 67, 72, 76], [45, 64, 69, 72, 76], [41, 65, 69, 72, 77], [43, 62, 67, 71, 74]]
bassline = [0, 0, 12, 7, 0, 10, 12, 7]
# 0 -> 1.6 : apparition, jolies notes en cascade
add(pad([64, 67, 72, 76], 1.9, hi=2600, a=.2, r=.5), 0, .2)
for k, nn in enumerate([84, 88, 91, 96]): add(pluck(nn, .7), F(6) + k * .07, .13, pan=k / 2 - .75)
add(pop(80), F(10), .28); add(pop(86), F(14), .22, pan=.4)
add(riser(.8), F(40) - .8, .2)
# 1.66 : explosion -> groove
add(boom(1.4, 42), F(40), .5)
t0 = F(40); j = 0
while t0 + j * B / 2 < F(262):
    t = t0 + j * B / 2; beat = j // 2; c = chords[(beat // 4) % 4]
    if j % 2 == 0:
        add(kick(), t, .3 if beat % 2 == 0 else .22)
        if beat % 2 == 1: add(clap(), t, .16, pan=-.1)
        if beat % 4 == 0: add(pad(c[1:], 4 * B + .1, hi=2400, a=.03, r=.2), t, .13)
    add(bass(c[0] - 12 + bassline[j % 8], .3), t, .2)
    add(hat(False), t + B / 4, .05, pan=.3)
    if j % 3 == 0: add(pluck(c[1 + (j // 3) % 4] + 12, .4), t, .07, pan=(-.4 if j % 2 else .4))
    j += 1
# ingrédients qui passent devant la caméra
for k, f in enumerate([92, 112, 130, 150, 170, 190, 210]): add(pop(76 + (k * 5) % 14, .2), F(f), .14, pan=(k % 2) * .8 - .4)
# 9.4 -> 10.9 : tout revient
add(riser(F(262) - F(226)), F(226), .22)
for k in range(9): add(thud(), F(250) + k * .055, .12 + .02 * k, pan=(k % 3 - 1) * .3)
add(boom(1.0, 50), F(262), .3)
# couvercle qui se ferme
add(thud(), F(292), .55); add(clap(), F(292), .12)
# écriture
add(scribble(F(316) - F(300) + .2), F(300), .12, pan=.2)
add(scribble(F(330) - F(314)), F(314), .1, pan=-.2)
# final
add(pad([60, 64, 67, 72, 76, 79], 2.3, hi=3200, a=.05, r=1.2), F(292), .26)
add(shimmer(2.0, 84), F(318), .2)
for k, nn in enumerate([72, 76, 79, 84, 88]): add(pluck(nn, 1.0), F(292) + .1 + k * .05, .09, pan=k / 2.5 - .8)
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
pk('whoosh', F(42), .26)
for f in [100, 140, 180, 220]: pk('whoosh-short', F(f), .16)
pk('whoosh', F(256), .2); pk('impact-bass-1', F(292), .22); pk('sparkle', F(316), .14); pk('chime', F(330), .2)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.0 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.5) / np.tanh(1.5) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
