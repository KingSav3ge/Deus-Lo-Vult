"""Old-map coordinates / old name checks. Read-only."""
import re,os,glob,collections,numpy as np
G=r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'; D=G+r'\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'; B=D+r'\world\maps\base'; S=G+r'\script\modules'
rl=lambda p:open(p,'rb').read().decode('latin-1').replace('\r','')
b=open(B+r'\map_regions.tga','rb').read(); w,h=b[12]|b[13]<<8,b[14]|b[15]<<8
a=np.frombuffer(b,np.uint8,offset=18+b[0],count=w*h*3).reshape(h,w,3); K=(a[...,2].astype(int)<<16)|(a[...,1].astype(int)<<8)|a[...,0]; SEA=0x298ce9
reg=rl(B+r'\descr_regions.txt'); R={}; SET={}; cur=None; n=0
for raw in reg.split('\n'):
    l=raw.split(';')[0]
    if not l.strip(): continue
    if not l[0].isspace(): cur=l.strip(); n=0; continue
    s=l.strip()
    if s.startswith('legion'): continue
    n+=1
    if n==1: SET[s]=cur
    if n==4:
        c=[int(x) for x in s.split()]; R[cur]=(c[0]<<16)|(c[1]<<8)|c[2]
inv={v:k for k,v in R.items()}
city={}
for y,x in zip(*np.where(K==0)):
    for dy,dx in((0,1),(1,0),(0,-1),(-1,0),(1,1),(-1,-1),(1,-1),(-1,1)):
        r=inv.get(int(K[min(h-1,max(0,y+dy)),min(w-1,max(0,x+dx))]))
        if r: city.setdefault(r,(int(x),int(y))); break
print('cities',len(city))
def at(x,y):
    if not(0<=x<w and 0<=y<h): return 'OUT'
    k=int(K[y,x]); return 'SEA' if k==SEA else 'CITY' if k==0 else 'PORT' if k==0xffffff else inv.get(k,'?')
t=rl(S+r'\dlva_tech.nut'); rt=t[t.index('local RTILE = {'):]; rt=rt[:rt.index('\n}')]
P=[(m[1],int(m[2]),int(m[3])) for m in re.finditer(r'\["(\w+)"\]\s*=\s*\[(\d+),\s*(\d+)\]',rt)]
far=[(r,x,y,city.get(r)) for r,x,y in P if r in city and max(abs(city[r][0]-x),abs(city[r][1]-y))>2]
print('tech RTILE',len(P),'more than 2 tiles from the live city',len(far),far[:8],'not live',[r for r,_,_ in P if r not in city][:5],'live regions lacking',len(set(city)-{p[0] for p in P}))
for n in('dlva_community_homelands','dlva_breakaways','dlva_faiths','dlva_cultures','dlva_realm','dlva_faith_ways','dlva_purse','dlva_ai_armies'):
    t=re.sub(r'(?m)//.*$','',rl(S+'\\'+n+'.nut')); L=[]
    for i,l in enumerate(t.split('\n'),1):
        for m in re.finditer(r'\b(\d{2,4}),\s*(\d{2,4})\b',l): L.append((i,int(m[1]),int(m[2]),l.strip()[:110]))
    print('==',n,len(L));
    if n!='dlva_ai_armies': [print('   ',i,x,y,at(x,y),'|',l) for i,x,y,l in L[:24]]
cs=rl(D+r'\world\maps\campaign\imperial_campaign\campaign_script.txt')
c=collections.Counter(at(int(x),int(y)) in('SEA','PORT') for x,y in re.findall(r'reveal_radius (\d+), (\d+)',cs)); print('reveal centres on sea',c)
for m in re.finditer(r'(?m)^\s*(spawn_\w+|create_\w+|move_\w+|set_\w*position\w*)\b.*$',cs): print('  verb',m[0].strip()[:100]); break
# strip regions: named content
strip=[x.split('\t')[0] for x in open(r'C:\Users\ian_c\Documents\DLVA\work\claude-faction-placement-20261203\strip_owners.tsv',encoding='utf-8').read().split('\n')[1:] if x]
nm=open(D+r'\text\english\imperial_campaign_regions_and_settlement_names.txt','rb').read().decode('utf-16'); T={m[1]:m[2].strip() for m in re.finditer(r'(?m)^\{([^}]+)\}\s*(.*)$',nm)}
RS={v:k for k,v in SET.items()}
print('strip display names',[(T.get(r),T.get(RS.get(r))) for r in strip[:14]])
own={};cur=None;st=rl(D+r'\world\maps\campaign\imperial_campaign\descr_strat.txt')
for l in st.split('\n'):
    m=re.match(r'faction\s+([^\s,]+)',l)
    if m:cur=m[1]
    m=re.match(r'\s+region\s+(\S+)',l)
    if m: own[m[1]]=cur
ph=[(r,T.get(r,''),T.get(RS[r],''),own[r]) for r in own if re.search(r'\bRegion \d|\b\d\d\b|placeholder|Centre$|Context|Study|province$',T.get(r,'')+'|'+T.get(RS[r],''),re.I)]
print('placeholder-looking display names',len(ph),ph[:14]);
dup=collections.defaultdict(list)
for r in own: dup[T.get(RS[r],'')].append(r)
d={k:v for k,v in dup.items() if len(v)>1}; print('same settlement display name on 2+ live regions',len(d),list(d.items())[:12])
# tag / faction coverage in scripts
allf=set(re.findall(r'(?m)^faction\s+([^\s,]+)',rl(D+r'\descr_sm_factions.txt')))
t=rl(S+r'\dlva_tech.nut'); print('tech lacks',sorted(f for f in allf if not re.search(r'\b'+f+r'\b',t)))
# building icons limited to cultures that can build
sm=rl(D+r'\descr_sm_factions.txt'); cult={}
for bl in re.split(r'(?m)^faction\s+',sm)[1:]: cult[bl.split()[0].rstrip(',')]=re.search(r'(?m)^culture\s+(\S+)',bl)[1]
import sys; sys.path.insert(0,r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools'); import packreader
H=set()
for root in(D,G+r'\data'):
    for dp,_,fn in os.walk(root+r'\ui'):
        for f in fn: H.add(os.path.relpath(os.path.join(dp,f),root).replace(os.sep,'/').lower())
for pp in glob.glob(G+r'\packs\*.pack'):
    for e in packreader.Pack(pp).entries: H.add((e if isinstance(e,str) else e[0]).replace('\\','/').lower().removeprefix('data/'))
E="\n".join(l.split(';')[0] for l in rl(D+r'\export_descr_buildings.txt').split('\n')); miss=collections.defaultdict(set); lv=None
for l in E.split('\n'):
    m=re.match(r'^\s*levels\s+(.+)$',l)
    if m: lv=set(m[1].split())
    m=re.match(r'^\s+(\S+)(?:\s+(?:city|castle))?\s+requires\s+factions\s*\{([^}]*)\}',l)
    if m and lv and m[1] in lv and 'dlva_landmark_never' not in l:
        for f in m[2].split(','):
            f=f.strip()
            for c in ([f] if f in set(cult.values()) else [cult[f]] if f in cult else set(cult.values()) if f=='all' else []):
                if f'ui/{c}/buildings/#{c}_{m[1].lower()}.tga' not in H: miss[m[1]].add(c)
print('levels missing icon for a culture that can build them',len(miss),[(k,sorted(v)) for k,v in list(miss.items())[:12]])
ei=rl(D+r'\descr_event_images.txt'); ev=sorted(set(re.findall(r'historic_event\s+(DLVA_\w+)',cs))); print('event images table mentions', [e for e in ev if e in ei], 'of', len(ev)); print(ei[:400])
