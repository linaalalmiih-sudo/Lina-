import csv
P = "https://www.planity.com/"; F = "Fresha"
# Ville | Métier | Nom | Adresse/quartier | Instagram | Téléphone | Source | Infos
R = """Marseille|Barbier|Le Salon d'Ema|13004|@le.salondema|07 67 95 75 50|Planity|
Marseille|Barbier|Le Barbier du Sud|13009|@lebarbierdusud||planity.com/le-barbier-du-sud-13009-marseille|
Marseille|Barbier|Culture Coiffeur Barbier|13006|@culture.coiffeur_barbier||Planity|
Marseille|Barbier|Falco Barber Shop|13012 La Blancarde||+33 6 20 29 51 67|planity.com/falco-barber-la-blancarde-13012-marseille|RDV par téléphone uniquement pour certaines prestations
Marseille|Barbier|Authentique Barbier|13004|||planity.com/authentique-barbier-13004-marseille|
Marseille|Barbier|Le Barbier de Marseille|13003|||planity.com/le-barbier-de-marseille-13003-marseille-3eme|
Marseille|Onglerie|Glow Nails|13015|@glownails_by_m||planity.com/glow-nails-13015-marseille|
Marseille|Onglerie|Sonails|13011|@solene_ongleriesonails||planity.com/sonails-13011-marseille|Nouvelles clientes par SMS/Instagram
Marseille|Onglerie|Sandrine Fabre styliste ongulaire|13005|@sandrine.nailartist||planity.com/sandrine-fabre-styliste-ongulaire-13005-marseille-05|
Marseille|Onglerie|Oh My Nails||@omn.gestion||Planity|
Marseille|Onglerie|Imagi'Nails|23 rue Alphonse Daudet 13013|||Fresha|
Marseille|Onglerie|Kimychic|107 rue de Rome 13006|||Fresha|
Marseille|Onglerie|Lj Beauty|13010 Chante Perdrix|@ljbeauty13||Planity|
Marseille|Onglerie|Poupette Nail's|Av. de la Capelette 13010|@poupette_nails||planity.com/poupette-nails-13010-marseille|
Marseille|Onglerie|L'Atelier de l'Ongle by Laurena|13010|||planity.com/latelier-de-longle-by-laurena-13010-marseille|
Marseille|Onglerie|Lexa Beauty|Rue du Cardinal Lavigerie 13010|||planity.com/lexa-beauty-13010-marseille-zfj|
Marseille|Onglerie|Kela Beauty|Rue Pierre Doize 13010|||Planity|
Marseille|Onglerie|Myla|Rue Saint-Hermentaire 13008|||planity.com/myla-13008-marseille|Propose aussi des formations
Marseille|Onglerie|Yurinails|13010|||planity.com/yurinails-13010-marseille|
Marseille|Onglerie|Luxy Ongles|13008|||planity.com/luxy-ongles-13008-marseille|
Marseille|Onglerie|NattyStudio|13008|||planity.com/nattystudio-13008-marseille|
Marseille|Onglerie|Tyna Nails|13008|||planity.com/tyna-nails-13008-marseille|
Marseille|Onglerie|Mademoiselle Beauté by Ashley|13008|||planity.com/mademoiselle-beaute-by-ashley-13008-marseille|
Lyon|Barbier|Little Barber|18 rue d'Algérie 69001|||PagesJaunes|
Lyon|Barbier|6th Barbershop|48 rue Turbil 69003|||PagesJaunes|
Lyon|Barbier|Yocolor|102 av. Lacassagne 69003|||Mappy|
Lyon|Barbier|Casa Barbershop Lyon|14 rue Romarin 69001|||Fresha|
Lyon|Barbier|L'Artisan Barbier|11 quai de Bondy 69005|||Fresha|
Lyon|Barbier|Barbier Coiffeur Réza|4 rue Perrod 69004|||Fresha|
Lyon|Barbier|Lorelei Da Barber|127 rue de Gerland 69007|||planity.com/lorelei-da-barber-69007-lyon|5,0 (349 avis), RDV uniquement Planity
Lyon|Barbier|Elina Selin – Barber|127 rue de Gerland 69007|||Planity|
Lyon|Barbier|Fame Barber|62 rue du Colombier 69007|||Planity|4,8 (1168 avis)
Lyon|Barbier|My Barber Shop|69 rue Maryse Bastié 69008|||planity.com/my-barber-shop-69008-lyon|4,9 (335 avis)
Lyon|Barbier|GNTLMN Barber|149 route de Vienne 69008|||Planity|
Lyon|Barbier|Barbier Prestige|263 av. Berthelot 69008|||Planity|
Lyon|Onglerie|Hiba onglerie|69004|@hiba_miss_ongles||Planity|
Lyon|Onglerie|Ikinahime|69008|@ikinahime||planity.com/ikinahime-69008-lyon|
Lyon|Onglerie|La Maison salon privé|69008|@lamaison_lyon||planity.com/la-maison-salon-prive-soins-sur-mesure-69008-lyon|
Lyon|Onglerie|Institut Canfora|69007|||Planity|
Lyon|Onglerie|Beauty RBS|Villeurbanne 69100|@beauty__rbs||planity.com/beauty-rbs-69100-villeurbanne|
Lyon|Onglerie|Glowry Nails|69005|||planity.com/glowrynails-69005-lyon|
Lyon|Onglerie|Myra Beauty||||Fresha|
Lyon|Onglerie|Claws To You||||Fresha|
Toulouse|Barbier|Barber shop rue de Metz|9 rue de Metz 31000|||Fresha|
Toulouse|Barbier|Tonsor & Cie|Capitole|||Fresha|
Toulouse|Barbier|La Caverne du Barbier|Capitole|||Fresha|
Toulouse|Barbier|Chez Dam's||||Fresha|5,0
Toulouse|Barbier|Joker BarberShop|Borderouge Nord|||Fresha|
Toulouse|Onglerie|Laure Nails|31200|@ongletoulouse_laurenails||planity.com/beauty-laure-nails-toulouse-31200|
Toulouse|Onglerie|Pop Atelier|31100 Bordeblanche|@popatelier31||planity.com/pop-atelier-31100-toulouse|
Toulouse|Onglerie|Pose, l'Onglerie|31500|@pose_longlerie||planity.com/pose-31500-toulouse|
Toulouse|Onglerie|L'Atelier Cosy|rue du Canon d'Arcole 31000|@latelier.cosy.toulouse||planity.com/latelier-cosy-31000-toulouse|
Toulouse|Onglerie|Tsumeya Nail Art|31200|@tsumeya_nail.art||planity.com/tsumeya-nail-art-31200-toulouse|
Toulouse|Onglerie|Au Binôme|Blagnac 31700|@aubinome||Planity|
Toulouse|Onglerie|Mon Instant Beauty|31100|||planity.com/mon-instant-beauty-31100-toulouse|
Bordeaux|Onglerie|Lounge Signature|33100|@loungesignature||planity.com/lounge-signature-33100-bordeaux|
Bordeaux|Onglerie|The Lounge Manucure|33800|@theloungenaturalnail||planity.com/the-lounge-manucure-33800-bordeaux|
Bordeaux|Onglerie|Manucure Russe Studio|rue Laclotte 33000|@manucurerussebordeaux||planity.com/manucure-russe-studio-33000-bordeaux|
Bordeaux|Onglerie|Sweet Nails by M|33300|@sweetnails_bym||planity.com/sweet-nails-by-m-33300-bordeaux|
Bordeaux|Onglerie|Tanoounails|33800|||Planity|
Bordeaux|Onglerie|Gogosnail|33000|||planity.com/gogosnail-33000-bordeaux|
Bordeaux|Onglerie|Ritual Nails Club|33000|||planity.com/ritual-nails-club-33000-bordeaux|
Bordeaux|Onglerie|LNails 33|33300|||planity.com/lnails-33-33300-bordeaux|
Bordeaux|Barbier|La barbière de Saint-Paul|rue Buhan|||Planity|
Bordeaux|Barbier|L'artisan Coiffeur de Bordeaux|cours de la Marne|||Planity|
Bordeaux|Barbier|LM Barber||||Fresha|
Bordeaux|Barbier|O2 Barbier||||Fresha|
Bordeaux|Barbier|Barber 5 Étoiles||||Fresha|
Lille|Institut|Atelier 59000|Vauban|||Planity|
Lille|Institut|Sophie Institut|Palais Rameau|||Planity|5,0 (133 avis)
Lille|Institut|La Pose Rosée||||Planity|
Lille|Institut|Noce Institut|rue Léon Gambetta|||planity.com/noce-institut-59000-lille-eqe|4,9 (207 avis)
Lille|Institut|Cherry Beauty||||Planity|
Lille|Institut|Thé en beauté||||Planity|
Lille|Institut|Instant Celest'|Tourcoing 59200|@instant.celest||planity.com/instant-celest-59200-tourcoing|
Lille|Onglerie|Hinaka Nails|59000|Hinaka Nails||planity.com/hinaka-nails-59000-lille|
Lille|Onglerie|Longlaury|59000|@longlaury||planity.com/longlaury-59000-lille|
Lille|Onglerie|LS Beauty à domicile|59800|@laurine.s.beauty|07 88 05 43 49|planity.com/ls-beauty-a-domicile-59800-lille|À domicile
Lille|Onglerie|Flawless Nails|2 rue Gombert 59800|||planity.com/flawless-nails-59800-lille|4,8 (49 avis)
Nice|Barbier|Coiffeur Homme Barbier Nice|6 av. des Diables Bleus 06300|||Fresha|
Nice|Barbier|Prince Barbier|165 av. de la Californie 06200|||Fresha|
Nice|Barbier|Barber cut|6 av. Saint-Augustin 06200|||Fresha|
Nice|Barbier|Le Saloon Coiffeur & Barbier|16 rue Barla 06300|||Fresha|
Nice|Barbier|My Barbershop|50 rue Arson 06300|||Fresha|
Nice|Onglerie|L'instant Nail|06200|@linstant.nail||planity.com/linstant-nail-06200-nice|
Nice|Onglerie|Addict By C|av. Jean Médecin|||planity.com/addict-by-c-nice|
Nice|Onglerie|Le Boudoir de Nina|06100|@boudoirdenina||planity.com/le-boudoir-de-nina-06100-nice|
Nice|Onglerie|Ness Concept|06200|@nessconcept_nice||planity.com/ness-concept-06200-nice|
Nice|Onglerie|Ass Nails|06000|@ass_naiils||planity.com/ass-nails-06000-nice|
Nice|Onglerie|LK Beauty|06200|@lkbeauty_house||planity.com/lk-beauty-06200-nice|
Nice|Onglerie|Nidanailz|06000|@nidanailz||planity.com/nidanailz-06000-nice|
Nice|Onglerie|EeKanna|06000|@eekanna.nails||planity.com/eekanna-06000-nice|
Nice|Onglerie|Fairy Nails|06100|@fairy_nailss___||planity.com/fairy-nails-06100-nice|
Nice|Onglerie|La Folie de Lolo|06300|||planity.com/la-folie-de-lolo-06300-nice|
Paris|Onglerie|La Griffe 75|18e|@lagriffe75||Instagram|RDV uniquement sur Instagram
Paris|Onglerie|City Nails|17e|@city_nails17||planity.com/city-nails-75017-paris|
Paris|Onglerie|Elly Nail Onglerie|rue Ferdinand Flocon 18e|||Fresha|
Paris|Onglerie|Meet Nails|rue Letort 18e|||Fresha|
Paris|Onglerie|Onglerie NYONG|bd Barbès 18e|||Fresha|
Nantes|Barbier|OMA le studio|44200|@oma_le_studio||planity.com/oma-44200-nantes|
Nantes|Barbier|Don Gomez|17 rue de Strasbourg|||planity.com/don-gomez-44000-nantes|
Nantes|Onglerie|Mélinails|137 rue Paul Bellamy|@melinailsnantes||planity.com/melinails-44000-nantes|
Nantes|Onglerie|Atypic Studio|44200|@_nails44||planity.com/atypic-studio-44200-nantes|
Nantes|Onglerie|Lou Nails|44100|||planity.com/lou-nails-onglerie-44100-nantes|5,0 (92 avis)
Nantes|Onglerie|C Nails Tiny Tattoo|44200|||planity.com/cnails-tinytattoo-44200-nantes|
Montpellier|Barbier|Le Barbier Nomade|Rambla des Calissons 34070|||planity.com/le-barbier-nomade-34070-montpellier|5,0 (226 avis)
Montpellier|Barbier|Barber Kong|Quai des Tanneurs 34090|||planity.com/barber-kong-34090-montpellier|4,9 (1019 avis)
Montpellier|Barbier|So Barber|rue de Verdun|||planity.com/sobarber-34000-montpellier|
Montpellier|Barbier|La Loge Barbier|bd de Strasbourg|||planity.com/barber-shop-montpellier-la-loge-barbier-34000|5,0 (30 avis)
Montpellier|Barbier|L'Homme Barber|Marché du Lez|||planity.com/lhomme-barber-34000-montpellier|
Montpellier|Barbier|Barber KB Shop|34070|||planity.com/barber-kb-shop-34070-montpellier|
Montpellier|Onglerie|The Nail Studio by Mathy|34070|@the.nail.studio.by.mathy||planity.com/the-nail-studio-by-mathy-34070-montpellier|
Montpellier|Onglerie|MBO Montpellier|34000|@mbomontpellier||planity.com/mbo-montpellier-34000|
Montpellier|Onglerie|Matica Ongles|34080|@matica_ongles|06 67 42 43 34|planity.com/matica-ongles-34080-montpellier|
Montpellier|Onglerie|Kelyane Nails|34000|@kelyane_nails||planity.com/kelyane-nails-34000-montpellier|
Montpellier|Onglerie|Armonea|34000|@armonea_mtp||planity.com/armonea-34000-montpellier|
Montpellier|Onglerie|Thilma Aesthetic|34070|@thilma.aesthetic||planity.com/thilma-34070-montpellier|Contact SMS uniquement
Strasbourg|Onglerie|Casey Beauty|Passage des Argonautes 67100|@_caseybeauty||Planity|5,0 (114 avis)
Strasbourg|Onglerie|Serenità Institut|67000|@serenità.institut||planity.com/serenita-institut-67000-strasbourg|
Strasbourg|Onglerie|Beauty Lab|67100|@beautylabb._||planity.com/beauty-lab-67100-strasbourg|
Strasbourg|Onglerie|Studio by Erine|67100|@studiobyerine||planity.com/studio-by-erine-67100-strasbourg-dg8|
Strasbourg|Onglerie|Pink Nails|9 rue de la Division Leclerc|||planity.com/pink-nails-67000-strasbourg|
Rennes|Onglerie|Ongles de Breizh|35000|@onglesdebreizh_||planity.com/ongles-de-breizh-35000-rennes|
Rennes|Onglerie|OH by Mel|35200|@ohbymel||planity.com/oh-by-mel-35200-rennes|
Rennes|Onglerie|TRVNails|35000|||planity.com/trvnails-35000-rennes|
Rennes|Onglerie|Lou'nnails|Saint-Jacques-de-la-Lande|@lou_.nnails||Planity|
Rennes|Onglerie|Ornita Nails|35000|||planity.com/ornita-nails-35000-rennes|"""
rows = []
for l in R.strip().split('\n'):
    v, m, n, a, ig, tel, src, info = l.split('|')
    prio = 'A – contacter en DM Instagram' if ig else ('A – appeler' if tel else 'B – trouver le contact')
    if src.startswith('planity.com'): src = 'https://www.' + src
    rows.append([len(rows) + 1, v, m, n, a, ig, tel, src, info, prio, 'Site perso à vérifier', '', '', ''])
H = ['#', 'Ville', 'Métier', 'Nom', 'Adresse / quartier', 'Instagram', 'Téléphone', 'Source / fiche', 'Infos', 'Priorité', 'A-t-il un site ?', 'Maquette envoyée', 'Statut', 'Relance']
with open('prospects-100.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f, delimiter=';'); w.writerow(H); w.writerows(rows)
try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook(); ws = wb.active; ws.title = 'Prospects'; ws.append(H)
    for r in rows: ws.append(r)
    for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F2937')
    for col, wd in zip('ABCDEFGHIJKLMN', [5, 12, 10, 30, 30, 26, 18, 50, 34, 26, 18, 16, 14, 12]): ws.column_dimensions[col].width = wd
    ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions
    wb.save('prospects-100.xlsx'); print('xlsx ok')
except ImportError: print('pas openpyxl')
print(len(rows), sum(1 for r in rows if r[5]), 'avec Instagram')
