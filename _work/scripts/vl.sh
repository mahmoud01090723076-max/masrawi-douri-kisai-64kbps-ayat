#!/bin/bash
P=$1; K=$2
F=/tmp/dk_out/$K.mp3
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $F)
PROMPT=$(python3 -c "import json;p=json.load(open('$P'));print([u['expected'] for u in p['units'] if u['key']=='$K'][0])")
T=0; : > /tmp/vl_$K.txt
while [ "$(python3 -c "print(1 if $T < $D-0.4 else 0)")" = "1" ]; do
  ffmpeg -v error -y -ss $T -t 13 -i $F -ac 1 -ar 8000 /tmp/vl_win.wav
  python3 /tmp/dk_work/vl1.py /tmp/vl_win.wav "$PROMPT" 2>/dev/null >> /tmp/vl_$K.txt
  T=$(python3 -c "print($T+13)")
done
python3 - "$P" "$K" "$D" <<'PY'
import json, sys
p, k, d = sys.argv[1], sys.argv[2], sys.argv[3]
u = [x for x in json.load(open(p))['units'] if x['key'] == k][0]
segs = []
for line in open('/tmp/vl_%s.txt' % k):
    line = line.strip()
    if line:
        try: segs += json.loads(line)
        except Exception: pass
words = ' '.join(segs).split()
print('%s exp(%d) got(%d) dur %s' % (k, len(u['expected'].split()), len(words), d))
print('  text:', ' '.join(words)[:240])
PY
