"""padtests.py <plan> <key> -> prepend 0.8s of the master's preceding audio, re-transcribe; prints words.
If a 'missing' first word shows up with the pad, the cut sits in silence and the file is complete."""
import json,subprocess,sys,os
sys.path.insert(0,'/tmp/dk_work')
from faster_whisper import WhisperModel
plan=json.load(open(sys.argv[1])); key=sys.argv[2]
u=[x for x in plan['units'] if x.get('key')==key][0]
pg=plan['pages'][0]; src='/downloads/dk/Page_%03d.mp3'%pg
st=max(0.0,u['start']-0.8); pad=u['start']-st
pre='/tmp/pad_pre.wav'; body='/tmp/pad_body.wav'; out='/tmp/pad_%s.wav'%key
for dst,a,b in ((pre,st,u['start']),(body,u['start'],u['end'])):
    subprocess.run(['ffmpeg','-v','error','-y','-ss','%.3f'%a,'-t','%.3f'%(b-a),'-i',src,'-ac','1','-ar','8000','-f','s16le',dst.replace('.wav','.raw')],check=True)
import numpy as np, wave
xs=[]
for p in (pre.replace('.wav','.raw'), body.replace('.wav','.raw')):
    xs.append(np.frombuffer(open(p,'rb').read(),dtype=np.int16))
x=np.concatenate(xs)
with wave.open(out,'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(x.tobytes())
m=WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=4,download_root="/tmp/models")
segs,info=m.transcribe(out,language="ar",word_timestamps=True,beam_size=5,vad_filter=False,condition_on_previous_text=False,initial_prompt=u['expected'])
ws=[w.word.strip() for s in segs for w in (s.words or [])]
print("%s pad=%.2fs got(%d): %s ... %s"%(key,pad,len(ws),' '.join(ws[:4]),' '.join(ws[-3:])))
print("exp(%d): %s ... %s"%(len(u['expected'].split()),' '.join(u['expected'].split()[:4]),' '.join(u['expected'].split()[-3:])))
