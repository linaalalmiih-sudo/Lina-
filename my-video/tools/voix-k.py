"""Prépare la voix off (Higgsfield Seed Audio, voix « Giselle ») de la pub « Comment Gloss by K… ».
Entrée : public/audio/k/raw<N>.wav. Sortie : public/audio/k/vo<N>.wav (silences coupés, -16 LUFS)
et src/story/vo.json : durée + mots horodatés (faster-whisper) pour synchroniser les titres."""
import os, json, subprocess, wave
import numpy as np
from faster_whisper import WhisperModel
ICI = os.path.dirname(os.path.abspath(__file__))
K = os.path.join(ICI, '..', 'public', 'audio', 'k')
m = WhisperModel('small', device='cpu', compute_type='int8')
out = {}
for n in range(1, 11):
    src, dst = os.path.join(K, f'raw{n}.wav'), os.path.join(K, f'vo{n}.wav')
    f = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
         "atempo=1.08,highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=80,loudnorm=I=-16:TP=-2")
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-af', f, '-ac', '1', '-ar', '48000', dst], check=True)
    with wave.open(dst) as w: d = w.getnframes() / w.getframerate()
    a = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', dst, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    segs, _ = m.transcribe(a, language='fr', word_timestamps=True)
    words = [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for s in segs for w in s.words]
    out[str(n)] = {'d': round(d, 3), 'words': words}
    print(n, round(d, 2), ' '.join(w[0] for w in words))
json.dump(out, open(os.path.join(ICI, '..', 'src', 'story', 'vo.json'), 'w'), ensure_ascii=False, indent=0)
