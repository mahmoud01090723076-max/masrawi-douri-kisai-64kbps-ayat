#!/bin/bash
# prefetch.sh START END [PARALLEL] -> download pages START..END into /downloads/dk
# Atomic (.part -> mv), skips existing >50KB, then verifies sizes against archive.org metadata.
s=${1:?start}; e=${2:?end}; p=${3:-6}
mkdir -p /downloads/dk
seq "$s" "$e" | xargs -P "$p" -I{} bash -c '
  n=$(printf "%03d" {})
  f=/downloads/dk/Page_$n.mp3
  [ -s "$f" ] && [ $(stat -c%s "$f") -gt 50000 ] && exit 0
  curl -sL --max-time 120 --retry 2 -o "$f.part" "https://archive.org/download/almasrawi-qiraat-douri-kisai/Page_$n.mp3" && mv "$f.part" "$f"'
python3 - "$s" "$e" <<'PY'
import json, os, sys
meta = json.load(open('/tmp/dk_meta.json'))
want = {f['name']: int(f['size']) for f in meta['files'] if f['name'].endswith('.mp3')}
s, e = int(sys.argv[1]), int(sys.argv[2])
bad = []
for i in range(s, e + 1):
    name = 'Page_%03d.mp3' % i
    path = '/downloads/dk/' + name
    got = os.path.getsize(path) if os.path.exists(path) else -1
    exp = want.get(name, -2)
    if got != exp:
        bad.append((name, got, exp))
print('checked %d pages, mismatches: %s' % (e - s + 1, bad if bad else 'none'))
PY
