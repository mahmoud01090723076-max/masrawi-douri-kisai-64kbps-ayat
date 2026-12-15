"""align_check.py <plan> <page> [tol] -> align each encoded file against the master page audio.

For each unit: decode the mp3 (8 kHz mono) and the master page window around the unit,
find the best normalized cross-correlation lag. Reports:
  - detected master offset vs the planned start (should be ~0)
  - correlation (< 0.80 = file not where it claims to be)
  - contiguity gap: detected_offset(N+1) - (detected_offset(N) + duration(N))
    a gap > 0.20 s means speech was lost between the two files.
"""
import json, subprocess, sys
import numpy as np

SR = 8000
plan = json.load(open(sys.argv[1]))
page = int(sys.argv[2])
tol = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
off0 = float(plan["page_offsets"][str(page)])

master = np.frombuffer(subprocess.run(
    ["ffmpeg", "-v", "error", "-i", "/downloads/dk/Page_%03d.mp3" % page, "-ac", "1", "-ar", str(SR),
     "-f", "s16le", "-"], capture_output=True, check=True).stdout, dtype=np.int16).astype(np.float32) / 32768.0

rows = []
for u in plan["units"]:
    key = u["key"]
    try:
        a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "/tmp/dk_out/%s.mp3" % key, "-ac", "1",
                                          "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout,
                           dtype=np.int16).astype(np.float32) / 32768.0
    except Exception:
        continue
    if len(a) < SR:
        continue
    rel = u["start"] - off0
    lo = max(0, int((rel - tol) * SR)); hi = min(len(master), int((rel + tol + len(a) / SR) * SR))
    win = master[lo:hi]
    if len(win) < len(a):
        continue
    n = 1
    while n < len(win) + len(a):
        n *= 2
    c = np.fft.irfft(np.fft.rfft(win, n) * np.conj(np.fft.rfft(a, n)), n)[:len(win) - len(a) + 1]
    e = np.sqrt(np.convolve(win ** 2, np.ones(len(a)), "valid")) * np.sqrt((a ** 2).sum()) + 1e-9
    ncc = c / e
    i = int(np.argmax(ncc))
    det = lo / SR + i / SR
    rows.append((key, rel, det, float(ncc[i]), len(a) / SR))

print("%-8s %9s %9s %7s %7s %8s" % ("key", "plan", "detect", "corr", "dur", "gap"))
prev_end = None
bad = []
for key, rel, det, corr, dur in rows:
    gap = "" if prev_end is None else "%.3f" % (det - prev_end)
    print("%-8s %9.3f %9.3f %7.3f %7.2f %8s" % (key, rel, det, corr, dur, gap))
    if corr < 0.80 or abs(det - rel) > 0.20:
        bad.append((key, "corr %.2f det-plan %+.2f" % (corr, det - rel)))
    if prev_end is not None and (det - prev_end) > 0.20:
        bad.append((key, "gap %.2f s before this file" % (det - prev_end)))
    prev_end = det + dur
print("FLAGGED:", bad if bad else "none")
