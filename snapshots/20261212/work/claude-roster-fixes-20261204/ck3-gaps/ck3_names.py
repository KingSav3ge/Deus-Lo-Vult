# CK3-inspired local names on existing units (no new EDU records). usage: ck3_names.py <dlva_local_names.nut in> <out> <EDU>
# Sets the local part of "<Local> (<Common>)" for (faction, dictionary); only for factions that own the unit in the EDU.
import re,sys
SET=[  # faction, EDU dictionary, local name   (inv. = invented descriptive form)
 ('lithuania','Baltic_Hunters','Girios Sargai'),                         # forest wardens
 ('zagwe','Dismounted_Arab_Cavalry','Zagwe Sarawit'),('damot','Dismounted_Arab_Cavalry','Damot Sarawit'),
 ('zagwe','Abbysini_Tribesmen','Highland Horn Warriors'),                # inv.
 ('hamdanids','Yemani_Javelinmen','Abudrar of the Jibal'),('hadramawt','Yemani_Javelinmen','Abudrar of Hadramawt'),
 ('nabhani','Yemani_Javelinmen','Abudrar of Oman'),('hejaz','Yemani_Javelinmen','Abudrar of Tihama'),
 ('ayyubids','Muslim_Swordsmen','Mubarizun'),('abbasids','Muslim_Swordsmen','Mubarizun'),
 ('berbers','Desert_Cavalry','Mulaththamun'),('almohads','Desert_Cavalry','Mulaththamun'),
 ('ghana','Arab_Cavalry','Sahel Horsemen of Wagadu'),('gao','Arab_Cavalry','Songhay Sahel Horsemen'),('soso','Arab_Cavalry','Soso Sahel Horsemen'),
]
nut=open(sys.argv[1],encoding='utf-8',newline='').read();edu=open(sys.argv[3],encoding='latin-1').read()
own={}
for m in re.finditer(r'(?ms)^type\s+.+?\r?\n(.*?)(?=^type\s|\Z)',edu):
    d=re.search(r'(?m)^dictionary\s+(\S+)',m.group(1));o=re.search(r'(?m)^ownership\s+(.+?)\r?$',m.group(1))
    if d and o: own[d.group(1)]={x.strip() for x in o.group(1).split(',')}
done=[];skip=[]
for f,dic,loc in SET:
    if f not in own.get(dic,()): skip.append((f,dic,'not owned'));continue
    m=re.search(r'(?m)^    "%s": \{.*$'%re.escape(f),nut)
    if not m: skip.append((f,dic,'no table'));continue
    line=m.group(0);k=re.search(r'"%s": "([^"]*)"'%re.escape(dic),line)
    if k:
        v=k.group(1);com=v[v.rindex('(')+1:-1] if v.endswith(')') and ' (' in v else v
        new=line[:k.start()]+'"%s": "%s (%s)"'%(dic,loc,com)+line[k.end():]
    else:
        com=dic.replace('_',' ');new=line.replace('{ ','{ "%s": "%s (%s)", '%(dic,loc,com),1)
    nut=nut[:m.start()]+new+nut[m.end():];done.append((f,dic,loc))
open(sys.argv[2],'w',encoding='utf-8',newline='').write(nut)
print('set',len(done),'skipped',skip)
