"""Bande-son Icon Luxury (12 s), 100 % synthétisée : nappe sombre, 808, hats, accents calés sur la caméra.
python3 audio_icon.py sortie.wav
"""
import os, sys, wave
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'motion-design-atelier-vision', 'src'))
from audio import SR, track, add, filt, tt, kick, hat, clap, ding, boom, whoosh, riser, pad, b808

D, FPS = 12.0, 24
BPM = 120
beat = 60 / BPM
f = lambda fr: fr / FPS

b = track(D + 1)
# nappe : Fm9 - Dbmaj7 - Bbm9 - C7sus (sombre et chic)
chords = [[53, 56, 60, 63, 67], [49, 53, 56, 60], [46, 49, 53, 56, 60], [48, 53, 55, 58]]
p = pad(D + 1, chords, beat, gain=.5)
add(b, p, 0, .55)

# intro : riser + ding quand le logo se pose
add(b, riser(2.4), 0.2, .25)
add(b, ding(1396, 2.5), f(64), .22, -.2)
add(b, ding(2093, 2.0), f(64) + .02, .08, .3)

# drop à 4 s : kick + 808 + hats + claps
roots = [41, 37, 34, 36]
t, i = 4.0, 0
while t < D - .5:
    bar = int((t - 4.0) / (beat * 4))
    if i % 4 in (0,) or (i % 8 == 6):
        add(b, kick(.5, 120, 40), t, .8)
    if i % 4 == 0:
        add(b, b808(440 * 2 ** ((roots[bar % 4] - 12 - 69) / 12), beat * 3.6), t, .55)
    if i % 2 == 1:
        add(b, clap(), t, .25, .1)
    for k in range(4):
        add(b, hat(), t + k * beat / 4, .10 if k % 2 else .16, .3 if k % 2 else -.3)
    t += beat
    i += 1

# whooshes sur les mouvements de caméra, boom sur le prix
for fr in (82, 182, 238):
    add(b, whoosh(.7), f(fr) - .15, .35)
add(b, boom(2.2), f(196), .6)
add(b, ding(1760, 1.6), f(214), .12, .25)
add(b, ding(1396, 2.5), f(272), .2, -.1)

b = b[: int(D * SR)]
b = np.tanh(b * 1.3)
b /= np.max(np.abs(b)) + 1e-9
fade = int(.8 * SR)
b[-fade:] *= np.linspace(1, 0, fade)[:, None]
b[: int(.05 * SR)] *= np.linspace(0, 1, int(.05 * SR))[:, None]
pcm = (np.clip(b * .89, -1, 1) * 32767).astype('<i2')
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('OK', sys.argv[1])
