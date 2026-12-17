"""merge_win.py <page> <t1> out.json win1.json win2.json ... -> p<page>.json (windows own [start,next_start))"""
import json, sys
page = int(sys.argv[1]); t1 = float(sys.argv[2]); out = sys.argv[3]
parts = [json.load(open(f)) for f in sys.argv[4:]]
parts.sort(key=lambda d: d["t0"])
words, dropped = [], []
for i, d in enumerate(parts):
    lo = d["t0"]; hi = parts[i + 1]["t0"] if i + 1 < len(parts) else t1 + 1
    words += [w for w in d["words"] if lo <= w["start"] < hi]
    dropped += d["dropped"]
words.sort(key=lambda w: w["start"])
json.dump({"page": page, "t0": 0.0, "t1": t1, "words": words, "dropped": dropped}, open(out, "w"),
          ensure_ascii=False, indent=1)
print("merged %d words -> %s (dropped %d)" % (len(words), out, len(dropped)))
