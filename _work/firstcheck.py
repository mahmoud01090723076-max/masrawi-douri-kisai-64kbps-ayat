"""firstcheck.py <dir> <key...> -> isolated ASR of each file; verdict on whether the ayah's FIRST words are present at the file's start."""
import json, sys, re, difflib
sys.path.insert(0,"/tmp/dk_work")
from faster_whisper import WhisperModel
d=json.load(open('/tmp/dk_work/hafsidx.json')); W=d['words']; A=d['ayah_starts']; S=d['surah_starts']
def n(x):
    x=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',x)
    x=x.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه').replace('ئ','ي').replace('ؤ','و')
    return re.sub(r'[^\u0621-\u064a]','',x)
def exp_words(key, k=3):
    s=int(key[:3]); a=int(key[3:])
    if s==1: j=0
    else: j=A.index(S[s-1])
    b=j+a-1
    return W[A[b]:A[b+1]][:k]
d_=sys.argv[1]; keys=sys.argv[2:]
m=WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=4,download_root="/tmp/models")
bad=0
for key in keys:
    e=exp_words(key); p="%s/%s.mp3"%(d_,key)
    segs,info=m.transcribe(p,language="ar",word_timestamps=True,beam_size=5,vad_filter=False,condition_on_previous_text=False,initial_prompt=" ".join(e))
    ws=[w.word.strip() for s in segs for w in (s.words or []) if w.word.strip()]
    ex=''.join(n(x) for x in e); g=''.join(n(x) for x in ws[:6])[:len(ex)+6]
    r=difflib.SequenceMatcher(None,ex,g).ratio()
    v='OK' if r>=0.70 else 'MISSING-FIRST'
    if v!='OK': bad+=1
    print("%s %-13s r=%.2f exp=%s got=%s"%(key,v,r," ".join(e),ws[:5]),flush=True)
print("checked=%d bad=%d"%(len(keys),bad))
