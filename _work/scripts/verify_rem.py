"""verify_rem.py <plan> <dir> <key...> -> isolated small ASR on downloaded remote files."""
import json, sys, re, difflib
sys.path.insert(0, "/tmp/dk_work")
from faster_whisper import WhisperModel
plan = json.load(open(sys.argv[1])); d = sys.argv[2]
by = {u["key"]: u for u in plan["units"] if u.get("key")}
m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=2, download_root="/tmp/models")
def n(x):
    x = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]', '', x)
    x = x.replace(chr(0x623),chr(0x627)).replace(chr(0x625),chr(0x627)).replace(chr(0x622),chr(0x627))
    x = x.replace(chr(0x649),chr(0x64a)).replace(chr(0x629),chr(0x647)).replace(chr(0x626),chr(0x64a)).replace(chr(0x624),chr(0x648))
    return re.sub(r'[^\u0621-\u064a]', '', x)
for key in sys.argv[3:]:
    u = by[key]; p = "%s/%s.mp3" % (d, key)
    segs, info = m.transcribe(p, language="ar", word_timestamps=True, beam_size=5, vad_filter=False,
                              condition_on_previous_text=False, initial_prompt=u["expected"])
    ws = [w.word.strip() for s in segs for w in (s.words or []) if w.word.strip()]
    exp = u["expected"].split()
    e0, e1 = n(exp[0]), n(exp[-1]); g0, g1 = n(ws[0]) if ws else "", n(ws[-1]) if ws else ""
    h = difflib.SequenceMatcher(None, g0, e0).ratio(); t = difflib.SequenceMatcher(None, g1, e1).ratio()
    print("%s exp=%d got=%d dur=%.2f first=%s(%s,%.2f) last=%s(%s,%.2f)" % (
        key, len(exp), len(ws), float(info.duration), ws[0] if ws else "-", "OK" if h >= .7 else "DIFF", h,
        ws[-1] if ws else "-", "OK" if t >= .7 else "DIFF", t), flush=True)
