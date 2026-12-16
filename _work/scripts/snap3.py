"""snap3.py <plan.json> <page> -> snap2 rule + reject a silence that is a breath inside the phrase.

For each internal boundary: find the last 100 ms window <= -50 dB inside [s-2.5, s+0.05]
(the snap2 rule, moves earlier only). Then reject that move when speech energy resumes
between the end of that silence and the original boundary (> -35 dB) -- that means the quiet
spot was a mid-phrase breath inside a madd, not the ayah boundary, and build_plan's value
(0.3 s before the next token) is the safer cut.
"""
import json, subprocess, sys
import numpy as np

SR = 8000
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
moved = kept = rejected = 0
for k in range(1, len(us)):
    s = us[k]["start"]
    if s <= 0.05:
        continue
    best = None
    t = s + 0.05 - 0.10
    while t >= s - 2.5:
        if t < 0:
            break
        e = db(t, t + 0.10)
        if e <= -50.0 and (best is None or t > best[1]):
            best = (e, t)
        t -= 0.02
    if best is None:
        kept += 1
        print("  %s: no silence in [s-2.5,s+0.05] - kept %.2f" % (us[k]["key"], s))
        continue
    t_end = best[1] + 0.10
    loud = max([db(w, w + 0.10) for w in np.arange(t_end, s - 0.05, 0.10)] or [-99.0])
    if loud > -35.0:
        rejected += 1
        print("  %s: REJECT move %.2f -> %.2f (speech resumes %.0f dB before the boundary) - kept %.2f"
              % (us[k]["key"], s, t_end, loud, s))
        continue
    if t_end < s - 0.02:
        new = round(t_end, 3)
        us[k]["start"] = new
        us[k - 1]["end"] = new
        moved += 1
    else:
        kept += 1
for u in us:
    if u["end"] < u["start"] + 0.05:
        print("  BAD range", u["key"])
json.dump(plan, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print("snap3 moved %d, rejected %d, kept %d" % (moved, rejected, kept))
for u in us:
    print("  %-7s %8.2f-%8.2f" % (u["key"], u["start"], u["end"]))
