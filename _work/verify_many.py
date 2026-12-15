"""verify_many.py <plan> <key...> -> isolated small ASR per encoded mp3; prints first/last/wordcount vs expected."""
import json, sys
sys.path.insert(0, "/tmp/dk_work")
from faster_whisper import WhisperModel
from asrfilter import strip_tail

plan = json.load(open(sys.argv[1]))
by = {u["key"]: u for u in plan["units"] if u.get("key")}
m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=1, download_root="/tmp/models")
for key in sys.argv[2:]:
    u = by[key]
    p = "/tmp/dk_out/%s.mp3" % key
    segs, info = m.transcribe(p, language="ar", word_timestamps=True, beam_size=5, vad_filter=False,
                              condition_on_previous_text=False, initial_prompt=u["expected"] or "بسم الله الرحمن الرحيم")
    ws = [w.word.strip() for s in segs for w in (s.words or []) if w.word.strip()]
    exp = (u["expected"] or "بِسۡمِ ٱللَّهِ").split()
    print("%s exp(%d): %s ... %s" % (key, len(exp), exp[0], exp[-1]))
    print("      got(%d): %s ... %s  dur %.2f" % (len(ws), ws[0] if ws else "-", ws[-1] if ws else "-", float(info.duration)), flush=True)
