#!/bin/bash
# verifyall.sh N FROM TO : isolated ASR for units FROM..TO (1-based indices) of page N
cd /tmp/dk_work
N=$1; F=$2; T=$3
KEYS=$(python3 -c "
import json
u=json.load(open('plan_p$N.json'))['units']
print(' '.join(x['key'] for x in u[$(($F-1)):$T]))")
python3 verify_many.py plan_p$N.json $KEYS 2>&1 | grep -v Warning >> /tmp/ver_$N.txt
echo "OK so far: $(grep -c 'HEAD2-OK' /tmp/ver_$N.txt)"
grep 'HEAD2-DIFF' /tmp/ver_$N.txt | head -6
python3 cntcheck.py $N
