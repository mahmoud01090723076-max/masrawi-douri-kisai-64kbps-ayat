"""snap.py <plan.json> <page> -> snaps each internal boundary to the quietest point within +-3 s."""
import json, subprocess, sys
import numpy as np
SR = 8000
plan = json.load(open(sys.argv[1])); page = int(sys.argv[2])
raw = subprocess.run(["ffmpeg","-v","error","-i","/downloads/dk/Page_%03d.mp3"%page,
                      "-ac","1","-ar",str(SR),"-f","s16le","-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32)/32768.0
def db(a,b):
    seg = x[int(a*SR):int(b*SR)]
    if len(seg)==0: return 0.0
    return 20*np.log10(max(float(np.sqrt((seg**2).mean())),1e-9))
changed=0
us = plan["units"]
for k in range(1,len(us)):
    s = us[k]["start"]
    if s <= 0.05: continue
    best=None
    t=s-3.0
    while t <= s+3.0:
        if t < 0: t+=0.02; continue
        e=db(t, t+0.10)
        if best is None or e < best[0]-1e-9:
            best=(e,t)
        t+=0.02
    e,t = best
    if e <= -55.0:
        new = round(t+0.10, 3)
        if new != us[k]["start"]:
            us[k]["start"]=new; changed+=1
        us[k-1]["end"]=new
    else:
        print("  %s: no silence near %.2f (min %.0f dB at %.2f) - kept" % (us[k]["key"], s, e, t))
for u in us:
    if u["end"] < u["start"]+0.05: print("  BAD range", u["key"])
json.dump(plan, open(sys.argv[1],"w"), ensure_ascii=False, indent=1)
print("snapped %d boundaries" % changed)
for u in us: print("  %-7s %8.2f-%8.2f" % (u["key"], u["start"], u["end"]))
