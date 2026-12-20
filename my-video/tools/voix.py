"""Voix off des pubs GlossbyK. VO=explainer pour la pub explicative (synthèse Piper, voix libre fr_FR-upmc-medium de rhasspy/piper-voices).
Usage : python3 tools/voix.py <dossier des modèles .onnx>
Écrit public/audio/vo-<id>.wav (48 kHz mono) et src/pub/vo.json (durées en secondes)."""
import sys, os, json, wave, io, subprocess
from piper import PiperVoice, SynthesisConfig

MODELES = sys.argv[1] if len(sys.argv) > 1 else '.'
ICI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ICI, '..', 'public', 'audio')
os.makedirs(OUT, exist_ok=True)

# id, texte prononcé (orthographe adaptée à la synthèse)
SERIE = os.environ.get('VO', 'microclimat')
REPLIQUES_EXPLAINER = [
    ('e1', "Tu as testé tous les produits anti-frisottis..."),
    ('e2', "et pourtant, tes cheveux gonflent toujours."),
    ('e3', "Pourquoi ? Avec l'humidité, l'eau de l'air pénètre dans la fibre... et la fait gonfler."),
    ('e4', "Mirror 72 H dépose un voile invisible, qui protège la fibre de l'humidité."),
    ('e5', "Comment l'utiliser ? Un : sur cheveux essorés."),
    ('e6', "Deux : une noisette, des longueurs aux pointes."),
    ('e7', "Trois : coiffe comme d'habitude. Il protège jusqu'à 230 degrés."),
    ('e8', "Résultat : des cheveux lisses et brillants, jusqu'à 72 heures. Même sous la pluie."),
    ('e9', "Mirror 72 H, par Gloss bi K. La météo n'a plus le dernier mot."),
]
REPLIQUES = [
    ('1', "Une heure de breuchingue. Un résultat parfait."),
    ('2', "Puis l'humidité s'invite... et tout gonfle."),
    ('3', "Frisottis. Volume. Plus rien ne tient."),
    ('4', "Mirror 72 H dépose un voile invisible et léger,"),
    ('5', "qui protège ta coiffure des frisottis et de l'humidité, jusqu'à 72 heures."),
    ('6', "Mirror 72 H, par Gloss bi K. La météo n'a plus le dernier mot."),
]
VITESSE = float(os.environ.get('VITESSE', '1.0'))
PITCH = .95
voix = PiperVoice.load(os.path.join(MODELES, 'fr_FR-upmc-medium.onnx'))

if SERIE == 'explainer':
    REPLIQUES = REPLIQUES_EXPLAINER
durees = {}
for rid, texte in REPLIQUES:
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        voix.synthesize_wav(texte, w, syn_config=SynthesisConfig(speaker_id=0, length_scale=VITESSE, noise_scale=.6, noise_w_scale=.7))
    src = os.path.join(OUT, f'vo-{rid}.brut.wav')
    dest = os.path.join(OUT, f'vo-{rid}.wav')
    open(src, 'wb').write(buf.getvalue())
    sr = wave.open(src).getframerate()
    filtres = (f"asetrate={int(sr * PITCH)},aresample=48000,atempo={1 / PITCH:.4f},"
               "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
               "highpass=f=80,equalizer=f=180:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1:g=2.5,"
               "acompressor=threshold=-20dB:ratio=3:attack=3:release=60,aecho=0.8:0.5:35:0.12,loudnorm=I=-16:TP=-2")
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-af', filtres, '-ac', '1', '-ar', '48000', dest], check=True)
    os.remove(src)
    with wave.open(dest) as w:
        durees[rid] = round(w.getnframes() / w.getframerate(), 3)
json.dump(durees, open(os.path.join(ICI, '..', 'src', 'explainer' if SERIE == 'explainer' else 'pub', 'vo.json'), 'w'), indent=1)
print(durees, sum(durees.values()))
