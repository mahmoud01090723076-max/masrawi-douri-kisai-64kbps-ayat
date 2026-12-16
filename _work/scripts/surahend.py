"""surahend.py <surah> -> tail-transcribe the surah's last file; check last 2 expected words present and no basmala sequence."""
import json,subprocess,sys,re,difflib
sys.path.insert(0,'/tmp/dk_work')
from faster_whisper import WhisperModel
def n(s):
    s=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',s)
    s=s.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه')
    return re.sub(r'[^\u0621-\u064a]','',s)
d=json.load(open('/tmp/dk_work/hafsidx.json'));W=d['words'];A=d['ayah_starts'];S=d['surah_starts']
s=int(sys.argv[1]); cnt=d['surahs'][s-1]['ayah_count']
j=0 if s==1 else A.index(S[s-1]); a=j+cnt-1; t=W[A[a]:A[a+1]]
key="%03d%03d"%(s,cnt); src='/tmp/dk_out/%s.mp3'%key
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',src],capture_output=True,text=True).stdout)
out='/tmp/se_%s.mp3'%key
subprocess.run(['ffmpeg','-v','error','-y','-ss','%.2f'%max(0,dur-12),'-i',src,'-c','copy',out],check=True)
m=WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=4,download_root="/tmp/models")
segs,info=m.transcribe(out,language="ar",word_timestamps=True,beam_size=5,vad_filter=False,condition_on_previous_text=False,initial_prompt=" ".join(t))
ws=[w.word.strip() for sg in segs for w in (sg.words or [])]
g=n(''.join(ws)); last2=''.join(n(x) for x in t[-2:]); basm=n('بسم الله الرحمن الرحيم')
r=difflib.SequenceMatcher(None,last2,g[-len(last2)-3:],autojunk=False).ratio()
print("%s exp_last2=%s | got_tail=%s | ratio=%.2f | basmala_in_tail=%s"%(
    key," ".join(t[-2:])," ".join(ws[-4:]),r,'YES' if basm[:8] in g else 'no'))
print("VERDICT:", 'OK' if r>=0.75 and basm[:8] not in g else 'CHECK')
