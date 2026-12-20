"""Bande-son originale de la pub GLOSS BY K (44 s), synthétisée avec numpy (aucun échantillon externe).
0 → 8 s   : tension (bourdon grave, pluie, tic-tac qui s'accélère, montée dissonante), aspiration du son.
8 s       : impact + accord lumineux : la solution.
8 → 25 s  : pulsation feutrée de luxe (arpèges de cloches, nappe), souffles sur chaque raccord.
21,6 → 25 : grésillement du lisseur, montée → impact du « 230 ».
28,6 → 34 : relance rythmique pour les types de cheveux.
34,6/35,25/35,9 : trois coups « Discipline. Brillance. Protection. ».
37,8 → 44 : packshot, accord final, scintillements, fondu.
Sortie : assets/audio/musique.wav (stéréo 48 kHz)."""
import numpy as np, wave, os

SR = 48000; DUR = 44.0; N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(230)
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

# ================= 0 → 8 s : le problème =================
add(pad([26, 33, 38, 39], 8.2, hi=600, a=1.5, r=.5), 0, .55)            # bourdon grave, seconde mineure
add(pad([62, 63], 7.6, hi=2500, a=6.5, r=.3), 0.2, .16)                   # tension aiguë qui monte
d = 8.0; rain = filt(noise(d), lo=700, hi=8000) * (0.6 + 0.4 * filt(noise(d), hi=3))
add(rain * fades(d, 1.0, .3), 0, .07)
for i in range(30):                                                       # gouttes sur la vitre
    at = 0.2 + i * 0.26 + rng.random() * 0.1; t = ta(.06); f = 1700 + rng.random() * 2000
    add(np.sin(2 * np.pi * f * t * (1 - t * 4)) * np.exp(-t * 90), at, .045, pan=rng.random() - .5)
# tic-tac : le temps file (s'accélère avec le compteur)
at, step, k = 0.45, 0.5, 0
while at < 7.6:
    add(tick(k % 2 == 0), at, .16, pan=.3 if k % 2 else -.3); k += 1
    step = max(0.12, step * 0.93); at += step
# battements sourds
for i, at in enumerate([1.0, 1.32, 2.6, 2.92, 4.1, 4.4, 5.4, 5.68, 6.5, 6.75]):
    add(sub(28, .5, 7), at, .45 if i % 2 == 0 else .3)
add(whoosh(.8, False), 4.45, .35)                                        # raccord vers la macro
add(riser(2.6), 5.3, .32)
add(whoosh(1.2), 6.75, .3, pan=-.3)
# aspiration : tout se coupe juste avant 8 s
cut = np.ones(N); tt = np.arange(N) / SR
cut[(tt > 7.72) & (tt < 8.0)] = np.clip((7.92 - tt[(tt > 7.72) & (tt < 8.0)]) / .2, 0, 1)
L *= cut; R *= cut

# ================= 8 s : la solution =================
add(boom(), 8.0, .75)
add(shimmer(2.6, 84), 8.02, .3)
add(bell(81, 3), 8.05, .18, pan=-.2); add(bell(88, 3), 8.1, .12, pan=.2)
BPM = 92; b = 60 / BPM
prog = [(8.0, [45, 57, 60, 64, 71]), (11.4, [41, 53, 57, 60, 67]), (14.8, [48, 55, 60, 64, 71]), (18.2, [43, 55, 59, 62, 69])]
for i, (at, ch) in enumerate(prog):
    add(pad(ch, 3.8, hi=2200, a=.4, r=.6), at, .32)
    j = 0
    while j * b / 2 < 3.4:
        tt0 = at + j * b / 2
        arp = ch[1:] + [ch[2] + 12]
        add(pluck(arp[j % len(arp)] + 12, .8), tt0, .07, pan=(-.35 if j % 2 else .35))
        if j % 2 == 0: add(sub(ch[0] - 12 + 12, .6), tt0, .32)
        if j % 4 == 2: add(hat(True), tt0, .05, pan=.2)
        j += 1
for at in [11.4, 14.8, 18.2, 21.6]:                                       # raccords
    add(whoosh(.75), at - .45, .38, pan=(-.4 if int(at) % 2 else .4))
    add(shimmer(1.3, 86), at + .3, .14)
# ---- lisseur : grésillement + montée vers le 230
add(pad([45, 52, 57, 59], 3.6, hi=1500, a=.4, r=.3), 21.6, .3)
add(sizzle(3.2), 21.7, .12, pan=.15)
add(riser(2.4), 22.65, .38)
add(sub(33, 1.2, 2), 23.0, .25)
# ================= 25 s : 230 °C =================
add(boom(3.2, 28), 25.0, .9)
add(bell(57, 3.5, 1.8), 25.02, .22); add(bell(64, 3.5, 1.8), 25.05, .14)
add(pad([33, 40, 45, 48, 52], 3.9, hi=1200, a=.3, r=.6), 25.0, .4)
add(crackle(3.6, 40), 25.1, .06)
add(sizzle(3.0), 25.3, .05, pan=-.2)
add(riser(1.0), 27.65, .3)
add(whoosh(.7), 28.25, .4)
# ================= 28,6 → 34,2 : tous les types de cheveux =================
b2 = 60 / 104
add(pad([40, 52, 56, 59, 64], 5.8, hi=2600, a=.3, r=.6), 28.6, .3)
j = 0
while 28.6 + j * b2 / 2 < 34.1:
    tt0 = 28.6 + j * b2 / 2
    if j % 2 == 0: add(kick(), tt0, .42)
    add(hat(j % 4 == 3), tt0 + (b2 / 4 if j % 2 else 0), .07, pan=.25)
    arp = [64, 68, 71, 76, 71, 68]
    add(pluck(arp[j % 6] + 12, .7), tt0, .06, pan=(-.3 if j % 2 else .3))
    j += 1
for at in [30.15, 31.55, 32.95, 34.2]:
    add(whoosh(.5), at - .32, .3, pan=(.4 if int(at * 10) % 2 else -.4))
    add(bell(83 + (int(at) % 3) * 2, 1.4), at + .05, .07)
# ================= 34,6 → 37,8 : Discipline. Brillance. Protection. =================
add(pad([45, 52, 57, 61, 64, 69], 3.8, hi=2400, a=.3, r=.8), 34.2, .32)
for at, n in [(34.6, 57), (35.25, 60), (35.9, 64)]:
    add(sub(n - 24, .9, 3), at, .45); add(bell(n + 24, 2.2), at + .02, .14); add(hat(True), at, .06)
add(riser(1.4), 36.5, .25)
add(whoosh(1.0), 37.4, .45)
# ================= 37,8 → 44 : packshot =================
add(boom(3.6, 30), 37.8, .55)
add(pad([38, 50, 57, 62, 66, 69, 73], 6.2, hi=2600, a=.25, r=2.2), 37.8, .42)
add(shimmer(3.0, 86), 37.85, .25)
for i, n in enumerate([74, 78, 81, 85, 86]):
    add(bell(n, 2.6), 39.4 + i * .14, .09, pan=-.4 + i * .2)
add(shimmer(1.8, 91), 41.35, .14)
add(bell(86, 3), 41.4, .1)

# ---------------- vrais bruitages (skill media-use : sons Pixabay fournis, licence commerciale)
import subprocess
SFX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'sfx')
def real(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(SFX, name + '.mp3'), '-f', 's16le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, '<i2').reshape(-1, 2) / 32768.0
    return a
def place(name, peak_at, g, peak_in_file, cut=None):
    a = real(name)
    if cut: a = a[:int(cut * SR)] * np.minimum(1, (cut - np.arange(int(cut * SR))[:, None] / SR) / 0.15)
    i = int((peak_at - peak_in_file) * SR)
    if i < 0: a = a[-i:]; i = 0
    j = min(N, i + len(a)); L[i:j] += a[:j - i, 0] * g; R[i:j] += a[:j - i, 1] * g
SR_PEAK = {'whoosh-cinematic': 2.5, 'whoosh': .16, 'whoosh-short': .16, 'impact-bass-1': .07, 'impact-bass-2': .12, 'riser': 2.46, 'sparkle': .03, 'chime': .42}
pk = lambda n, at, g, cut=None: place(n, at, g, SR_PEAK[n], cut)
pk('riser', 7.85, .22, cut=2.5)                 # montée vers la solution (s'arrête avant l'aspiration)
pk('impact-bass-2', 8.0, .5)                    # la solution
pk('whoosh-cinematic', 7.95, .28)
pk('sparkle', 8.4, .12)
for at in [11.4, 14.8, 18.2, 21.6]: pk('whoosh', at - .05, .2)
pk('impact-bass-1', 25.0, .55)                  # 230 °C
pk('whoosh-cinematic', 25.0, .22)
for at in [30.15, 31.55, 32.95, 34.2]: pk('whoosh-short', at - .03, .16)
for at in [34.6, 35.25, 35.9]: pk('impact-bass-1', at, .22)
pk('whoosh-cinematic', 37.8, .3)
pk('impact-bass-2', 37.85, .4)
pk('sparkle', 39.45, .12); pk('chime', 41.4, .35)

# ---------------- mixage
mix = np.stack([L, R])
fade = np.ones(N); nf = int(1.6 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.6) / np.tanh(1.6) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok', OUT)
