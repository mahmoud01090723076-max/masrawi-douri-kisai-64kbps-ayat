#!/bin/bash
# countkeys.sh FIRST LAST : hafsidx-expected keys vs plan keys (dups) vs keys present on origin/main
cd /downloads/dkrepo || exit 1
git fetch -q origin main
python3 - "$@" <<'PY'
import json, subprocess, sys, bisect, collections, glob
a, b = int(sys.argv[1]), int(sys.argv[2])
IDX = json.load(open('/tmp/dk_work/hafsidx.json'))
W, A, S, PS = IDX['words'], IDX['ayah_starts'], IDX['surah_starts'], IDX['page_starts']
def ayah_of(w): return bisect.bisect_right(A, w) - 1
exp = []
for n in range(a, b + 1):
    x = PS[n - 1]; y = PS[n] if n < len(PS) else len(W)
    for s in range(len(S)):
        j = S[s]
        if (x < j <= y - 1) or j == x:
            if s + 1 in (1, 9): continue
            exp.append('%03d000' % (s + 1))
    for ai in range(ayah_of(x), len(A)):
        if A[ai] >= y: break
        if A[ai] < x: continue
        su = bisect.bisect_right(S, A[ai])
        exp.append('%03d%03d' % (su, ai - ayah_of(S[su - 1]) + 1))
plans = collections.Counter()
for n in range(a, b + 1):
    f = '/tmp/dk_work/plan_p%d.json' % n
    try: p = json.load(open(f))
    except FileNotFoundError: continue
    for u in p['units']: plans[u['key']] += 1
dups = {k: v for k, v in plans.items() if v > 1}
tree = set(subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'origin/main'],
                          capture_output=True, text=True, cwd='/downloads/dkrepo').stdout.split())
miss_remote = [k for k in plans if k + '.mp3' not in tree]
lost = [k for k in exp if k not in plans]
print('countkeys %d-%d: hafsidx=%d plan=%d dups=%s lost(not in any plan)=%s not_on_remote=%d %s'
      % (a, b, len(exp), len(plans), dups or 'none', lost or 'none', len(miss_remote), miss_remote[:6]))
PY
