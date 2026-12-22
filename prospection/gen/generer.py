"""Génère une maquette de site par prospect (prospects-100.csv) dans ../maquettes/<slug>/index.html.
Usage : python3 generer.py [auteur]"""
import csv, html, os, re, sys, unicodedata, urllib.parse, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
OUT = os.path.join(ROOT, 'maquettes')
AUTEUR = sys.argv[1] if len(sys.argv) > 1 else 'Lina'
TPL = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()


def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def h(s): return html.escape(s, quote=True)


# ------------------------------------------------------------------ objets 3D en CSS (un par métier)
POLE = ('<div class="pole"><div class="cap t"></div><div class="glass"><div class="stripes"></div></div><div class="cap b"></div></div>',
        """.pole{position:absolute;inset:0;animation:fl 6s ease-in-out infinite alternate;transform-style:preserve-3d}
@keyframes fl{from{transform:translateY(-8px) rotateZ(-3deg)}to{transform:translateY(8px) rotateZ(3deg)}}
.pole .glass{position:absolute;left:12%;right:12%;top:13%;bottom:13%;border-radius:40px;overflow:hidden;box-shadow:inset 0 0 0 2px rgba(255,255,255,.25),0 30px 60px -20px rgba(0,0,0,.6)}
.pole .stripes{position:absolute;inset:-60% 0;background:repeating-linear-gradient(-32deg,#c0392b 0 18px,#f5f1ea 18px 36px,#1f4fa0 36px 54px,#f5f1ea 54px 72px);animation:sp 2.6s linear infinite}
@keyframes sp{to{transform:translateY(102px)}}
.pole .glass::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.55),rgba(255,255,255,.35) 32%,rgba(255,255,255,.05) 48%,rgba(0,0,0,.6))}
.pole .cap{position:absolute;left:4%;right:4%;height:15%;border-radius:50% 50% 12px 12px/60% 60% 12px 12px;background:linear-gradient(90deg,#6b5a3a,#f6e2a8 35%,#b8954f 55%,#4d3f26)}
.pole .cap.t{top:0}.pole .cap.b{bottom:0;border-radius:12px 12px 50% 50%/12px 12px 60% 60%}""", 92, 300)
FLACON = ('<div class="fl3"><div class="cap"></div><div class="neck"></div><div class="body"><div class="liq"></div><i></i></div></div>',
          """.fl3{position:absolute;inset:0;animation:fl 6s ease-in-out infinite alternate}
@keyframes fl{from{transform:translateY(-10px) rotate(-8deg)}to{transform:translateY(10px) rotate(6deg)}}
.fl3 .cap{position:absolute;left:30%;right:30%;top:0;height:42%;border-radius:14px 14px 6px 6px;background:linear-gradient(90deg,#1b1b1b,#6d6d6d 30%,#2a2a2a 55%,#0d0d0d);box-shadow:0 10px 20px -8px rgba(0,0,0,.5)}
.fl3 .neck{position:absolute;left:34%;right:34%;top:41%;height:6%;background:linear-gradient(90deg,#ccc,#fff,#aaa)}
.fl3 .body{position:absolute;left:4%;right:4%;top:46%;bottom:0;border-radius:26px;overflow:hidden;background:rgba(255,255,255,.18);box-shadow:inset 0 0 0 2px rgba(255,255,255,.55),0 40px 60px -25px rgba(0,0,0,.45);backdrop-filter:blur(4px)}
.fl3 .liq{position:absolute;inset:8% 8% 7%;border-radius:18px;background:linear-gradient(160deg,var(--acc2),var(--acc) 55%,color-mix(in srgb,var(--acc) 60%,#000))}
.fl3 .body i{position:absolute;left:14%;top:10%;width:16%;height:70%;border-radius:20px;background:linear-gradient(180deg,rgba(255,255,255,.85),rgba(255,255,255,0))}""", 130, 240)
ORBE = ('<div class="orb"><i></i></div>',
        """.orb{position:absolute;inset:0;border-radius:50%;background:conic-gradient(from 0deg,var(--acc),var(--acc2),#fff,var(--acc));animation:rot 9s linear infinite,fl 6s ease-in-out infinite alternate;filter:saturate(1.1);box-shadow:0 40px 80px -30px rgba(0,0,0,.5)}
.orb::before{content:"";position:absolute;inset:4%;border-radius:50%;background:radial-gradient(circle at 32% 28%,rgba(255,255,255,.95),rgba(255,255,255,.15) 30%,transparent 60%),radial-gradient(circle at 70% 80%,rgba(0,0,0,.35),transparent 55%);backdrop-filter:blur(6px)}
.orb i{position:absolute;inset:-12%;border-radius:50%;border:1px solid rgba(255,255,255,.55);transform:rotateX(70deg);animation:rot 6s linear infinite reverse}
@keyframes rot{to{rotate:360deg}}@keyframes fl{from{translate:0 -10px}to{translate:0 10px}}""", 180, 180)

# ------------------------------------------------------------------ métiers
M = {
 'Barbier': dict(label='Barbier', obj=POLE, font=("'Bebas Neue',Impact,sans-serif", 'Bebas+Neue'), weight='400',
   palettes=[dict(BG='#0c0a08', BG2='#17130f', INK='#f3ece2', MUTE='#a89c8c', ACC='#c9a35b', ACC2='#f1d9a0', LINE='rgba(243,236,226,.12)', ACC_INK='#120d06'),
             dict(BG='#0a0d0c', BG2='#121816', INK='#eef2ee', MUTE='#93a39b', ACC='#d0b27a', ACC2='#f0e3c2', LINE='rgba(238,242,238,.12)', ACC_INK='#0d0a05'),
             dict(BG='#100a0a', BG2='#1a1111', INK='#f6ecea', MUTE='#ad9894', ACC='#c4473a', ACC2='#f3b7a5', LINE='rgba(246,236,234,.12)', ACC_INK='#fff')],
   tagline=['La coupe nette, la barbe parfaite. Vous ressortez une autre personne.', 'Dégradés précis, barbe taillée au rasoir. Le geste du vrai barbier.', 'Votre style, au millimètre. Installez-vous, on s\'occupe du reste.'],
   marquee=['Dégradé', 'Taille de barbe', 'Rasage à l\'ancienne', 'Contours au rasoir', 'Soin barbe', 'Coupe enfant'],
   svc_kicker='Prestations', svc_title='Le <em>savoir-faire</em> du barbier.', svc_sub='Chaque coupe commence par un vrai conseil : votre visage, votre style, votre quotidien.',
   cards=[('Coupe & dégradé', 'Low, mid, high, taper : un dégradé propre, fondu et symétrique.'), ('Barbe sculptée', 'Tracé net, contours au rasoir et serviette chaude.'), ('Le combo', 'Coupe + barbe, la formule complète pour ressortir impeccable.')],
   gal_kicker='Réalisations', gal_title='Le résultat <em>parle</em>.', caps=['Dégradé', 'Barbe', 'Contours', 'Finitions', 'Ambiance'],
   why_kicker='Pourquoi nous', why_title='Plus qu\'une <em>coupe</em>.', why=[('Précision', 'Des finitions au rasoir, sans compromis.'), ('Conseil', 'On adapte la coupe à votre visage et à votre style.'), ('Ambiance', 'Un vrai salon de quartier où l\'on prend son temps.')],
   final_kicker='Prêt pour la coupe ?', final_title='Réservez <em>votre</em> place.', cta='Réserver ma coupe'),
 'Onglerie': dict(label='Onglerie', obj=FLACON, font=("'Cormorant Garamond',Georgia,serif", 'Cormorant+Garamond:ital,wght@0,500;0,600;1,500'), weight='600',
   palettes=[dict(BG='#fbf4f1', BG2='#ffffff', INK='#2b1a1e', MUTE='#8a6f74', ACC='#c9587a', ACC2='#f6b3c6', LINE='rgba(43,26,30,.10)', ACC_INK='#fff'),
             dict(BG='#f7f3ee', BG2='#ffffff', INK='#26201b', MUTE='#867565', ACC='#b48a5a', ACC2='#ecd3b0', LINE='rgba(38,32,27,.10)', ACC_INK='#fff'),
             dict(BG='#f5f2f8', BG2='#ffffff', INK='#221c2c', MUTE='#7c7189', ACC='#8a5cc9', ACC2='#d9c3f5', LINE='rgba(34,28,44,.10)', ACC_INK='#fff')],
   tagline=['Des ongles qui attirent tous les regards. Pose, nail art et soin, avec une précision d\'orfèvre.', 'Votre manucure de rêve, pensée dans les moindres détails.', 'Gel, semi-permanent, nail art : des mains sublimées, qui tiennent.'],
   marquee=['Semi-permanent', 'Pose gel', 'Nail art', 'Manucure russe', 'Remplissage', 'Beauté des pieds'],
   svc_kicker='Prestations', svc_title='Des mains <em>sublimées</em>.', svc_sub='Hygiène irréprochable, produits de qualité et un vrai sens du détail, de la cuticule au top coat.',
   cards=[('Semi-permanent', 'Une couleur brillante et impeccable, sans écaille, pendant des semaines.'), ('Pose & extensions', 'Gel ou capsules : la longueur et la forme de vos rêves.'), ('Nail art', 'Chrome, french, strass, dessins : on crée votre modèle unique.')],
   gal_kicker='Réalisations', gal_title='Nos <em>créations</em>.', caps=['Nail art', 'French', 'Chrome', 'Nude', 'Gel'],
   why_kicker='Pourquoi nous', why_title='Le détail <em>fait tout</em>.', why=[('Précision', 'Une préparation soignée pour une tenue durable.'), ('Hygiène', 'Matériel désinfecté et limes à usage unique.'), ('Sur-mesure', 'Envoyez votre inspiration, on la réalise.')],
   final_kicker='Envie de jolies mains ?', final_title='Réservez <em>votre</em> moment.', cta='Prendre rendez-vous'),
 'Institut': dict(label='Institut de beauté', obj=ORBE, font=("'Cormorant Garamond',Georgia,serif", 'Cormorant+Garamond:ital,wght@0,500;0,600;1,500'), weight='600',
   palettes=[dict(BG='#f3f1ea', BG2='#fbfaf6', INK='#1f2620', MUTE='#6f7a70', ACC='#6f8a6a', ACC2='#cfe0c3', LINE='rgba(31,38,32,.10)', ACC_INK='#fff'),
             dict(BG='#f6f0ea', BG2='#fffaf5', INK='#2a2019', MUTE='#88766a', ACC='#b07a5a', ACC2='#f0d2bd', LINE='rgba(42,32,25,.10)', ACC_INK='#fff'),
             dict(BG='#eef2f3', BG2='#fafcfc', INK='#1a2326', MUTE='#6a7b80', ACC='#4f8a93', ACC2='#c4e3e6', LINE='rgba(26,35,38,.10)', ACC_INK='#fff')],
   tagline=['Une parenthèse rien que pour vous. Soins visage, regard et épilation, en toute douceur.', 'Prenez soin de vous, on s\'occupe du reste.', 'Des soins sur-mesure dans un cocon de calme.'],
   marquee=['Soin visage', 'Extension de cils', 'Rehaussement', 'Épilation', 'Sourcils', 'Massage'],
   svc_kicker='Soins', svc_title='Votre <em>moment</em> beauté.', svc_sub='Des protocoles adaptés à votre peau et à vos envies, réalisés avec des produits choisis avec soin.',
   cards=[('Soin du visage', 'Nettoyage, éclat, hydratation : une peau qui respire.'), ('Regard', 'Extension, rehaussement de cils et restructuration des sourcils.'), ('Épilation', 'Rapide, précise et la plus douce possible.')],
   gal_kicker='L\'institut', gal_title='Un lieu pour <em>souffler</em>.', caps=['Soin', 'Regard', 'Détente', 'Éclat', 'Cocon'],
   why_kicker='Pourquoi nous', why_title='La douceur <em>avant tout</em>.', why=[('Écoute', 'Chaque soin commence par un diagnostic.'), ('Qualité', 'Des produits sélectionnés pour leur efficacité.'), ('Calme', 'Un cocon pour décrocher du quotidien.')],
   final_kicker='Envie d\'une pause ?', final_title='Réservez <em>votre</em> soin.', cta='Réserver un soin'),
}


def imgs(metier):
    d = os.path.join(OUT, 'assets', metier.lower())
    return sorted(f for f in os.listdir(d) if f.lower().endswith(('.jpg', '.jpeg', '.webp', '.png'))) if os.path.isdir(d) else []


def lieu(v, a):
    m = re.search(r'\b(\d{5})\b', a)
    if m and v in ('Marseille', 'Lyon', 'Paris') and m.group(1)[:2] in ('13', '69', '75'):
        arr = int(m.group(1)[-2:])
        return f'{v} {arr}e' if arr > 1 else f'{v} 1er'
    m2 = re.search(r'\b(\d{1,2})e\b', a)
    if v == 'Paris' and m2: return f'Paris {m2.group(1)}e'
    for town in ('Villeurbanne', 'Blagnac', 'Tourcoing', 'Saint-Jacques-de-la-Lande'):
        if town in a: return town
    return v


def build(r):
    met = r['Métier']; cfg = M[met]; k = zlib.crc32(r['Nom'].encode())
    pal = cfg['palettes'][k % 3]; pool = imgs(met)
    pick = lambda i: f'../assets/{met.lower()}/{pool[(k + i) % len(pool)]}' if pool else ''
    nom = r['Nom']; v = r['Ville']; a = r['Adresse / quartier']; ig = r['Instagram'].strip(); tel = r['Téléphone'].strip(); src = r['Source / fiche']
    L = lieu(v, a)
    ig_url = 'https://www.instagram.com/' + ig.lstrip('@').replace(' ', '') + '/' if ig.startswith('@') else ''
    book = src if src.startswith('http') else ''
    if book: cta_url, cta_short = book, 'Réserver'
    elif ig_url: cta_url, cta_short = ig_url, 'Réserver'
    elif tel: cta_url, cta_short = 'tel:' + re.sub(r'[^\d+]', '', tel), 'Appeler'
    else: cta_url, cta_short = '#infos', 'Réserver'
    if tel: alt_url, alt_label, alt_short = 'tel:' + re.sub(r'[^\d+]', '', tel), 'Appeler', 'Appeler'
    elif ig_url and cta_url != ig_url: alt_url, alt_label, alt_short = ig_url, 'Instagram', 'Instagram'
    else: alt_url, alt_label, alt_short = '#infos', 'Nous trouver', 'Plan'
    note = re.search(r'(\d,\d)\s*\((\d+)\s*avis\)', r['Infos'])
    badge = f'<div class="badge fade-in d3">★ <b>{note.group(1)}</b> · {note.group(2)} avis clients</div>' if note else ''
    hero_fade = pal['BG']
    infos = f'<dt>Adresse</dt><dd>{h(a) if a else h(L)}</dd>'
    if tel: infos += f'<dt>Téléphone</dt><dd><a href="tel:{re.sub(r"[^0-9+]", "", tel)}">{h(tel)}</a></dd>'
    if ig: infos += f'<dt>Instagram</dt><dd><a href="{ig_url or "#"}" target="_blank" rel="noopener">{h(ig)}</a></dd>'
    infos += '<dt>Horaires</dt><dd>Sur rendez-vous · horaires à compléter</dd>'
    cards = ''.join(f'<article class="card"><div class="n">0{i+1}</div><h3>{t}</h3><p>{d}</p><a class="go" href="{h(cta_url)}" target="_blank" rel="noopener">Réserver →</a></article>' for i, (t, d) in enumerate(cfg['cards']))
    gal = ''.join(f'<figure class="rv"><img loading="lazy" src="{pick(i+1)}" alt="{h(cfg["caps"][i])}"><figcaption>{cfg["caps"][i]}</figcaption></figure>' for i in range(5)) if pool else ''
    why = ''.join(f'<div class="rv"><b>{t}</b><span>{d}</span></div>' for t, d in cfg['why'])
    mq = ''.join(f'<span>{w}</span>' for w in cfg['marquee'])
    oh, ocss, ow, ohh = cfg['obj']
    fam, furl = cfg['font']
    rep = {
        'NOM': h(nom), 'VILLE': h(v), 'LIEU': h(L), 'METIER_LABEL': cfg['label'], 'METIER_LABEL_LOW': cfg['label'].lower(),
        'TAGLINE': cfg['tagline'][k % 3], 'FONT_DISPLAY_URL': furl, 'FONT_DISPLAY': f"{cfg['weight']} 1em {fam}",
        'IMG_HERO': pick(0), 'HERO_FADE': hero_fade if met != 'Barbier' else pal['BG'],
        'OBJ_HTML': oh, 'OBJ_CSS': ocss, 'OBJ_W': str(ow), 'OBJ_H': str(ohh),
        'CTA_URL': h(cta_url), 'CTA_SHORT': cta_short, 'CTA_LABEL': cfg['cta'], 'ALT_URL': h(alt_url), 'ALT_LABEL': alt_label, 'ALT_SHORT': alt_short,
        'BADGE': badge, 'MARQUEE': mq, 'SVC_KICKER': cfg['svc_kicker'], 'SVC_TITLE': cfg['svc_title'], 'SVC_SUB': cfg['svc_sub'], 'CARDS': cards,
        'GAL_KICKER': cfg['gal_kicker'], 'GAL_TITLE': cfg['gal_title'], 'GALLERY': gal, 'WHY_KICKER': cfg['why_kicker'], 'WHY_TITLE': cfg['why_title'], 'WHY': why,
        'INFOS': infos, 'MAPQ': urllib.parse.quote(f'{nom} {a} {v}'), 'FINAL_KICKER': cfg['final_kicker'], 'FINAL_TITLE': cfg['final_title'],
        'AUTEUR': h(AUTEUR), 'MAP_FILTER': 'grayscale(1) invert(.92) contrast(.9)' if met == 'Barbier' else 'grayscale(.4)',
        **pal,
    }
    out = TPL
    for key in sorted(rep, key=len, reverse=True):
        out = out.replace('{{' + key + '}}', rep[key])
    assert '{{' not in out, re.findall(r'\{\{\w+\}\}', out)
    s = f"{int(r['#']):03d}-{slug(nom)}"
    os.makedirs(os.path.join(OUT, s), exist_ok=True)
    open(os.path.join(OUT, s, 'index.html'), 'w', encoding='utf-8').write(out)
    return s


rows = list(csv.DictReader(open(os.path.join(ROOT, 'prospects-100.csv'), encoding='utf-8-sig'), delimiter=';'))
slugs = [build(r) for r in rows]
open(os.path.join(OUT, 'liste.txt'), 'w').write('\n'.join(slugs))
print(len(slugs), 'maquettes')
