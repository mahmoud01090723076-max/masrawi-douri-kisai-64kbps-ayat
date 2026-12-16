"""build_plan.py <page> -> plan_pNNN.json

Automated ayah-boundary plan from a page ASR (pNNN.json) + hafsidx expected text.
Unit start = (start time of the first transcript token of the unit) - 0.30 s.
A plan covers the units that START on page N; the last unit may run into page N+1,
so p(N+1).json is used for its end boundary (page_offsets gives the page length).
"""
import json, sys, os, re, bisect, difflib

BASE = os.path.dirname(os.path.abspath(__file__))
IDX = json.load(open(os.path.join(BASE, 'hafsidx.json')))
W = IDX['words']; A = IDX['ayah_starts']; S = IDX['surah_starts']; PS = IDX['page_starts']
BASM = ['بِسۡمِ', 'ٱللَّهِ', 'ٱلرَّحۡمَٰنِ', 'ٱلرَّحِيمِ']
LEAD = 0.30


def norm(s):
    s = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]', '', s or '')
    s = s.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ى', 'ي')
    s = s.replace('ة', 'ه').replace('ئ', 'ي').replace('ؤ', 'و')
    return re.sub(r'[^\u0621-\u064a]', '', s)


def ayah_of(w):
    return bisect.bisect_right(A, w) - 1


def surah_of(ai):
    return bisect.bisect_right(S, A[ai]) - 1  # 0-based


def sim(a, b):
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def align(exp, tr):
    n, m = len(exp), len(tr)
    GAP = -0.85
    sc = [[0.0] * (m + 1) for _ in range(n + 1)]
    ptr = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        sc[i][0] = sc[i - 1][0] + GAP; ptr[i][0] = 1
    for j in range(1, m + 1):
        sc[0][j] = sc[0][j - 1] + GAP; ptr[0][j] = 2
    for i in range(1, n + 1):
        ei = exp[i - 1]; row = sc[i]; prow = sc[i - 1]; pr = ptr[i]
        for j in range(1, m + 1):
            s = sim(ei, tr[j - 1])
            sub = 2.0 if s >= 0.80 else (1.0 if s >= 0.55 else -1.2)
            best = prow[j - 1] + sub; mv = 0
            d = prow[j] + GAP
            if d > best: best = d; mv = 1
            ins = row[j - 1] + GAP
            if ins > best: best = ins; mv = 2
            row[j] = best; pr[j] = mv
    i, j = n, m
    mp = [None] * n
    while i > 0 or j > 0:
        mv = ptr[i][j]
        if i > 0 and j > 0 and mv == 0:
            mp[i - 1] = j - 1; i -= 1; j -= 1
        elif i > 0 and mv == 1:
            i -= 1
        else:
            j -= 1
    return mp


def page_words(p):
    a = PS[p - 1]
    b = PS[p] if p < len(PS) else len(W)
    return a, b


def build_rows(p):
    """exp tokens + owner labels + unit start indices (expected-index space)."""
    a, b = page_words(p)
    exp, owner = [], []
    surah_starts_here = []
    for s in range(len(S)):
        j = S[s]
        if (a < j <= b - 1) or j == a:
            if s + 1 in (1, 9):
                continue
            surah_starts_here.append((j, s + 1))
    basmala_first = {}
    k = a
    while k < b:
        for j, su in surah_starts_here:
            if k == j:
                for w in BASM:
                    exp.append(norm(w)); owner.append(('B', su))
                basmala_first[su] = len(exp) - len(BASM)
        ai = ayah_of(k)
        exp.append(norm(W[k])); owner.append(('A', ai))
        k += 1
    starts = []
    for i, ow in enumerate(owner):
        if ow[0] == 'B':
            su = ow[1]
            if basmala_first.get(su) == i:
                starts.append(i)
        else:
            ai = ow[1]
            if A[ai] >= a and i > 0 and owner[i - 1] != ('A', ai):
                starts.append(i)
            elif A[ai] >= a and i == 0:
                starts.append(i)
    return exp, owner, starts, basmala_first


def token_times(exp, dump):
    tr = [norm(w['text']) or 'x' for w in dump['words']]
    mp = align(exp, tr)
    times = [None] * len(exp)
    for i, j in enumerate(mp):
        if j is not None:
            times[i] = dump['words'][j]['start']
    known = [i for i in range(len(exp)) if times[i] is not None]
    for i in range(len(exp)):
        if times[i] is None:
            prev = max([k for k in known if k < i], default=None)
            nxt = min([k for k in known if k > i], default=None)
            if prev is not None and nxt is not None and nxt > prev:
                f = (i - prev) / (nxt - prev)
                times[i] = times[prev] + f * (times[nxt] - times[prev])
            elif prev is not None:
                times[i] = times[prev] + 0.45 * (i - prev)
            elif nxt is not None:
                times[i] = max(0.0, times[nxt] - 0.45 * (nxt - i))
            else:
                times[i] = 0.0
    return times, mp


def unit_of(owner, i):
    kind, ref = owner[i]
    if kind == 'B':
        return ('basmala', '%03d000' % ref, ' '.join(BASM), 0)
    ai = ref
    su = surah_of(ai) + 1
    ay = ai - ayah_of(S[su - 1]) + 1
    end_w = A[ai + 1] if ai + 1 < len(A) else len(W)
    return ('ayah', '%03d%03d' % (su, ay), ' '.join(W[A[ai]:end_w]), ay)


def main():
    p = int(sys.argv[1])
    dump = json.load(open('p%d.json' % p))
    dur = float(dump['t1'])
    lens0 = json.load(open(os.path.join(BASE, 'page_lens.json')))
    gdur = lens0[str(p)] / 22050.0
    exp, owner, starts, bfirst = build_rows(p)
    times, mp = token_times(exp, dump)
    nxt = None
    npth = 'p%d.json' % (p + 1)
    if os.path.exists(npth):
        d2 = json.load(open(npth))
        exp2, owner2, starts2, _ = build_rows(p + 1)
        if starts2:
            t2, _ = token_times(exp2, d2)
            nxt = gdur + max(0.0, t2[starts2[0]] - LEAD)
    lens = json.load(open(os.path.join(BASE, 'page_lens.json')))
    gdur = lens[str(p)] / 22050.0
    plan = {'pages': [p] + ([p + 1] if os.path.exists(npth) else []),
            'page_offsets': {str(p): 0.0}, 'units': []}
    if os.path.exists(npth):
        plan['page_offsets'][str(p + 1)] = round(gdur, 6)
    # gap fix: if a unit's first expected token is unmatched (e.g. a muqatta'at token the
    # ASR split into letter names), place the boundary at the first transcript token after
    # the previous unit's last aligned token instead of interpolating forward.
    for k, i in enumerate(starts):
        if k == 0:
            continue
        prev_idx = [mp[j] for j in range(i) if mp[j] is not None]
        if not prev_idx:
            continue
        nxi = max(prev_idx) + 1
        if nxi < len(dump['words']):
            tg = dump['words'][nxi]['start']
            ta = times[i]
            if ta is None or 0.0 <= ta - tg <= 3.0:
                times[i] = tg
    for k, i in enumerate(starts):
        st = round(max(0.0, times[i] - LEAD), 3)
        if k + 1 < len(starts):
            en = round(max(st + 0.05, times[starts[k + 1]] - LEAD), 3)
        else:
            en = round(nxt if nxt is not None else gdur, 3)
        kind, key, expected, ay = unit_of(owner, i)
        plan['units'].append({'i': k, 'kind': kind, 'key': key, 'start': st, 'end': en,
                              'ayah': ay, 'cov': [0, 0], 'expected': expected})
    # first unit on a page must start at 0.00 (main's bug report 2026-12-16: a split
    # first word makes alignment snap the boundary to 0.3-0.8 s and clips it)
    if plan['units']:
        plan['units'][0]['start'] = 0.0
    json.dump(plan, open('plan_p%d.json' % p, 'w'), ensure_ascii=False, indent=1)
    print('plan p%d: %d units dur=%.2f' % (p, len(plan['units']), dur))
    for u in plan['units']:
        print('  %-7s %-7s %8.2f-%8.2f %2dw %s' % (u['key'], u['kind'], u['start'], u['end'],
                                                   len(u['expected'].split()),
                                                   ' '.join(u['expected'].split()[:5])))


if __name__ == '__main__':
    main()
