"""snap4.py <plan> <page> -> put every internal boundary at the centre of the nearest run of
DIGITAL silence (<= -100 dB, 50 ms windows) within +-2.0 s. No digital silence nearby -> keep the
build_plan value (token start - 0.3). Madd and breath pauses sit at -14..-38 dB, so this can never
land on one."""
import json, subprocess, sys
import numpy as np
SR = 8000
plan = json.load(open(sys.argv[1])); page = int(sys.argv[2])
WIN = 0.05
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "/downloads/dk/Page_%03d.mp3" % page,
                      "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
k = int(WIN * SR)
n = len(x) // k
e = 20 * np.log10(np.maximum(np.sqrt((x[:n * k].reshape(n, k) ** 2).mean(1)), 1e-9))
quiet = e <= -100.0
us = plan["units"]
moved = []
for i in range(1, len(us)):
    s = us[i]["start"]
    lo = max(0, int((s - 2.0) / WIN)); hi = min(n - 1, int((s + 2.0) / WIN))
    runs = []
    j = lo
    while j <= hi:
        if quiet[j]:
            a = j
            while a > 0 and quiet[a - 1]:
                a -= 1
            z = j
            while z + 1 < n and quiet[z + 1]:
                z += 1
            runs.append((a, z))
            j = z + 1
        else:
            j += 1
    if not runs:
        continue
    def dist(r):
        c = (r[0] + r[1] + 1) * WIN / 2
        return abs(c - s)
    r = min(runs, key=dist)
    c = round((r[0] + r[1] + 1) * WIN / 2, 3)
    if c <= us[i - 1]["start"] + 0.15 or c >= us[i]["end"] - 0.15:
        continue
    if abs(c - s) > 0.02:
        moved.append((us[i]["key"], s, c))
        us[i]["start"] = c
        us[i - 1]["end"] = c
for m in moved:
    print("  moved %-7s %.2f -> %.2f" % m)
for a, b in zip(us, us[1:]):
    if b["start"] < a["start"] + 0.05:
        print("  BAD range", a["key"], b["key"])
json.dump(plan, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print("snap4 moved %d of %d boundaries" % (len(moved), len(us) - 1))
