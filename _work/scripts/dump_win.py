"""dump_win.py <page> <t0> <t1> <out.json> [prompt] -> small ASR words, page-local times."""
import json, subprocess, sys, wave, os
import numpy as np
from faster_whisper import WhisperModel
sys.path.insert(0, "/tmp/dk_work")
from asrfilter import strip_tail

page = int(sys.argv[1]); t0, t1 = float(sys.argv[2]), float(sys.argv[3]); out = sys.argv[4]
src = "/downloads/dk/Page_%03d.mp3" % page
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t0, "-t", "%.3f" % (t1 - t0),
                      "-i", src, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                     capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
wav = "/tmp/dk_work/_w%d_%d.wav" % (page, int(t0 * 1000))
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
    w.writeframes((x * 32767).astype(np.int16).tobytes())
m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=2, download_root="/tmp/models")
prompt = sys.argv[5] if len(sys.argv) > 5 else None
segs, info = m.transcribe(wav, language="ar", word_timestamps=True, beam_size=5, vad_filter=False,
                          condition_on_previous_text=False, initial_prompt=prompt)
ws = [{"start": round(w.start + t0, 3), "end": round(w.end + t0, 3), "text": w.word.strip()}
      for s in segs for w in (s.words or []) if w.word.strip()]
ws, dropped = strip_tail(ws, t0 + float(info.duration))
os.remove(wav)
json.dump({"page": page, "t0": t0, "t1": t1, "words": ws, "dropped": [d["text"] for d in dropped]},
          open(out, "w"), ensure_ascii=False, indent=1)
print("%s: %d words" % (out, len(ws)))
print(" ".join("%.2f:%s" % (w["start"], w["text"]) for w in ws))
