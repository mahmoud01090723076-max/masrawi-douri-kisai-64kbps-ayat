#!/bin/bash
# commit_page.sh N [M] : copy page-N mp3s into the repo, commit and push to main
cd /tmp/dk_work
N=$1
MSG=$(python3 - <<PY
import json
p=json.load(open('plan_p$N.json'))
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
cd /downloads/dkrepo
git checkout main -q
git pull --rebase -q
for k in $(python3 -c "import json;print(' '.join(u['key'] for u in json.load(open('/tmp/dk_work/plan_p$N.json'))['units']))"); do cp /tmp/dk_out/$k.mp3 .; done
git add $(python3 -c "import json;print(' '.join(u['key']+'.mp3' for u in json.load(open('/tmp/dk_work/plan_p$N.json'))['units']))")
git commit -q -m "$MSG"
if ! git push origin main 2>&1 | tail -2; then
  git pull --rebase -q && git push origin main 2>&1 | tail -2
fi
git log --oneline -1
# remote integrity: the blob on origin/main must be byte-identical to the encoded file
git fetch -q origin
bad=0
for k in $(python3 -c "import json;print(' '.join(u['key'] for u in json.load(open('/tmp/dk_work/plan_p$N.json'))['units']))"); do
  rb=$(git rev-parse origin/main:$k.mp3 2>/dev/null)
  lb=$(git hash-object /tmp/dk_out/$k.mp3)
  if [ "$rb" != "$lb" ]; then echo "REMOTE-MISMATCH $k"; bad=$((bad+1)); fi
done
echo "remote blob check: $bad mismatches"
