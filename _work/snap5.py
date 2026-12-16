"""snap5.py <plan> <page> -> boundary move, backwards only, final agreed rule.

1. Prefer a digital-silence run (<= -100 dB) up to 2.0 s back: move to its centre.
2. Otherwise, within 0.35 s back, accept a <= -50 dB window only if the energy
   between it and the original boundary never returns above -35 dB.
3. Otherwise keep the build_plan value. Never move forward.
"""
import json, subprocess, sys
import numpy as np

SR = 8000
MAXBACK = 0.35
MAXDIG = 2.0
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


def maxdb(a, b):
    """loudest 100 ms window between a and b"""
    best = -120.0
    t = a
    while t + 0.10 <= b:
        best = max(best, db(t, t + 0.10))
        t += 0.02
    return best


us = plan["units"]
moved = rejected = 0
for k in range(1, len(us)):
    s = us[k]["start"]
    if s <= 0.05:
        continue
    i0 = max(0, int((s - MAXDIG) / 0.010)); i1 = min(len(x) // 80, int((s + MAXDIG) / 0.010))
    seg = x[: (len(x) // 80) * 80].reshape(-1, 80)
    e10 = 20 * np.log10(np.maximum(np.sqrt((seg ** 2).mean(1)), 1e-9))
    quiet = e10 <= -100.0
    dig = None
    i = i0
    while i < i1:
        if quiet[i]:
            j = i
            while j + 1 < len(quiet) and quiet[j + 1]:
                j += 1
            if j - i >= 2:
                centre = (i + j) / 2.0 * 0.010
                if dig is None or centre > dig:
                    dig = centre
            i = j + 1
        else:
            i += 1
    if dig is not None and dig > s + 0.02:
        # forward move is safe only if every sample between the old and the new cut is digital
        a, b = int(s * 8000), int(dig * 8000)
        if b <= len(x) and np.max(np.abs(x[a:b])) <= 3e-4:
            new = round(dig, 3)
            us[k]["start"] = new
            us[k - 1]["end"] = new
            moved += 1
            print("  digital-fwd %s %.2f -> %.2f" % (us[k]["key"], s, new))
            continue
        dig = None
    if dig is not None and dig < s - 0.02 and dig > us[k - 1]["start"] + 0.1:
        new = round(dig, 3)
        us[k]["start"] = new
        us[k - 1]["end"] = new
        moved += 1
        print("  digital %s %.2f -> %.2f" % (us[k]["key"], s, new))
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
    if best is None:
        continue
    new = round(best[1] + 0.10, 3)
    if new >= s - 0.02:
        continue
    back = maxdb(new, s)
    if back > -35.0:
        rejected += 1
        print("  reject %s %.2f (silence at %.2f %.0f dB, but %.0f dB returns before the cut)"
              % (us[k]["key"], s, new, best[0], back))
        continue
    us[k]["start"] = new
    us[k - 1]["end"] = new
    moved += 1
    print("  moved %s %.2f -> %.2f (%.0f dB)" % (us[k]["key"], s, new, best[0]))
for u in us:
    if u["end"] < u["start"] + 0.05:
        print("  BAD range", u["key"])
json.dump(plan, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print("snap5 moved %d, rejected %d" % (moved, rejected))
