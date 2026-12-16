#!/bin/bash
# firstunit.sh N... : flag plans whose first unit starts after 0.05 s
cd /tmp/dk_work
for N in "$@"; do
python3 -c "
import json,sys
p=json.load(open('plan_p$N.json'))
u=p['units'][0]
print('p$N first %s start=%.2f %s' % (u['key'],u['start'],'OK' if u['start']<=0.05 else 'BUG-FIRST-UNIT'))
"
done
