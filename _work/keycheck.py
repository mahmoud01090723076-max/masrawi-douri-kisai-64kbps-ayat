"""keycheck.py N -> expected delivery keys for page N from hafsidx vs the plan's keys.
Flags missing/extra keys (e.g. an ayah whose recording sits on the next page, or a stray unit)."""
import json, sys, bisect
N = int(sys.argv[1])
IDX = json.load(open('/tmp/dk_work/hafsidx.json'))
W = IDX['words']; A = IDX['ayah_starts']; S = IDX['surah_starts']; PS = IDX['page_starts']
a = PS[N - 1]; b = PS[N] if N < len(PS) else len(W)
def ayah_of(w): return bisect.bisect_right(A, w) - 1
def surah_of(ai): return bisect.bisect_right(S, A[ai]) - 1
exp = []
for s in range(len(S)):
    j = S[s]
    if (a < j <= b - 1) or j == a:
        if s + 1 in (1, 9):
            continue
        exp.append('%03d000' % (s + 1))
ai0 = ayah_of(a)
for ai in range(ai0, len(A)):
    if A[ai] >= b:
        break
    if A[ai] < a:
        continue
    su = surah_of(ai) + 1
    exp.append('%03d%03d' % (su, ai - ayah_of(S[su - 1]) + 1))
plan = json.load(open('/tmp/dk_work/plan_p%d.json' % N))
got = [u['key'] for u in plan['units']]
miss = [k for k in exp if k not in got]
extra = [k for k in got if k not in exp]
print('keycheck p%d: expected=%d plan=%d missing=%s extra=%s' % (N, len(exp), len(got), miss, extra))
sys.exit(1 if (miss or extra) else 0)
