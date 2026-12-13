# CARD-PLAN-DORM.json for the dormant slots (units from picks_dm, donor folder first)
import re,json,sys,os
sys.path.insert(0,'tools/rosters_dm'); from picks_dm import UNITS,DONOR
E=open(sys.argv[1],encoding='latin-1').read(); D={}
for b in re.split(r'(?m)^type\s+',E)[1:]:
    n=b.split('\n')[0].strip(); m=re.search(r'(?m)^dictionary\s+(\S+)',b)
    if m: D[n]=m.group(1)
plan=[dict(faction=f,unit=u,dict=D[u],search=[d,'castile','spain','portugal','england','france']) for f,d in DONOR.items() for u in UNITS]
json.dump(plan,open('CARD-PLAN-DORM.json','w'),indent=1); print(len(plan),'card entries')
