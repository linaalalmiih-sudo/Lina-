"""Génère les maquettes scroll-story (moteur story/noir-co.html) pour chaque prospect du CSV.
python3 gen/story_gen.py  ->  maquettes/<NNN-slug>/index.html"""
import csv, os, re, sys, unicodedata
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(D, 'story'))
import fill

def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:40]

PAL = {
 'Barbier': dict(cream='#E9E1D5', panel='#22302F', cocoa='#171310', berry='#2B1E15', ink='#1A1411', milk='#F5F0E8', tan='#9A6B3C', gold='#B08A55', green='#2E3B32'),
 'Onglerie': dict(cream='#F6E7E4', panel='#A63A52', cocoa='#4E1A26', berry='#6E2035', ink='#2A1418', milk='#FBF3F1', tan='#B86A76', gold='#C98E96', green='#5A2A36'),
 'Institut': dict(cream='#F1EBE2', panel='#857056', cocoa='#3A3024', berry='#544433', ink='#241C14', milk='#FAF6F0', tan='#A9834F', gold='#BF9C68', green='#46543F'),
}
TXT = {
 'Barbier': dict(sub='Barbier', giant='BARBE.', over='Votre barbier à {ville}', h1a='Coupe nette,', h1b='barbe soignée',
   l_init='D', l_rest='égradé', l_word1='Dégradé', l_word2='Sur mesure', l_label='Tondeuse & ciseaux', l_pill='Voir les coupes', l_t1='Court', l_t2='Fondu',
   r_init='R', r_rest='asage', r_word1='Rasage', r_word2="À l'ancienne", r_label='Serviette chaude', r_pill='Voir la barbe', r_t1='Taille', r_t2='Rasage',
   s3=['Mousse riche', 'Blaireau', 'Bol en céramique', 'Huile de cèdre', 'Barbe nourrie', 'Finition nette'], s4=['Copeaux de cèdre', 'Lames neuves'],
   cta4='Les prestations', video='barbier'),
 'Onglerie': dict(sub='Onglerie', giant='NAILS.', over='Prothésiste ongulaire · {ville}', h1a='Des ongles', h1b='qui brillent',
   l_init='V', l_rest='ernis', l_word1='Vernis', l_word2='Longue tenue', l_label='Pose soignée', l_pill='Voir les poses', l_t1='Naturel', l_t2='Couleur',
   r_init='N', r_rest='ail art', r_word1='Nail art', r_word2='Sur mesure', r_label='Design unique', r_pill='Voir les designs', r_t1='Court', r_t2='Long',
   s3=['Base nacrée', 'Pinceau précis', 'Coupelle', 'Rouge brillant', 'Finition gel', 'Tenue longue'], s4=['Strass', 'Capsules'],
   cta4='Les prestations', video='onglerie'),
 'Institut': dict(sub='Institut', giant='GLOW.', over='Institut de beauté · {ville}', h1a='Une peau', h1b='qui rayonne',
   l_init='S', l_rest='oin', l_word1='Soin', l_word2='Visage', l_label='Peau éclatante', l_pill='Voir les soins', l_t1='Hydrater', l_t2='Éclat',
   r_init='D', r_rest='étente', r_word1='Détente', r_word2='Totale', r_label='Un moment pour soi', r_pill='Voir les massages', r_t1='Doux', r_t2='Profond',
   s3=['Crème fondante', 'Spatule dorée', 'Pot en verre', 'Sérum doré', 'Peau douce', 'Texture légère'], s4=['Pétales de rose', 'Perles nacrées'],
   cta4='Les prestations', video='institut'),
}

def cfg(row):
    m = row['Métier']; t = TXT[m]; nom = row['Nom'].strip(); ville = row['Ville'].strip()
    ig = row['Instagram'].strip().lstrip('@'); tel = re.sub(r'\D', '', row['Téléphone'])
    src = row['Source / fiche'].strip()
    book = src if src.startswith('http') else (f'tel:+33{tel[1:]}' if tel else (f'https://instagram.com/{ig}' if ig else '#'))
    igu = f'https://instagram.com/{ig}' if ig else book
    contact = f'tel:+33{tel[1:]}' if tel else igu
    c = dict(PAL[m])
    c.update(title=f'{nom} — {t["sub"]} à {ville}', brand=nom.upper(), brand_sub=t['sub'], giant=t['giant'], s1_over=t['over'].format(ville=ville),
             s1_h1a=t['h1a'], s1_h1b=t['h1b'], cta1='Réserver', cta1_url=book, cta2_url=book,
             s3_tags=t['s3'], s4_tags=t['s4'], cta3='Réserver mon créneau', cta3_url=book, cta4=t['cta4'], cta4_url=book,
             nav1='Instagram' if ig else 'Appeler', nav1_url=igu if ig else contact, nav2='Réserver', nav2_url=book,
             chat_url=contact, chat_label='Nous contacter',
             menu=[('Réserver', book)] + ([('Instagram', igu)] if ig else []) + ([('Appeler', contact)] if tel else []) + [('Maquette proposée par Lina', '#')],
             video=f'../assets/video/{t["video"]}.mp4', poster=f'../assets/video/{t["video"]}.jpg', seams=[])
    for k in ('l_init', 'l_rest', 'l_word1', 'l_word2', 'l_label', 'l_pill', 'l_t1', 'l_t2', 'r_init', 'r_rest', 'r_word1', 'r_word2', 'r_label', 'r_pill', 'r_t1', 'r_t2'):
        c[k] = t[k]
    return c

if __name__ == '__main__':
    rows = list(csv.DictReader(open(os.path.join(D, 'prospects-100.csv'), encoding='utf-8-sig'), delimiter=';'))
    out = os.path.join(D, 'maquettes'); n = 0
    for r in rows:
        if r['Métier'] not in TXT: continue
        d = os.path.join(out, f'{int(r["#"]):03d}-{slug(r["Nom"])}'); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(fill.render(cfg(r))); n += 1
    print(n, 'maquettes')
