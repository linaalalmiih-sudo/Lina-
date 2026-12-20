"""Bande-son originale du concept Revolut (18 s, 120 BPM), synthétisée avec numpy + bruitages libres (assets/sfx).
Croquis / notification / appli / carte / virement / « Pensé pour » / signature."""
import numpy as np, wave, os

SR = 48000; DUR = 18.0; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(2015)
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
B = 0.5
CUTS = [2.6, 4.8, 7.6, 10.2, 12.8, 15.4]
def snap():
    t = ta(.12); return filt(noise(.12), lo=1500, hi=8000) * env(.12, .001, .03) + np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 90) * .3
def pop(n=84):
    t = ta(.18); f = midi(n) * (1 + 1.5 * np.exp(-t * 60))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22)
def scribble(d):
    t = ta(d); m = 0.35 + 0.65 * np.abs(np.sin(2 * np.pi * 7.5 * t + 3 * np.sin(2 * np.pi * 1.3 * t)))
    return filt(noise(d), lo=1800, hi=7000) * m * fades(d, .05, .2)
# accords (fa majeur lumineux) : F, Dm, Bb, C
chords = [[41, 65, 69, 72, 77], [38, 62, 65, 69, 74], [46, 62, 65, 70, 74], [48, 64, 67, 72, 76]]
# 0 → 2.6 : croquis, plucks légers + crayon
for k in range(5): add(pluck([77, 81, 84, 81, 88][k], .7), 0.1 + k * B, .12, pan=(k % 2) * .5 - .25)
add(pad([65, 69, 72, 77], 2.8, hi=2200, a=.4, r=.4), 0, .18)
add(scribble(1.7), 0.5, .07, pan=.3); add(scribble(1.3), 0.75, .05, pan=-.3)
add(riser(1.1), 1.5, .16)
# 2.6 → 15.4 : groove 120 BPM
j = 0
while 2.6 + j * B < 15.35:
    t0 = 2.6 + j * B; c = chords[(j // 4) % 4]
    if j % 4 == 0:
        add(pad(c[1:], 4 * B + .2, hi=2600, a=.05, r=.25), t0, .16)
        add(sub(c[0] - 12, 4 * B, 1.4), t0, .32)
    add(kick(), t0, .34 if j % 2 == 0 else .24)
    add(hat(False), t0 + B / 2, .07, pan=.25); add(hat(False), t0 + B / 4 * 3, .035, pan=-.25)
    if j % 2 == 1: add(snap(), t0, .16, pan=-.1)
    add(pluck(c[1 + (j * 3) % 4] + 12, .5), t0 + (B / 2 if j % 2 else 0), .09, pan=(-.4 if j % 2 else .4))
    j += 1
# événements à l'écran
add(pop(88), 3.15, .3)                                    # notification
for k in range(8): add(tick(k % 2 == 0), 5.05 + k * .09, .1, pan=.2)  # solde qui défile
for k in range(5): add(pop(84 + k * 2), 7.8 + k * .06, .12, pan=(k / 2 - 1))  # pièces
for k in range(5): add(tick(True), 10.55 + k * .1, .14)  # montant
add(pop(76), 11.2, .3)                                    # appui « Envoyer »
for k, n in enumerate([84, 88, 91, 96]): add(pluck(n, .8), 11.35 + k * .05, .12)  # bannière
for k, at in enumerate([13.05, 13.65, 14.25, 14.85]): add(pop(86 + k * 3), at, .26)  # mots
add(riser(.9), 14.5, .2)
# 15.4 : signature
add(boom(2.4, 36), 15.45, .5)
add(pad([53, 65, 69, 72, 77, 81], 2.6, hi=3200, a=.05, r=1.4), 15.45, .32)
add(shimmer(2.2, 89), 15.47, .22)
for k, n in enumerate([77, 81, 84, 89, 93]): add(pluck(n, 1.2), 15.5 + k * .045, .1, pan=(k / 2.5 - .8))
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
pk('whoosh', 2.55, .2)
for at in [4.75, 7.55, 10.15, 12.7, 15.3]: pk('whoosh-short', at, .24)
pk('sparkle', 8.5, .1); pk('chime', 11.4, .18); pk('impact-bass-2', 15.45, .3); pk('chime', 15.5, .22)
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.2 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.5) / np.tanh(1.5) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
