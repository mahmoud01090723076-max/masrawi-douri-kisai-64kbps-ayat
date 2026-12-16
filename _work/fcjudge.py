import json,re,difflib,sys
d=json.load(open('/tmp/dk_work/hafsidx.json'));W=d['words'];A=d['ayah_starts'];S=d['surah_starts']
def n(x):
    x=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',x)
    x=x.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه').replace('ئ','ي').replace('ؤ','و')
    return re.sub(r'[^\u0621-\u064a]','',x)
MUQ={2,3,7,10,11,12,13,14,15,19,20,26,27,28,29,30,31,32,36,38,40,41,42,43,44,45,46,50,68}
def exp3(key,k=3):
    s=int(key[:3]);a=int(key[3:]); j=0 if s==1 else A.index(S[s-1]); b=j+a-1
    return W[A[b]:A[b+1]][:k]
rows=[json.loads(l) for l in open('/tmp/fc_tok.jsonl')]
bad=[]
for r in rows:
    key=r['key']; e=exp3(key); ex=''.join(n(x) for x in e); g=''.join(n(x) for x in r['ws'])
    best=0;bk=0
    for k in (1,2,3):
        p=''.join(n(x) for x in e[:k])
        for ln in range(len(p)-2,len(p)+4):
            if ln<2: continue
            best=max(best,difflib.SequenceMatcher(None,p,g[:ln]).ratio()) if ln<=len(g) else best
    v='OK' if best>=0.80 else 'CHECK'
    if v!='OK': bad.append(key)
    print("%s %-5s best=%.2f exp=%s | got=%s"%(key,v,best," ".join(e)," ".join(r['ws'][:6])))
print("checked=%d check=%d"%(len(rows),len(bad)),bad)
