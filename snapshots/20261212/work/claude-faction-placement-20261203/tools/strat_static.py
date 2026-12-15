"""Static check of factions the engine has not parsed yet. usage: strat_static.py DATA STRAT"""
import re,sys,os
import numpy as np
from collections import Counter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
D,S=sys.argv[1:3]
L=open(S,encoding='latin-1').read().replace('\r','').split('\n')
K=np.asarray(Image.open(D+'/world/maps/base/map_regions.tga').convert('RGB')).astype(int)[::-1]; K=(K[...,0]<<16)|(K[...,1]<<8)|K[...,2]; H,W=K.shape
sm=set(re.findall(r'(?m)^faction\s+([^\s,]+)',open(D+'/descr_sm_factions.txt',encoding='latin-1').read()))
edu=set(x.strip() for x in re.findall(r'(?m)^type\s+(.+?)\s*(?:;.*)?$',open(D+'/export_descr_unit.txt',encoding='latin-1').read()))
traits=set(re.findall(r'(?m)^Trait\s+(\S+)',open(D+'/export_descr_character_traits.txt',encoding='latin-1').read()))
anc=set(re.findall(r'(?m)^Ancillary\s+(\S+)',open(D+'/export_descr_ancillaries.txt',encoding='latin-1').read()))
dn=open(D+'/descr_names.txt',encoding='latin-1').read().replace('\r',''); pool={}
for b in re.split(r'(?m)^faction:\s*',dn)[1:]:
    pool[b.split('\n')[0].strip()]={x.strip() for x in b.split('\n')[1:]}
f=None; regs=Counter(); tiles={}; lead=Counter(); err=[]; started=set()
for i,l in enumerate(L,1):
    l=l.split(';')[0].rstrip()
    if l.startswith('faction_relationships') or L[i-1].startswith('; >>>> start of dip'): break
    m=re.match(r'faction\s+([^\s,]+),',l)
    if m:
        f=m.group(1); 
        if f not in sm: err.append((i,f,'not in sm_factions'))
        continue
    m=re.match(r'\s+region\s+(\S+)',l)
    if m: regs[m.group(1)]+=1; started.add(f)
    m=re.match(r'character\t(?:sub_faction\s+(\w+),\s*)?([^,]+),\s*([^,]+),(.*)x\s+(\d+),\s*y\s+(\d+)',l)
    if m:
        x,y=int(m[5]),int(m[6]); fp=pool.get(m[1] or f,set())
        for part in m[2].split():
            if part not in fp: err.append((i,f,'name not in pool: '+m[2])); break
        if not(0<=x<W and 0<=y<H): err.append((i,f,'off map'))
        elif K[y,x]==0x298ce9 and m[3] not in('admiral',): err.append((i,f,'in sea %s %d,%d'%(m[3],x,y)))
        if m[3] in('general','named character'):
            if (x,y) in tiles: err.append((i,f,'stacked with line %d'%tiles[x,y]))
            tiles[x,y]=i
        if re.search(r'\bleader\b',m[4]): lead[f]+=1
    elif l.startswith('character\t'): err.append((i,f,'unparsed character '+l))
    m=re.match(r'unit\s+(.+?)\s+exp',l)
    if m and m[1] not in edu: err.append((i,f,'unknown unit '+m[1]))
    if l.startswith('traits '):
        for t in l[7:].split(','):
            if t.strip() and t.split()[0] not in traits: err.append((i,f,'unknown trait '+t))
    if l.startswith('ancillaries '):
        for t in l[12:].split(','):
            if t.strip() not in anc: err.append((i,f,'unknown ancillary '+t))
print('regions',len(regs),'dups',[r for r,n in regs.items() if n>1]); print('land but no leader',[x for x in started if lead[x]!=1 and x!='slave'])
print(len(err),'issues'); [print(e) for e in err[:40]]
