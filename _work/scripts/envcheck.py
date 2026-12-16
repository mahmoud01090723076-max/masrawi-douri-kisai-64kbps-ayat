"""envcheck.py <plan.json> <page> [--all] [--words N]
Energy-envelope cross-check: each encoded file vs the master at its planned span.
corr>=0.80 and |offset|<=0.10 s required. Default only units with <=3 expected words.
"""
import json, subprocess, sys
import numpy as np

SR = 8000
HOP = 0.010
NF = int(HOP * SR)

def pcm(path, ss=None, t=None):
    cmd = ["ffmpeg", "-v", "error"]
    if ss is not None:
        cmd += ["-ss", "%.3f" % ss]
    if t is not None:
        cmd += ["-t", "%.3f" % t]
    cmd += ["-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

def env(x):
    n = len(x) // NF
    if n < 2:
        return np.zeros(0, np.float32)
    seg = x[: n * NF].reshape(n, NF)
    rms = np.sqrt((seg ** 2).mean(1))
    return 20 * np.log10(np.maximum(rms, 1e-9))

def corr(a, b):
    a = a - a.mean(); b = b - b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 0 else 0.0

plan = json.load(open(sys.argv[1]))
page = int(sys.argv[2])
rest = sys.argv[3:]
maxw = 3
if "--all" in rest:
    maxw = 10 ** 6
if "--words" in rest:
    maxw = int(rest[rest.index("--words") + 1])
master = pcm("/downloads/dk/Page_%03d.mp3" % page)
dur = len(master) / SR
bad = 0
for u in plan["units"]:
    exp = (u.get("expected") or "").split()
    if len(exp) > maxw:
        continue
    f = pcm("/tmp/dk_out/%s.mp3" % u["key"])
    fe = env(f)
    if len(fe) < 3:
        print("%s SHORT-FILE" % u["key"]); bad += 1; continue
    best = (-2.0, -9.9)
    lo = int(round(u["start"] - 2.0, 3)); 
    for d in [x / 1000.0 for x in range(-2000, 2001, 10)]:
        s = u["start"] + d
        if s < 0 or s + len(fe) * HOP > dur:
            continue
        me = env(master[int(round(s * SR)): int(round(s * SR)) + len(fe) * NF])
        if len(me) != len(fe):
            continue
        c = corr(fe, me)
        if c > best[1]:
            best = (d, c)
    d, c = best
    ok = c >= 0.80 and abs(d) <= 0.10
    if not ok:
        bad += 1
    print("%s words=%d corr=%.3f offset=%+.3fs %s" % (u["key"], len(exp), c, d, "OK" if ok else "FLAG"))
print("envcheck: units_checked=%d flagged=%d" % (sum(1 for u in plan["units"] if len((u.get('expected') or '').split()) <= maxw), bad))
sys.exit(0 if bad == 0 else 1)
