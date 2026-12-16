"""vjudge.py <verify-output-file> : PASS if every unit is HEAD2-OK, word count >= exp-2, last word sim>=0.75"""
import sys, re, difflib
def n(x):
    x = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]', '', x)
    x = x.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه').replace('ئ','ي').replace('ؤ','و')
    return re.sub(r'[^\u0621-\u064a]', '', x)
rows = []
for ln in open(sys.argv[1]):
    m = re.match(r'^(\d{6}) exp\((\d+)\): (\S+) \.\.\. (\S+)', ln)
    if m: rows.append({'key':m.group(1),'exp':int(m.group(2)),'first':m.group(3),'last':m.group(4)}); continue
    m = re.match(r'^\s+got\((\d+)\): (\S+) \.\.\. (\S+)\s+dur ([\d.]+)\s+head2=.*?(HEAD2-OK|HEAD2-DIFF\([\d.]+\))\s*$', ln)
    if m and rows:
        r = rows[-1]; r['got']=int(m.group(1)); r['glast']=m.group(3); r['verdict']=m.group(5)
bad = []
for r in rows:
    if 'got' not in r: bad.append((r['key'],'no-verify')); continue
    sim = difflib.SequenceMatcher(None, n(r['glast']), n(r['last']), autojunk=False).ratio()
    ok = r['verdict']=='HEAD2-OK' and r['got'] >= r['exp']-2 and sim >= 0.75
    print('%s exp=%d got=%d last=%s/%s sim=%.2f %s %s' % (r['key'], r['exp'], r['got'], r['glast'], r['last'], sim, r['verdict'], 'OK' if ok else 'FAIL'))
    if not ok: bad.append((r['key'], 'got=%d exp=%d sim=%.2f %s' % (r['got'], r['exp'], sim, r['verdict'])))
print('JUDGE:', 'PASS' if not bad else 'FAIL %s' % bad)
