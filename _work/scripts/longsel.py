"""longsel.py N -> keys of units >30 words or >40 s (need chunked isolated ASR)."""
import json, sys, re
N = int(sys.argv[1])
p = json.load(open('/tmp/dk_work/plan_p%d.json' % N))
def wc(t):
    n = 0
    for w in (t or '').split():
        w = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]', '', w)
        if re.search(r'[\u0621-\u064a]', w):
            n += 1
    return n
for u in p['units']:
    if wc(u['expected']) > 30 or (u['end'] - u['start']) > 40:
        print(u['key'])
