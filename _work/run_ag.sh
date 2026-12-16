#!/bin/bash
cd /tmp/dk_work
bash run_a.sh $1 2>&1 | grep -E 'words|plan p|snap2|done:'
bash gates.sh $1 2>&1 | grep -vE '^-- (sil|tail)'
python3 coverage.py plan_p$1.json m_p$1.json 1.65 $(python3 -c "import json;print(sorted({u['key'][:3] for u in json.load(open('plan_p$1.json'))['units']})[0])") | tail -2
rm -f /tmp/ver_$1.txt
