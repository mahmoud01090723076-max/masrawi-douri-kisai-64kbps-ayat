"""clampend.py <page> : clamp last unit end to page length when it overshoots (main's guard)."""
import json, sys
p = int(sys.argv[1])
pl = json.load(open('plan_p%d.json' % p))
lens = json.load(open('/tmp/dk_work/page_lens.json'))
g = lens[str(p)] / 22050.0
u = pl['units'][-1]
if u['end'] > g + 0.35:
    print('clamp %s %.2f -> %.2f' % (u['key'], u['end'], round(g, 3)))
    u['end'] = round(g, 3)
    json.dump(pl, open('plan_p%d.json' % p, 'w'), ensure_ascii=False, indent=1)
else:
    print('last unit %s end %.2f within page %.2f' % (u['key'], u['end'], g))
