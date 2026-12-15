import re,sys
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from modeldb import find_model,tex_sections
edu=open(sys.argv[1],encoding='latin-1').read(); mdb=open(sys.argv[2],encoding='latin-1').read()
smf=open(sys.argv[3],encoding='latin-1').read()
cult={}
for m in re.finditer(r'faction\s+(\S+)\s*\n(?:.*\n){0,6}?\s*culture\s+(\S+)',smf): cult[m.group(1)]=m.group(2)
cultures=set(cult.values())
gaps=[]
for blk in re.split(r'\n(?=type\s)',edu):
    m=re.match(r'type\s+(.+)',blk)
    if not m: continue
    u=m.group(1).strip()
    so=re.search(r'\nsoldier\s+([^,\s]+)',blk); ow=re.search(r'\nownership\s+(.+)',blk)
    if not so or not ow: continue
    owners=[x.strip() for x in ow.group(1).split(',') if x.strip()]
    mods=[so.group(1)]+re.findall(r'\nofficer\s+(\S+)',blk)
    for md in mods:
        p=find_model(mdb,md)
        if p is None: gaps.append((u,md,'*','model-missing'));continue
        facs=set(e[0].lower() for e in tex_sections(mdb,p)[0][3])
        for o in owners:
            fs=[o] if o not in cultures else [f for f,c in cult.items() if c==o]
            for f in fs:
                if f.lower() not in facs and 'merc' not in facs: gaps.append((u,md,f,'no-texture'))
for g in gaps: print('\t'.join(g))
print(len(gaps),file=sys.stderr)
