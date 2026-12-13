"""Read-only wide reference check of the live DLVA install (12-13). Prints sections."""
import re, os, sys, glob, collections
import xml.etree.ElementTree as ET
G=r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
D=G+r"\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"; B=D+r"\world\maps\base"; I=D+r"\world\maps\campaign\imperial_campaign"; T=D+r"\text\english"
def rd(p):
    b=open(p,'rb').read()
    if b[:2] in (b'\xff\xfe',b'\xfe\xff'): return b.decode('utf-16')
    try: return b.decode('utf-8-sig')
    except: return b.decode('latin-1')
nc=lambda t:"\n".join(l.split(';')[0].rstrip() for l in t.replace('\r','').split('\n'))
def show(t,xs,n=14):
    xs=list(xs); print(f"[{len(xs)}] {t}");
    if xs: print("     ",' | '.join(map(str,xs[:n])))
# -- text files: encoding + keys + duplicates
keys={}
print('== TEXT')
for p in sorted(glob.glob(T+r'\*.txt')):
    b=open(p,'rb').read(); n=os.path.basename(p)
    enc='utf16' if b[:2]==b'\xff\xfe' else ('utf16be' if b[:2]==b'\xfe\xff' else 'other')
    t=rd(p); k=re.findall(r'(?m)^\s*\{([^}\n]+)\}',t); keys[n.lower()]=set(x.lower() for x in k)
    d=[x for x,c in collections.Counter(x.lower() for x in k).items() if c>1]
    bad=[l[:50] for l in t.replace('\r','').split('\n') if re.match(r'^\s*\{[^}]*$',l)]
    if enc!='utf16' or bad or (d and len(d)>0): print('  ',n,enc,'keys',len(k),'dups',len(d),d[:4],'broken',bad[:3])
    moj=len(re.findall('\u00c3[\u0080-\u00bf]|\ufffd|\u00e2\u20ac',t))
    if moj: print('   mojibake',n,moj)
K=lambda n:keys.get(n.lower(),set())
bins=glob.glob(T+r'\*.strings.bin'); show('strings.bin files (stale cache risk)',[os.path.basename(x) for x in bins])
# -- core lists
sm=nc(rd(D+r'\descr_sm_factions.txt')); fac=re.findall(r'(?m)^faction\s+([^\s,]+)',sm); F=set(fac)
CU=set(re.findall(r'(?m)^culture\s+(\S+)',nc(rd(D+r'\descr_cultures.txt'))))
print('== CORE factions',len(F),'cultures',sorted(CU))
RL=set(re.findall(r'(?m)^\s*(\w+)',nc(rd(D+r'\descr_religions.txt'))))
smc=set(re.findall(r'(?m)^culture\s+(\S+)',sm)); smr=set(re.findall(r'(?m)^religion\s+(\S+)',sm)); show('sm_factions unknown culture',smc-CU); show('sm_factions unknown religion',smr-RL)
reg=nc(rd(B+r'\descr_regions.txt')); R={}; cur=None; blk=None
for l in reg.split('\n'):
    if not l.strip(): continue
    if not l[0].isspace(): cur=l.strip(); R[cur]=[]
    elif cur: R[cur].append(l.strip())
S={}; HR=set(); CRE={}; REB={}
for r,v in R.items():
    vv=[x for x in v if not x.startswith('legion')]
    if len(vv)<5: continue
    S[vv[0]]=r; CRE[r]=vv[1]; REB[r]=vv[2]
    for x in vv[4:5]: HR|={y.strip() for y in x.split(',')}
strat=nc(rd(I+r'\descr_strat.txt')); owner={}; cur=None; CH=collections.defaultdict(set); live=set(); chars=[]
for l in strat.split('\n'):
    m=re.match(r'^faction\s+([^\s,]+)',l)
    if m: cur=m[1]
    m=re.match(r'^\s+region\s+(\S+)',l)
    if m and cur: owner[m[1]]=cur
    m=re.match(r'^character\s+(?:sub_faction\s+\w+,\s*)?([^,]+),\s*([^,]+),',l)
    if m: CH[cur].add(m[1].strip()); chars.append((cur,l))
rebtypes=set(re.findall(r'(?m)^rebel_type\s+(\S+)',nc(rd(D+r'\descr_rebel_factions.txt'))))
print('== REGIONS',len(R),'settlements',len(S),'owned',len(owner))
show('region rebel type undefined',sorted({REB[r] for r in REB if REB[r] not in rebtypes}))
show('region creator faction undefined',sorted({CRE[r] for r in CRE if CRE[r] not in F}))
show('strat region not in descr_regions',[r for r in owner if r not in R])
lk=set(x.strip() for x in re.split(r'\s+',rd(I+r'\descr_regions_and_settlement_name_lookup.txt')) if x.strip())
NM=K('imperial_campaign_regions_and_settlement_names.txt')
own=set(owner); ownS={s for s,r in S.items() if r in own}
show('owned regions missing from name lookup',[r for r in own|ownS if r not in lk]); show('lookup entries not in regions/settlements',[x for x in lk if x not in R and x not in S])
show('owned region/settlement without display text',[r for r in sorted(own|ownS) if r.lower() not in NM])
show('name text keys for nothing',[x for x in NM if x not in {y.lower() for y in list(R)+list(S)}])
# -- win conditions
win=nc(rd(I+r'\descr_win_conditions.txt')); cur=None; W={}; badr=[]; badf=[]
for l in win.split('\n'):
    s=l.split()
    if not s: continue
    if len(s)==1 and s[0] not in('short_campaign','hold_regions'): cur=s[0]; W[cur]=set(); badf+= [cur] if cur not in F else []
    else:
        if s[0]=='short_campaign': s=s[1:]
        if s and s[0]=='hold_regions':
            for r in s[1:]:
                W[cur].add(r)
                if r not in owner: badr.append((cur,r))
        elif s and s[0]=='outlive':
            for f in s[1:]:
                if f not in F: badf.append((cur,'outlive',f))
print('== WIN factions',len(W)); show('win region not on live map',badr); show('win unknown faction',badf); show('factions without win block',[f for f in fac if f not in W and f!='slave'],40)
strip=[x.split('\t')[0] for x in open(r'C:\Users\ian_c\Documents\DLVA\work\claude-faction-placement-20261203\strip_owners.tsv',encoding='utf-8').read().split('\n')[1:] if x]
sw=collections.defaultdict(list)
for f,rs in W.items():
    for r in rs:
        if r in strip: sw[f].append(r)
show('win conditions that still ask for parked strip regions',[f'{f}:{len(v)}' for f,v in sorted(sw.items())],60); print('     regions',sum(map(len,sw.values())))
# -- other maps files
print('== MERCS/EVENTS')
mer=nc(rd(I+r'\descr_mercenaries.txt')); mr=set();
for m in re.finditer(r'(?m)^\s*regions\s+(.+)$',mer): mr|=set(m[1].split())
edu=nc(rd(D+r'\export_descr_unit.txt')); U=set(x.strip() for x in re.findall(r'(?m)^type\s+(.+?)\s*$',edu)); Ul={u.lower() for u in U}
show('merc regions not in descr_regions',sorted(mr-set(R))); show('merc regions off live map',sorted(x for x in mr if x in R and x not in owner)); show('live regions in no merc pool',sorted(own-mr))
mu=re.findall(r'(?m)^\s*unit\s+(.+?),?\s+exp\s',mer); show('merc units unknown',sorted({u for u in mu if u.strip().lower() not in Ul}))
show('strip regions in merc pools',[r for r in strip if r in mr],5)
pools={}; cur=None
for l in mer.split('\n'):
    m=re.match(r'^pool\s+(\S+)',l.strip())
    if m: cur=m[1]
    m=re.match(r'^\s*regions\s+(.+)$',l)
    if m:
        for r in m[1].split(): pools.setdefault(r,[]).append(cur)
show('regions in 2+ merc pools',[r for r,p in pools.items() if len(p)>1]); print('     strip pools',collections.Counter(p for r in strip for p in pools.get(r,['-'])).most_common(12))
for n in ('descr_sounds_music_types.txt',):
    t=nc(rd(B+'\\'+n)); rs=set()
    for m in re.finditer(r'(?m)^\s*regions\s+(.+)$',t): rs|=set(m[1].split())
    show(n+' unknown regions',sorted(rs-set(R))); show(n+' live regions without music type',sorted(own-rs))
dis=nc(rd(B+r'\descr_disasters.txt')); ev=nc(rd(I+r'\descr_events.txt'))
for n,t in(('disasters',dis),('events',ev)):
    pos=re.findall(r'(?m)^\s*position\s+(\d+)\s*,\s*(\d+)',t); print('  ',n,'positions',len(pos),pos[:6],'out of map',[p for p in pos if int(p[0])>=3400 or int(p[1])>=1750][:5])
# -- EDB
print('== EDB'); edb=nc(rd(D+r'\export_descr_buildings.txt'))
hrdecl=re.search(r'(?m)^hidden_resources\s+(.+)$',edb)[1].split(); H=set(hrdecl); print('  hidden resources',len(H))
show('EDB hidden_resource undeclared',sorted(set(re.findall(r'hidden_resource\s+(\w+)',edb))-H)); rs=nc(rd(D+r'\descr_sm_resources.txt')); RT=set(re.findall(r'(?m)^type\s+(\w+)',rs))
show('region hidden resources undeclared',sorted(x for x in HR if x and x not in H and x not in RT)); show('EDB hidden resource never in any region',sorted(set(re.findall(r'hidden_resource\s+(\w+)',edb))-HR))
show('EDB resource unknown',sorted(set(re.findall(r'(?<!hidden_)\bresource\s+(\w+)',edb))-RT))
fr=set();
for m in re.finditer(r'factions\s*\{([^}]*)\}',edb): fr|={x.strip() for x in m[1].split(',') if x.strip()}
show('EDB faction/culture unknown',sorted(fr-F-CU-{'all'}))
trees=set(re.findall(r'(?m)^building\s+(\w+)',edb)); lv=collections.defaultdict(list); cur=None
for l in edb.split('\n'):
    m=re.match(r'^building\s+(\w+)',l)
    if m: cur=m[1]
    m=re.match(r'^\s*levels\s+(.+)$',l)
    if m: lv[cur]=m[1].split()
L={x for v in lv.values() for x in v}
show('EDB building_present_min_level unknown',sorted({a+' '+b for a,b in re.findall(r'building_present_min_level\s+(\w+)\s+(\w+)',edb) if a not in trees or b not in lv.get(a,[])}))
show('EDB building_present unknown',sorted(set(re.findall(r'building_present\s+(\w+)',edb))-trees));
evc=set(re.findall(r'event_counter\s+(\w+)',edb)); cs=rd(I+r'\campaign_script.txt').replace('\r',''); cs=nc(cs)
nuts={os.path.basename(p):rd(p) for p in glob.glob(G+r'\script\modules\*.nut')}; allnut='\n'.join(nuts.values())
edct=nc(rd(D+r'\export_descr_character_traits.txt')); edan=nc(rd(D+r'\export_descr_ancillaries.txt'))
setc=set(re.findall(r'(?:set_event_counter|inc_event_counter|historic_event|declare_counter)\s+(\w+)',cs))|set(re.findall(r'(?m)^\s*event\s+\w+\s+(\w+)',ev))
show('EDB event_counter never set in script or .nut',sorted(x for x in evc if x not in setc and x not in allnut),40)
BT=K('export_buildings.txt'); miss=[]
for x in sorted(L):
    if x.lower() not in BT and not any(k.startswith(x.lower()+'_') for k in BT): miss.append(x)
show('EDB levels without building text',miss); show('EDB trees without name text',[t for t in sorted(trees) if t.lower()+'_name' not in BT])
used=set(re.findall(r'recruit_pool\s+"([^"]+)"',edb)); show('EDU units nowhere recruitable (EDB/merc/strat/script)',sorted(u for u in U if u not in used and u not in mu and u not in strat and u not in cs and u not in allnut),30)
# -- EDU
print('== EDU'); EUT=K('export_units.txt'); ud=set(re.findall(r'(?m)^dictionary\s+(\S+)',edu))
show('EDU no name/descr/short',[d+s for d in ud for s in('','_descr','_descr_short') if (d+s).lower() not in EUT])
ow=set()
for m in re.finditer(r'(?m)^ownership\s+(.+)$',edu): ow|={x.strip() for x in m[1].split(',')}
for m in re.finditer(r'(?m)^era\s+\d\s+(.+)$',edu): ow|={x.strip() for x in m[1].split(',')}
show('EDU unknown owner',sorted(ow-F-CU-{'all',''}))
# -- traits / ancs
print('== EDCT/EDAN'); V=K('export_vnvs.txt'); A=K('export_ancillaries.txt')
show('trait level/desc text missing',sorted({x for x in re.findall(r'(?m)^\s*(?:Level|Description|EffectsDescription|GainMessage|LoseMessage|Epithet)\s+(\S+)',edct) if x.lower() not in V}),20)
show('ancillary desc text missing',sorted({x for x in re.findall(r'(?m)^\s*(?:Description|EffectsDescription)\s+(\S+)',edan) if x.lower() not in A}),20)
TR=set(re.findall(r'(?m)^Trait\s+(\S+)',edct)); AN=set(re.findall(r'(?m)^Ancillary\s+(\S+)',edan))
for n,t in(('EDCT',edct),('EDAN',edan),('campaign_script',cs),('EDB',edb),('guilds',nc(rd(D+r'\export_descr_guilds.txt')))):
    show(n+' Trait cond unknown',sorted(set(re.findall(r'\b(?:Trait|FactionLeaderTrait|FatherTrait)\s+(\w+)\s*[<>=]',t))-TR)); show(n+' HasAncType/AcquireAncillary unknown',sorted(set(re.findall(r'\b(?:HasAncType|AcquireAncillary)\s+(\S+)',t))-AN))
    ff=set(re.findall(r'\b(?:FactionType|TargetFactionType|I_LocalFaction|OwnerFactionType|LocalFaction|DiplomaticStanceFromFaction)\s+(\w+)',t)); show(n+' faction cond unknown',sorted(ff-F))
    show(n+' culture cond unknown',sorted(set(re.findall(r'\b(?:CultureType|FactionCultureType|TargetFactionCultureType|GeneralHostileCulture)\s+(\w+)',t))-CU-F)); show(n+' religion cond unknown',sorted(set(re.findall(r'\b(?:CharacterReligion|FactionReligion|TargetFactionReligion|SettlementReligion)\s+(\w+)',t))-RL))
    show(n+' building cond unknown',sorted(x for x in set(re.findall(r'\b(?:SettlementBuildingExists|SettlementBuildingFinished|GovernorInResidence|SettlementBuildingQueued)\s*[<>=]+\s*(\w+)',t)) if x not in L))
    sn=set(re.findall(r'\b(?:SettlementName|I_SettlementOwner|I_NumberUnitsInSettlement|I_SettlementUnderSiege|I_SettlementLevel)\s+([^\s=<>,]+)',t)); show(n+' settlement cond unknown',sorted(sn-set(S))); show(n+' settlement cond off live map',sorted(x for x in sn if x in S and S[x] not in own))
show('EDCT excluded/anti unknown',sorted({y.strip() for m in re.finditer(r'(?m)^\s*AntiTraits\s+(.+)$',edct) for y in m[1].split(',')}-TR))
# -- campaign script
print('== CAMPAIGN SCRIPT'); HE=K('historic_events.txt')
he=set(re.findall(r'historic_event\s+(\w+)',cs))|set(re.findall(r'(?m)^\s*event\s+\w+\s+(\w+)',ev))
show('event title/body text missing',sorted(x for x in he if (x+'_title').lower() not in HE or (x+'_body').lower() not in HE),20)
show('create_building etc bad',sorted({a+' '+b for a,b in re.findall(r'console_command\s+create_building\s+(\S+)\s+(\S+)',cs) if a not in S or b not in L}),10)
for cmd in('add_population','create_unit','add_settlement_turmoil','set_building_health','capture_settlement','destroy_buildings','retrofit_settlement'):
    v=set(re.findall(cmd+r'\s+"?([^\s",]+)',cs)); b=[x for x in v if x not in S and x not in F and x not in('this',)];
    if v: show(cmd+' first arg unknown',sorted(b)); show(cmd+' off live map',sorted(x for x in v if x in S and S[x] not in own))
show('reveal/region-like refs unknown',sorted({x for x in re.findall(r'\b(\w+_[Pp]rovince|\w+_Region)\b',cs) if x not in R}))
show('region refs off live map',sorted({x for x in re.findall(r'\b(\w+_[Pp]rovince|\w+_Region)\b',cs) if x in R and x not in own}))
xy=[(int(a),int(b)) for a,b in re.findall(r'\bx\s+(\d+)\s*,?\s*y\s+(\d+)',cs)]+[(int(a),int(b)) for a,b in re.findall(r'(?:move_strat_camera|snap_strat_camera|reveal_tile|reposition_character\s+\S+)\s+(\d+)\s*,?\s*(\d+)',cs)]
print('  script coordinates',len(xy),'max',max([a for a,b in xy] or [0]),max([b for a,b in xy] or [0]),'verbs',collections.Counter(re.findall(r'(?m)^\s*(\w+)[^\n]*\bx\s+\d+',cs)).most_common(8))
show('spawned units unknown',sorted({u.strip() for u in re.findall(r'(?m)^\s*unit\s+(.+?),?\s+(?:soldiers\s+\d+\s+)?exp',cs) if u.strip().lower() not in Ul}))
show('spawn faction unknown',sorted(set(re.findall(r'(?m)^\s*faction\s+(\w+)',cs))-F))
cn=lambda p:[len(re.findall(r'(?m)^\s*'+x+r'\b',cs)) for x in p]
print('  monitor_event/end',cn(['monitor_event','monitor_conditions','end_monitor']),'if/end_if',cn(['if','end_if']),'spawn',cn(['spawn_army','end']),'while',cn(['while','end_while']),'for',cn(['for_each','end_for']))
kc=re.findall(r'kill_character\s+"?([^"\n]+)"?',cs); allc={c for v in CH.values() for c in v}; show('kill_character names not in strat',sorted({k.strip() for k in kc if k.strip() not in allc}))
show('.nut quoted region off live map',sorted({(n,x) for n,t in nuts.items() for x in re.findall(r'"(\w+_[Pp]rovince|\w+_Region)"',t) if x not in own}),30)
srn=[(n,sum(1 for r in strip if '"'+r+'"' in t)) for n,t in nuts.items()]; show('.nut files naming strip regions',[x for x in srn if x[1]],40)
# -- xml
print('== XML')
for p in glob.glob(D+r'\*.xml')+glob.glob(D+r'\ui\**\*.xml',recursive=True)+glob.glob(D+r'\world\**\*.xml',recursive=True):
    try: ET.parse(p)
    except Exception as e: print('  ',os.path.relpath(p,D),e)
# -- faction x files
print('== FACTION LISTS');
for n,rx in(('descr_names.txt',r'(?m)^faction:\s*(\S+)'),('descr_character.txt',r'(?m)^faction\s+(\S+)'),('descr_sounds_accents.txt',r'(?m)^factions?\s+(.+)$'),('descr_model_strat.txt',r'(?m)^texture\s+(\w+)\s*,'),('descr_faction_standing.txt',r'FactionType\s+(\w+)'),('descr_standards.txt',r'(?m)^faction\s+(\S+)'),('descr_banners_new.xml',r'<Faction name="(\w+)"')):
    t=nc(rd(D+'\\'+n)) if n.endswith('txt') else rd(D+'\\'+n); v=set(x.strip() for m in re.findall(rx,t) for x in m.split(','))
    show(n+' unknown factions',sorted(v-F-CU-{'all','merc',''}),20); show(n+' lacks',[f for f in fac if f not in v],6)
g=[f for f in fac if not os.path.isdir(D+r'\ui\units'+'\\'+f)]; show('no ui/units folder',g); g=[f for f in fac if not os.path.isdir(D+r'\ui\unit_info'+'\\'+f)]; show('no ui/unit_info folder',g)
g=[f for f in fac if not os.path.exists(D+r'\ui\captain banners\captain_card_'+f+'.tga')]; show('no captain card',g,30)
show('no picker map',[f for f in fac if not os.path.exists(I+'\\map_'+f+'.tga')],40)
