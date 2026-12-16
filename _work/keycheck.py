"""keycheck.py <page> -> plan keys vs hafsidx keys for that page (missing/extra)."""
import json, sys, bisect, os
IDX = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hafsidx.json')))
W=IDX['words']; A=IDX['ayah_starts']; S=IDX['surah_starts']; PS=IDX['page_starts']
N = int(sys.argv[1])
a = PS[N-1]; b = PS[N] if N < len(PS) else len(W)
want = set()
for k in range(a, b):
    ai = bisect.bisect_right(A, k) - 1
    if k == A[ai]:
        su = bisect.bisect_right(S, A[ai])
        ay = ai - bisect.bisect_right(A, S[su-1]) + 2  # off-by-one fix 2026-12-16: A[S[su-1]] is the surah's own first ayah
        want.add('%03d%03d' % (su, ay))
for s in range(len(S)):
    j = S[s]
    if ((a < j <= b-1) or j == a) and s+1 not in (1, 9):
        want.add('%03d000' % (s+1))
plan = json.load(open('plan_p%d.json' % N))
have = {u['key'] for u in plan['units']}
miss = sorted(want - have); extra = sorted(have - want)
print('keycheck p%d: want=%d have=%d missing=%s extra=%s' % (N, len(want), len(have), miss or 'none', extra or 'none'))
