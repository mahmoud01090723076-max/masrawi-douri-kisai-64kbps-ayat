import re, sys
N = sys.argv[1]
txt = open('/tmp/ver_%s.txt' % N).read().splitlines()
rows = []
cur = None
for ln in txt:
    m = re.match(r'^(\S+) exp\((\d+)\)', ln)
    if m:
        cur = [m.group(1), int(m.group(2)), None]; rows.append(cur); continue
    m = re.match(r'^\s+got\((\d+)\)', ln)
    if m and cur is not None:
        cur[2] = int(m.group(1))
susp = [(k, e, g) for k, e, g in rows if g is not None and g < e - 2]
print('units=%d suspicious(missing>=3 words)=%d %s' % (len(rows), len(susp), susp))
