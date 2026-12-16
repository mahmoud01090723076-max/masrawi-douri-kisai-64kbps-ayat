import json,re,difflib,sys,os
def n(x):
    x=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',x)
    x=x.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه').replace('ئ','ي').replace('ؤ','و')
    return re.sub(r'[^\u0621-\u064a]','',x)
tot=0; rows=[]
for pg in sys.argv[1:]:
    dp='p%s.json'%pg; pl='plan_p%s.json'%pg
    if not (os.path.exists(dp) and os.path.exists(pl)): continue
    d=json.load(open(dp)); plan=json.load(open(pl))
    ws=[(w['start'],n(w['text'])) for w in d['words']]
    us=[u for u in plan['units'] if u.get('key') and u.get('expected')]
    for u in us[1:]:
        w1=n(u['expected'].split()[0])
        if len(w1)<3: continue
        tot+=1; hit=None
        for t,w in ws:
            if not (u['start']-6.0 <= t <= u['start']-0.35): continue
            r=difflib.SequenceMatcher(None,w1,w).ratio()
            if r>=0.85: hit=(round(r,2),round(t,2),w)
        if hit: rows.append(('DEFECT',pg,u['key'],hit[0],hit[1],hit[2],u['start']))
for r in rows: print("%-6s p%-3s %s r=%.2f @%.2f word=%s start=%.2f"%r)
print("boundaries=%d defect=%d"%(tot,len(rows)))
