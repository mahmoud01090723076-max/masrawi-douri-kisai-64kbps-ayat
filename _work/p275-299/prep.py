"""prep.py N : build_plan -> first-unit rule -> snap6 -> print plan summary."""
import json,subprocess,sys,os
N=int(sys.argv[1])
print(subprocess.run(["python3","build_plan.py",str(N)],capture_output=True,text=True,cwd="/tmp/dk_work").stdout)
pl=json.load(open('/tmp/dk_work/plan_p%d.json'%N))
u0=pl['units'][0]
if u0['start']<=0.45:
    print("first unit %s start %.2f -> 0.00"%(u0['key'],u0['start']))
    u0['start']=0.0
else:
    print("first unit %s starts %.2f (previous-page ayah extends in?) - left as is"%(u0['key'],u0['start']))
json.dump(pl,open('/tmp/dk_work/plan_p%d.json'%N,'w'),ensure_ascii=False,indent=1)
r=subprocess.run(["python3","snap6.py","plan_p%d.json"%N,str(N)],capture_output=True,text=True,cwd="/tmp/dk_work")
print(r.stdout.strip())
pl=json.load(open('/tmp/dk_work/plan_p%d.json'%N))
print("units=%d dur=%.2f"%(len(pl['units']),pl['units'][-1]['end']-pl['units'][0]['start']))
for u in pl['units']:
    print("  %-7s %7.2f-%7.2f %2dw"%(u['key'],u['start'],u['end'],len(u['expected'].split())))
