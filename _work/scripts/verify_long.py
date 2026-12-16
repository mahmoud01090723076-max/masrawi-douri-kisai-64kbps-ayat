"""verify_long.py <key> [win] : split the encoded mp3 into ~win-second windows, transcribe each, print all words."""
import sys, subprocess, json, os, re
sys.path.insert(0, "/tmp/dk_work")
import numpy as np
from faster_whisper import WhisperModel
from asrfilter import strip_tail
page = int(sys.argv[1]); key = sys.argv[2]; WIN = float(sys.argv[3]) if len(sys.argv) > 3 else 13.0
plan = json.load(open('/tmp/dk_work/plan_p%d.json' % page))
u = [x for x in plan['units'] if x['key'] == key][0]
p = '/tmp/dk_out/%s.mp3' % key
dur = float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],
                           capture_output=True,text=True).stdout.strip())
m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=1, download_root='/tmp/models')
allw = []
t = 0.0
while t < dur - 0.05:
    seg = min(WIN, dur - t)
    raw = subprocess.run(['ffmpeg','-v','error','-ss','%.3f'%t,'-t','%.3f'%seg,'-i',p,'-ac','1','-ar','8000',
                          '-f','s16le','-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32)/32768.0
    import wave
    with wave.open('/tmp/dk_work/_vw.wav','wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes((x*32767).astype(np.int16).tobytes())
    segs, info = m.transcribe('/tmp/dk_work/_vw.wav', language='ar', word_timestamps=True, beam_size=5,
                              vad_filter=False, condition_on_previous_text=False,
                              initial_prompt=u['expected'] or 'بسم الله الرحمن الرحيم')
    ws = [w.word.strip() for s in segs for w in (s.words or []) if w.word.strip()]
    allw += ws
    print('  win %.1f+%.1f: %s' % (t, seg, ' '.join(ws)), flush=True)
    t += WIN
def n(x):
    x=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',x)
    return re.sub(r'[^\u0621-\u064a]','',x)
exp = u['expected'].split()
print('TOTAL got=%d exp=%d dur=%.1f' % (len(allw), len(exp), dur))
print('  first:', ' '.join(allw[:3]), '| exp:', ' '.join(exp[:2]))
print('  last :', ' '.join(allw[-3:]), '| exp:', ' '.join(exp[-2:]))
