import json,re,sys,os,statistics,difflib
def n(s):
    s=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',s)
    s=s.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه').replace('ئ','ي').replace('ؤ','و')
    return re.sub(r'[^\u0621-\u064a]','',s)
def recall(exp,win):
    E=[n(x) for x in exp.split() if n(x)]; G=[n(x) for x in win]
    j=0;hit=0
    for e in E:
        while j<len(G):
            if difflib.SequenceMatcher(None,e,G[j]).ratio()>=0.75: hit+=1;j+=1;break
            j+=1
    return hit/max(1,len(E))
pg=sys.argv[1]; sh=float(sys.argv[2]) if len(sys.argv)>2 else 0.0
d=json.load(open('p%s.json'%pg)); plan=json.load(open('plan_p%s.json'%pg))
us=[u for u in plan['units'] if u.get('key') and u.get('expected') and not u['key'].endswith('000')]
vals=[]
for u in us:
    s=u['start']+sh; e=u['end']+sh
    win=[w['text'] for w in d['words'] if s-0.2<=w['start']<e-0.05]
    vals.append((u['key'],round(recall(u['expected'],win),2)))
med=statistics.median(v for _,v in vals)
print("shift=%+.1f median=%.2f"%(sh,med),vals)
