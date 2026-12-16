"""ubound2.py <page...> [--shift S] -> presence gate (proven recipe):
window [start-4.5, start+2.5]; target = first TWO expected words concatenated; search the concatenated
transcript of tokens that ENDED before start-0.35; similarity >= 0.8 = DEFECT."""
import json,re,sys,os,difflib
def n(s):
    s=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',s)
    s=s.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه').replace('ئ','ي').replace('ؤ','و')
    return re.sub(r'[^\u0621-\u064a]','',s)
def best(target,g):
    L=len(target); b=0
    for i in range(0,max(1,len(g)-L+3)):
        b=max(b,difflib.SequenceMatcher(None,target,g[i:i+L+2],autojunk=False).ratio())
    return b
args=[a for a in sys.argv[1:] if not a.startswith('--')]
shift=0.0
for a in sys.argv[1:]:
    if a.startswith('--shift'): shift=float(a.split('=')[1])
tot=0;rows=[]
for pg in args:
    dp='p%s.json'%pg; pl='plan_p%s.json'%pg
    if not(os.path.exists(dp) and os.path.exists(pl)): continue
    d=json.load(open(dp)); plan=json.load(open(pl))
    ws=[(w['start'],w['end'],n(w['text'])) for w in d['words']]
    us=[u for u in plan['units'] if u.get('key') and u.get('expected')]
    for u in us[1:]:
        st=u['start']+shift
        words=u['expected'].split()
        if len(words)<2: continue
        tgt=n(words[0])+n(words[1])
        before=''.join(w for s,e,w in ws if st-4.5<=s<st-0.35 and e<=st+2.5)
        if not before: continue
        tot+=1; r=best(tgt,before)
        if r>=0.80: rows.append(('DEFECT',pg,u['key'],round(r,2),st))
for r in rows: print("%-6s p%-3s %s r=%.2f start=%.2f"%r)
print("boundaries=%d defect=%d shift=%+.1f"%(tot,len(rows),shift))
