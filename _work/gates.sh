#!/bin/bash
# gates.sh N : the cheap gates only (no ASR)
cd /tmp/dk_work
N=$1
SU=$(python3 -c "import json;print(','.join(sorted({u['key'][:3] for u in json.load(open('plan_p$N.json'))['units']})))")
KEYS=$(python3 -c "import json;print(' '.join(u['key'] for u in json.load(open('plan_p$N.json'))['units']))")
echo "-- keycheck"; python3 keycheck.py $N
echo "-- coverage"; python3 coverage.py plan_p$N.json m_p$N.json 1.65 $SU | tail -2
echo "-- pagegate"; python3 pagegate.py plan_p$N.json m_p$N.json
echo "-- ubound2"; python3 ubound2.py $N | tail -3
echo "-- sil"; python3 silcheck.py $KEYS | grep -E 'TRAIL|LEAD|SILENT' || echo "sil ok"
echo "-- env"; python3 envcheck.py plan_p$N.json $N --all | grep -E 'FLAG|envcheck'
echo "-- align"; python3 align_check.py plan_p$N.json $N | grep -E 'FLAGGED'
echo "-- plancheck"; python3 plancheck.py $N
echo "-- tail"; python3 tailcheck.py $N
