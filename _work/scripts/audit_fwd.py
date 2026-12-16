"""audit_fwd.py <page...> -> forward-moved boundaries: is the skipped audio madd (low flux) or speech (high flux)?"""
import json, subprocess, sys
import numpy as np
SR=8000
def pcm(p):
    return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i","/downloads/dk/Page_%03d.mp3"%p,
        "-ac","1","-ar",str(SR),"-f","s16le","-"],capture_output=True,check=True).stdout,
        dtype=np.int16).astype(np.float32)/32768.0
def flux(x,a,b):
    s=x[int(a*SR):int(b*SR)]
    N=256;hop=128
    fr=[s[i:i+N] for i in range(0,len(s)-N,hop)]
    if len(fr)<3: return 0.0
    mg=[np.abs(np.fft.rfft(f*np.hanning(N))) for f in fr]
    fl=[np.linalg.norm(m2-m1)/(np.linalg.norm(m1)+1e-9) for m1,m2 in zip(mg,mg[1:])]
    return float(np.mean(fl))
for p in [int(a) for a in sys.argv[1:]]:
    pushed=json.load(open('plan_p%d.json'%p))
    subprocess.run(['python3','build_plan.py',str(p)],capture_output=True,check=True)
    base=json.load(open('plan_p%d.json'%p))
    json.dump(pushed,open('plan_p%d.json'%p,'w'),ensure_ascii=False,indent=1)
    x=pcm(p)
    for k in range(len(base['units'])):
        b0=base['units'][k]['start']; p0=pushed['units'][k]['start']
        if p0 > b0+0.35:
            f=flux(x,b0+0.05,p0-0.10)
            tag='SPEECH?' if f>3.0 else 'madd-ok'
            print('p%-4d %-7s fwd=%+.2f  flux=%7.2f  %s'%(p,base['units'][k]['key'],p0-b0,f,tag))
