"""audit_edges.py <plan> <dump...> -> for each unit, check the first/last transcribed word inside the
unit's time window against the ayah's expected first/last word. Reports mismatches."""
import json, re, sys, difflib

DIAC = re.compile("[\u064B-\u065F\u0670\u06D6-\u06ED\u08F0-\u08FF\u0640\u0653-\u0655\u06E1-\u06E9\u06DD-\u06DF\u0870-\u088F]")
NM = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي", "ء": "", "ٓ": "", "ۥ": "و", "ۦ": "ي"})


def norm(s):
    s = DIAC.sub("", s or "").translate(NM)
    return "".join(c for c in s if "\u0600" <= c <= "\u06FF")


def sim(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


plan = json.load(open(sys.argv[1]))
words = []
for f in sys.argv[2:]:
    words += json.load(open(f))["words"]
words.sort(key=lambda w: w["start"])
bad = []
for u in plan["units"]:
    if not u.get("expected"):
        continue
    exp = [norm(w) for w in (u["expected"] or "").split() if norm(w)]
    inside = [w for w in words if u["start"] <= (w["start"] + w["end"]) / 2 < u["end"]]
    if not inside:
        bad.append((u["key"], "NO-WORDS", "", ""))
        continue
    f_got, l_got = inside[0]["text"], inside[-1]["text"]
    f_ok = sim(f_got, exp[0]) > 0.5
    l_ok = sim(l_got, exp[-1]) > 0.5
    if not f_ok or not l_ok:
        bad.append((u["key"], ("first" if not f_ok else "") + ("/last" if not l_ok else ""),
                    "got %s..%s" % (f_got, l_got), "exp %s..%s" % (exp[0], exp[-1])))
print("units checked:", len([u for u in plan["units"] if u.get("expected")]), "flagged:", len(bad))
for b in bad:
    print("  ", b)
