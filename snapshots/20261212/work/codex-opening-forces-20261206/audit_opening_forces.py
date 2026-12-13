from pathlib import Path
from collections import Counter,defaultdict
import sys,csv,re,hashlib,json
M,W,regions=map(Path,sys.argv[1:]);S=M/'data/world/maps/campaign/imperial_campaign/descr_strat.txt';E=M/'data/export_descr_unit.txt';L=M/'data/text/english/export_units.txt';F=M/'data/descr_sm_factions.txt'
def digest(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
defs={}
english=dict(re.findall(r'(?m)^\{([^}\r\n]+)\}([^\r\n]*)',L.read_bytes().decode('utf-16')))
for b in re.split(r'(?m)(?=^type[ \t])',E.read_text('latin1')):
 def get(k,default=''):
  m=re.search(r'(?m)^'+k+r'[ \t]+([^;\r\n]+)',b)
  return m[1].strip() if m else default
 key=get('type')
 if not key:continue
 if key in defs:raise ValueError(('duplicate EDU',key))
 dic=get('dictionary')
 vals=[int(x) for x in get('stat_cost').split(',') if x.strip().isdigit()]
 defs[key]={'id':key,'display':english.get(dic,dic).strip(),'category':get('category'),'class':get('class'),'owners':set(x.strip() for x in get('ownership').split(',')),'stats':vals,'soldiers':get('soldier'),'dictionary':dic}
fac_culture={}
for b in re.split(r'(?m)(?=^faction[ \t])',F.read_text('latin1')):
 m=re.match(r'^faction[ \t]+(\w+)',b)
 c=re.search(r'(?m)^culture[ \t]+(\w+)',b)
 if m and c: fac_culture[m[1]]=c[1]
peasant=lambda k: bool(re.search(r'\bpeasant(s)?\b', k, re.I) or re.search(r'\bpeasant(s)?\b',defs.get(k,{}).get('display',''),re.I))
core={'Peasants':'Town Militia','EE Peasants':'EE Town Militia','ME Peasants':'ME Town Militia'}
raw=S.read_bytes();s=raw.decode('latin1');body,sep,tail=s.partition('; >>>> start of regions section');assert sep
row={r['name']:r for r in csv.DictReader(regions.open(encoding='utf-8-sig')) if r['owner']}
assert len(row)==950
city={tuple(map(int,r['city_xy'].split(','))):r for r in row.values()}
assert len(city)==950
ports={tuple(map(int,p.split(','))) for r in row.values() for p in r['port_xy'].split(';') if p}
fac='';sub='';actor=None;armies=[];sites={};site_pending=None;pending_deep=0;unattached=[];first={};faction_order=[]
lines=body.splitlines(keepends=True)
for i,line in enumerate(lines):
 l=line.partition(';')[0].strip()
 if m:=re.match(r'^faction\s+([\w_]+),',line):
  fac=m[1];faction_order.append(fac);actor=None;continue
 if site_pending is not None:
  pending_deep+=l.count('{')-l.count('}')
  if '{' in l:site_pending['opened']=True
  if l.startswith('level '):site_pending['tier']=l.split()[1]
  if l.startswith('region '):site_pending['region']=l.split()[1]
  if pending_deep==0 and site_pending['opened']:
   z=site_pending;assert z['region'] not in sites;sites[z['region']]=z
   first.setdefault(z['owner'],z['region']);site_pending=None
  continue
 if m:=re.fullmatch(r'settlement(?:\s+(castle))?',l):
  assert fac;actor=None;site_pending={'owner':fac,'castle':bool(m[1]),'line':i+1,'opened':False};pending_deep=0;continue
 if re.match(r'^character(?:_record)?\b|^relative\b',line):
  actor=None
  if line.startswith('character') and not line.startswith('character_record') and (m:=re.search(r'\bx\s+(\d+),\s*y\s+(\d+)',l)):
   pp=l.split(','); sub=re.match(r'^character\s+sub_faction\s+(\w+),',l)
   name=pp[1].strip() if sub else re.sub(r'^character\s+','',pp[0]);typ=pp[2 if sub else 1].strip().split()[0]
   actor={'actor':name,'type':typ,'x':int(m[1]),'y':int(m[2]),'owner':fac,'sub_faction':sub[1] if sub else '', 'line':i+1,'role':'leader' if re.search(r',\s*leader\s*,',l) else 'heir' if re.search(r',\s*heir\s*,',l) else ''}
  continue
 if l=='army':
  if actor:
   actor={**actor,'units':[]};armies.append(actor)
  else:unattached.append([fac,i+1,l])
  continue
 if l.startswith('unit ') or l.startswith('unit\t'):
  if (m:=re.match(r'^unit\s+(.+?)\s+exp\s+',l)) and actor is not None and 'units' in actor:
   actor['units'].append((m[1],i))
  else:unattached.append([fac,i+1,l])
assert set(sites)==set(row) and all(sites[k]['owner']==row[k]['owner'] for k in row)
uplus=Counter(); reasons=Counter(); site_stacks=defaultdict(list); forces=[]; edits={}; pending=[]
for a in armies:
 coord=a['x'],a['y'];r=city.get(coord); us=[t[0] for t in a['units']];cats=[defs.get(u,{}).get('category','') for u in us]
 if not us: classid='empty_army_block'
 elif a['type']=='admiral' or all(c=='ship' for c in cats):classid='fleet'
 elif 'ship' in cats:classid='mixed_naval_hold'
 elif r and r['owner']==a['owner']:classid='garrison'
 elif r:classid='foreign_city_actor_hold'
 elif coord in ports:classid='port_tile_hold'
 else:classid='field'
 if classid=='garrison':site_stacks[r['name']].append(a)
 p=sum(peasant(u) for u in us);uplus[classid,'stacks']+=1;uplus[classid,'units']+=len(us);uplus[classid,'peasant_stacks']+=bool(p);uplus[classid,'peasant_units']+=p;uplus[classid,'peasant_only']+=bool(us) and p==len(us)
 for u,i in a['units']:
  if not peasant(u):continue
  dest=core.get(u); reason=''
  if classid!='garrison':reason=classid
  elif a['owner']=='slave' or a['sub_faction']:reason='local independent or sub-faction roster needs exact admission'
  elif not dest:reason='no approved like-for-like local Town Militia'
  elif dest not in defs or a['owner'] not in defs[dest]['owners']:reason='Town Militia not owned by faction'
  elif defs[dest]['display'].casefold()!='town militia':reason='receiving localization not exact Town Militia'
  elif a['owner'] not in defs[u]['owners']:reason='existing unit ownership exception'
  elif a['role']:reason='leader or heir retinue needs individual check'
  elif r['name']==first[a['owner']]:reason='first-settlement capital candidate needs review'
  elif len(us)>4 or sum(1 for z in us if 'bodyguard' in z.casefold())>0:reason='mixed/large roster needs review'
  elif re.search(r'\b(?:exp|armour|weapon_lvl)\s+[1-9]',lines[i]):reason='existing upgrades or veteran record needs review'
  else:
   if not re.fullmatch(r'\s*unit\s+'+re.escape(u)+r'\s+exp\s+0\s+armour\s+0\s+weapon_lvl\s+0\s*',lines[i]):reason='nonstandard unit record'
   else:edits[i]=(u,dest,a,r);reason='pilot eligible (staging only)'
  reasons[reason]+=1
  pending.append({'disposition':reason,'owner':a['owner'],'actor':a['actor'],'region':r['name'] if r else '', 'current_unit':u,'exact_town_militia_candidate':dest or '','line':i+1,'x':a['x'],'y':a['y']})
 roles=Counter((defs.get(u,{}).get('category','?')+'/'+defs.get(u,{}).get('class','?')) for u in us)
 forces.append({'context':classid,'owner':a['owner'],'sub_faction':a['sub_faction'],'actor':a['actor'],'native_actor_type':a['type'],'leader_or_heir':a['role'],'x':a['x'],'y':a['y'],'region':r['name'] if r else '', 'settlement_display':r['settlement_display'] if r else '', 'units':len(us),'peasant_units':p,'roster':'; '.join(us),'roles':'; '.join(f'{k}={v}' for k,v in sorted(roles.items())),'actor_line':a['line']})
tiers={False:{'village':(1,0,0),'town':(2,0,0),'large_town':(2,1,0),'city':(2,2,0),'large_city':(2,2,1),'huge_city':(2,3,1)}, True:{'village':(1,1,0),'town':(2,1,0),'large_town':(1,3,0),'city':(1,3,1),'large_city':(1,3,2),'huge_city':(1,3,2)}}
outsites=[]; ts=Counter()
for id,z in sites.items():
 r=row[id]; aa=site_stacks[id];us=[u for a in aa for u,i in a['units']]; pp=sum(peasant(u) for u in us);ts['settlements_with_stack']+=bool(aa);ts['settlements_no_resident_army']+=not bool(aa);ts['settlements_peasant_only']+=bool(us) and pp==len(us);ts['settlements_with_peasants']+=bool(pp)
 militia=[k for k,x in defs.items() if x['display'].casefold()=='town militia' and z['owner'] in x['owners']]
 if z['owner']!='slave' and not militia:ts['named_owner_settlements_missing_exact_town_militia']+=1
 vals=tiers[z['castle']][z['tier']]
 outsites.append({'region':id,'settlement':r['settlement_display'],'owner':z['owner'],'owner_culture':fac_culture.get(z['owner']), 'kind':'castle' if z['castle'] else 'city','tier':z['tier'],'first_in_owner_section_review_capital':first[z['owner']]==id and z['owner']!='slave','baseline_town_militia_companies':vals[0],'baseline_trained_companies':vals[1],'baseline_elite_companies':vals[2], 'resident_stacks':len(aa),'resident_units':len(us),'resident_peasant_units':pp,'resident_roster':'; '.join(us),'registered_town_militia':'; '.join(militia),'x_y':r['city_xy']})
def csv_write(name,rs):
 rs=list(rs)
 with (W/name).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
csv_write('SETTLEMENT-GARRISON-DESIGN.csv',outsites)
csv_write('OPENING-STACKS.csv',forces)
csv_write('PEASANT-REPLACEMENT-QUEUE.csv',pending)
ps={}
for c in sorted({k for k,_ in uplus}):ps[c]={k:uplus[c,k] for k in ['stacks','units','peasant_stacks','peasant_units','peasant_only']}
summary={'hashes':{x.name:digest(x) for x in [S,E,L,F]},'settlements':dict(ts),'tier_counts':{f"{'castle' if c else 'city'}:{t}":sum(z['castle']==c and z['tier']==t for z in sites.values()) for c,ts0 in tiers.items() for t in ts0},'contexts':ps,'unparsed_army_or_unit_lines':unattached,'reasons':dict(reasons),'eligible_candidate_rows':len(edits),'eligible_candidate_factions':dict(Counter(a['owner'] for _,_,a,r in edits.values())),'peasant_types':dict(Counter(p['current_unit'] for p in pending))}
(W/'OPENING-FORCES-BASELINE.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2)[:10500])
