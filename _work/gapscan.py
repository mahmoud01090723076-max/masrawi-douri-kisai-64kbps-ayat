import json,subprocess,re,sys
p=sys.argv[1]; mp3=sys.argv[2]
d=json.load(open(p)); ws=d['words']
prev=None; out=[]
for w in ws:
    t=float(w['start'])
    if prev is not None and t-prev[0]>2.5: out.append((prev[0],t,prev[1],w['text']))
    prev=(t,w['text'])
print("gaps>2.5s:",len(out))
for a,b,wa,wb in out:
    r=subprocess.run(["ffmpeg","-hide_banner","-nostats","-v","info","-ss",str(a),"-to",str(b),"-i",mp3,"-af","volumedetect","-f","null","-"],capture_output=True,text=True)
    m=re.search(r"mean_volume: (-?[\d.]+) dB",r.stderr)
    print("  %.2f-%.2f (%.1fs) %s -> %s mean=%s dB"%(a,b,b-a,wa,wb,m.group(1) if m else "?"))
