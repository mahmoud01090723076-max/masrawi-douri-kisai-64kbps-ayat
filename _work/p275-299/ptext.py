import json,sys
IDX=json.load(open('/tmp/dk_work/hafsidx.json'))
W=IDX['words'];PS=IDX['page_starts'];S=IDX['surah_starts']
def ptext(p):
    a=PS[p-1]; b=PS[p] if p<len(PS) else len(W)
    return ' '.join(W[a:b])
if __name__=='__main__':
    import os
    d={}
    if os.path.exists('/tmp/dk_work/ptext.json'):
        d=json.load(open('/tmp/dk_work/ptext.json'))
    for a in sys.argv[1:]:
        d[str(int(a))]=ptext(int(a))
    json.dump(d,open('/tmp/dk_work/ptext.json','w'),ensure_ascii=False)
    for a in sys.argv[1:]:
        print(a, len(ptext(int(a)).split()), 'words')
