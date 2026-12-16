"""coverage.py <plan> <manifest> <ref_rate> <surah...> -> coverage ratio per surah.
BLOCKING threshold is SHORT: ratio < 0.65 = defect (rebuild with small). Long (>1.4) is a review signal only:
the reciter's pace varies 0.5x-2.7x, and long ratios with the right text are not defects."""
import json, sys, statistics

MUQATTAAT = {2,3,7,10,11,12,13,14,15,19,20,26,27,28,29,30,31,32,36,38,40,41,42,43,44,45,46,50,68}

def excluded(key):
    """Basmala files and hurouf muqatta'at ayahs always trip the short gate; they are not defects."""
    if key.endswith("000"):
        return True
    return key[3:] == "001" and int(key[:3]) in MUQATTAAT

plan = json.load(open(sys.argv[1]))
man = {f["key"]: f for f in json.load(open(sys.argv[2]))["files"]}
ref = float(sys.argv[3])
tot_ok = tot = 0
for s in sys.argv[4:]:
    units = [u for u in plan["units"] if u["key"] and u["key"][:3] == s and u["expected"]]
    ok = 0
    bad = []
    for u in units:
        if excluded(u["key"]):
            continue
        n = len(u["expected"].split())
        d = man[u["key"]]["mp3_dur"] if u["key"] in man else (u["end"] - u["start"])
        r = d / (n * ref)
        if 0.65 <= r <= 3.0:
            ok += 1
        else:
            bad.append((u["key"], n, round(d, 2), round(r, 2)))
    units_checked = [u for u in units if not excluded(u["key"])]
    cov = ok / len(units_checked) if units_checked else 1.0
    tot_ok += ok
    tot += len(units_checked)
    print("%s ayat=%2d coverage=%.1f%% %s" % (s, len(units), 100 * cov, bad[:4]))
print("TOTAL ayat=%d coverage=%.1f%%" % (tot, 100 * tot_ok / tot))
