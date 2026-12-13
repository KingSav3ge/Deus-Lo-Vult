# Batch 4 (2026-12-04): EU5 carve-outs + Andes + Castile y Leon. Donor roster + adds/drops. Ownership read live from EDU.
import re,os
EDU=os.environ['EDU']
_t=open(EDU,encoding='latin-1').read(); OWN={}
for b in re.split(r'(?m)^type\s+',_t)[1:]:
    n=b.split('\n')[0].strip(); o=re.search(r'(?m)^ownership\s+(.*)',b)
    if o: OWN[n]=[x.strip() for x in o.group(1).split(',')]
def roster(f): return [u for u,o in OWN.items() if f in o and not u.startswith('DLVA ')]
CULT={'champagne':'northern_european','savoy':'southern_european','wanka':'mesoamerican','cajamarca':'mesoamerican','castile':'southern_european','burgundy':'northern_european','montferrat':'southern_european','brandenburg':'northern_european','chimor':'mesoamerican'}
SPEC={
 # Champagne: French roster without the royal household/later Scots and French royal specials
 'champagne':(['france'],'france',[],['Scots Guard','holk']),
 # Savoy: feudal Italian (Sicilian) roster without Norman/Saracen/fleet specials; inland Alpine county
 'savoy':(['sicily','holy_roman_empire'],'sicily',['Crossbowmen','Spear Militia'],['Sicilian Muslim Archers','Norman Knights','Dismounted Norman Knights','Pisan and Geonese sailors','carrack','galley','lanternas']),
 'wanka':(['cundiboyacense_communities'],'cundiboyacense_communities',[],[]),
 'cajamarca':(['cundiboyacense_communities'],'cundiboyacense_communities',[],[]),
}
SPEC['burgundy']=SPEC['champagne']; SPEC['montferrat']=SPEC['savoy']; SPEC['chimor']=SPEC['wanka']
SPEC['brandenburg']=(['holy_roman_empire'],'holy_roman_empire',[],[])
PICKS={}
for f,(d,b,add,drop) in SPEC.items():
    r=roster(b);u=r+[x for x in add if x not in r];u=[x for x in u if x not in drop]
    for x in u: assert x in OWN,(f,x)
    PICKS[f]=(d,u)
# Castile y Leon: castile takes Leon's DLVA specials
PICKS['castile']=(['leon'],['DLVA leon Knights of Santiago','DLVA leon Town Militia'])
if __name__=='__main__':
    for f,(d,u) in PICKS.items(): print(f,len(u),u)
