import json, re, sys
N = int(sys.argv[1])
pl = json.load(open('/tmp/dk_work/plan_p%d.json' % N))
man = {f['key']: f for f in json.load(open('/tmp/dk_work/m_p%d.json' % N))['files']}
MUQ = {2,3,7,10,11,12,13,14,15,19,20,26,27,28,29,30,31,32,36,38,40,41,42,43,44,45,46,50,68}
def wc(t):
    n = 0
    for w in (t or '').split():
        w = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]', '', w)
        if re.search(r'[\u0621-\u064a]', w):
            n += 1
    return n
weak = []
for u in pl['units']:
    k = u['key']
    if k.endswith('000') or (k[3:] == '001' and int(k[:3]) in MUQ):
        continue
    f = man.get(k) or {}
    d = f.get('mp3_dur') or 0.0
    n = wc(u['expected'])
    if not n: continue
    r = d / (n * 1.65)
    if r < 0.80 or r > 1.60:
        weak.append((k, n))
ev = {}; cur = None
try:
    for line in open('/tmp/log/ver%d.log' % N):
        m = re.match(r'^(\d{6}) exp\((\d+)\)', line)
        if m:
            cur = m.group(1); ev.setdefault(cur, {})['exp'] = int(m.group(2)); continue
        m = re.match(r'\s+got\((\d+)\)', line)
        if m and cur: ev[cur]['got'] = int(m.group(1))
except FileNotFoundError:
    pass
try:
    for line in open('/tmp/log/pad%d.log' % N):
        m = re.match(r'^(\d{6}) pad=[\d.]+s got\((\d+)\)', line)
        if m: ev.setdefault(m.group(1), {})['pad'] = int(m.group(2))
except FileNotFoundError:
    pass
bad = [(k, n, ev.get(k, {}).get('got'), ev.get(k, {}).get('pad')) for k, n in weak
       if not (ev.get(k, {}).get('got', -1) >= n - 1 or ev.get(k, {}).get('pad', -1) >= n - 1)]
print('weakok p%d: weak=%d unproven=%s' % (N, len(weak), bad or 'none'))
sys.exit(1 if bad else 0)
