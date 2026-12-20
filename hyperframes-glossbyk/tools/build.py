"""Génère le projet HyperFrames « Comment Gloss by K… » (index.html + compositions/*.html).

Les temps viennent de vo.json (voix off Higgsfield « Giselle », mots horodatés par faster-whisper),
avec la même règle que la version Remotion : 0,4 s d'attente puis 0,3 s entre deux répliques.
Usage : python3 tools/build.py   (depuis le dossier du projet)
"""
import json, os, re

ICI = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(ICI, '..')
VO = json.load(open(os.path.join(ROOT, 'vo.json')))
GAP = 0.3
T = [0, 0.4]
for n in range(1, 11):
    T.append(T[n] + VO[str(n)]['d'] + GAP)
TOTAL = round(T[11] + 3.2, 2)
END = lambda n: T[n] + VO[str(n)]['d']

CAPTIONS = {
    1: "Comment Gloss by K a réglé le problème *numéro* *un* des cheveux\u00a0: la [météo\u00a0?]",
    2: "Et non, ce n'est pas grâce à un énième [sérum.]",
    3: "Tout commence avec K. Une coiffure *parfaite…* [ruinée] dix minutes plus tard par l'humidité.",
    4: "*Sérums,* *sprays,* *crèmes*\u00a0: elle a tout essayé. [Rien] [ne] [tenait.]",
    5: "Alors elle a arrêté de chercher le bon produit… et elle l'a [créé.]",
    6: "*Mirror* *72H.* Une noisette sur cheveux essorés, des longueurs aux pointes, et tu coiffes comme d'habitude, jusqu'à [230] [°C.]",
    7: "Il dépose un voile *invisible* qui protège ta coiffure de l'humidité, jusqu'à [72] [heures*.]",
    8: "Pluie, vapeur, chaleur\u00a0: tes cheveux restent *lisses* et *brillants.*",
    9: "Coiffée une fois. [Impeccable] jusqu'au lendemain.",
    10: "Elle n'a pas inventé le soin. Elle a inventé le [bouclier] [météo.]",
}
tokens = lambda n: CAPTIONS[n].split(' ')


def spoken(n):
    out = []
    for w, s, _ in VO[str(n)]['words']:
        if w.startswith("'") and out:
            continue
        out.append((w, s))
    return out


def tok_time(n, i):
    sp, N = spoken(n), len(tokens(n))
    j = i if N == len(sp) else round(i * (len(sp) - 1) / max(1, N - 1))
    return T[n] + sp[min(j, len(sp) - 1)][1]


def W(n, w):
    i = next((k for k, t in enumerate(tokens(n)) if w.lower() in t.lower()), 0)
    return tok_time(n, i)


r2 = lambda x: round(x, 3)

# ------------------------------------------------------------------ shared CSS
FONTS = """
@font-face { font-family: 'Montserrat'; src: url('assets/fonts/Montserrat-600-normal.woff2'); font-weight: 600; }
@font-face { font-family: 'Montserrat'; src: url('assets/fonts/Montserrat-700-normal.woff2'); font-weight: 700; }
@font-face { font-family: 'Montserrat'; src: url('assets/fonts/Montserrat-800-normal.woff2'); font-weight: 800; }
@font-face { font-family: 'Playfair Display'; src: url('assets/fonts/PlayfairDisplay-500-italic.woff2'); font-weight: 500; font-style: italic; }
@font-face { font-family: 'Noto Color Emoji'; src: url('assets/fonts/NotoColorEmoji.ttf'); }
"""
COMMON = """
.obj { position: absolute; transform: translate(-50%, -50%); }
.obj img { width: 100%; display: block; filter: drop-shadow(0 30px 34px rgba(74,42,36,.26)) drop-shadow(0 6px 10px rgba(74,42,36,.16)); }
.obj.flat img { filter: none; }
.pill { position: absolute; transform: translate(-50%, -50%); white-space: nowrap; }
.pill > div { background: #FFFDF9; color: #2A1810; font-family: 'Montserrat'; font-weight: 700; border-radius: 999px;
  display: flex; align-items: center; gap: .45em; padding: .55em 1.05em; box-shadow: 0 18px 40px rgba(74,42,36,.16), 0 3px 8px rgba(74,42,36,.10); }
.pill.dark > div { background: #2A1810; color: #FFFDF9; }
.emo { position: absolute; transform: translate(-50%, -50%); font-family: 'Noto Color Emoji'; line-height: 1; }
.emo > div { filter: drop-shadow(0 14px 18px rgba(74,42,36,.25)); }
.x { position: absolute; transform: translate(-50%, -50%); }
.gold { color: #C08A2E; }
"""


class Scene:
    """Collects markup and GSAP tweens for one sub-composition. Times passed in are global seconds."""

    def __init__(self, sid, start, end, extra_css=''):
        self.id, self.S, self.E = sid, start, end
        self.html, self.js, self.css = [], [], extra_css
        self.k = 0

    def L(self, g):
        return r2(max(0, g - self.S))

    def uid(self, p):
        self.k += 1
        return f'{self.id}-{p}{self.k}'

    def clip(self, cls, x, y, inner, t_in, t_out, style=''):
        i = self.uid(cls.split()[0])
        t_out = min(t_out if t_out is not None else self.E, self.E)
        self.html.append(f'<div id="{i}" class="clip {cls}" data-start="{self.L(t_in)}" data-duration="{r2(t_out - max(t_in, self.S) + 0.02)}" '
                         f'data-track-index="1" style="left:{x}px; top:{y}px; {style}"><div class="pop"><div class="fl">{inner}</div></div></div>')
        return i, t_out

    def enter(self, i, t, frm='bottom', rot=0, dur=0.8):
        dx, dy, s = {'bottom': (0, 160, .85), 'top': (0, -160, .85), 'left': (-420, 0, .85), 'right': (420, 0, .85), 'scale': (0, 0, .4)}[frm]
        r0 = rot + (12 if frm != 'left' else -12)
        self.js.append(f'tl.fromTo("#{i} .pop", {{opacity:0, x:{dx}, y:{dy}, scale:{s}, rotation:{r0}, filter:"blur(14px)"}}, '
                       f'{{opacity:1, x:0, y:0, scale:1, rotation:{rot}, filter:"blur(0px)", duration:{dur}, ease:"back.out(1.5)"}}, {self.L(t)});')

    def leave(self, i, t_out, to='fade'):
        ex, ey = {'fade': (0, -30), 'left': (-900, 0), 'right': (900, 0), 'down': (0, 520)}[to]
        if t_out >= self.E - 0.01:
            return
        self.js.append(f'tl.to("#{i} .pop", {{opacity:0, x:{ex}, y:{ey}, scale:.9, duration:.4, ease:"power2.in", overwrite:"auto"}}, {self.L(t_out - 0.42)});')

    def float(self, i, t_in, t_out, amp=9, period=1.7):
        n = max(0, int((t_out - t_in) / period) - 1)
        self.js.append(f'tl.fromTo("#{i} .fl", {{y:{-amp}}}, {{y:{amp}, duration:{period}, ease:"sine.inOut", yoyo:true, repeat:{n}}}, {self.L(t_in)});')

    # high-level helpers ---------------------------------------------------------
    def obj(self, src, x, y, w, t_in, t_out=None, frm='bottom', to='fade', rot=0, amp=9, flat=False, style=''):
        i, t_out = self.clip('obj' + (' flat' if flat else ''), x, y, f'<img src="assets/img/{src}" alt="">', t_in, t_out, f'width:{w}px; {style}')
        self.enter(i, t_in, frm, rot, r2(min(0.8, (t_out - t_in) * 0.45)))
        self.float(i, t_in + 0.8, t_out, amp)
        self.leave(i, t_out, to)
        return i

    def pill(self, x, y, inner, t_in, t_out=None, size=30, dark=False):
        i, t_out = self.clip('pill' + (' dark' if dark else ''), x, y, f'<div style="font-size:{size}px">{inner}</div>', t_in, t_out)
        self.js.append(f'tl.fromTo("#{i} .pop", {{opacity:0, scale:0}}, {{opacity:1, scale:1, duration:.5, ease:"back.out(2.2)"}}, {self.L(t_in)});')
        self.float(i, t_in + 0.5, t_out, 5, 1.9)
        self.leave(i, t_out)
        return i

    def emo(self, e, x, y, t_in, t_out=None, size=90, fx=None, fy=None):
        i, t_out = self.clip('emo', x, y, f'<div style="font-size:{size}px">{e}</div>', t_in, t_out)
        dx, dy = (fx - x if fx is not None else 0), (fy - y if fy is not None else 0)
        self.js.append(f'tl.fromTo("#{i} .pop", {{opacity:0, x:{dx}, y:{dy}, scale:0, rotation:40}}, {{opacity:1, x:0, y:0, scale:1, rotation:0, duration:.6, ease:"back.out(1.8)"}}, {self.L(t_in)});')
        self.float(i, t_in + 0.6, t_out, 8, 1.5)
        self.leave(i, t_out)
        return i

    def cross(self, x, y, t, t_out=None, size=220):
        inner = (f'<svg width="{size}" height="{size}" viewBox="0 0 100 100" style="filter:drop-shadow(0 10px 14px rgba(150,30,30,.35))">'
                 '<line class="a" x1="14" y1="14" x2="86" y2="86" stroke="#D2343B" stroke-width="13" stroke-linecap="round" pathLength="100" stroke-dasharray="100 120" stroke-dashoffset="100"/>'
                 '<line class="b" x1="86" y1="14" x2="14" y2="86" stroke="#D2343B" stroke-width="13" stroke-linecap="round" pathLength="100" stroke-dasharray="100 120" stroke-dashoffset="100"/></svg>')
        i, t_out = self.clip('x', x, y, inner, t, t_out)
        self.js.append(f'tl.fromTo("#{i} .pop", {{scale:1.3}}, {{scale:1, duration:.3, ease:"power3.out"}}, {self.L(t)});')
        self.js.append(f'tl.fromTo("#{i} line.a", {{strokeDashoffset:100}}, {{strokeDashoffset:0, duration:.18, ease:"power2.out", autoRound:false}}, {self.L(t)});')
        self.js.append(f'tl.fromTo("#{i} line.b", {{strokeDashoffset:100}}, {{strokeDashoffset:0, duration:.18, ease:"power2.out", autoRound:false}}, {self.L(t + 0.12)});')
        self.leave(i, t_out, 'down')
        return i

    def counter(self, el_sel, a, b, t0, t1, suffix=''):
        self.js.append(f'(function(){{ const o={{v:{a}}}; const el=document.querySelector("{el_sel}"); tl.fromTo(o, {{v:{a}}}, {{v:{b}, duration:{r2(max(.1, t1 - t0))}, ease:"power3.out", '
                       f'onUpdate:()=>{{ el.textContent = Math.round(o.v) + "{suffix}"; }}}}, {self.L(t0)}); }})();')

    def raw(self, html):
        self.html.append(html)

    def write(self):
        body = '\n    '.join(self.html)
        js = '\n    '.join(self.js)
        doc = f"""<template>
  <style>
    {FONTS}
    #root {{ position: absolute; inset: 0; }}
    {COMMON}
    {self.css}
  </style>
  <div id="root" data-composition-id="{self.id}" data-width="1920" data-height="1080" data-layout-allow-overlap data-layout-allow-overflow>
    {body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {js}
    window.__timelines["{self.id}"] = tl;
  </script>
</template>
"""
        open(os.path.join(ROOT, 'compositions', f'{self.id}.html'), 'w').write(doc)


scenes = []

# 1 ------------------------------------------------------------------- logo + météo
s = Scene('s1', 0, T[3])
s.raw(f'<div id="s1-logo" class="clip obj" data-start="0" data-duration="{r2(T[3])}" data-track-index="1" style="left:960px; top:600px; width:360px">'
      '<div class="pop"><div class="fl"><img src="assets/img/logo.png" alt="GLOSS BY K" style="border-radius:50%; filter:none; box-shadow:0 40px 70px rgba(42,24,16,.35), 0 0 0 6px rgba(232,194,122,.35)"></div></div></div>')
s.js.append('tl.fromTo("#s1-logo .pop", {scale:.92, opacity:1}, {scale:1, duration:.8, ease:"back.out(1.6)"}, 0);')
s.float('s1-logo', T[1] + 0.9, T[3], 8, 2.2)
s.js.append(f'tl.to("#s1-logo .pop", {{x:-420, scale:.85, duration:.6, ease:"power3.inOut"}}, {s.L(T[2] - 0.2)});')
s.leave('s1-logo', T[3] - 0.05)
m = W(1, 'météo')
for k, (e, x, y) in enumerate([('🌧️', 560, 430), ('💧', 1380, 400), ('☁️', 1420, 760), ('🌫️', 520, 780), ('☔', 760, 900), ('💦', 1200, 920)]):
    s.emo(e, x, y, m + k * 0.05, W(2, 'énième') - 0.2, 90, 960, 600)
p = s.pill(960, 890, '💧 Humidité <span id="s1-hum">40 %</span>', m + 0.2, W(2, 'énième'), 30)
s.counter('#s1-hum', 40, 90, m + 0.25, T[2], ' %')
scenes.append((s, 1))

# 2 ------------------------------------------------------------------- not a serum
s = Scene('s2', T[2] - 0.4, T[3])
s.obj('serum.webp', 1480, 620, 250, W(2, 'énième') - 0.3, T[3], 'right')
s.cross(1480, 620, W(2, 'sérum') + 0.1, T[3], 300)
scenes.append((s, 2))

# 3 ------------------------------------------------------------------- K's story
s = Scene('s3', T[3], T[4])
r = W(3, 'ruinée')
a = s.obj('woman-smooth.webp', 960, 650, 560, T[3] + 0.1, r + 0.35)
b = s.obj('woman-frizz.webp', 960, 650, 600, r - 0.05, T[4], 'scale')
s.js.append(f'tl.fromTo("#{b}", {{x:0}}, {{x:10, duration:.05, ease:"none", yoyo:true, repeat:9}}, {s.L(r)});')
s.emo('✨', 720, 430, W(3, 'parfaite'), r, 80)
s.emo('✨', 1210, 520, W(3, 'parfaite') + 0.1, r, 60)
s.obj('vapor.webp', 560, 620, 520, r + 0.1, T[4] - 0.05, 'left', flat=True, amp=16, style='mix-blend-mode:multiply;')
s.pill(1480, 560, '⏱️ <span id="s3-min">0</span> min', W(3, 'parfaite') + 0.1, T[4] - 0.05, 34)
s.counter('#s3-min', 0, 10, W(3, 'parfaite') + 0.2, W(3, 'minutes') + 0.2)
s.emo('😩', 1430, 760, W(3, 'humidité'), T[4] - 0.05, 110)
scenes.append((s, 1))

# 4 ------------------------------------------------------------------- tout essayé
s = Scene('s4', T[4], T[5])
rien = W(4, 'rien')
for k, (src, x, w, word) in enumerate([('serum.webp', 540, 250, 'sérums'), ('spray.webp', 900, 230, 'sprays'), ('jar.webp', 1330, 400, 'crèmes')]):
    s.obj(src, x, 620, w, W(4, word) - 0.1, rien + 0.95 + k * 0.12, 'bottom', 'down', (k - 1) * 5)
    s.cross(x, 620, rien + k * 0.12, rien + 0.95 + k * 0.12, 200)
s.pill(960, 900, '✅ Tout testé', W(4, 'essayé'), rien + 0.9, 30)
scenes.append((s, 2))

# 5 ------------------------------------------------------------------- the search, then the creation
s = Scene('s5', T[5], T[6], """
#s5-search .bar { width: 940px; background:#FFFDF9; border-radius:999px; padding:26px 40px; display:flex; align-items:center; gap:22px;
  box-shadow:0 24px 50px rgba(74,42,36,.16); font-family:'Montserrat'; font-weight:600; font-size:34px; color:#2A1810; }
#s5-search .row { margin:22px 40px 0; height:64px; border-radius:18px; background:rgba(255,253,249,.92); box-shadow:0 10px 24px rgba(74,42,36,.08);
  display:flex; align-items:center; gap:18px; padding:0 24px; }
#s5-search .sq { width:36px; height:36px; border-radius:10px; background:#EEE6DA; }
#s5-search .ln { height:14px; border-radius:7px; background:#E7DED2; }
""")
born = W(5, 'créé')
txt = "mon soin anti-humidité qui tient"
rows = ''.join(f'<div class="row r{k}"><span class="sq"></span><span class="ln" style="width:{300 - k * 60}px"></span><span style="margin-left:auto; font-family:\'Noto Color Emoji\'">❌</span></div>' for k in range(3))
s.raw(f'<div id="s5-search" class="clip" data-start="{s.L(T[5] + 0.1)}" data-duration="{r2(born - T[5])}" data-track-index="1" style="position:absolute; left:490px; top:420px">'
      f'<div class="pop"><div class="bar"><span style="font-family:\'Noto Color Emoji\'">🔍</span><span><span id="s5-typed"></span><span class="cur gold">|</span></span></div>{rows}</div></div>')
s.js.append(f'tl.fromTo("#s5-search .pop", {{opacity:0, y:60, scale:.9}}, {{opacity:1, y:0, scale:1, duration:.6, ease:"back.out(1.4)"}}, {s.L(T[5] + 0.1)});')
s.js.append(f'(function(){{ const o={{v:0}}; const el=document.getElementById("s5-typed"); const t={json.dumps(txt)}; tl.fromTo(o, {{v:0}}, {{v:t.length, duration:{r2(W(5, "produit") + 0.4 - W(5, "chercher"))}, ease:"none", onUpdate:()=>{{ el.textContent = t.slice(0, Math.round(o.v)); }}}}, {s.L(W(5, "chercher"))}); }})();')
s.js.append(f'tl.fromTo("#s5-search .cur", {{opacity:1}}, {{opacity:0, duration:.4, ease:"steps(1)", yoyo:true, repeat:{int((born - T[5]) / .4)}}}, 0);')
s.js.append(f'tl.fromTo("#s5-search .row", {{opacity:0, y:30}}, {{opacity:1, y:0, duration:.35, stagger:.08, ease:"power2.out"}}, {s.L(W(5, "produit") + 0.3)});')
s.js.append(f'tl.to("#s5-search .pop", {{opacity:0, y:-80, duration:.3, ease:"power2.in"}}, {s.L(born - 0.32)});')
scenes.append((s, 1))

# 6 ------------------------------------------------------------------- how to use
s = Scene('s6', T[6], T[7], """
.step { position:absolute; left:520px; display:flex; align-items:center; gap:22px; }
.step .n { width:64px; height:64px; border-radius:32px; background:#FFFDF9; display:flex; align-items:center; justify-content:center; position:relative;
  font-family:'Montserrat'; font-weight:800; font-size:30px; color:#2A1810; box-shadow:0 12px 24px rgba(74,42,36,.14); }
.step .ck { position:absolute; inset:0; }
.step .t { font-family:'Montserrat'; font-weight:700; font-size:34px; color:#2A1810; width:470px; line-height:1.15; }
""")
STEPS = [("Une noisette", 'noisette', 'essorés'), ("Cheveux essorés, longueurs → pointes", 'essorés', 'coiffes'), ("Coiffe comme d'habitude", 'coiffes', '°C')]
CHECK = ('<svg class="ck" viewBox="0 0 40 40"><circle cx="20" cy="20" r="19" fill="#C08A2E"/>'
         '<path d="M11 20.5 L17.5 27 L29 14" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" pathLength="100" stroke-dasharray="100 120" stroke-dashoffset="100"/></svg>')
for k, (label, w, done) in enumerate(STEPS):
    sid = f's6-step{k}'
    s.raw(f'<div id="{sid}" class="clip step" data-start="{s.L(T[6] + 0.4 + k * 0.1)}" data-duration="{r2(T[7] - T[6] - 0.5 - k * 0.1)}" data-track-index="1" style="top:{380 + k * 150}px">'
          f'<div class="pop" style="display:flex; align-items:center; gap:22px"><div class="n">{k + 1}{CHECK}</div><div class="t">{label}</div></div></div>')
    s.js.append(f'tl.fromTo("#{sid} .pop", {{opacity:0, x:-60}}, {{opacity:.35, x:0, duration:.5, ease:"power3.out"}}, {s.L(T[6] + 0.4 + k * 0.1)});')
    s.js.append(f'tl.to("#{sid} .pop", {{opacity:1, x:10, duration:.3, ease:"power2.out"}}, {s.L(W(6, w) - 0.15)});')
    s.js.append(f'tl.fromTo("#{sid} .ck", {{scale:0, transformOrigin:"50% 50%"}}, {{scale:1, duration:.35, ease:"back.out(2)"}}, {s.L(W(6, done))});')
    s.js.append(f'tl.fromTo("#{sid} .ck path", {{strokeDashoffset:100}}, {{strokeDashoffset:0, duration:.3, ease:"power2.out", autoRound:false}}, {s.L(W(6, done) + 0.1)});')
s.obj('finger-gel.webp', 1450, 600, 540, W(6, 'noisette') - 0.1, W(6, 'essorés') - 0.1, 'bottom', rot=-4)
s.obj('towel.webp', 1450, 620, 640, W(6, 'essorés'), W(6, 'longueurs') - 0.05, 'right')
s.obj('smooth-lock.webp', 1450, 600, 360, W(6, 'longueurs'), W(6, 'coiffes') - 0.1, 'top')
hand = s.emo('👇', 1600, 430, W(6, 'longueurs') + 0.2, W(6, 'coiffes'), 60)
s.js.append(f'tl.to("#{hand}", {{y:370, duration:{r2(W(6, "pointes") - W(6, "longueurs"))}, ease:"power1.inOut"}}, {s.L(W(6, "longueurs") + 0.3)});')
s.obj('flat-iron.webp', 1430, 580, 720, W(6, 'coiffes'), T[7], 'right', rot=-6)
s.pill(1430, 850, '🔥 Jusqu\'à <span class="gold" id="s6-deg">0 °C</span>', W(6, 'jusqu') - 0.1, T[7], 38)
s.counter('#s6-deg', 0, 230, W(6, 'jusqu'), W(6, '°C') + 0.3, ' °C')
scenes.append((s, 1))

# 7 ------------------------------------------------------------------- the invisible veil
s = Scene('s7', T[7], T[8], """
.fiber img { -webkit-mask-image: linear-gradient(to right, transparent, black 14%, black 86%, transparent); mask-image: linear-gradient(to right, transparent, black 14%, black 86%, transparent); filter:none; }
#s7-wipe { position:absolute; inset:0; clip-path: inset(0 100% 0 0); }
#s7-glint { position:absolute; left:560px; top:390px; width:40px; height:420px; opacity:0;
  background: radial-gradient(ellipse, rgba(255,230,160,.95), rgba(232,194,122,0) 70%); filter: blur(6px); }
""")
v = W(7, 'voile')
w_end = W(7, 'invisible') + 0.7
s.obj('fiber-open.webp', 1150, 600, 1180, T[7] + 0.05, v + 1.6, 'right', amp=0, flat=True)
s.html[-1] = s.html[-1].replace('class="clip obj flat"', 'class="clip obj flat fiber"')
s.raw(f'<div id="s7-wipe" class="clip" data-start="{s.L(v - 0.2)}" data-duration="{r2(T[8] - v + 0.2)}" data-track-index="2">'
      f'<div class="obj fiber" style="left:1150px; top:600px; width:1180px"><img src="assets/img/fiber-sealed.webp" alt=""></div></div>')
s.raw(f'<div id="s7-glintc" class="clip" data-start="{s.L(v)}" data-duration="{r2(w_end - v + 0.1)}" data-track-index="3"><div id="s7-glint"></div></div>')
s.js.append(f'tl.fromTo("#s7-wipe", {{clipPath:"inset(0 100% 0 0)"}}, {{clipPath:"inset(0 0% 0 0)", duration:{r2(w_end - v)}, ease:"power2.inOut"}}, {s.L(v)});')
s.js.append(f'tl.fromTo("#s7-glint", {{x:0, opacity:1}}, {{x:1180, opacity:1, duration:{r2(w_end - v)}, ease:"power2.inOut"}}, {s.L(v)});')
s.pill(760, 880, f'<svg width="32" height="32" viewBox="0 0 40 40"><circle cx="20" cy="20" r="19" fill="#C08A2E"/><path d="M11 20.5 L17.5 27 L29 14" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/></svg> Anti-frisottis', W(7, 'protège'), T[8], 30)
s.pill(1160, 880, f'<svg width="32" height="32" viewBox="0 0 40 40"><circle cx="20" cy="20" r="19" fill="#C08A2E"/><path d="M11 20.5 L17.5 27 L29 14" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/></svg> Anti-humidité', W(7, 'humidité'), T[8], 30)
n72 = W(7, '72')
s.pill(1600, 880, '<span id="s7-h" style="color:#E8C27A">0h*</span>', n72 - 0.1, T[8], 46, True)
s.counter('#s7-h', 0, 72, n72, END(7) + 0.2, 'h*')
scenes.append((s, 2))

# 8 ------------------------------------------------------------------- weather cards
s = Scene('s8', T[8], T[9], """
.card { position:absolute; transform: translate(-50%,-50%); }
.card .pop > .fl { width:280px; height:300px; border-radius:36px; background:#FFFDF9; box-shadow:0 30px 60px rgba(74,42,36,.16);
  display:flex; flex-direction:column; align-items:center; justify-content:center; gap:16px; }
.card .e { font-family:'Noto Color Emoji'; font-size:100px; }
.card .l { font-family:'Montserrat'; font-weight:700; font-size:32px; color:#2A1810; display:flex; gap:10px; align-items:center; }
.card .ck2 { width:34px; height:34px; }
""")
l = W(8, 'lisses')
for k, (e, label, w, x) in enumerate([('🌧️', 'Pluie', 'pluie', 420), ('🌫️', 'Vapeur', 'vapeur', 760), ('☀️', 'Chaleur', 'chaleur', 1100)]):
    t = W(8, w)
    i, _ = s.clip('card', x, 430, f'<div class="e">{e}</div><div class="l">{label} <svg class="ck2" viewBox="0 0 40 40"><circle cx="20" cy="20" r="19" fill="#C08A2E"/><path d="M11 20.5 L17.5 27 L29 14" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/></svg></div>', t, T[9])
    s.js.append(f'tl.fromTo("#{i} .pop", {{opacity:0, scale:0, rotation:10}}, {{opacity:1, scale:1, rotation:0, duration:.55, ease:"back.out(1.8)"}}, {s.L(t)});')
    s.js.append(f'tl.fromTo("#{i} .ck2", {{scale:0, transformOrigin:"50% 50%"}}, {{scale:1, duration:.3, ease:"back.out(2.4)"}}, {s.L(l + k * 0.1)});')
    s.float(i, t + 0.6, T[9], 6, 1.8)
    s.leave(i, T[9])
s.obj('rain-strands.webp', 820, 800, 1150, l - 0.15, T[9], 'left', flat=True,
      style='-webkit-mask-image:linear-gradient(to right, transparent, black 10%); mask-image:linear-gradient(to right, transparent, black 10%);')
scenes.append((s, 1))

# 9 ------------------------------------------------------------------- jusqu'au lendemain
s = Scene('s9', T[9], T[10], """
#s9-track { position:absolute; left:360px; top:800px; width:1000px; height:10px; border-radius:5px; background:#E9E0D4; }
#s9-fill { position:absolute; left:0; top:0; width:1000px; height:10px; border-radius:5px; background:linear-gradient(90deg,#E8C27A,#C08A2E); transform-origin: 0 50%; }
#s9-sun { position:absolute; left:-40px; top:-38px; width:80px; text-align:center; font-family:'Noto Color Emoji'; font-size:64px; }
.s9-lbl { position:absolute; top:850px; font-family:'Montserrat'; font-weight:700; font-size:30px; color:#7A5E48; }
""")
a, b = W(9, 'coiffée'), W(9, 'lendemain') + 0.4
s.obj('smooth-lock.webp', 860, 470, 330, T[9] + 0.05, T[10] - 0.05, 'scale')
s.raw(f'<div id="s9-tl" class="clip" data-start="{s.L(T[9])}" data-duration="{r2(T[10] - T[9])}" data-track-index="2">'
      '<div id="s9-track"><div id="s9-fill"></div><div id="s9-sun"><span class="d1">☀️</span></div></div>'
      '<div class="s9-lbl" style="left:280px">Aujourd\'hui 8h</div><div class="s9-lbl" id="s9-next" style="left:1280px">Lendemain ✓</div></div>')
s.js.append(f'tl.fromTo("#s9-tl", {{opacity:0}}, {{opacity:1, duration:.4}}, 0);')
s.js.append(f'tl.fromTo("#s9-fill", {{scaleX:0}}, {{scaleX:1, duration:{r2(b - a - 0.2)}, ease:"power2.inOut"}}, {s.L(a + 0.2)});')
s.js.append(f'tl.fromTo("#s9-sun", {{x:0}}, {{x:1000, duration:{r2(b - a - 0.2)}, ease:"power2.inOut"}}, {s.L(a + 0.2)});')
s.js.append(f'tl.fromTo("#s9-next", {{color:"#7A5E48"}}, {{color:"#2A1810", duration:.2}}, {s.L(b)});')
s.js.append(f'tl.to("#s9-tl", {{opacity:0, duration:.3}}, {s.L(T[10] - 0.35)});')
scenes.append((s, 2))

# 10 ------------------------------------------------------------------ the weather shield + end card
s = Scene('s10', T[10], TOTAL)
soin, bq = W(10, 'soin'), W(10, 'bouclier')
endT = END(10) + 0.4
for k, (src, x, w) in enumerate([('serum.webp', 380, 150), ('spray.webp', 560, 140), ('jar.webp', 1400, 200)]):
    s.obj(src, x, 640, w, T[10] + 0.1 + k * 0.08, soin + 0.9 + k * 0.06, 'bottom', 'down', style='filter:grayscale(1); opacity:.85;')
    s.cross(x, 640, soin + k * 0.06, soin + 0.9 + k * 0.06, 140)
s.raw(f'<div id="s10-shield" class="clip" data-start="{s.L(bq - 0.1)}" data-duration="{r2(TOTAL - bq + 0.1)}" data-track-index="2" style="position:absolute; inset:0">'
      '<svg width="1920" height="1080" style="position:absolute; inset:0; overflow:visible"><defs><linearGradient id="sg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F3D58E"/><stop offset="1" stop-color="#B07A22"/></linearGradient></defs>'
      '<path id="s10-path" d="M960 215 C1100 265 1190 270 1270 270 C1285 560 1190 790 960 945 C730 790 635 560 650 270 C730 270 820 265 960 215 Z" fill="rgba(243,213,142,.10)" stroke="url(#sg)" stroke-width="10" stroke-linejoin="round" pathLength="100" stroke-dasharray="100 120" stroke-dashoffset="100" style="filter:drop-shadow(0 0 18px rgba(232,194,122,.8))"/></svg>'
      + ''.join(f'<div class="drop" style="position:absolute; left:{600 + (k * 37) % 720}px; top:120px; width:4px; height:40px; border-radius:2px; background:linear-gradient(rgba(127,166,201,0), rgba(127,166,201,.85))"></div>' for k in range(20))
      + '</div>')
s.js.append(f'tl.fromTo("#s10-path", {{strokeDashoffset:100}}, {{strokeDashoffset:0, duration:.9, ease:"power3.out", autoRound:false}}, {s.L(bq - 0.1)});')
for k in range(20):
    x = 600 + (k * 37) % 720
    stop = 215 + abs(x - 960) / 310 * 55 - 40 - 120
    per = 0.6 + (k * 0.137) % 0.4
    s.js.append(f'tl.fromTo("#s10-shield .drop:nth-of-type({k + 1})", {{y:0, opacity:1}}, {{y:{r2(stop)}, duration:{r2(per)}, ease:"none", repeat:{int((TOTAL - bq) / per)}}}, {s.L(bq + (k * 0.071) % per)});')
s.raw(f'<div id="s10-logo" class="clip obj" data-start="{s.L(endT)}" data-duration="{r2(TOTAL - endT)}" data-track-index="3" style="left:300px; top:560px; width:260px">'
      '<div class="pop"><div class="fl"><img src="assets/img/logo.png" alt="GLOSS BY K" style="border-radius:50%; filter:none; box-shadow:0 30px 60px rgba(42,24,16,.35), 0 0 0 6px rgba(232,194,122,.35)"></div></div></div>')
s.enter('s10-logo', endT, 'scale')
s.pill(1620, 560, 'glossbyk.com', endT + 0.3, None, 34, True)
s.raw(f'<div id="s10-tag" class="clip" data-start="{s.L(endT + 0.5)}" data-duration="{r2(TOTAL - endT - 0.5)}" data-track-index="4" style="position:absolute; left:0; right:0; top:960px; text-align:center">'
      '<div class="pop" style="font-family:\'Playfair Display\'; font-style:italic; font-size:46px; color:#C08A2E" data-var-text="tagline">Tes cheveux ne devraient jamais dépendre de la météo.</div></div>')
s.js.append(f'tl.fromTo("#s10-tag .pop", {{opacity:0, y:20}}, {{opacity:1, y:0, duration:.5, ease:"power2.out"}}, {s.L(endT + 0.5)});')
scenes.append((s, 1))

for sc, _ in scenes:
    sc.write()

# ------------------------------------------------------------------ captions (one host, one group per line)
cap_html, cap_js = [], []
for n in range(1, 11):
    a0, a1 = T[n] - 0.1, (T[n + 1] if n < 10 else TOTAL)
    spans = []
    for i, tk in enumerate(tokens(n)):
        chip, acc = tk.startswith('['), (not tk.startswith('[')) and tk.startswith('*')
        txt = re.sub(r'[\[\]]', '', tk) if chip else tk.replace('*', '')
        cls = 'cw' + (' chip' if chip else '') + (' acc' if acc else '')
        spans.append(f'<span class="{cls}">{txt}</span>')
        t = tok_time(n, i) - 0.05 - a0
        cap_js.append(f'tl.fromTo("#cap{n} .cw:nth-child({i + 1})", {{opacity:0, y:26, filter:"blur(10px)"}}, {{opacity:1, y:0, filter:"blur(0px)", duration:.3, ease:"expo.out"}}, {r2(a0 + t)});')
    cap_html.append(f'<div id="cap{n}" class="clip caption-group" data-start="{r2(a0)}" data-duration="{r2(a1 - a0)}" data-track-index="1">{"".join(spans)}</div>')
    if n < 10:
        cap_js.append(f'tl.to("#cap{n} .cw", {{opacity:0, filter:"blur(8px)", duration:.16}}, {r2(a1 - 0.18)});')
open(os.path.join(ROOT, 'compositions', 'captions.html'), 'w').write(f"""<template>
  <style>
    {FONTS}
    #root {{ position: absolute; inset: 0; }}
    .caption-group {{ position:absolute; left:160px; right:160px; top:58px; display:flex; flex-wrap:wrap; justify-content:center; column-gap:.27em; row-gap:8px;
      font-family:'Montserrat'; font-weight:700; font-size:48px; line-height:1.15; color:#2A1810; }}
    .cw {{ display:inline-block; }}
    .cw.acc {{ font-family:'Playfair Display'; font-style:italic; font-weight:500; font-size:56px; color:#A06F1C; }}
    .cw.chip {{ background:#2A1810; color:#FFFDF9; border-radius:14px; padding:2px 16px; box-shadow:0 10px 24px rgba(42,24,16,.25); }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1920" data-height="1080" data-layout-allow-overlap>
    {chr(10).join('    ' + h for h in cap_html)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {chr(10).join('    ' + j for j in cap_js)}
    window.__timelines["captions"] = tl;
  </script>
</template>
""")

# ------------------------------------------------------------------ root: scene hosts, hero tube, disclaimer, audio
hosts = []
for sc, lane in scenes:
    hosts.append(f'<div id="{sc.id}" data-composition-id="{sc.id}" data-composition-src="compositions/{sc.id}.html" data-start="{r2(sc.S)}" '
                 f'data-duration="{r2(sc.E - sc.S)}" data-track-index="{lane}" data-track-kind="graphics" data-width="1920" data-height="1080"></div>')
hosts.append(f'<div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{TOTAL}" '
             f'data-track-index="4" data-track-kind="captions" data-width="1920" data-height="1080"></div>')

born = W(5, 'créé')
K = [born, T[6], T[6] + 0.6, T[8], T[8] + 0.6, T[10], T[10] + 0.7]
X = [960, 960, 300, 300, 1640, 1640, 960]
Y = [600, 600, 640, 640, 660, 660, 600]
Wd = [300, 300, 220, 220, 200, 200, 240]
R = [0, 0, -6, -6, 6, 6, 0]
tube_js = [f'tl.fromTo("#tube .in", {{y:-520, rotation:25, opacity:0}}, {{y:0, rotation:0, opacity:1, duration:.9, ease:"back.out(1.2)"}}, {r2(born)});',
           f'tl.fromTo("#tube .glow", {{scale:.4, opacity:0}}, {{scale:1, opacity:1, duration:.9, ease:"power3.out"}}, {r2(born)});']
for k in range(3):
    tube_js.append(f'tl.fromTo("#tube .ring{k}", {{scale:0, opacity:.9}}, {{scale:1, opacity:0, duration:1.1, ease:"power3.out"}}, {r2(born + k * 0.15)});')
for k in range(1, len(K)):
    if K[k] - K[k - 1] > 0.05 and (X[k], Y[k], Wd[k], R[k]) != (X[k - 1], Y[k - 1], Wd[k - 1], R[k - 1]):
        tube_js.append(f'tl.fromTo("#tube .mv", {{x:{X[k - 1] - 960}, y:{Y[k - 1] - 600}, scale:{r2(Wd[k - 1] / 300)}, rotation:{R[k - 1]}}}, '
                       f'{{x:{X[k] - 960}, y:{Y[k] - 600}, scale:{r2(Wd[k] / 300)}, rotation:{R[k]}, duration:{r2(K[k] - K[k - 1])}, ease:"power3.inOut", immediateRender:false}}, {r2(K[k - 1])});')
n_fl = int((TOTAL - born - 0.9) / 1.8) - 1
tube_js.append(f'tl.fromTo("#tube .fl", {{y:-8}}, {{y:8, duration:1.8, ease:"sine.inOut", yoyo:true, repeat:{n_fl}}}, {r2(born + 0.9)});')

tube_local = [re.sub(r', (-?[0-9.]+)\);$', lambda mm: f', {r2(max(0, float(mm.group(1)) - born))});', j).replace('#tube ', '#tube-root ') for j in tube_js]
TUBE_CSS = """
    #tube-root { position:absolute; inset:0; pointer-events:none; }
    #tube-root .mv { position:absolute; left:810px; top:233px; width:300px; height:733px; }
    #tube-root .glow { position:absolute; left:-210px; top:6px; width:720px; height:720px; border-radius:50%; background: radial-gradient(circle, rgba(232,194,122,.5), rgba(232,194,122,0) 62%); }
    #tube-root .ring { position:absolute; left:-150px; top:66px; width:600px; height:600px; border-radius:50%; border:3px solid #E8C27A; }
    #tube-root img { width:300px; display:block; filter: drop-shadow(0 40px 40px rgba(74,42,36,.30)) drop-shadow(0 8px 10px rgba(74,42,36,.2)); }
"""
open(os.path.join(ROOT, 'compositions', 'tube.html'), 'w').write("""<template>
  <style>
    #root { position: absolute; inset: 0; }
""" + TUBE_CSS + """  </style>
  <div id="root" data-composition-id="tube" data-width="1920" data-height="1080" data-layout-allow-overflow>
    <div id="tube-root">
      <div class="mv"><div class="glow"></div><div class="ring ring0"></div><div class="ring ring1"></div><div class="ring ring2"></div>
        <div class="fl"><div class="in"><img src="assets/img/tube-gen.webp" alt="Mirror 72H"></div></div></div>
    </div>
  </div>
  <script>
    const tl = gsap.timeline({ paused: true });
""" + '\n'.join('    ' + j for j in tube_local) + """
    window.__timelines["tube"] = tl;
  </script>
</template>
""")

aud = []
for n in range(1, 11):
    aud.append(f'<audio id="vo{n}" class="clip" src="assets/audio/vo{n}.wav" data-start="{r2(T[n])}" data-duration="{r2(VO[str(n)]["d"])}" data-track-index="10" data-volume="1"></audio>')
aud.append(f'<audio id="music" class="clip" src="assets/audio/musique.wav" data-start="0" data-duration="{TOTAL}" data-track-index="11" data-volume="0.55"></audio>')

open(os.path.join(ROOT, 'index.html'), 'w').write(f"""<!doctype html>
<html lang="fr" data-composition-variables='[{{"id":"tagline","type":"string","label":"Phrase de fin","default":"Tes cheveux ne devraient jamais dépendre de la météo."}}]'>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="assets/gsap.min.js"></script>
    <style>
      {FONTS}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: #FBF8F4; }}
      #root {{ width: 100%; height: 100%; position: relative; }}
      #bg {{ position:absolute; inset:0; background: radial-gradient(ellipse 80% 75% at 50% 45%, #FFFFFF 0%, #FBF8F4 60%, #F1EAE1 100%); }}
      #floor {{ position:absolute; left:360px; right:360px; top:900px; height:90px; border-radius:50%; background: radial-gradient(ellipse, rgba(74,42,36,.10), rgba(74,42,36,0) 70%); }}
      #tube {{ z-index: 20; }}
      #disc {{ position:absolute; left:0; right:0; bottom:22px; text-align:center; font-family:'Montserrat'; font-weight:600; font-size:22px; color:#7A5E48; z-index:30; }}
      .scenes > div {{ z-index: 10; }}
      #captions {{ z-index: 40; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
      <div id="bg"></div>
      <div id="floor"></div>
      {chr(10).join('      ' + h for h in hosts)}
      <div id="tube" data-composition-id="tube" data-composition-src="compositions/tube.html" data-start="{r2(born)}" data-duration="{r2(TOTAL - born)}" data-track-index="3" data-track-kind="graphics" data-width="1920" data-height="1080"></div>
      <div id="disc" class="clip" data-layout-ignore data-start="{r2(T[7])}" data-duration="{r2(TOTAL - T[7])}" data-track-index="5">
        <span class="t">*Selon le type de cheveux, le coiffage et la météo. Les résultats peuvent varier.</span>
      </div>
      {chr(10).join('      ' + a for a in aud)}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#disc .t", {{ opacity: 0 }}, {{ opacity: 1, duration: .4 }}, {r2(T[7])});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
""")
print('ok', TOTAL, [round(t, 2) for t in T])
