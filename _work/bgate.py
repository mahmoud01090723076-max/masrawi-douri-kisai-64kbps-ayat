import json,re,difflib,sys,os
BASM="بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ"
def n(x):
    x=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',x)
    x=x.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه').replace('ئ','ي').replace('ؤ','و')
    return re.sub(r'[^\u0621-\u064a]','',x)
def sims(exp,dump,mode):
    g=''.join(n(x) for x in dump); best=0
    for k in (1,2,3):
        p=''.join(n(x) for x in (exp[:k] if mode=='start' else exp[-k:]))
        if not p: continue
        cand = g[:len(p)+4] if mode=='start' else g[-(len(p)+4):]
        best=max(best,difflib.SequenceMatcher(None,p,cand).ratio())
    return best
bad=[]
for pg in sys.argv[1:]:
    dp='p%s.json'%pg; pl='plan_p%s.json'%pg
    if not (os.path.exists(dp) and os.path.exists(pl)): print(pg,'NO-FILES'); continue
    d=json.load(open(dp)); plan=json.load(open(pl))
    us=[u for u in plan['units'] if u.get('key')]
    if not us: print(pg,'NO-UNITS'); continue
    ws=[w['text'] for w in d['words']]
    e0=(us[0]['expected'] or BASM).split(); eN=(us[-1]['expected'] or BASM).split()
    s0=sims(e0,ws[:7],'start'); sN=sims(eN,ws[-7:],'end')
    t_end=max(u['end'] for u in us)
    out=[w for w in d['words'] if w['start']>t_end+0.4]
    v='OK' if (s0>=0.80 and sN>=0.80 and not out) else 'CHECK'
    if v!='OK': bad.append(pg)
    print("%s %-5s first=%.2f last=%.2f out=%d | d0=%s | e0=%s | dN=%s | eN=%s"%(pg,v,s0,sN,len(out)," ".join(ws[:3])," ".join(e0[:3])," ".join(ws[-3:])," ".join(eN[-3:])),flush=True)
print("pages=%d flagged=%d"%(len(sys.argv)-1,len(bad)),bad)
