"""bcheck.py <plan> <page> [tol] -> for each internal boundary: min dB in +-0.6 s, and whether a <=-50 dB gap covers it."""
import json, subprocess, sys
import numpy as np
SR=8000
plan=json.load(open(sys.argv[1])); page=int(sys.argv[2]); tol=float(sys.argv[3]) if len(sys.argv)>3 else 0.6
raw=subprocess.run(["ffmpeg","-v","error","-i","/downloads/dk/Page_%03d.mp3"%page,"-ac","1","-ar",str(SR),"-f","s16le","-"],capture_output=True,check=True).stdout
x=np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768.0
def db(a,b):
    s=x[int(a*SR):int(b*SR)]
    return 20*np.log10(max(float(np.sqrt((s**2).mean())),1e-9)) if len(s) else 0.0
bad=0
for u in plan["units"][1:]:
    s=u["start"]; best=(0.0,0.0)
    t=s-tol
    while t<=s+tol-0.10:
        e=db(t,t+0.10)
        if best==(0.0,0.0) or e<best[0]: best=(e,t)
        t+=0.02
    ok = best[0]<=-50.0
    if not ok: bad+=1
    print("%-7s start=%7.2f  min=%6.1f dB at %.2f  %s"%(u["key"],s,best[0],best[1],"OK" if ok else "CHECK"))
print("bcheck: %d boundaries, %d need review"%(len(plan["units"])-1,bad))
