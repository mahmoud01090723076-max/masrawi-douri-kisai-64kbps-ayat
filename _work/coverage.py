"""coverage.py <plan> <manifest> <ref_rate> <surah...> -> coverage ratio per surah.
BLOCKING threshold is SHORT: ratio < 0.65 = defect (rebuild with small). Long (>1.4) is a review signal only:
the reciter's pace varies 0.5x-2.7x, and long ratios with the right text are not defects."""
import json, sys, statistics

plan = json.load(open(sys.argv[1]))
man = {f["key"]: f for f in json.load(open(sys.argv[2]))["files"]}
ref = float(sys.argv[3])
tot_ok = tot = 0
for s in sys.argv[4:]:
    units = [u for u in plan["units"] if u["key"] and u["key"][:3] == s and u["expected"]]
    ok = 0
    bad = []
    for u in units:
        if u["key"].endswith("000"):
            continue  # basmala: 4 words in 3-4 s always trips the short gate
        n = len(u["expected"].split())
        d = man[u["key"]]["mp3_dur"] if u["key"] in man else (u["end"] - u["start"])
        r = d / (n * ref)
        if 0.65 <= r <= 3.0:
            ok += 1
        else:
            bad.append((u["key"], n, round(d, 2), round(r, 2)))
    units_checked = [u for u in units if not u["key"].endswith("000")]
    cov = ok / len(units_checked) if units_checked else 1.0
    tot_ok += ok
    tot += len(units_checked)
    print("%s ayat=%2d coverage=%.1f%% %s" % (s, len(units), 100 * cov, bad[:4]))
print("TOTAL ayat=%d coverage=%.1f%%" % (tot, 100 * tot_ok / tot))
