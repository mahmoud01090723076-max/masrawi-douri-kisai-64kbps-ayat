import json, sys
N = sys.argv[1]
d = json.load(open('p%s.json' % N))
w = d['words']
bad = [(round(a['end'], 1), round(b['start'], 1)) for a, b in zip(w, w[1:]) if b['start'] - a['end'] > 8.0]
if bad:
    print('GAP_WARNING page %s gaps>8s: %s -> re-dump the window before building' % (N, bad))
    sys.exit(1)
print('gapguard ok (no gap > 8s)')
