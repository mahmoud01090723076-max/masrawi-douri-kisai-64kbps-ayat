#!/bin/bash
# auto_page.sh N [ASR_PAGE] : do_page + auto-push only if every gate is clean
N=$1; AP=${2:-}
LOG=/tmp/log/dp$N.log
bash /tmp/dk_work/do_page.sh $N $AP > $LOG 2>&1
tail -22 $LOG
V=$(grep -cE 'HEAD2-DIFF' $LOG)
OKCOV=$(grep -cE 'TOTAL ayat=[1-9][0-9]* coverage=100\.0%' $LOG)
BAD=$(grep -cE 'BLOCKED|DEFECT|FLAGGED: \[|flagged=[1-9]|problems: [0-9]|missing=\[|extra=\[|TRAIL>600|LEAD>600|SILENT' $LOG)
if [ "$V" = 0 ] && [ "$OKCOV" = 1 ] && [ "$BAD" = 0 ]; then
  echo "=== AUTO-PUSH p$N (all gates clean)"
  bash /tmp/dk_work/push2.sh $N 2>&1 | tail -2
else
  echo "=== STOP p$N: HEAD2-DIFF=$V cov100=$OKCOV bad=$BAD -> review"
fi
