"""tailcheck.py NNN... -> page duration vs last transcript word; flags a silent tail drop."""
import json,os,subprocess,sys,re
for a in sys.argv[1:]:
    n=int(a); mp3='/downloads/dk/Page_%03d.mp3'%n
    d=json.load(open('p%d.json'%n))
    dur=float(d.get('t1') or 0) or float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',mp3],capture_output=True,text=True).stdout)
    last=max(float(w['end']) for w in d['words'])
    tail=dur-last
    tag=''
    if tail>3.0:
        r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-v','info','-ss','%.2f'%last,'-i',mp3,'-af','volumedetect','-f','null','-'],capture_output=True,text=True)
        m=re.search(r'mean_volume: (-?[\d.]+) dB',r.stderr)
        tag=' TAIL-SPEECH mean=%s dB'%m.group(1) if m and float(m.group(1))>-42 else ' tail-silent'
    print('p%-3d dur=%.1f last=%.1f tail=%.1f%s'%(n,dur,last,tail,tag))
