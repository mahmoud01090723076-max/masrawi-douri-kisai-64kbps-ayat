import json,bisect
IDX=json.load(open('hafsidx.json'))
W=IDX['words'];A=IDX['ayah_starts'];S=IDX['surah_starts']
su=76; base=bisect.bisect_right(A,S[su-1])-1
gaps=[9.30,20.25,31.03,44.30,53.37,63.66,71.45,83.88,92.87,106.80,
      116.06,125.42,132.15,146.46,155.97,177.87,189.08,197.62,206.37]
starts=[0.00]+gaps
END=212.43
def text(ay):
    ai=base+ay-1; e=A[ai+1] if ai+1<len(A) else len(W)
    return ' '.join(W[A[ai]:e])
units=[]
for i in range(20):
    ay=6+i
    units.append({'i':i,'kind':'ayah','key':'076%03d'%ay,'start':starts[i],
                  'end':starts[i+1] if i+1<len(starts) else END,'ayah':ay,'cov':[0,0],'expected':text(ay)})
json.dump({'pages':[579],'page_offsets':{'579':0.0},'units':units},open('plan_p579.json','w'),ensure_ascii=False,indent=1)
print('rebuilt with gap centers: %d units'%len(units))
for u in units: print('  %-7s %8.2f-%8.2f'%(u['key'],u['start'],u['end']))
