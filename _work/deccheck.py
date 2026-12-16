"""deccheck.py <first> <last> -> decode every page fully; decoded duration vs ffprobe duration. >1s diff = corrupt master."""
import subprocess, sys, os
def dur(p):
    return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],
                                capture_output=True,text=True).stdout.strip() or 0)
bad=[]
for pg in range(int(sys.argv[1]), int(sys.argv[2])+1):
    p="/downloads/dk/Page_%03d.mp3"%pg
    if not os.path.exists(p): print(pg,"MISSING"); continue
    d1=dur(p)
    out=subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","1","-ar","8000","-f","s16le","-"],capture_output=True)
    dec=len(out.stdout)/2.0/8000.0
    flag="" if abs(dec-d1)<=1.0 else "  <<< SHORT DECODE"
    if flag: bad.append((pg,round(d1,1),round(dec,1)))
    print("p%-3d ffprobe=%.1f decoded=%.1f%s"%(pg,d1,dec,flag),flush=True)
print("pages=%d bad=%d"%(int(sys.argv[2])-int(sys.argv[1])+1,len(bad)),bad)
