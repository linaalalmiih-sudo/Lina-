# Atelier Vision : motion design et campagne concept Coca-Cola

Deux vidéos verticales **1080×1920, 30 i/s, avec son**, prêtes pour TikTok et Reels.

| Fichier | Durée | Rôle |
|---|---|---|
| `exports/atelier-vision-services.mp4` | 18 s | Présente tes services et pousse le « JE VEUX » en DM |
| `exports/coca-spec-stop-sur-ton-prenom.mp4` | 17 s | Campagne **concept** pour Coca-Cola, faite pour générer des commentaires |
| `exports/atelier-vision-ecran-funk-vertical.mp4` | 22,5 s | Motion design « écran d'ordi » (Créer une campagne → Publiée !) sur une musique façon funk brésilien qui ne s'arrête jamais |
| `exports/atelier-vision-story-voix-ia.mp4` | 28 s | Story façon appli photo (jaune vif, stickers, sous-titres karaoké) avec **voix off IA** sur le branding et les campagnes. Texte et prompt dans `PROMPT-VOIX-OFF.md` |
| `exports/atelier-vision-ecran-funk-16x9.mp4` | 22,5 s | La même animation en 16:9 : lance-la en plein écran sur ton ordi et filme l'écran avec ton téléphone |

La musique et les bruitages sont synthétisés de zéro : aucun son n'est sous droits. Tu peux aussi remplacer la bande-son par un son tendance directement dans TikTok (voir plus bas).

---

## 1. Vidéo « Services » : le déroulé

1. **0–3 s** : logo AV doré qui se dessine, puis « ATELIER VISION · STUDIO ».
2. **3–6 s** : accroche « Des pubs qui ont l'air tournées *en studio.* », puis un tampon **SANS LE BUDGET STUDIO** avec un léger tremblement d'écran.
3. **6–11 s** : une interface « Nouvelle campagne » (dans le style de la vidéo de référence). On tape le brief, on clique sur le bouton, les étapes se valident une à une, puis « Campagne prête. »
4. **11–15 s** : tes 4 services, 01 à 04 (campagnes pub IA, motion design, sites clé en main, contenus TikTok et Reels).
5. **15–18 s** : une conversation DM où l'on tape « JE VEUX » et l'envoie. Le message **ENVOIE « JE VEUX » EN DM** s'affiche avec une flèche qui pulse.

**Légende proposée :**
> Ta marque mérite une pub qui a l'air tournée en studio 🎬 (sans le budget studio).
> Campagnes IA · Motion design · Sites clé en main.
> Envoie « JE VEUX » en DM 👇
> #motiondesign #pubIA #marketingdigital #entrepreneur #petitemarque #branding #creatif

**À épingler en haut du profil.** C'est ta vitrine.

---

## 2. Campagne concept Coca-Cola : « STOP SUR TON PRÉNOM »

### L'idée
Une canette défile avec **50 prénoms à toute vitesse** (environ 10 par seconde). La consigne : **« Mets pause dessus »**. Le prénom sur lequel tu tombes, c'est la personne à qui tu dois un Coca. Tu la tagues en commentaire. La roulette ralentit puis s'arrête sur **« TOI »**.

### Pourquoi ça fait interagir (ce que mesure l'algorithme)
- **Pauses et revisionnages** : impossible de lire tous les prénoms d'un coup, donc les gens reviennent en arrière et regardent plusieurs fois. La durée de visionnage augmente.
- **Commentaires avec tags** : « je suis tombé sur Inès », « @ines tu me dois un Coca ». Chaque tag ramène une nouvelle personne sur la vidéo.
- **Personnalisation** : chacun cherche son propre prénom, et ceux qui ne le trouvent pas le réclament en commentaire. Tu as alors l'idée de la partie 2.
- **Fin en boucle** : la carte de fin enchaîne bien sur le début de la vidéo.

### Légende proposée
> Mets pause ⏸️ Le prénom sur lequel tu tombes, c'est à lui/elle que tu dois un Coca. Tague-le 👇
> (concept spec non officiel, réalisé par Atelier Vision)
> #specad #pubIA #motiondesign #cocacola #marketing #conceptpub

### Commentaire à épingler toi-même
> T'es tombé·e sur qui ? 👀 Ton prénom n'y est pas ? Écris-le, je fais la partie 2 avec vos prénoms.

### Plan de publication (pour que les gens voient TON travail)
1. **Jour 1** : publie la vidéo Coca (c'est elle qui attire du monde) entre 18 h et 21 h.
2. **Pendant la première heure** : réponds à tous les commentaires. Ça relance la diffusion.
3. **Jour 2** : publie « Services », puis épingle-la. Les gens qui arrivent par la vidéo Coca découvrent ton offre.
4. **Jour 3 à 5** : publie la **partie 2** avec les prénoms demandés en commentaire, en **réponse vidéo** aux commentaires. Ça crée une série et des abonnés.
5. Ajoute ce texte à l'écran dans la vidéo Coca, ou en commentaire : « Je fais ça pour ta marque aussi : DM "CAMPAGNE" ».

---

## ⚠️ Important : le côté légal
La vidéo Coca est un **spec ad**, c'est-à-dire une pub d'entraînement ou de portfolio **non commandée par la marque**. C'est une pratique courante, mais :
- garde la mention « concept spec non officiel » (déjà intégrée dans la vidéo) et précise-la dans ta légende ;
- **ne la sponsorise pas** (pas de pub payante) et ne la présente jamais comme un travail commandé par Coca-Cola ;
- le nom et la marque appartiennent à The Coca-Cola Company. Si la marque te demande de la retirer, retire-la.

Le texte de la canette est écrit dans une police manuscrite générique : ce n'est pas le vrai logo.

---

## 3. Vidéo « écran » sur une musique façon funk brésilien
- 128 BPM, rythme de funk brésilien (808, claps, tambours, cowbell et sifflet). La musique **ne coupe jamais**.
- Elle dure exactement 12 mesures (22,5 s). Quand TikTok relance la vidéo en boucle, le rythme continue **sans coupure**.
- Chaque étape de l'animation tombe sur le temps de la musique.

**Légende proposée :**
> POV : ta pub en motion design… sans payer une agence 🤫
> Envoie « JE VEUX » en DM 👇
> #motiondesign #pubIA #marketingdigital #entrepreneur #branding #funkbrasileiro

## Modifier les vidéos
Les sources se trouvent dans `src/`. Ce sont des animations en HTML et canvas : ouvre un fichier `.html` dans Chrome pour voir l'aperçu en boucle.

```bash
cd src
python3 audio.py v1 v1.wav && node render.js video1-services.html ../exports/atelier-vision-services.mp4 v1.wav
python3 audio.py v2 v2.wav && node render.js video2-coca-spec.html ../exports/coca-spec-stop-sur-ton-prenom.mp4 v2.wav
python3 audio.py v3 v3.wav && node render.js video3-ecran-campagne.html ../exports/atelier-vision-ecran-funk-vertical.mp4 v3.wav
node render.js "video3-ecran-campagne.html?mode=screen" ../exports/atelier-vision-ecran-funk-16x9.mp4 v3.wav
```
Tu peux changer les textes, les prénoms (tableau `NAMES`) ou les couleurs en haut de chaque fichier.
