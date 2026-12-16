#!/bin/bash
N=$1; AP=${2:-}
LOG=/tmp/log/dp$N.log
bash /tmp/dk_work/do_page.sh $N $AP > $LOG 2>&1
tail -12 $LOG
V=$(grep -cE 'HEAD2-DIFF' $LOG)
BAD=$(grep -cE 'BLOCKED|DEFECT|FLAGGED: \[|flagged=[1-9]|problems: [0-9]|missing=\[|extra=\[|TRAIL>600|LEAD>600|SILENT' $LOG)
COVOK=$(python3 - "$N" "$LOG" <<'PY'
import re,sys
N,log=sys.argv[1],sys.argv[2]
txt=open(log,errors='replace').read()
bad=[(m.group(1),float(m.group(4))) for m in re.finditer(r"\('(\d{6})', (\d+), ([\d.]+), ([\d.]+)\)",txt)]
if not bad: print('1'); raise SystemExit
try: ver=open('/tmp/ver_%s.txt'%N,errors='replace').read()
except FileNotFoundError: ver=''
ok=all(('%s exp'%k in ver and re.search(r'%s exp.*?HEAD2-OK'%k,ver,re.S)) for k,r in bad)
print('1' if ok else '0')
PY
)
echo "HEAD2-DIFF=$V bad=$BAD cov_ok=$COVOK"
if [ "$V" = 0 ] && [ "$BAD" = 0 ] && [ "$COVOK" = 1 ]; then
  echo "=== AUTO-PUSH p$N"; bash /tmp/dk_work/push2.sh $N 2>&1 | tail -2
else
  echo "=== STOP p$N -> review"
fi
