"""gaps.py N... -> gaps > 8 s between consecutive transcript tokens (ASR dropped a chunk)."""
import json, sys
for a in sys.argv[1:]:
    n = int(a)
    d = json.load(open('/tmp/dk_work/p%d.json' % n))
    w = d['words']
    big = []
    for p, q in zip(w, w[1:]):
        g = q['start'] - p['end']
        if g > 8.0:
            big.append((round(p['end'], 2), round(q['start'], 2), round(g, 1)))
    print('p%-3d words=%3d gaps>8s=%d %s' % (n, len(w), len(big), big[:3]))
