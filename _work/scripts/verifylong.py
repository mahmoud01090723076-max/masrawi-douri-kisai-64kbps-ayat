"""verifylong.py <plan> <key> -> chunked isolated ASR (13 s windows) for long units (>30 words or >40 s);
concatenates the windows so whisper cannot drop a whole stretch. Prints total tokens vs expected."""
import json, sys, subprocess, wave, re
import numpy as np
sys.path.insert(0, '/tmp/dk_work')
from faster_whisper import WhisperModel
plan = json.load(open(sys.argv[1])); by = {u['key']: u for u in plan['units']}
m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=1, download_root='/tmp/models')
WIN = 13.0
def norm(x):
    x = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]', '', x)
    x = x.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه')
    return re.sub(r'[^\u0621-\u064a]', '', x)
for key in sys.argv[2:]:
    u = by[key]; p = '/tmp/dk_out/%s.mp3' % key
    raw = subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar','8000','-f','s16le','-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.int16)
    dur = len(x) / 8000.0
    words = []
    t = 0.0
    while t < dur - 0.4:
        seg = x[int(t*8000):int(min(dur, t+WIN)*8000)]
        w = '/tmp/dk_work/_vl.wav'
        with wave.open(w, 'wb') as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(8000)
            f.writeframes(seg.tobytes())
        segs, _ = m.transcribe(w, language='ar', word_timestamps=True, beam_size=5,
                               vad_filter=False, condition_on_previous_text=False,
                               initial_prompt=' '.join(u['expected'].split()[:6]))
        got = [ww.word.strip() for s in segs for ww in (s.words or []) if ww.word.strip()]
        words += got
        t += WIN
    exp = u['expected'].split()
    print('%s exp(%d) got(%d) dur %.1f  first=%s last=%s' % (
        key, len(exp), len(words), dur,
        (words[0] if words else '-'), (words[-1] if words else '-')))
    print('   head:', ' '.join(words[:8]))
    print('   tail:', ' '.join(words[-6:]))
