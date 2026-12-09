"""Bande-son 100 % synthétisée (aucun son sous droits) pour les deux vidéos.
python3 audio.py v1 sortie.wav   |   python3 audio.py v2 sortie.wav
"""
import sys, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
rng = np.random.default_rng(1)


def track(dur):
    return np.zeros((int(dur * SR), 2))


def add(buf, sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf):
        return
    sig = sig[: len(buf) - i]
    l, r = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
    buf[i:i + len(sig), 0] += sig * gain * l * 1.414
    buf[i:i + len(sig), 1] += sig * gain * r * 1.414


def filt(x, kind, f):
    return sosfilt(butter(2, f, kind, fs=SR, output='sos'), x)


def tt(d):
    return np.arange(int(d * SR)) / SR


def kick(d=.45, f0=150, f1=45):
    t = tt(d)
    f = f1 + (f0 - f1) * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 7) + .3 * np.sin(ph) * np.exp(-t * 60)


def hat(d=.06, op=False):
    t = tt(.25 if op else d)
    return filt(rng.standard_normal(len(t)), 'highpass', 7000) * np.exp(-t * (14 if op else 70))


def clap(d=.25):
    t = tt(d)
    n = filt(rng.standard_normal(len(t)), 'bandpass', [900, 3500])
    e = np.exp(-t * 22) + .6 * np.exp(-np.maximum(t - .012, 0) * 40) * (t > .012)
    return n * e


def click(f=2400, d=.03):
    t = tt(d)
    return (np.sin(2 * np.pi * f * t) * .6 + filt(rng.standard_normal(len(t)), 'highpass', 3000) * .4) * np.exp(-t * 180)


def ding(f=1320, d=1.2):
    t = tt(d)
    return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * k) for a, m, k in [(1, 1, 4), (.4, 2.01, 7), (.2, 3.02, 11)])


def boom(d=2.0):
    t = tt(d)
    f = 30 + 70 * np.exp(-t * 6)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2)
    n = filt(rng.standard_normal(len(t)), 'lowpass', 900) * np.exp(-t * 5) * .6
    return s + n


def whoosh(d=.7, up=True):
    t = tt(d)
    n = rng.standard_normal(len(t))
    out = np.zeros_like(n)
    segs = 24
    for k in range(segs):  # balayage de fréquence par segments
        a, b = k * len(n) // segs, (k + 1) * len(n) // segs
        p = k / segs if up else 1 - k / segs
        out[a:b] = filt(n, 'bandpass', [300 + 2500 * p, 900 + 7000 * p])[a:b]
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    return out * env


def riser(d=1.2):
    return whoosh(d, True) * np.linspace(0, 1, int(d * SR)) ** 2


def pssht(d=1.4):
    t = tt(d)
    n = filt(rng.standard_normal(len(t)), 'highpass', 2500) * (np.exp(-t * 3) * (1 - np.exp(-t * 200)))
    crack = np.zeros(len(t))
    idx = rng.integers(0, len(t), 500)
    crack[idx] = rng.standard_normal(500) * np.exp(-t[idx] * 1.5)
    crack = filt(crack, 'highpass', 4000) * 3
    pop = click(900, .05) * 2
    n[:len(pop)] += pop
    return n + crack


def pad(dur, chords, beat, gain=.12):
    """nappe d'accords (scies désaccordées filtrées)"""
    out = np.zeros(int(dur * SR))
    step = beat * 8
    for i in range(int(np.ceil(dur / step))):
        notes = chords[i % len(chords)]
        t = tt(step + .5)
        s = np.zeros(len(t))
        for n in notes:
            f = 440 * 2 ** ((n - 69) / 12)
            for det in (-.08, .08):
                s += 2 * ((t * f * (1 + det / 100)) % 1) - 1
        s = filt(s, 'lowpass', 1300) * np.minimum(1, t / .4) * np.exp(-np.maximum(t - step, 0) * 8)
        a = int(i * step * SR)
        seg = s[: len(out) - a]
        out[a:a + len(seg)] += seg * gain / len(notes)
    return out


def bass(dur, roots, beat, start, gain=.35):
    out = np.zeros(int(dur * SR))
    t0 = start
    k = 0
    while t0 < dur:
        bar = int((t0 - start) / (beat * 8))
        f = 440 * 2 ** ((roots[bar % len(roots)] - 69) / 12)
        t = tt(beat * .9)
        s = np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t)
        s *= np.minimum(1, t / .01) * np.exp(-t * 3)
        a = int(t0 * SR)
        seg = s[: len(out) - a]
        out[a:a + len(seg)] += seg * gain
        t0 += beat
        k += 1
    return out


def drums(buf, start, end, beat, kick_g=.9, hats16=False, claps=True):
    t = start
    i = 0
    while t < end:
        add(buf, kick(), t, kick_g)
        if claps and i % 2 == 1:
            add(buf, clap(), t, .35, .1)
        add(buf, hat(), t + beat / 2, .18, .3)
        if hats16:
            add(buf, hat(), t + beat / 4, .08, -.3)
            add(buf, hat(), t + 3 * beat / 4, .08, -.3)
        t += beat
        i += 1


def master(buf):
    buf = np.tanh(buf * 1.2)
    buf /= np.max(np.abs(buf)) + 1e-9
    fade = int(.4 * SR)
    buf[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return buf * .89


def v1():
    D = 18.0
    beat = 60 / 108
    b = track(D)
    # Am - F - C - G (graves, élégant)
    chords = [[57, 60, 64, 71], [53, 57, 60, 64], [48, 55, 60, 64], [55, 59, 62, 66]]
    p = pad(D, chords, beat)
    b[:, 0] += p; b[:, 1] += p
    add(b, riser(1.8), 1.5, .35)
    add(b, ding(880, 2.5), .9, .18)            # cercle doré
    add(b, ding(1760, 1.5), 2.1, .08, .4)      # reflet
    add(b, boom(), 3.3, .8)
    drums(b, 3.3, 14.6, beat, .8)
    bs = bass(14.6, [45, 41, 36, 43], beat, 3.3)
    b[:len(bs), 0] += bs; b[:len(bs), 1] += bs
    for k, w in enumerate(['Des', 'pubs', 'qui', 'ont', 'l', 'tour', 'en', 'studio']):
        add(b, whoosh(.25), 3.3 + [0, .08, .16, .24, .3, .38, .55, .63][k], .07, (k % 2) * .6 - .3)
    add(b, boom(1.2), 5.05, .7)                # tampon
    add(b, clap(), 5.05, .5)
    for at in (6.5, 10.75, 14.75):
        add(b, whoosh(.6), at - .3, .45)
    for k in range(30):                        # frappe du brief
        add(b, click(2000 + rng.integers(0, 800)), 7.0 + k * .025, .12, rng.uniform(-.3, .3))
    add(b, click(1500, .05), 8.12, .5)         # clic bouton
    for i in range(4):
        add(b, ding(1046 * 2 ** (i * 2 / 12), .8), 6.5 + 1.85 + i * .38 + .55, .16, -.3 + i * .2)
    add(b, ding(1568, 2.0), 10.0, .25)
    add(b, ding(2093, 2.0), 10.05, .12)
    for i in range(4):
        add(b, whoosh(.35), 10.75 + .35 + i * .18, .12, .5)
    for i in range(4):
        add(b, click(1200, .04), 10.75 + 1.75 + i * .45, .2)
    # CTA : rythme allégé
    drums(b, 14.75, D, beat, .6, claps=False)
    for k in range(7):
        add(b, click(2200, .03), 15.2 + k * .08, .15)
    add(b, click(1400, .05), 15.93, .4)
    add(b, whoosh(.3), 15.95, .25)
    add(b, ding(1318, .9), 16.25, .2)
    add(b, ding(988, .9), 17.35, .18)
    return master(b)


def v2():
    D = 17.0
    beat = 60 / 128
    b = track(D)
    add(b, pssht(), 0.0, .55)
    add(b, boom(1.5), .27, .85)
    add(b, whoosh(.4), .65, .12)
    add(b, ding(660, .6), 1.4, .15)
    add(b, riser(1.0), 1.6, .4)
    add(b, whoosh(.8), 2.5, .5)
    add(b, boom(1.0), 3.55, .6)              # la canette atterrit
    add(b, ding(2637, .6), 3.6, .12, .3)     # tintement
    drums(b, 3.6, 9.6, beat, .95, hats16=True)
    chords = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]
    p = pad(D, chords, beat, .1)
    b[:, 0] += p; b[:, 1] += p
    bs = bass(9.6, [48, 45, 41, 43], beat, 3.6, .3)
    b[:len(bs), 0] += bs; b[:len(bs), 1] += bs
    # ticks de la roulette (même programme que la vidéo)
    t, ticks = 4.3, []
    while t < 9.6:
        ticks.append(t); t += .1
    d = .12
    while t < 10.9:
        ticks.append(t); t += d; d *= 1.32
    for i, tk in enumerate(ticks):
        add(b, click(2600 if i % 2 else 2300, .025), tk, .22 if tk > 9.6 else .14, .15 if i % 2 else -.15)
    add(b, riser(1.4), 9.6, .45)
    add(b, boom(2.5), 11.0, 1.0)
    add(b, clap(.5), 11.0, .7)
    add(b, hat(op=True), 11.0, .5)
    for k, f in enumerate([1046, 1318, 1568, 2093]):
        add(b, ding(f, 1.6), 11.0 + k * .03, .1)
    drums(b, 11.4 + beat * 0, D, beat, .7, claps=True)
    add(b, whoosh(.6), 13.1, .3)
    for k in range(24):
        add(b, click(2100 + rng.integers(0, 600), .03), 14.8 + k * .042, .12)
    add(b, ding(1318, 1.0), 15.9, .15)
    return master(b)


# ---------- funk brésilien (style baile funk / phonk BR), boucle sans coupure ----------
def cowbell(f=587, d=.22):
    t = tt(d)
    sq = lambda fr: np.sign(np.sin(2 * np.pi * fr * t))
    s = filt(sq(f) + sq(f * 1.48), 'bandpass', [f * .8, f * 4])
    return s * (np.exp(-t * 18) * .8 + np.exp(-t * 6) * .2)


def b808(f, d):
    t = tt(d)
    ff = f * (1 + .6 * np.exp(-t * 40))
    s = np.sin(2 * np.pi * np.cumsum(ff) / SR)
    s = np.tanh(s * 2.2) * np.exp(-t * 2.5) * np.minimum(1, t / .003)
    return s


def tom(f=190, d=.25):
    t = tt(d)
    ff = f * (1 + .5 * np.exp(-t * 30))
    return (np.sin(2 * np.pi * np.cumsum(ff) / SR) + .3 * filt(rng.standard_normal(len(t)), 'bandpass', [300, 2000])) * np.exp(-t * 14)


def apito(d=.9):
    """sifflet de samba (deux tons rapides)"""
    t = tt(d)
    f = np.where((t * 9) % 1 < .5, 2650, 2350)
    s = np.sin(2 * np.pi * np.cumsum(f * (1 + .01 * np.sin(2 * np.pi * 30 * t))) / SR)
    s += .15 * filt(rng.standard_normal(len(t)), 'bandpass', [2000, 4000])
    return s * np.minimum(1, t / .02) * np.minimum(1, (d - t) / .05)


def shaker(d=.07):
    t = tt(d)
    return filt(rng.standard_normal(len(t)), 'bandpass', [5000, 11000]) * np.minimum(1, t / .01) * np.exp(-t * 50)


def funk_bed(N):
    BPM = 128
    beat = 60 / BPM
    bar = 4 * beat
    st = beat / 4
    D = N * bar  # 22.5 s
    b = track(D + 3)
    roots = [45, 45, 41, 43]  # La, La, Fa, Sol (graves)
    kick_steps = [0, 3, 7, 10]
    tamb = [2, 6, 9, 11, 14, 15]
    mel_a = [(0, 0), (3, 3), (6, 0), (8, 7), (10, 5), (12, 3), (14, 0)]
    mel_b = [(0, 12), (2, 10), (3, 7), (6, 7), (8, 5), (10, 3), (11, 5), (14, 7)]
    for k in range(N):
        t0 = k * bar
        root = roots[k % 4]
        for s_ in range(16):
            t = t0 + s_ * st
            add(b, shaker(), t, .10 if s_ % 2 else .05, .35)
            if s_ in kick_steps or (k % 2 == 1 and s_ == 14):
                add(b, kick(.3, 170, 50), t, .75)
                nxt = min([x for x in kick_steps + [16] if x > s_]) - s_
                add(b, b808(440 * 2 ** ((root - 69) / 12) / 2, nxt * st * .98), t, .55)
            if s_ in (4, 12):
                add(b, clap(), t, .55, -.05)
            if s_ in tamb:
                add(b, tom(210 if s_ % 3 else 160), t, .28, -.4 if s_ % 2 else .4)
            if s_ % 4 == 2:
                add(b, hat(), t, .12, .2)
        mel = mel_a if k % 2 == 0 else mel_b
        base = 440 * 2 ** ((root + 24 - 69) / 12)
        for s_, n in mel:
            add(b, cowbell(base * 2 ** (n / 12)), t0 + s_ * st, .22, .25 if s_ % 4 else -.25)
        if k % 4 == 0:
            add(b, apito(.75), t0 + 2 * beat, .07, -.5)
    return b, D, bar, beat


def v3():
    b, D, bar, beat = funk_bed(12)
    # accents synchronisés à l'image (sans jamais couper la musique)
    T = lambda br, bt=0: br * bar + bt * beat
    add(b, ding(880, 1.5), T(0, .5), .14)
    add(b, whoosh(.5), T(1, 0) - .2, .15)
    add(b, whoosh(.45), T(2, .8) - .1, .12)
    for c in (T(2, 3), T(4, 2.5), T(6, 3.3)):
        add(b, click(1500, .05), c, .45)
    add(b, whoosh(.9), T(3) - .3, .3)
    add(b, boom(1.0), T(3), .45)
    add(b, whoosh(.5), T(5) - .2, .2)
    add(b, boom(.8), T(5, 1.9), .4)  # le produit tombe
    for i in range(27):
        add(b, click(2100 + rng.integers(0, 700), .03), T(6, .7) + i * (T(6, 2.4) - T(6, .7)) / 27, .1)
    for i in range(3):
        add(b, ding(1046 * 2 ** (i * 4 / 12), .7), T(7, 2.2 + i * .5), .12)
    add(b, ding(1568, 1.8), T(8, 1.0), .2)
    add(b, ding(2093, 1.8), T(8, 1.05), .1)
    add(b, riser(1.2), T(8, 1.5), .2)
    add(b, clap(.4), T(9), .4)
    add(b, apito(1.0), T(9), .08, .5)
    for i in range(26):
        add(b, click(2300, .025), T(9, .4) + i * (T(9, 2.6) - T(9, .4)) / 26, .08)
    add(b, ding(1318, .9), T(10, .5), .15)
    # boucle : la fin déborde au début → enchaînement continu
    tail = b[int(D * SR):].copy()
    b = b[:int(D * SR)]
    b[:len(tail)] += tail
    b = np.tanh(b * 1.3)
    return b / (np.max(np.abs(b)) + 1e-9) * .89


def load_wav(path):
    with wave.open(path) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768
    x = x.reshape(-1, ch).mean(axis=1)
    n = int(len(x) * SR / sr)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)


def v4(voice_path='voix-off-elodie.wav', vo=0.3):
    b, D, bar, beat = funk_bed(15)
    b *= .55
    voice = load_wav(voice_path)
    voice = voice / (np.max(np.abs(voice)) + 1e-9)
    # ducking : la musique baisse sous la voix
    env = np.zeros(len(b))
    i0 = int(vo * SR)
    lv = np.abs(voice)
    k = int(.05 * SR)
    sm = np.convolve(lv, np.ones(k) / k, 'same')
    env[i0:i0 + len(sm)] = np.clip(sm[: len(b) - i0] * 12, 0, 1)
    env = np.convolve(env, np.ones(int(.25 * SR)) / int(.25 * SR), 'same')
    b *= (1 - .55 * env)[:, None]
    o = lambda x: x + vo  # temps voix → temps vidéo
    for at in (4.6, 9.8, 15.32, 17.6, 19.7, 22.78):
        add(b, whoosh(.45), o(at) - .3, .25)
    add(b, ding(660, .8), o(1.88), .12)
    for at in (4.68, 7.86, 8.6, 9.26):
        add(b, click(900, .06), o(at), .35); add(b, ding(1320, .4), o(at), .08)
    add(b, boom(1.0), o(6.92), .35)
    add(b, riser(1.8), o(10.6), .18)
    add(b, click(1800, .04), o(12.66), .5)  # déclencheur photo
    add(b, boom(1.4), o(12.66), .5)
    add(b, boom(1.0), o(14.2), .55); add(b, clap(), o(14.2), .4)
    add(b, whoosh(1.4), o(15.38), .2)
    add(b, boom(.8), o(16.84), .55); add(b, clap(.3), o(16.84), .4)
    add(b, click(1500, .05), o(18.94), .45)
    add(b, ding(1568, 1.0), o(18.98), .15); add(b, ding(2093, 1.0), o(19.02), .1)
    for at in (19.78, 20.36, 21.18):
        add(b, whoosh(.3), o(at), .2)
    add(b, boom(1.5), o(22.28), .5); add(b, apito(.6), o(22.3), .05)
    for kk in range(7):
        add(b, click(2200, .03), o(22.82) + kk * .075, .12)
    add(b, click(1400, .05), o(23.45), .35); add(b, ding(1318, .7), o(23.5), .12); add(b, ding(988, .7), o(24.18), .12)
    add(b, whoosh(.6), o(25.3), .3); add(b, boom(1.2), o(25.5), .4)
    vv = np.zeros(len(b)); vv[i0:i0 + len(voice)] = voice[: len(b) - i0]
    b += vv[:, None] * .9
    tail = b[int(D * SR):].copy()
    b = b[:int(D * SR)]
    b[:len(tail)] += tail * .5
    b = np.tanh(b * 1.1)
    return b / (np.max(np.abs(b)) + 1e-9) * .9


if __name__ == '__main__':
    which, out = sys.argv[1], sys.argv[2]
    data = {'v1': v1, 'v2': v2, 'v3': v3, 'v4': v4}[which]()
    pcm = (np.clip(data, -1, 1) * 32767).astype('<i2')
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    print('OK', out)
