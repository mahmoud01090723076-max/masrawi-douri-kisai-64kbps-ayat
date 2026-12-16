"""snap6.py <plan> <page> -> FINAL boundary rule (agreed by all agents 2026-12-16):
target = centre of a DIGITAL silence run (<= -100 dB, 50 ms windows).
Backward search up to 2.0 s (safe, only trims madd); forward at most 0.35 s.
No such silence -> keep the build_plan value."""
import json, subprocess, sys
import numpy as np
SR = 8000; WIN = 0.05; BACK = 2.0; FWD = 0.35
plan = json.load(open(sys.argv[1])); page = int(sys.argv[2])
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "/downloads/dk/Page_%03d.mp3" % page,
                      "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
k = int(WIN * SR); n = len(x) // k
e = 20 * np.log10(np.maximum(np.sqrt((x[:n * k].reshape(n, k) ** 2).mean(1)), 1e-9))
quiet = e <= -100.0
us = plan["units"]
moved = []
for i in range(1, len(us)):
    s = us[i]["start"]
    lo = max(0, int((s - BACK) / WIN)); hi = min(n - 1, int((s + FWD) / WIN))
    runs = []; j = lo
    while j <= hi:
        if quiet[j]:
            a = j
            while a > 0 and quiet[a - 1]:
                a -= 1
            z = j
            while z + 1 < n and quiet[z + 1]:
                z += 1
            runs.append((a, z)); j = z + 1
        else:
            j += 1
    if not runs:
        continue
    def centre(r):
        return (r[0] + r[1] + 1) * WIN / 2
    holding = [r for r in runs if r[0] * WIN <= s <= (r[1] + 1) * WIN]
    if holding:
        # boundary already inside a digital-silence run: any forward move inside it is word-safe
        c = round(centre(max(holding, key=lambda r: r[1] - r[0])), 3)
        if c < s - BACK or c > s + 5.0:
            continue
    else:
        c = round(centre(min(runs, key=lambda r: abs(centre(r) - s))), 3)
        if c > s + FWD or c < s - BACK:
            continue
    if c <= us[i - 1]["start"] + 0.15 or c >= us[i]["end"] - 0.15:
        continue
    if abs(c - s) > 0.02:
        moved.append((us[i]["key"], s, c))
        us[i]["start"] = c; us[i - 1]["end"] = c
for m in moved:
    print("  moved %-7s %.2f -> %.2f" % m)
for a, b in zip(us, us[1:]):
    if b["start"] < a["start"] + 0.05:
        print("  BAD range", a["key"], b["key"])
json.dump(plan, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print("snap6 moved %d of %d boundaries" % (len(moved), len(us) - 1))
