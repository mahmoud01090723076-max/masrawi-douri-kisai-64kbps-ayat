"""plancheck.py <page> -> planning sanity: unit shorter than 1 s, or ratio > 3x expected."""
import json, sys, re
N = sys.argv[1]
plan = json.load(open('plan_p%s.json' % N))
man = {f['key']: f for f in json.load(open('m_p%s.json' % N))['files']}
def wc(t):
    n = 0
    for x in (t or '').split():
        x = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]', '', x)
        if re.search(r'[\u0621-\u064a]', x):
            n += 1
    return n
bad = []
for u in plan['units']:
    d = man.get(u['key'], {}).get('mp3_dur') or 0
    n = wc(u['expected'])
    if d < 1.0:
        bad.append((u['key'], 'dur<1s', round(d, 2)))
    elif n and d / (n * 1.65) > 3.0:
        bad.append((u['key'], 'ratio>3x', round(d / (n * 1.65), 2)))
print('plancheck: %d units, problems: %s' % (len(plan['units']), bad if bad else 'none'))
