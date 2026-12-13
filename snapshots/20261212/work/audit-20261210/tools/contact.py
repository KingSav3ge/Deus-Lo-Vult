import re, collections
N=r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules\dlva_tech.nut"
S=r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\world\maps\campaign\imperial_campaign\descr_strat.txt"
n=open(N,encoding='utf-8',errors='replace').read()
rt=n[n.index('local RTILE = {'):]; rt=rt[:rt.index('\n}')]
R={m[1]:(int(m[2]),int(m[3])) for m in re.finditer(r'\["(\w+)"\]\s*=\s*\[(\d+),\s*(\d+)\]',rt)}
am=n[n.index('local AMERICAS = {'):]; am=am[:am.index('}')]
A=set(re.findall(r'\["(\w+)"\]',am))
t=open(S,encoding='latin-1').read(); cur=None; ch=[]
for l in t.splitlines():
    m=re.match(r'^faction\s+(\w+)',l)
    if m: cur=m[1]
    m=re.search(r'^character\s.*x\s+(\d+),\s*y\s+(\d+)',l)
    if m: ch.append((cur,int(m[1]),int(m[2])))
ind=set(re.findall(r'"(\w+_communities|\w+_chiefdoms)"',n))
hits=collections.Counter(); regs=set()
for f,x,y in ch:
    if x>=1956 or f=='slave' or f in ind: continue
    for r,(rx,ry) in R.items():
        if r in A and (rx-x)**2+(ry-y)**2<=3600: hits[f]+=1; regs.add(r)
print('RTILE',len(R),'americas',len(A)); print('Old World stacks within 60 of a stale American RTILE:',sum(hits.values()),hits.most_common(15)); print('regions',sorted(regs)[:15], len(regs))
own={}; cur=None
for l in t.splitlines():
    m=re.match(r'^faction\s+(\w+)',l)
    if m: cur=m[1]
    m=re.match(r'^\s+region\s+(\S+)',l)
    if m and cur: own[m[1]]=cur
native=set(own[r] for r in A if r in own)-{'slave','qara_khitai','ghurids'}
hits=collections.Counter(); regs=collections.Counter()
for f,x,y in ch:
    if x>=1956 or f=='slave' or f in native: continue
    for r,(rx,ry) in R.items():
        if r in A and own.get(r) in native and (rx-x)**2+(ry-y)**2<=3600: hits[f]+=1; regs[r]+=1
print('NON-NATIVE stacks triggering contact:',sum(hits.values()),hits.most_common(20)); print('american regions hit',len(regs),[ (r,own[r]) for r,_ in regs.most_common(12)])
