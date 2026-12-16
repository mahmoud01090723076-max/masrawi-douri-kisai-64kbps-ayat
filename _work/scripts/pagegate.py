"""pagegate.py <plan> <manifest> -> BLOCKED_SKIP / BLOCKED_SUM gate."""
import json,sys
plan=json.load(open(sys.argv[1])); man={f["key"]:f for f in json.load(open(sys.argv[2]))["files"]}
units=[u for u in plan["units"] if u.get("key")]
skip=[u["key"] for u in units if u["key"] not in man or not man[u["key"]].get("mp3_dur")]
s=sum(man[u["key"]]["mp3_dur"] for u in units if u["key"] in man)
span=(max(u["end"] for u in units)-min(u["start"] for u in units)) if units else 0
tot=span
diff=(tot-s) if tot else 0
msgs=[]
if skip:
    for u in units:
        if u["key"] in skip:
            msgs.append("BLOCKED_SKIP: surah %s ayah %s has no aligned words" % (u["key"][:3], u["key"][3:]))
if abs(diff)>10: msgs.append("BLOCKED_SUM sum=%.2f span=%.2f diff=%+.2f"%(s,tot,diff))
print((" ".join(msgs)+"  |  ") if msgs else "OK  |  " + "sum=%.2f span=%.2f diff=%+.2f"%(s,tot,diff))
sys.exit(1 if msgs else 0)
