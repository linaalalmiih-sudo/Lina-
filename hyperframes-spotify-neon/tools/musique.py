"""Musique originale du concept Spotify (25 s, 120 BPM), synthétisée avec numpy.
0-3 s : battement seul (le point vert) · 3 s : le beat démarre · 7 s : groove + accords (carrousel)
12-17 s : une variation par mood (Focus doux, Workout rapide, Chill feutré, Night drive synthwave)
17-21 s : groove plein (lecture en cours) · 21 s : impact + accord final qui s'éteint.
Sortie : assets/audio/musique.wav"""
import numpy as np, wave, os

SR = 48000; DUR = 25.0; N = int(DUR * SR); B = 0.5
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(1)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'audio', 'musique.wav')

def ta(d): return np.arange(int(d * SR)) / SR
def add(s, at, g=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N: return
    j = min(N, i + len(s)); L[i:j] += s[:j - i] * g * (1 - max(0, pan)); R[i:j] += s[:j - i] * g * (1 + min(0, pan))
def midi(n): return 440 * 2 ** ((n - 69) / 12)
def filt(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    if hi: X = X / (1 + (f / hi) ** 4)
    if lo: X = X / (1 + (lo / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X, len(x))
def noise(d): return rng.standard_normal(int(d * SR))
def kick(g=1):
    t = ta(.4); f = 45 + 120 * np.exp(-t * 32)
    return np.tanh(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) * 1.8) * g
def snare():
    t = ta(.25); return filt(noise(.25), lo=1500, hi=9000) * np.exp(-t * 16) * .8 + np.sin(2 * np.pi * 200 * t) * np.exp(-t * 25) * .4
def clap():
    d = .25; s = np.zeros(int(d * SR))
    for k, off in enumerate([0, .008, .017]):
        n = filt(noise(d), lo=1000, hi=7000) * np.exp(-ta(d) / (.012 if k < 2 else .08)); i = int(off * SR); s[i:] += n[:len(s) - i]
    return s
def hat(o=False):
    d = .18 if o else .04; return filt(noise(d), lo=7000) * np.exp(-ta(d) / (.05 if o else .01))
def bass(n, d=.45):
    t = ta(d); f = midi(n); s = np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)
    return np.tanh(s * 1.5) * np.minimum(1, t / .005) * np.exp(-t * 3)
def chord(notes, d, hi=3000, att=.01, rel=3):
    t = ta(d); s = np.zeros(len(t))
    for n in notes:
        for det in (-.1, 0, .1):
            ph = 2 * np.pi * midi(n + det) * t; s += 2 * ((ph / (2 * np.pi)) % 1) - 1  # dents de scie
    return filt(s / (len(notes) * 3), hi=hi) * np.minimum(1, t / att) * np.exp(-t * rel)
def pluck(n, d=.4):
    t = ta(d); f = midi(n); s = sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (6 + h * 3)) / h for h in range(1, 6))
    return s
def heartbeat():
    t = ta(.3); return np.sin(2 * np.pi * 55 * t) * np.exp(-t * 14)
def riser(d):
    t = ta(d); return filt(noise(d), lo=1500) * (t / d) ** 2.5
def boom():
    t = ta(2.5); f = 35 + 80 * np.exp(-t * 8)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)

prog = [[45, 57, 60, 64], [41, 53, 57, 60], [48, 55, 60, 64], [43, 55, 59, 62]]  # Am F C G

# 0-3 s : battement
for i in range(6):
    at = i * B; add(heartbeat(), at, .7); add(heartbeat(), at + .14, .4)
add(riser(1.5), 1.5, .25)
add(chord([57, 64, 69], 2.0, hi=1500, att=.6, rel=.8), 1.0, .25)
# 3-12 s : le beat
for k in range(int(9 / B)):
    at = 3 + k * B; bar = int((at - 3) / 2) % 4; ch = prog[bar]
    add(kick(), at, .8)
    if k % 2 == 1: add(clap(), at, .45, pan=.1)
    add(hat(), at + B / 2, .22, pan=.3); add(hat(), at + B / 4, .08, pan=-.3)
    add(bass(ch[0] - 12 + (12 if k % 4 == 3 else 0)), at, .5)
    if at >= 7 and k % 4 == 0: add(chord(ch[1:] + [ch[1] + 12], 2.0, hi=2500, rel=1.2), at, .22)
    if at >= 7: add(pluck(ch[(k % 3) + 1] + 12), at + B / 2, .12, pan=(-.4 if k % 2 else .4))
add(riser(1.0), 6.0, .3)    # le bouton play
add(riser(1.0), 11.0, .3)
# 12-17 s : moods
moods = [(12.0, 'focus'), (13.25, 'workout'), (14.5, 'chill'), (15.75, 'night')]
for at0, m in moods:
    add(boom(), at0, .25)
    if m == 'focus':
        for k in range(5): add(pluck(72 + [0, 7, 12, 7, 4][k], .8), at0 + k * .25, .2)
        add(chord([60, 64, 67, 71], 1.25, hi=1500, att=.05, rel=.6), at0, .25)
    elif m == 'workout':
        for k in range(10):
            add(kick(1.1), at0 + k * .125 if k % 2 == 0 else at0 + k * .125, .6 if k % 2 == 0 else 0)
            add(hat(), at0 + k * .125, .18)
        add(snare(), at0 + .5, .5); add(snare(), at0 + 1.0, .5)
        for k in range(5): add(bass(41 if k < 3 else 43, .24), at0 + k * .25, .55)
    elif m == 'chill':
        add(chord([57, 60, 64, 67], 1.25, hi=1100, att=.2, rel=.5), at0, .35)
        add(kick(.7), at0, .5); add(clap(), at0 + .5, .25); add(kick(.7), at0 + .75, .4)
    else:
        for k in range(10): add(bass([38, 38, 50, 38][k % 4], .12), at0 + k * .125, .45)
        add(chord([62, 65, 69, 72], 1.25, hi=3500, att=.01, rel=.9), at0, .25)
        add(kick(), at0, .7); add(snare(), at0 + .5, .5); add(kick(), at0 + .75, .5)
# 17-21 s : groove plein
for k in range(int(4 / B)):
    at = 17 + k * B; ch = prog[int(k / 4) % 4]
    add(kick(), at, .8)
    if k % 2 == 1: add(clap(), at, .45); add(snare(), at, .2)
    add(hat(), at + B / 2, .25, pan=.3); add(hat(True), at + B * .75, .08, pan=-.3)
    add(bass(ch[0] - 12), at, .55); add(bass(ch[0]), at + B / 2, .25)
    if k % 4 == 0: add(chord(ch[1:] + [ch[1] + 12], 2.0, hi=3000, rel=1.0), at, .25)
    add(pluck(ch[(k % 3) + 1] + 24), at + B / 4, .1, pan=(-.4 if k % 2 else .4))
add(riser(1.2), 19.8, .35)
# 21 s : final
add(boom(), 21.0, .8); add(kick(1.2), 21.0, .8)
add(chord([45, 57, 64, 69, 72, 76], 4.0, hi=2600, att=.01, rel=.55), 21.0, .4)
for k, n in enumerate([81, 84, 88, 93]): add(pluck(n, 1.2), 21.95 + k * .12, .14, pan=-.3 + k * .2)
for i in range(6): add(heartbeat(), 21.5 + i * .2, .25 * (1 - i / 6))

mix = np.stack([L, R]); fade = np.ones(N); nf = int(1.0 * SR); fade[-nf:] = np.linspace(1, 0, nf) ** 2; mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9; mix = np.tanh(mix * 1.6) / np.tanh(1.6) * .9
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('ok')
