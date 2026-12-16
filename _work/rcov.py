"""rcov.py <page...> -> per-file relative text coverage from the page dump restricted to the file's own span."""
import json,re,sys,os,statistics,difflib
def n(s):
    s=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',s)
    s=s.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه').replace('ئ','ي').replace('ؤ','و')
    return re.sub(r'[^\u0621-\u064a]','',s)
bad=[]
for pg in sys.argv[1:]:
    dp='p%s.json'%pg; pl='plan_p%s.json'%pg
    if not(os.path.exists(dp) and os.path.exists(pl)): continue
    d=json.load(open(dp)); plan=json.load(open(pl))
    us=[u for u in plan['units'] if u.get('key') and u.get('expected')]
    rows=[]
    for u in us:
        if u['key'].endswith('000'): continue
        txt=''.join(n(w['text']) for w in d['words'] if u['start']-0.2<=w['start']<u['end']-0.05)
        e=n(u['expected']); c=difflib.SequenceMatcher(None,e,txt).ratio()
        rows.append((u['key'],round(c,3)))
    if not rows: continue
    med=statistics.median(c for _,c in rows)
    for k,c in rows:
        if c<0.9 and c<med-0.08: bad.append((pg,k,c,round(med,3)))
for b in bad: print("FLAG p%s %s cov=%.3f median=%.3f"%b)
print("units=%d flagged=%d"%(sum(1 for pg in sys.argv[1:] for _ in [0]),len(bad)))
