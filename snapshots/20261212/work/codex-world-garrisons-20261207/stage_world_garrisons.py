from pathlib import Path
from collections import Counter,defaultdict
import sys,csv,re,hashlib,json,difflib
m,w=map(Path,sys.argv[1:3]); live=m/'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
src=Path(next((x for x in sys.argv[3:] if not x.startswith('--')),live))
edu=m/'data/export_descr_unit.txt'; txt=m/'data/text/english/export_units.txt'; facs=m/'data/descr_sm_factions.txt'
regions=Path(__file__).resolve().parent.parent/'codex-region-ownership-20261206'/'REGION-OWNERSHIP.csv'
read=lambda p:p.read_bytes()
sha=lambda raw:hashlib.sha256(raw).hexdigest()
nl=lambda s:'\r\n' if s.endswith('\r\n') else '\n'
lines=read(src).decode('latin1').splitlines(keepends=True)
row={r['name']:r for r in csv.DictReader(regions.open(encoding='utf-8-sig')) if r['owner']}
city={tuple(map(int,r['city_xy'].split(','))):r for r in row.values()}
assert len(row)==len(city)==950
def prop(k,b):
 p=re.search(r'(?m)^'+re.escape(k)+r'[ \t]+([^;\r\n]+)',b)
 return p[1].strip() if p else ''
def escaped(u):return json.dumps(u,ensure_ascii=True)
loc=dict(re.findall(r'(?m)^\{([^}\r\n]+)\}([^\r\n]*)',txt.read_text('utf-16')))
U={}
for b in re.split(r'(?m)(?=^type[ \t])',edu.read_text('latin1')):
 k=prop('type',b)
 if not k: continue
 assert k not in U
 costs=list(map(int,prop('stat_cost',b).split(',')))
 title=loc.get(prop('dictionary',b),'').strip()
 U[k]={'title':title,'model':prop('soldier',b).split(',')[0].strip(),'cat':prop('category',b),'class':prop('class',b),'own':set(re.split(r'\s*,\s*',prop('ownership',b))), 'stats':costs,'attr':prop('attributes',b) }
FA={prop('faction',b).split(',')[0].strip():prop('culture',b) for b in re.split(r'(?m)(?=^faction[ \t])',facs.read_text('latin1')) if prop('culture',b)}
rb=defaultdict(list)
label=''
for l in (m/'data/descr_rebel_factions.txt').read_text('latin1').splitlines():
 if g:=re.match(r'^rebel_type\s+(\w+)',l):label=g[1]
 if label and (g:=re.match(r'^unit\s+([^;\r\n]+)',l)):rb[label].append(g[1].strip())
bodies={}; first={}; armies=defaultdict(list); occupants=defaultdict(list); actors=[]; by_owner=defaultdict(list)
owner=''; actor=None; site=None; depth=0; seen=False
tail_at=next(i for i,s in enumerate(lines) if s.startswith('; >>>> start of regions section'))
for i,line in enumerate(lines[:tail_at]):
 l=line.partition(';')[0].strip()
 if g:=re.match(r'^faction\s+(\w+),',line):owner=g[1];actor=None;continue
 if site is not None:
  depth+=l.count('{')-l.count('}');seen|='{' in l
  if l.startswith('level '):site['tier']=l.split()[1]
  if l.startswith('region '):site['region']=l.split()[1]
  if seen and depth==0:
   k=site['region'];assert k not in bodies
   bodies[k]=site;first.setdefault(owner,k);site=None
  continue
 if g:=re.fullmatch(r'settlement(?:\s+(castle))?',l):
  actor=None;site={'owner':owner,'castle':bool(g[1]),'start':i};depth=0;seen=False;continue
 if re.match(r'^character(?:_record)?\b|^relative\b',line):
  actor=None
  if line.startswith('character') and not line.startswith('character_record') and (g:=re.search(r'\bx\s+(\d+),\s*y\s+(\d+)',l)):
   xy=tuple(map(int,g.groups())); sub=re.match(r'^character\s+sub_faction\s+(\w+),',l); parts=l.split(',')
   actor=dict(xy=xy,owner=owner,sub=sub[1] if sub else '',type=parts[2 if sub else 1].strip().split()[0],line=i,army=False,units=[])
   actors.append(actor);occupants[xy].append(actor);by_owner[owner].append(actor)
  continue
 if l=='army':
  assert actor and not actor['army']
  actor['army']=True;armies[actor['xy']].append(actor)
 if g:=re.match(r'^unit\s+(.+?)\s+exp\s+',l):
  assert actor and actor['army'],(i,l)
  actor['units'].append((g[1],i))
assert set(bodies)==set(row)
peasant=lambda k: k in U and ('is_peasant' in U[k]['attr'] or bool(re.search(r'\bpeasants?\b',k+' '+U[k]['title'],re.I)))
eligible=lambda k,f: k in U and f in U[k]['own'] and bool(U[k]['title']) and bool(U[k]['model']) and U[k]['cat']=='infantry' and not peasant(k) and not (f=='ireland' and k in ('Irish Swordsmen','Viking Raiders','Galloglaich','Cruitearan Gorm','Irish Pikemen')) and not re.search(r'bodyguard|gun|muskete|arquebus|janissar|halberd|rocket|hussite|walking|siege|wagon|ship|templar|hospitaller|teutonic|DLVA_Sig_',k,re.I)
strict='--strict-models' in sys.argv
if strict:
 model_path=Path(__file__).resolve().parent/'GARRISON-MODEL-BASE.csv'
 model_ok={r['unit'] for r in csv.DictReader(model_path.open(encoding='utf-8-sig')) if int(r['meshes_expected'])>0 and r['meshes_expected']==r['meshes_found']}
 eligible_owned=eligible
 eligible=lambda k,f: k in model_ok and eligible_owned(k,f)
C={
'northern_european':('Town Militia|Irish Kerns|Partisan Militia|Swordstaff Militia|Spear Militia','Spear Militia|Levy Spearmen|Sergeant Spearmen|Scots Pike Militia','Archer Militia|Crossbow Militia|Highland Archers|Irish Bowmen|Norse Archers|Crossbowmen','Sergeant Spearmen|Levy Spearmen|Sergeant Swordsmen|Armored Sergeants|Norse Swordsmen|Irish Swordsmen'),
'southern_european':('Town Militia|SE Town Militia|Italian Militia|Swordsmen Militia|Spear Militia','Spear Militia|SE Spear Militia|Sergeant Spearmen|Italian Spear Militia','Crossbow Militia|S Archer Militia|Javelinmen|Genoese Crossbow Militia|Pavise Crossbow Militia|Crossbowmen','Sergeant Spearmen|Sergeant Swordsmen|Armored Sergeants|Italian Spear Militia'),
'eastern_european':('EE Town Militia|EE Spear Militia|Woodsmen|Slav Levies|Baltic Spearmen','EE Spear Militia|Slav Levies|Baltic Spearmen|EE Spearmen','EE Archer Militia|EE Crossbow Militia|Lithuanian Skirmishers|Baltic Hunters|Ruthenian Archers','EE Spearmen|Axemen|Baltic Spearmen|Croat Axemen'),
'greek':('EE Town Militia|Contaratoi|Acontistae|Shinakan Zork|Armenian Militia|Kartlian Spearmen|SE Spear Militia|Slav Levies','Contaratoi|EE Spear Militia|Kartlian Spearmen|Pavise Spearmen|SE Spear Militia','Toxotae|EE Archer Militia|S Archer Militia|Armount Archers|Svanian Archers|Latinn Crossbow Militia','Acritae|Menaulatoi|Armenian Militia|Georgian Heavy Militia|Pavise Spearmen'),
'middle_eastern':('ME Town Militia|ME Spear Militia|Ahdath Militiaa|Mutatawwi\'a|Urban Militia|Azabs|Saracen Militia','ME Spear Militia|Bedouinspearmen|Ahdath Militiaa|ME Levy Spearmen','ME Archer Militia|Turkish Javelinmen|Kurdish Javelinmen|Desert Archers|Yemani Javelinmen|Abid Al Javelinmenn|ME Crossbow Militia','Saracen Militia|Muslim Swordsmen|Ahdath Militiaa|Urban Militia'),
'north_african':('ME Town Militia|ME Spear Militia|Berber Spearmen|Mutatawwi\'a|Urban Militia','Berber Spearmen|ME Spear Militia|ME Levy Spearmen','ME Archer Militia|ME Crossbow Militia|Desert Archers|Sudanese Javelinmen|Nubian Archers','Berber Spearmen|Andalusian Infantry|Muslim Swordsmen|Saracen Militia'),
'african':('ME Town Militia|ME Spear Militia|Berber Spearmen|Sudanese Tribesmen','ME Spear Militia|Berber Spearmen|ME Levy Spearmen','Sudanese Javelinmen|Nubian Archers|Desert Archers|ME Archer Militia','Sudanese Tribesmen|Berber Spearmen|Muslim Swordsmen'),
'east_african':('ME Town Militia|ME Spear Militia|Abbysini Tribesmen|Sudanese Tribesmen','ME Spear Militia|ME Levy Spearmen|Abbysini Tribesmen','ME Archer Militia|Nubian Archers|Sudanese Javelinmen|Desert Archers','Abbysini Tribesmen|Muslim Swordsmen'),
'steppe':('ME Town Militia|ME Spear Militia|EE Spear Militia|Woodsmen|Slav Levies','ME Spear Militia|EE Spear Militia|EE Spearmen|Slav Levies','Turkish Javelinmen|Turkish Archers|ME Archer Militia|EE Archer Militia','EE Spearmen|Muslim Swordsmen|Saracen Militia'),
'nativeindian':('Americas Spear Warriors|Native Warriors','Americas Spear Warriors|Native Warriors','Americas Bowmen|Americas Dart Throwers|Native Archers','Americas Club Warriors|Native Warriors'),
'mesoamerican':('Americas Spear Warriors|Aztec Spearmen|Native Warriors','Americas Spear Warriors|Aztec Spearmen','Americas Dart Throwers|Aztec Spear Throwers|Americas Bowmen|Aztec Archers|Native Archers','Americas Club Warriors|Aztec Warriors|Native Warriors')}
ROLES=['militia','spear','ranged','trained']
def independent_culture(r,old):
 t=r['rebels_subtype'];creator=r['creator'];x=int(r['city_xy'].split(',')[0]); yr=tuple(old)
 if x<1580: return 'mesoamerican' if creator in ('mexica','tarascans','zapotec','mixtec','tututepec') else 'nativeindian'
 if t in ('Arab_Rebels','Saharan_Rebels'):return 'african' if any('Nubian' in k or 'Nile' in k or 'Sudanese' in k for k in yr) else FA.get(creator,'north_african') if FA.get(creator) in ('african','east_african','north_african','middle_eastern') else 'north_african'
 if t in ('Rus_Rebels','Livonian_Rebels','Bulgarian_Rebels','Steppe_Rebels'):return 'steppe' if t=='Steppe_Rebels' else 'eastern_european'
 if any(k.startswith('ME ') for k in yr):return 'middle_eastern'
 if any(k.startswith('EE ') for k in yr):return 'eastern_european'
 if any(k.startswith('Southern ') for k in yr):return 'southern_european'
 if creator in FA and creator!='apachean':return FA[creator]
 return 'northern_european'
def picks(f,cul,r,stock):
 profile=C[cul]; rebels=rb[r['rebels_subtype']] if f=='slave' else []
 own=[k for k in U if eligible(k,f)]
 foot=lambda k:U[k]['class'] not in ('missile','skirmish')
 roleok=[lambda k:foot(k) or (k=='Irish Kerns' and f=='ireland'),foot,lambda k:not foot(k),foot]
 fallback=[k for k in own if U[k]['stats'][1]<=1450 and U[k]['stats'][2]<=250 and not re.search(r'(noble|knight|elite|royal|DLVA .* )',k,re.I)]
 priority=[]; sel=[]
 for i in range(4):
  preferred=profile[i].split('|')
  # For non-European American settlements use existing local cohort rather than a foreign militia.
  if f=='slave' and cul=='nativeindian':preferred=[['Native Warriors'],['Native Warriors'],['Native Archers'],['Native Warriors']][i]
  # Keep the exact eligible named faction Town Militia ahead of substitute foot when available.
  if i==0 and f!='slave':
   ms=[k for k in own if U[k]['title'].casefold()=='town militia']
   preferred=[k for k in preferred if k in ms]+ms+preferred
  pool=([k for k in preferred if eligible(k,f) and roleok[i](k)]
       +[k for k in stock if eligible(k,f) and roleok[i](k)]
       +[k for k in rebels if eligible(k,f) and roleok[i](k) and U[k]['stats'][1]<=1450])
  if f!='slave':
   pool+=sorted([k for k in fallback if roleok[i](k)],key=lambda k:(U[k]['stats'][2],U[k]['stats'][1],k))
  sel.append(pool[0] if pool else None)
  priority.append('regional' if pool and pool[0] in preferred else 'existing local' if pool and pool[0] in stock else 'rebel list' if pool and pool[0] in rebels else 'owned fallback' if pool else 'missing')
 return sel,priority
base={False:{'village':[0,0],'town':[0,0],'large_town':[0,0,2],'city':[0,0,2,3],'large_city':[0,0,2,3,3],'huge_city':[0,0,2,3,3,2]},
      True:{'village':[0,1],'town':[0,1,2],'large_town':[0,1,2,3],'city':[0,1,2,3,1],'large_city':[0,1,2,3,1,3],'huge_city':[0,1,2,3,1,3]}}
edits={}; report=[]; total=Counter(); upkeep=Counter(); blank=[]; denied=[]
for k,r in row.items():
 z=bodies[k];f=z['owner'];xy=tuple(map(int,r['city_xy'].split(',')))
 aa=[a for a in armies[xy] if a['owner']==f and a['type']!='admiral' and a['units'] and all(U.get(u,{}).get('cat')!='ship' for u,j in a['units'])]
 roster=[(u,j) for a in aa for u,j in a['units']]
 stock=[u for u,j in roster]
 cul=FA[f] if f!='slave' else independent_culture(r,stock)
 slots=list(base[z['castle']][z['tier']]);cap=first[f]==k and f!='slave'
 if cap:slots.append(0 if len(slots)<=2 else 3)
 preferred,why=picks(f,cul,r,stock)
 fill=preferred[0] or preferred[1] or preferred[3] or preferred[2]
 target=[preferred[t] or fill for t in slots]
 pending=''; replacements=0; additions=0; out=list(stock)
 footcount=lambda rs: sum(1 for k in rs if not peasant(k) and U.get(k,{}).get('cat')=='infantry' and not re.search(r'bodyguard',k,re.I))
 if not all(target):
  pending='no approved or eligible infantry';denied.append(k)
 elif not aa:
  foreign=[a for a in occupants[xy] if a['owner']!=f and a['army']]
  status='off-owner army at marker' if foreign else 'requires empty-garrison runtime initialization'
  blank.append(dict(region=k,settlement=r['settlement_display'],owner=f,x=xy[0],y=xy[1],units=target,blocker=status))
  pending=status
 else:
  held=set()
  # Keep existing non-peasant units (including special formations and characters), then match the target roles.
  kept=Counter(u for u in stock if not peasant(u) and U.get(u,{}).get('cat')=='infantry' and not re.search(r'bodyguard',u,re.I))
  missing=[]
  for u in target:
   if kept[u]:kept[u]-=1
   else:missing.append(u)
  mqueue=list(missing)
  for idx,(u,j) in enumerate(roster):
   if not peasant(u):continue
   if not re.fullmatch(r'\s*unit\s+.+?\s+exp\s+0\s+armour\s+0\s+weapon_lvl\s+0\s*',lines[j]): held.add('preserved experienced peasant record');continue
   dest=mqueue.pop(0) if mqueue else (preferred[2] or fill) if U[u]['class'] in ('missile','skirmish') else fill
   pattern=r'^(\s*unit\s+)'+re.escape(u)+r'(\s+exp\b)'
   rep,count=re.subn(pattern,lambda m:m[1]+dest+m[2],lines[j],count=1)
   assert count==1 and j not in edits and eligible(dest,f) and dest!=u
   edits[j]=rep;out[idx]=dest;replacements+=1
   upkeep[f]+=U[dest]['stats'][2]-U[u]['stats'][2]
  needed=max(0,len(slots)-footcount(out));main=aa[0]; room=max(0,20-len(main['units']))
  for i in range(min(needed,room)):
   dest=mqueue[i] if i<len(mqueue) else fill
   j=main['units'][-1][1]
   new='\t' if lines[j].startswith('\t') else ''
   new+=f'unit\t\t{dest}\t\texp 0 armour 0 weapon_lvl 0'+nl(lines[j])
   edits[j]=edits.get(j,lines[j])+new;out.append(dest);additions+=1;upkeep[f]+=U[dest]['stats'][2]
  if needed>room:held.add('existing army capacity')
  pending='; '.join(sorted(held))
 total.update({'sites':1,'changed':bool(replacements+additions),'replacements':replacements,'additions':additions,
 'standing_floor_met':footcount(out)>=len(slots),'remaining_peasants':sum(map(peasant,out)),'sites_with_exceptions':bool(pending)})
 report.append(dict(region=k,settlement=r['settlement_display'],owner=f,group=cul,kind='castle' if z['castle'] else 'urban',tier=z['tier'],first_settlement_capital_candidate=cap,
  floor=len(slots),before='; '.join(stock),after='; '.join(out),planned_baseline='; '.join(u or 'MISSING' for u in target),role_sources='; '.join(why),
  replacements=replacements,additions=additions,exception=pending))
new=list(lines)
for i,x in edits.items():new[i]=x
a=''.join(lines).encode('latin1');b=''.join(new).encode('latin1')
stripunit=lambda s:re.sub(rb'(?m)^[ \t]*unit[ \t]+[^\r\n]*\r?\n',b'',s)
assert stripunit(a)==stripunit(b), "non-unit data changed"
assert all(i<tail_at for i in edits)
assert sum(x['additions'] for x in report)==len(re.findall(rb'(?m)^[ \t]*unit[ \t]+',b))-len(re.findall(rb'(?m)^[ \t]*unit[ \t]+',a))
assert read(src)==a
(w/'descr_strat.WORLD-GARRISONS.candidate').write_bytes(b)
(w/'WORLD-GARRISONS.diff').write_text(''.join(difflib.unified_diff(''.join(lines).splitlines(keepends=True),''.join(new).splitlines(keepends=True),fromfile='before/descr_strat.txt',tofile='after/descr_strat.txt')),encoding='latin1',newline='')
with (w/'GARRISON-COVERAGE.csv').open('w',encoding='utf-8-sig',newline='') as o:
 cw=csv.DictWriter(o,fieldnames=list(report[0]));cw.writeheader();cw.writerows(report)
with (w/'MAX-NOMINAL-UPKEEP-DELTA.csv').open('w',encoding='utf-8-sig',newline='') as o:
 cw=csv.writer(o);cw.writerow(['faction','upkeep_delta_before_free_upkeep']);cw.writerows(upkeep.most_common())
assert len(report)==950
(w/'EMPTY-GARRISON-BINDINGS.json').write_text(json.dumps(blank,indent=2),encoding='utf-8')
summary={'source':str(src),'strict_models':strict,'live_scene_sha':sha(read(live)),'input_sha':sha(a),'candidate_sha':sha(b),'source_edu_sha':sha(read(edu)), 'stats':dict(total),'empty':blank,'denied':denied,'upkeep_nominal':sum(upkeep.values()),'max_upkeep_by_owner':upkeep.most_common(12)}
(w/'GARRISON-RECEIPT.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
