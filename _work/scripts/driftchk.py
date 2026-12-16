import json,sys,bisect
IDX=json.load(open('/tmp/dk_work/hafsidx.json'))
W=IDX['words']; A=IDX['ayah_starts']; S=IDX['surah_starts']; PS=IDX['page_starts']; SU=IDX['surahs']
cum=[0]
for s in SU: cum.append(cum[-1]+s['ayah_count'])
for pg in [int(x) for x in sys.argv[1:]]:
    a=PS[pg-1]; ai=bisect.bisect_right(A,a)-1
    s=bisect.bisect_right(S,a)-1
    print('page %d: hafsidx first ayah = %d:%d -> %s'%(pg,SU[s]['number'],ai-cum[s]+1,' '.join(W[A[ai]:A[ai]+6])))
