"""trim_sil.py <plan.json> <page> -> trim leading/trailing silence inside each unit.

Rule (STATE.md): trail > 600 ms -> trim to 300 ms; lead > 600 ms -> trim to 100 ms.
Only silence is removed; boundaries between units are not moved.
"""
import json, subprocess, sys
import numpy as np

SR = 8000
plan = json.load(open(sys.argv[1])); page = int(sys.argv[2])
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "/downloads/dk/Page_%03d.mp3" % page,
                      "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                     capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
hop = 40
n = len(x) // hop
e = 20 * np.log10(np.maximum(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)), 1e-9))


def first_speech(a, b):
    i0, i1 = int(a / 0.005), min(n, int(b / 0.005))
    idx = np.where(e[i0:i1] > -45)[0]
    return None if len(idx) == 0 else (i0 + idx[0]) * 0.005


def last_speech(a, b):
    i0, i1 = max(0, int(a / 0.005)), min(n, int(b / 0.005))
    idx = np.where(e[i0:i1] > -45)[0]
    return None if len(idx) == 0 else (i0 + idx[-1]) * 0.005


moved = 0
for u in plan["units"]:
    s, en = u["start"], u["end"]
    fs = first_speech(s, min(en, s + 2.0))
    if fs is not None and fs - s > 0.6:
        u["start"] = round(fs - 0.1, 3); moved += 1
    ls = last_speech(max(u["start"], en - 2.5), en)
    if ls is not None and en - ls > 0.6:
        u["end"] = round(ls + 0.3, 3); moved += 1
json.dump(plan, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print("trim_sil adjusted %d edges" % moved)
for u in plan["units"]:
    print("  %-7s %8.2f-%8.2f" % (u["key"], u["start"], u["end"]))
