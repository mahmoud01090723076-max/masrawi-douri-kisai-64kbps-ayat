#!/bin/bash
# run_a.sh N : ASR of page N+1 (if needed), plan for page N, encode page N
set -e
cd /tmp/dk_work
N=$1
M=$((N+1))
if [ ! -f p$M.json ] && [ -f /downloads/dk/Page_$(printf %03d $M).mp3 ]; then
  D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 /downloads/dk/Page_$(printf %03d $M).mp3)
  python3 dump_page.py $M 0 $D p$M.json > /tmp/d$M.log 2>&1 || { tail -3 /tmp/d$M.log; exit 1; }
  grep -E '^words' /tmp/d$M.log
fi
python3 build_plan.py $N | head -2
python3 snap2.py plan_p$N.json $N | head -1
SU=$(python3 -c "import json;print(','.join(sorted({u['key'][:3] for u in json.load(open('plan_p$N.json'))['units']})))")
python3 enc.py --plan plan_p$N.json --surahs $SU --page-dir /downloads/dk --out /tmp/dk_out --manifest m_p$N.json | tail -3
