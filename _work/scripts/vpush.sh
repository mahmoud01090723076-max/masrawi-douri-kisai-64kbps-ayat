#!/bin/bash
# vpush.sh N : gates + selected verification + push (plan & manifest already built)
cd /tmp/dk_work
N=$1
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
MUQ={2,3,7,10,11,12,13,14,15,19,20,26,27,28,29,30,31,32,36,38,40,41,42,43,44,45,46,50,68}
sel=[];longs=[]
for i,u in enumerate(p['units']):
    d=(man.get(u['key']) or {}).get('mp3_dur') or 0.0; n=wc(u['expected']); r=d/(n*1.65) if n else 0
    if n>30 or (u['end']-u['start'])>40: longs.append(u['key']); continue
    if i==0 or i==len(p['units'])-1 or u['key'] in moved or (n and (r<0.8 or r>1.6)):
        sel.append(u['key'])
print(' '.join(sel)); print('LONG: '+' '.join(longs))
PY
SEL=$(head -1 /tmp/vsel_$N.txt); LONG=$(sed -n 's/^LONG: //p' /tmp/vsel_$N.txt)
echo "verify-sel: $SEL | long: $LONG"
if [ -n "$SEL" ]; then python3 verify_many.py plan_p$N.json $SEL 2>/dev/null > /tmp/ver_$N.txt; grep -E 'exp\(|got\(' /tmp/ver_$N.txt | cut -c1-150; grep -oE 'HEAD2-(OK|DIFF\([0-9.]+\))' /tmp/ver_$N.txt | sort | uniq -c; fi
if [ -n "$LONG" ]; then echo "== long:"; python3 verifylong.py plan_p$N.json $LONG 2>/dev/null | cut -c1-170; fi
