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
    import re as _re
    def _n(x):
        x=_re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u0671]','',x)
        x=x.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه')
        return _re.sub(r'[^\u0621-\u064a]','',x)
    h2=[_n(w) for w in ws[:2]]; e2=[_n(x) for x in exp[:2]]
    import difflib as _dl
    _a=''.join(h2); _b=''.join(e2)[:len(_a)]
    _r=_dl.SequenceMatcher(None,_a,_b).ratio()
    v='HEAD2-OK' if _r>=0.75 else 'HEAD2-DIFF(%.2f)'%_r
    print("      got(%d): %s ... %s  dur %.2f  head2=%s exp=%s %s" % (len(ws), ws[0] if ws else "-", ws[-1] if ws else "-", float(info.duration), h2, e2, v), flush=True)
