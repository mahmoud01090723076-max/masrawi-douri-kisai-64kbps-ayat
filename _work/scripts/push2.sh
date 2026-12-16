#!/bin/bash
# push2.sh N : copy page N files into /downloads/repo main, pull --rebase, push, verify
set -u
N=$1
cd /downloads/repo || exit 1
git checkout main -q 2>/dev/null
KEYS=$(python3 -c "import json;print(' '.join(u['key'] for u in json.load(open('/tmp/dk_work/plan_p$N.json'))['units']))")
MSG=$(python3 - <<PY
import json
p=json.load(open('/tmp/dk_work/plan_p$N.json'))
ks=[u['key'] for u in p['units']]
a=[k for k in ks if not k.endswith('000')]
su=sorted({k[:3] for k in ks})
parts=[]
for s in su:
    ay=[k for k in a if k[:3]==s]
    if ay: parts.append('%s: ayat %d-%d'%(s,int(ay[0][3:]),int(ay[-1][3:])))
    if any(k.endswith('000') for k in ks if k[:3]==s): parts.append('basmala')
print(' + '.join(parts)+' (page $N)')
PY
)
for k in $KEYS; do cp /tmp/dk_out/$k.mp3 . ; done
git add $(for k in $KEYS; do echo $k.mp3; done) || exit 1
git commit -q -m "$MSG" || { echo "nothing to commit"; }
for a in 1 2 3 4; do
  git pull --rebase -q origin main >> /tmp/log/pull$N.log 2>&1
  git push origin main >> /tmp/log/push$N.log 2>&1
  LOCAL=$(git rev-parse HEAD); REMOTE=$(git ls-remote origin main | awk '{print $1}')
  if [ "$LOCAL" = "$REMOTE" ]; then break; fi
  sleep 3
done
echo "local=$LOCAL remote=$REMOTE"
git fetch -q origin main
ok=0; bad=0
for k in $KEYS; do
  if git cat-file -e origin/main:$k.mp3 2>/dev/null && [ "$(git rev-parse origin/main:$k.mp3)" = "$(git hash-object /tmp/dk_out/$k.mp3)" ]; then ok=$((ok+1)); else bad=$((bad+1)); echo "MISMATCH $k"; fi
done
echo "remote-verified $ok/$((ok+bad)) msg=$MSG"
