"""prof.py <page> <t0> <t1> [step] -> energy profile (dB) of a page window."""
import subprocess, sys
import numpy as np

pg = int(sys.argv[1]); a = float(sys.argv[2]); b = float(sys.argv[3]); step = float(sys.argv[4]) if len(sys.argv) > 4 else 0.1
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "/downloads/dk/Page_%03d.mp3" % pg,
                      "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
i0 = int(a * 8000); hop = int(step * 8000); n = int((b - a) / step)
seg = x[i0:i0 + n * hop].reshape(n, hop)
e = 20 * np.log10(np.maximum(np.sqrt((seg ** 2).mean(1)), 1e-9))
print(" ".join("%.1f:%.0f" % (a + i * step, v) for i, v in enumerate(e)))
