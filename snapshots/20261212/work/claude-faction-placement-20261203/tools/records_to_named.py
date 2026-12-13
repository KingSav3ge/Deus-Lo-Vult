"""Launch fix 12-05: the engine requires live males over 16 to be named characters, not character_records
("X is a live male of age > 16 and so must be created as a named character"). Converts each such record into a
named character on its faction leader's tile with the leader's bodyguard unit; fix_stacks then steps it out to a free
tile. Also renames duplicate full names inside a faction (engine: "duplicated character name in this faction").
usage: records_to_named.py STRAT_IN STRAT_OUT"""
import re,sys
src,dst=sys.argv[1:3]; t=open(src,'rb').read().decode('latin-1'); nl='\r\n' if '\r\n' in t else '\n'; L=t.split(nl)
end=next(i for i,l in enumerate(L) if 'start of regions section' in l)
RX=re.compile(r'^character_record\s+([^,]+),\s*male,\s*age\s*(\d+),\s*alive\b')
done=[];i=0
while i<end:
    m=RX.match(L[i])
    if m and int(m.group(2))>16:
        name,age=m.group(1).strip(),m.group(2)
        a=max(k for k in range(i) if L[k].startswith('faction ')); fac=L[a].split()[1].rstrip(',')
        ld=next(k for k in range(a,i) if re.match(r'^character\s.*\bleader\b',L[k]))
        xy=re.search(r'x\s+\d+,\s*y\s+\d+',L[ld]).group(0)
        bg=next(L[k] for k in range(ld+1,ld+4) if L[k].startswith('unit'))
        first_rec=next(k for k in range(a,i+1) if L[k].startswith('character_record'))
        del L[i]
        L[first_rec:first_rec]=['character\t%s, named character, male, age %s, %s'%(name,age,xy),'army',bg,'']
        end+=3; done.append((fac,name,age)); i+=4; continue
    i+=1
# duplicate full names among 'character' lines of one faction (keep the named one, rename the captain)
DUP={('chernihiv','Igor Svyatoslavich'):'Oleg'}
cur=None
for i,l in enumerate(L[:end]):
    if l.startswith('faction '): cur=l.split()[1].rstrip(',')
    m=re.match(r'^character\s+([^,]+),\s*general,',l)
    if m and (cur,m.group(1).strip()) in DUP:
        L[i]=l.replace(m.group(1),DUP[(cur,m.group(1).strip())],1); done.append((cur,'captain renamed',m.group(1).strip()))
open(dst,'wb').write(nl.join(L).encode('latin-1')); print(len(done),done)
