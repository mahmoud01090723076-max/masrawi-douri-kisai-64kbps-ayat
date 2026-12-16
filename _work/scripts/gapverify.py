"""gapverify.py NNN... -> for every gap >2.5 s, re-transcribe the window and flag it only when it
yields >=2 expected words missing from the page transcript (pNNN.json). Madd yields zero new words."""
import json,os,re,subprocess,sys,tempfile,wave,array,math
sys.path.insert(0,'/tmp/dk_work')
from faster_whisper import WhisperModel
MIN_GAP=2.5; FLOOR=-42.0
M=WhisperModel('base',device='cpu',compute_type='int8',cpu_threads=1,download_root='/tmp/models')
def norm(s):
    s=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',s)
    s=s.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه')
    return re.sub(r'[^\u0621-\u064a]','',s)
def energy(path,a,b):
    tmp=tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg','-v','error','-y','-ss','%.2f'%a,'-t','%.2f'%max(.05,b-a),'-i',path,'-ar','22050','-ac','1',tmp],check=True)
    w=wave.open(tmp); d=array.array('h'); d.frombytes(w.readframes(w.getnframes())); w.close(); os.unlink(tmp)
    if not len(d): return -99.0
    return 20*math.log10(max(1e-9,math.sqrt(sum(x*x for x in d)/len(d))/32768))
def rec(path,a,b):
    tmp=tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg','-v','error','-y','-ss','%.2f'%a,'-t','%.2f'%(b-a),'-i',path,'-ar','22050','-ac','1',tmp],check=True)
    segs,_=M.transcribe(tmp,language='ar',word_timestamps=True,beam_size=5,vad_filter=False,condition_on_previous_text=False)
    os.unlink(tmp)
    return [norm(x.word) for s in segs for x in (s.words or []) if norm(x.word)]
for a in sys.argv[1:]:
    n=int(a); path='/downloads/dk/Page_%03d.mp3'%n
    ws=json.load(open('p%d.json'%n))['words']
    plan=json.load(open('plan_p%d.json'%n)) if os.path.exists('plan_p%d.json'%n) else None
    exp=set()
    if plan:
        for u in plan['units']: exp|={norm(x) for x in (u.get('expected') or '').split() if norm(x)}
    have={norm(w['text']) for w in ws}
    gaps=[]
    for i in range(len(ws)-1):
        e=float(ws[i]['end']); s=float(ws[i+1]['start'])
        if s-e>MIN_GAP and energy(path,e,s)>FLOOR: gaps.append((e,s))
    flagged=[]
    for e,s in gaps:
        new=[t for t in rec(path,e,s) if t in exp and t not in have]
        if len(new)>=2: flagged.append((round(e,1),round(s,1),round(s-e,1),new[:8]))
    print('p%-3d gaps=%d flagged=%d %s'%(n,len(gaps),len(flagged),flagged if flagged else ''),flush=True)
