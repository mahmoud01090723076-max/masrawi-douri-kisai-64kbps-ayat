"""plancheck.py N -> flag planning errors: unit shorter than 1.0 s, or duration > 3x expected,
plus print the page's first unit for review (page-split boundary)."""
import json, re, sys
N = int(sys.argv[1])
pl = json.load(open('/tmp/dk_work/plan_p%d.json' % N))
man = {f['key']: f for f in json.load(open('/tmp/dk_work/m_p%d.json' % N))['files']}
def wc(t):
    n = 0
    for w in (t or '').split():
        w = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]', '', w)
        if re.search(r'[\u0621-\u064a]', w):
            n += 1
    return n
bad = []
for u in pl['units']:
    f = man.get(u['key']) or {}
    d = f.get('mp3_dur') or 0.0
    n = wc(u['expected'])
    if u['key'].endswith('000'):
        continue
    if d < 1.0:
        bad.append((u['key'], 'dur %.2fs < 1.0' % d))
    elif n and d > 3.0 * n * 1.65:
        bad.append((u['key'], 'dur %.1fs vs %dw' % (d, n)))
first = pl['units'][0]
print('plancheck p%d: first=%s %.2f-%.2f (%dw)  errors=%d %s' % (
    N, first['key'], first['start'], first['end'], wc(first['expected']), len(bad), bad[:4]))
sys.exit(1 if bad else 0)
