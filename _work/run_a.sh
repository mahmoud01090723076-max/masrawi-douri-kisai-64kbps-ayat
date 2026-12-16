#!/bin/bash
# run_a.sh N : ASR of page N+1 (if needed), plan N -> snap2 -> bsnap, encode N
set -e
cd /tmp/dk_work
N=$1
M=$((N+1))
if [ ! -f p$M.json ] && [ -f /downloads/dk/Page_$(printf %03d $M).mp3 ]; then
  D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 /downloads/dk/Page_$(printf %03d $M).mp3)
  python3 dump_page.py $M 0 $D p$M.json > /tmp/d$M.log 2>&1 || { tail -3 /tmp/d$M.log; exit 1; }
  grep -E '^words' /tmp/d$M.log
fi
python3 gapguard.py $N || exit 1
python3 build_plan.py $N | head -1
python3 snap5.py plan_p$N.json $N | grep -E "moved|reject|BAD"
SU=$(python3 -c "import json;print(','.join(sorted({u['key'][:3] for u in json.load(open('plan_p$N.json'))['units']})))")
for k in $(python3 -c "import json;print(' '.join(u['key'] for u in json.load(open('plan_p$N.json'))['units']))"); do rm -f /tmp/dk_out/$k.mp3; done
rm -f m_p$N.json
python3 enc.py --plan plan_p$N.json --surahs $SU --page-dir /downloads/dk --out /tmp/dk_out --manifest m_p$N.json | tail -1
