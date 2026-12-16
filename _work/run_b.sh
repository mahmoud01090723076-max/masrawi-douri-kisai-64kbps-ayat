#!/bin/bash
# run_b.sh N : gates + isolated verify + commit/push for page N; then ASR of page N+2
cd /tmp/dk_work
N=$1
SU=$(python3 -c "import json;print(','.join(sorted({u['key'][:3] for u in json.load(open('plan_p$N.json'))['units']})))")
KEYS=$(python3 -c "import json;print(' '.join(u['key'] for u in json.load(open('plan_p$N.json'))['units']))")
FIRST=$(echo $KEYS | cut -d' ' -f1)
echo "-- coverage"; python3 coverage.py plan_p$N.json m_p$N.json 1.65 $SU | tail -1
echo "-- pagegate"; python3 pagegate.py plan_p$N.json m_p$N.json
echo "-- ubound2"; python3 ubound2.py $N | tail -1
echo "-- sil"; python3 silcheck.py $KEYS | grep -E 'TRAIL|LEAD|SILENT' || echo "sil ok"
echo "-- env"; python3 envcheck.py plan_p$N.json $N --all | tail -1
echo "-- align"; python3 align_check.py plan_p$N.json $N | tail -1
echo "-- tail"; python3 tailcheck.py $N
echo "-- verify"; python3 verify_many.py plan_p$N.json $FIRST 2>&1 | grep -v Warning | tail -1
