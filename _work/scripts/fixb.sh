#!/bin/bash
# fixb.sh N KEY NEWSTART : move boundary before KEY to NEWSTART, re-encode KEY and previous unit
cd /tmp/dk_work
N=$1; K=$2; T=$3
python3 - $N $K $T <<'PY'
import json,sys
N,K,T=int(sys.argv[1]),sys.argv[2],float(sys.argv[3])
pf='plan_p%d.json'%N; mf='m_p%d.json'%N
p=json.load(open(pf)); us=p['units']
i=[u['key'] for u in us].index(K)
print('old',us[i-1]['key'],us[i-1]['end'],'|',K,us[i]['start'])
us[i]['start']=T; us[i-1]['end']=T
json.dump(p,open(pf,'w'),ensure_ascii=False,indent=1)
m=json.load(open(mf))
drop={us[i-1]['key'],K}
m['files']=[f for f in m['files'] if f['key'] not in drop]
json.dump(m,open(mf,'w'),ensure_ascii=False,indent=1)
print('new',us[i-1]['key'],us[i-1]['end'],'|',K,us[i]['start'])
PY
SU=$(python3 -c "import json;print(','.join(sorted({u['key'][:3] for u in json.load(open('plan_p$N.json'))['units']})))")
python3 -c "
import json
p=json.load(open('plan_p$N.json'))
print(' '.join(u['key'] for u in p['units']))" | tr ' ' '\n' | while read k; do [ -f /tmp/dk_out/$k.mp3 ] || rm -f /tmp/dk_out/$k.mp3; done
rm -f /tmp/dk_out/$K.mp3
python3 enc.py --plan plan_p$N.json --surahs $SU --page-dir /downloads/dk --out /tmp/dk_out --manifest m_p$N.json 2>&1 | tail -4
