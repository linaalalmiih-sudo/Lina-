# GLOSS BY K — pub premium photoréaliste (44 s, 16:9, 1080p60)

DA : marron espresso / chocolat, or, crème. Typo Bodoni Moda (titres capitales espacées) + Montserrat (sous-titres or).
Plans réels animés (Higgsfield Cinema Studio 3.0, 720p → 1080p lanczos) + 3D Three.js (230 °C, packshot) + titres HyperFrames.
Raccords « caméra continue » : chaque plan pousse lentement, sortie en zoom + flou, entrée en flou → net, éclat doré.

| Temps | Plan | Texte |
|---|---|---|
| 0–5 | Le problème : femme, brushing qui frise près d'une fenêtre pluvieuse (pas d'« après » sur elle) | HUMIDITÉ 48→93 %, + 00:00→05:00 · « 1 heure de brushing. » « Ruinée en 5 minutes. » |
| 4,6–8,4 | Macro fibres qui frisottent dans l'humidité | « Frisottis. Volume. Gonflement. » |
| 8 | Aspiration du son → impact, la solution | |
| 8–11,8 | Ruban de cheveux en apesanteur | « Une coiffure disciplinée, peu importe la météo » |
| 11,4–15,2 | Gaine dorée, gouttes qui rebondissent | « Bouclier capillaire anti-humidité » / Protection contre les frisottis |
| 14,8–18,6 | Vague de lumière dorée sur les mèches | « Anti-frisottis » / Une chevelure disciplinée et soyeuse |
| 18,2–22 | Survol, brume repoussée | « Anti-humidité » / Une coiffure maîtrisée, même par temps humide |
| 21,6–25,4 | Lisseur, vapeur | « Protection thermique jusqu'à » |
| 25–29 | « 230 °C » géant 3D or, braises, distorsion de chaleur | |
| 28,6–34,4 | Bouclés · crépus · ondulés · lisses | « Pour les cheveux bouclés / crépus / ondulés / et lisses » |
| 34,2–38 | Plan héros | « Discipline. Brillance. Protection. » |
| 37,8–44 | Packshot 3D du tube sur socle | GLOSS BY K · MIRROR 72H · « Une coiffure parfaite, peu importe la météo. » · GLOSSBYK.COM |

Musique originale (tools/musique.py) : tension (bourdon, pluie, tic-tac qui s'accélère) → aspiration → impact → pulsation luxe, grésillement + impact du 230, relance rythmique, trois coups, accord final.

## Son (skill media-use)
- Bruitages réels fournis par media-use (Pixabay, licence commerciale) dans `assets/sfx/`, placés par `tools/musique.py` sur les raccords : montée + impact basse à 8 s, souffles à chaque plan, impact du 230, trois coups, impact du packshot, scintillement et carillon final.
- Volume final normalisé à −14 LUFS (standard réseaux), crête −1 dBTP : `ffmpeg … loudnorm=I=-14:TP=-1` en deux passes après `python3 tools/musique.py`.
