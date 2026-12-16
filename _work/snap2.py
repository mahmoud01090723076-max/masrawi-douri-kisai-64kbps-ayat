"""snap2.py <plan.json> <page> -> pull each internal boundary BACK into the real silence.

Rule: the boundary may only move EARLIER (never later), into the end of the last
quiet 100 ms window (<= -50 dB) found in [s-MAXBACK, s+0.05]. Moving later risks
cutting into the first word of the next ayah (whisper lags the token after a long
madd, so the true silence sits before the transcript time).
"""
import json, subprocess, sys
import numpy as np

SR = 8000
MAXBACK = 0.35   # never jump further back: a deeper "silence" may be a breath inside the ayah

plan = json.load(open(sys.argv[1])); page = int(sys.argv[2])
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "/downloads/dk/Page_%03d.mp3" % page,
                      "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                     capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def db(a, b):
    seg = x[int(a * SR):int(b * SR)]
    if len(seg) == 0:
        return 0.0
    return 20 * np.log10(max(float(np.sqrt((seg ** 2).mean())), 1e-9))


us = plan["units"]
changed = 0
for k in range(1, len(us)):
    s = us[k]["start"]
    if s <= 0.05:
        continue
    best = None
    t = s + 0.05 - 0.10
    while t >= s - MAXBACK:
        if t < 0:
            break
        e = db(t, t + 0.10)
        if e <= -50.0 and (best is None or t > best[1]):
            best = (e, t)
        t -= 0.02
    if best is not None and best[1] + 0.10 < s - 0.02:
        new = round(best[1] + 0.10, 3)
        us[k]["start"] = new
        us[k - 1]["end"] = new
        changed += 1
        print("  moved %s %.2f -> %.2f (%.0f dB)" % (us[k]["key"], s, new, best[0]))
    elif best is None:
        print("  %s: no silence before %.2f - kept" % (us[k]["key"], s))
for u in us:
    if u["end"] < u["start"] + 0.05:
        print("  BAD range", u["key"])
json.dump(plan, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print("snap2 moved %d boundaries" % changed)
for u in us:
    print("  %-7s %8.2f-%8.2f" % (u["key"], u["start"], u["end"]))
