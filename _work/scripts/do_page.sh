#!/bin/bash
# do_page.sh N [ASR_PAGE] : full page pipeline up to verification (no push)
cd /tmp/dk_work
N=$1; AP=${2:-}
if [ -n "$AP" ] && [ ! -f p$AP.json ]; then
  D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 /downloads/dk/Page_$AP.mp3)
  python3 dump_page.py $AP 0 $D p$AP.json "$(python3 ptext.py $AP)" 2>&1 | head -1
  python3 gaps.py $AP
fi
python3 build_plan.py $N | head -1
python3 - $N <<'PY'
import json,sys,bisect
N=int(sys.argv[1]); IDX=json.load(open('/tmp/dk_work/hafsidx.json'))
A=IDX['ayah_starts']; PS=IDX['page_starts']; a=PS[N-1]
f='plan_p%d.json'%N; p=json.load(open(f))
ai=bisect.bisect_right(A,a)-1
if A[ai]==a and 0 < p['units'][0]['start'] <= 1.5:
    print('patch first start %.2f -> 0.0'%p['units'][0]['start'])
    p['units'][0]['start']=0.0; json.dump(p,open(f,'w'),ensure_ascii=False,indent=1)
PY
python3 snap6.py plan_p$N.json $N | tee /tmp/snap_$N.txt
SU=$(python3 -c "import json;print(','.join(sorted({u['key'][:3] for u in json.load(open('plan_p$N.json'))['units']})))")
for k in $(python3 -c "import json;print(' '.join(u['key'] for u in json.load(open('plan_p$N.json'))['units']))"); do rm -f /tmp/dk_out/$k.mp3; done
rm -f m_p$N.json
python3 enc.py --plan plan_p$N.json --surahs $SU --page-dir /downloads/dk --out /tmp/dk_out --manifest m_p$N.json 2>&1 | tail -1
bash g2.sh $N
python3 - $N <<'PY' > /tmp/vsel_$N.txt
import json,sys,re
N=int(sys.argv[1])
p=json.load(open('plan_p%d.json'%N)); man={f['key']:f for f in json.load(open('m_p%d.json'%N))['files']}
def wc(t):
    n=0
    for w in (t or '').split():
        w=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',w)
        if re.search(r'[\u0621-\u064a]',w): n+=1
    return n
moved=set()
try:
    for ln in open('/tmp/snap_%d.txt'%N):
        m=re.match(r'\s*moved (\S+)',ln)
        if m: moved.add(m.group(1))
except FileNotFoundError: pass
sel=[];longs=[]
for i,u in enumerate(p['units']):
    d=(man.get(u['key']) or {}).get('mp3_dur') or 0.0; n=wc(u['expected']); r=d/(n*1.65) if n else 0
    if u['key'].endswith('000') or (u['key'][3:]=='001' and int(u['key'][:3]) in {2,3,7,10,11,12,13,14,15,19,20,26,27,28,29,30,31,32,36,38,40,41,42,43,44,45,46,50,68}):
        pass
    elif n>30 or (u['end']-u['start'])>40: longs.append(u['key']); continue
    if i==0 or u['key'] in moved or (n and (r<0.8 or r>1.6)):
        sel.append(u['key'])
print(' '.join(sel)); print('LONG: '+' '.join(longs))
PY
SEL=$(head -1 /tmp/vsel_$N.txt); LONG=$(sed -n 's/^LONG: //p' /tmp/vsel_$N.txt)
echo "verify-sel: $SEL | long: $LONG"
if [ -n "$SEL" ]; then python3 verify_many.py plan_p$N.json $SEL 2>/dev/null > /tmp/ver_$N.txt; grep -E 'exp\(' /tmp/ver_$N.txt | cut -c1-60; grep -oE 'HEAD2-(OK|DIFF\([0-9.]+\))' /tmp/ver_$N.txt | sort | uniq -c; grep -E 'got\(' /tmp/ver_$N.txt | cut -c1-140; fi
if [ -n "$LONG" ]; then echo "== long:"; python3 verifylong.py plan_p$N.json $LONG 2>/dev/null | cut -c1-160; fi
