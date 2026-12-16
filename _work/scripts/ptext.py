import json,sys,bisect,re
IDX=json.load(open('/tmp/dk_work/hafsidx.json'))
W=IDX['words']; A=IDX['ayah_starts']; S=IDX['surah_starts']; PS=IDX['page_starts']
BASM=['بِسۡمِ','ٱللَّهِ','ٱلرَّحۡمَٰنِ','ٱلرَّحِيمِ']
p=int(sys.argv[1])
a=PS[p-1]; b=PS[p] if p<len(PS) else len(W)
starts=[s for s in range(len(S)) if (a<S[s]<=b-1) or S[s]==a]
out=[];k=a
while k<b:
    for s in starts:
        if k==S[s]:
            out+=BASM
    out.append(W[k]); k+=1
print(' '.join(out))
