"""fc2.py <dir> <key...> -> isolated ASR of each file's first seconds; appends tokens to /tmp/fc_tok.jsonl (resumable)."""
import json,sys,re,os
sys.path.insert(0,"/tmp/dk_work")
from faster_whisper import WhisperModel
done=set()
if os.path.exists('/tmp/fc_tok.jsonl'):
    for l in open('/tmp/fc_tok.jsonl'):
        try: done.add(json.loads(l)['key'])
        except: pass
d_=sys.argv[1]; keys=[k for k in sys.argv[2:] if k not in done]
if not keys: print("all done"); sys.exit()
m=WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=4,download_root="/tmp/models")
for key in keys:
    segs,info=m.transcribe("%s/%s.mp3"%(d_,key),language="ar",word_timestamps=True,beam_size=5,vad_filter=False,condition_on_previous_text=False,initial_prompt="بسم الله الرحمن الرحيم")
    ws=[w.word.strip() for s in segs for w in (s.words or []) if w.word.strip()]
    open('/tmp/fc_tok.jsonl','a').write(json.dumps({"key":key,"ws":ws[:14],"dur":float(info.duration)},ensure_ascii=False)+"\n")
    print(key," ".join(ws[:6]),flush=True)
