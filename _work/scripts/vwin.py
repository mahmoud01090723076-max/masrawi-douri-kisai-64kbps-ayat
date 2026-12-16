"""vwin.py <page> <key> <win> <start> <nwin> : transcribe nwin windows of the unit, print words per window."""
import sys, subprocess, json, wave, gc
import numpy as np
from faster_whisper import WhisperModel
page=int(sys.argv[1]); key=sys.argv[2]; WIN=float(sys.argv[3]); START=float(sys.argv[4]); NW=int(sys.argv[5])
plan=json.load(open('/tmp/dk_work/plan_p%d.json'%page))
u=[x for x in plan['units'] if x['key']==key][0]
p='/tmp/dk_out/%s.mp3'%key
m=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=1,download_root='/tmp/models')
out=[]
for i in range(NW):
    t=START+i*WIN
    raw=subprocess.run(['ffmpeg','-v','error','-ss','%.3f'%t,'-t','%.3f'%WIN,'-i',p,'-ac','1','-ar','8000','-f','s16le','-'],capture_output=True,check=True).stdout
    x=np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768.0
    with wave.open('/tmp/dk_work/_w.wav','wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes((x*32767).astype(np.int16).tobytes())
    segs,info=m.transcribe('/tmp/dk_work/_w.wav',language='ar',word_timestamps=True,beam_size=5,vad_filter=False,
                           condition_on_previous_text=False,initial_prompt=u['expected'] or 'بسم الله الرحمن الرحيم')
    ws=[w.word.strip() for s in segs for w in (s.words or []) if w.word.strip()]
    del segs
    gc.collect()
    out+=ws
    print('win %d @%.1f (%d): %s'%(i,t,len(ws),' '.join(ws)),flush=True)
print('TOTAL got=%d exp=%d'%(len(out),len(u['expected'].split())))
