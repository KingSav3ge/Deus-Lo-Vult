# Batch 3 (2026-12-04): 10 Minor3 factions. Donor roster + adds/drops, like batches 1-2.
import json,os
OWN=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'own.json')))['OWN']
def roster(f): return [t for t,(o,a,d) in OWN.items() if f in o and not t.startswith('DLVA ')]
CULT={'duklja':'greek','estonians':'eastern_european','semigallians':'eastern_european','prussians':'eastern_european','perm':'eastern_european',
      'mordvins':'eastern_european','damot':'middle_eastern','shewa':'middle_eastern','manden':'middle_eastern','djenne':'middle_eastern'}
# Duklja: Serbian roster without the crusader orders (a coastal Catholic principality, not a crusader state)
ORDERS=['Knights Templar','Knights Hospitaller','Dismounted Knights Templar','Dismounted Knights Hospitaller','Templar Sergeant']
# Baltic and Finnic pagans: Lithuanian roster without the Grand Duchy's late/court units and gunpowder
LITH_DROP=['gun holk','holk','Polish Retainers','Hussars','Arquebusiers','Hand Gunners','EE Ribault','EE Cannon','EE Serpentine','CE Wagon Fort',
 'Ducal Axe','Lithuanian Noble Sons','Noble Sons Cavalry','Ducal Cavalry','Ducal Sword Infantry','Noble Inf','Lithuanian Gunmans',
 'Lithuania Regular swordsmans','Lithuanian Regular Crossbowmans','Lithuanian Regular Spearmans','Lithuanian Regular Cavalry','Merchant Cavalry Militia']
BALT=(['lithuania'],'lithuania',[],LITH_DROP)
FINN=(['lithuania'],'lithuania',[],LITH_DROP+['cog','Letts Crossbowmen'])   # inland Perm/Mordvins: no ship
# Ethiopian highlands: Zagwe set without desert/camel units
ETH_DROP=['baghlah','Desert Cavalry','Bedouin Camel Riders','Desert Archers']
SAH=(['berbers','almohads','makuria','ghana'],'ghana',['Sudanese Tribesmen Mercs'],[])
SPEC={'duklja':(['serbia'],'serbia',[],ORDERS),
 'estonians':BALT,'semigallians':BALT,'prussians':BALT,'perm':FINN,'mordvins':FINN,
 'damot':(['zagwe','makuria'],'zagwe',['Sudanese Javelinmen'],ETH_DROP),
 'shewa':(['zagwe','hejaz'],'zagwe',['Muslim Swordsmen'],ETH_DROP),
 'manden':SAH,'djenne':(['ghana','berbers','almohads'],'ghana',['Sudanese Tribesmen Mercs'],[])}
assert set(SPEC)==set(CULT)
PICKS={}
for f,(d,b,add,drop) in SPEC.items():
    r=roster(b);u=r+[x for x in add if x not in r];u=[x for x in u if x not in drop]
    for x in u: assert x in OWN,(f,x)
    PICKS[f]=(d,u)
if __name__=='__main__':
    for f,(d,u) in PICKS.items(): print(f,len(u),u)
