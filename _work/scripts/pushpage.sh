#!/bin/bash
# pushpage.sh N : commit page N's files and push safely; verify ref == local and 3 files exist on remote.
set -u
N=$1
cd /downloads/dkrepo || exit 1
git config credential.helper /tmp/gitcred.sh
bash /tmp/dk_work/commit_page.sh $N > /tmp/log/commit$N.log 2>&1
for a in 1 2 3 4 5; do
  git pull --rebase -q origin main >> /tmp/log/commit$N.log 2>&1
  git push origin main >> /tmp/log/push$N.log 2>&1
  LOCAL=$(git rev-parse HEAD)
  REMOTE=$(git ls-remote origin main | awk '{print $1}')
  if [ "$LOCAL" = "$REMOTE" ]; then
    git fetch -q origin main
    KEYS=$(python3 -c "import json;print(' '.join(u['key'] for u in json.load(open('/tmp/dk_work/plan_p$N.json'))['units']))")
    FIRST=$(echo $KEYS | cut -d' ' -f1); LAST=$(echo $KEYS | rev | cut -d' ' -f1 | rev); MID=$(echo $KEYS | cut -d' ' -f$(( $(echo $KEYS | wc -w) / 2 + 1 )))
    OK=1
    for k in $FIRST $MID $LAST; do
      git cat-file -e origin/main:$k.mp3 2>/dev/null || OK=0
    done
    if [ $OK = 1 ]; then echo "$(date +%T) pushed+verified p$N $LOCAL" >> /tmp/log/clean.log; exit 0; fi
  fi
  sleep 4
done
echo "$(date +%T) PUSHFAIL p$N" >> /tmp/log/err.log
exit 1
