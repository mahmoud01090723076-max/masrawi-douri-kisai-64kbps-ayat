"""bscan.py <page> -> for each internal boundary, nearest <=-100 dB runs within +-3s."""
import json, subprocess, sys
import numpy as np
pg = int(sys.argv[1])
raw = subprocess.run(["ffmpeg","-v","error","-i","/downloads/dk/Page_%03d.mp3"%pg,"-ac","1","-ar","8000","-f","s16le","-"],capture_output=True,check=True).stdout
x = np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768.
step=0.01; hop=int(step*8000); n=len(x)//hop
e = 20*np.log10(np.maximum(np.sqrt((x[:n*hop].reshape(n,hop)**2).mean(1)),1e-9))
u = json.load(open('plan_p%d.json'%pg))['units']
for i in range(1,len(u)):
    t=u[i]['start']
    a=int(max(0,(t-3.0)/step)); b=int(min(n,(t+3.0)/step))
    runs=[]; run=0; st=None
    for j in range(a,b):
        if e[j]<=-100:
            if run==0: st=j
            run+=1
        else:
            if run>0: runs.append((st,run)); run=0
    if run>0: runs.append((st,run))
    out=[]
    for st,ln in runs:
        s0=round(st*step,2); s1=round((st+ln)*step,2)
        out.append('%.2f-%.2f(%.2fs,%+.2f)'%(s0,s1,ln*step,(s0+s1)/2-t))
    print('%-7s t=%-7.2f %s'%(u[i]['key'],t,'  '.join(out) if out else 'NO-SILENCE'))
