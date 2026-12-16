"""silcheck.py <keys...> -> lead/trail silence (ms); rule: trail>600ms -> trim to 300, lead>600 -> 100."""
import subprocess, sys
import numpy as np

for k in sys.argv[1:]:
    p = "/tmp/dk_out/%s.mp3" % k
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    hop = 40; n = len(x) // hop
    e = 20 * np.log10(np.maximum(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)), 1e-9))
    idx = np.where(e > -45)[0]
    if len(idx) == 0:
        print(k, "SILENT"); continue
    lead = idx[0] * 0.005 * 1000; trail = (n - 1 - idx[-1]) * 0.005 * 1000; dur = n * 0.005
    flag = []
    if trail > 600: flag.append("TRAIL>600")
    if lead > 600: flag.append("LEAD>600")
    print("%s dur=%.2f lead=%.0fms trail=%.0fms %s" % (k, dur, lead, trail, " ".join(flag)))
