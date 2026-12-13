from pathlib import Path
from collections import Counter,defaultdict
import csv,json,sys,re,hashlib
M,W,N=map(Path,sys.argv[1:]);S=M/'data/world/maps/campaign/imperial_campaign/descr_strat.txt';E=M/'data/export_descr_unit.txt';B=M/'data/export_descr_buildings.txt';F=M/'data/descr_sm_factions.txt';L=M/'data/text/english/export_units.txt'
def get(b,k):
 m=re.search(r'(?m)^'+k+r'[ \t]+([^;\r\n]+)',b)
 return m[1].strip() if m else ''
def csv_write(p,rs):
 rs=list(rs)
 with (W/p).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
fac={}
for b in re.split(r'(?m)(?=^faction[ \t])',F.read_text('latin1')):
 if key:=get(b,'faction'):
  n=key.split(',')[0].strip();fac[n]=get(b,'culture')
assert len(fac)==187
cultures=set(fac.values()); assert '' not in cultures
loc=dict(re.findall(r'(?m)^\{([^}\r\n]+)\}([^\r\n]*)',L.read_bytes().decode('utf-16')))
defs={}
for b in re.split(r'(?m)(?=^type[ \t])',E.read_text('latin1')):
 key=get(b,'type')
 if not key:continue
 assert key not in defs
 dic=get(b,'dictionary')
 us={f.strip() for f in get(b,'ownership').split(',') if f.strip()};owners={x for x,c in fac.items() if x in us or c in us or 'all' in us}
 display=loc.get(dic,'').strip()
 cat=get(b,'category');cl=get(b,'class');attrs=get(b,'attributes')
 if re.search(r'\b(?:general_unit|general_unit_upgrade)\b',attrs) or re.search(r'\bbodyguard\b',key+' '+display,re.I):role='command_guard'
 elif cat=='infantry':
  if re.search(r'\bpeasants?\b',key+' '+display,re.I) and cl not in ('missile','skirmish'):role='peasants'
  elif display.casefold()=='town militia':role='town_militia'
  elif cl=='spearmen':role='spear_foot'
  elif cl in ('missile','skirmish'):role='foot_missile'
  else:role='melee_foot'
 elif cat=='cavalry':role='mounted_missile' if cl in ('missile','skirmish') else 'mounted_melee'
 elif cat=='siege':role='siege'
 elif cat=='ship':role='fleet'
 else:role='other'
 defs[key]={'role':role,'display':display,'owners':owners,'dic':dic,'category':cat,'class':cl,'era0':get(b,'era 0')}
raw=S.read_text('latin1'); header=raw.split('\nfaction ',1)[0];m=re.search(r'(?ms)^playable\s*\n(.*?)^end\s*$',header);pick={}
for mode in ('playable','unlockable','nonplayable'):
 t=re.search(r'(?ms)^'+mode+r'\s*\n(.*?)^end\s*$',header)
 if t:
  for l in t[1].splitlines():
   k=l.partition(';')[0].strip()
   if k:pick[k]=mode
body=raw.split('; >>>> start of regions section',1)[0]; opening=defaultdict(dict); own=''; block=None; depth=0; seen=False
for l in body.splitlines():
 v=l.partition(';')[0].strip()
 if m:=re.match('^faction ([a-zA-Z0-9_]+),',l):own=m[1]
 if re.fullmatch(r'settlement(?:\s+castle)?',v):
  assert block is None;block=['',set()];depth=0;seen=False;continue
 if block is None:continue
 depth+=v.count('{')-v.count('}');seen|='{' in v
 if m:=re.fullmatch(r'region\s+(\S+)',v):block[0]=m[1]
 if m:=re.fullmatch(r'type\s+(\S+)\s+(\S+)',v):block[1].add((m[1],m[2]))
 if seen and depth==0:
  r,links=block;assert r and r not in opening[own];opening[own][r]=links;block=None
assert sum(len(x) for x in opening.values())==950
text=B.read_text('latin1')
pools=[];missing_pools=Counter();pool_cases=Counter();all_levels=set();tree=None;level=None
for i,line in enumerate(text.splitlines(),1):
 v=line.partition(';')[0].strip()
 if m:=re.fullmatch(r'building\s+(\S+)',v):
  tree=m[1];level=None;continue
 if m:=re.match(r'^(\S+)\s+(?:(?:city|castle|city_castle)\s+)?requires\b',v):
  level=m[1];all_levels.add((tree,level));continue
 if v.startswith('recruit_pool'):
  m=re.match(r'^recruit_pool\s+"([^"]+)"\s+\S+\s+\S+\s+\S+\s+\S+(.*)$',v)
  if not m or not tree or not level:
   pool_cases['unsupported_line']+=1;continue
  u,req=m[1],m[2].strip()
  if u not in defs:missing_pools[u]+=1;continue
  # One simple positive or negated faction/culture clause, plus optional unverified conditions.
  fsets=list(re.finditer(r'(?i)(?:\bnot\s+)?\bfactions\s*\{([^}]+)\}',req))
  if len(fsets)>1 or re.search(r'\bor\b',req):
   scope='COMPLEX'; eligible=set();pool_cases['complex_known_reference']+=1
  else:
   eligible=set(defs[u]['owners']); scope='UNCONDITIONAL'
   if fsets:
    ff=fsets[0];names={x.strip() for x in ff[1].split(',') if x.strip()};pull={f for f,c in fac.items() if f in names or c in names or 'all' in names}
    eligible=eligible-pull if ff[0].lower().startswith('not ') else eligible&pull
    head=(req[:ff.start()]+req[ff.end():]).strip()
    if head not in ('','requires'):scope='CONDITIONAL'
   elif req:scope='CONDITIONAL'
  pools.append((tree,level,u,scope,eligible,i))
  pool_cases[scope]+=1
rows=[]; detail=[]; usages=defaultdict(Counter)
for r in csv.DictReader((W/'OPENING-STACKS.csv').open(encoding='utf-8-sig')):
 usages[r['owner']][r['context']+'_stacks']+=1
 usages[r['owner']][r['context']+'_peasants']+=int(r['peasant_units'])
sites=list(csv.DictReader((W/'SETTLEMENT-GARRISON-DESIGN.csv').open(encoding='utf-8-sig')))
unit_families=['town_militia','spear_foot','foot_missile','melee_foot','mounted_melee','mounted_missile','siege','fleet','command_guard','peasants','other']
for f,c in fac.items():
 owned={u for u,z in defs.items() if f in z['owners']}
 byrole=Counter(defs[u]['role'] for u in owned)
 known_links=set().union(*opening[f].values()) if opening[f] else set()
 open_simple=set();open_cond=set();reachable_any=set()
 for tree,lvl,u,scope,eligible,lin in pools:
  if f not in eligible:continue
  reachable_any.add(u)
  if (tree,lvl) in known_links:
   if scope=='UNCONDITIONAL':open_simple.add(u)
   elif scope=='CONDITIONAL':open_cond.add(u)
 open_or=open_simple|open_cond
 role_open=Counter(defs[u]['role'] for u in open_or)
 role_any=Counter(defs[u]['role'] for u in reachable_any)
 front=sum(byrole[z] for z in ['spear_foot','melee_foot','town_militia'])
 have_ranged=byrole['foot_missile']+byrole['mounted_missile']
 issues=[];active=bool(opening[f]) and f!='slave'
 if active:
  if not byrole['town_militia']:issues.append('no owned Town Militia')
  if not front:issues.append('no owned non-peasant line infantry')
  if not have_ranged:issues.append('no owned missile unit')
  if not open_simple and not open_cond:issues.append('no matched literal pool at opening structures')
  if not (role_open['spear_foot']+role_open['melee_foot']+role_open['town_militia']):issues.append('no matched non-peasant line pool at opening structures')
  if not (role_open['foot_missile']+role_open['mounted_missile']):issues.append('no matched missile pool at opening structures')
  # Absence of cavalry, heavy armour, siege or ships can be deliberate, not automatically a gap.
 r={'faction':f,'culture':c,'picker_status':pick.get(f,'not_listed'),'opening_settlements':len(opening[f]),'active_named_faction':active,'owned_definitions':len(owned),'owned_non_peasant_line':front,'owned_ranged':have_ranged,'any_literal_pool_units':len(reachable_any),'opening_pool_simple':len(open_simple),'opening_pool_conditional_only':len(open_cond-open_simple),'opening_pool_units_total':len(open_or),'opening_pool_line':sum(role_open[z] for z in ['spear_foot','melee_foot','town_militia']),'opening_pool_ranged':role_open['foot_missile']+role_open['mounted_missile'],'resident_peasant_units':usages[f]['garrison_peasants'],'field_peasant_units':usages[f]['field_peasants'],'flags':'; '.join(issues)}
 r.update({f'owned_{z}':byrole[z] for z in unit_families});rows.append(r)
 for u in sorted(owned):
  detail.append({'faction':f,'unit_id':u,'display':defs[u]['display'],'role':defs[u]['role'],'literal_pool_any':u in reachable_any,'opening_simple_clause':u in open_simple,'opening_conditional_clause':u in open_cond,'scope':'ownership / EDB static; not runtime or chronological admission'})
a=[r for r in rows if r['active_named_faction']]
assert len(a)==156
csv_write('FACTION-ROSTER-WEAKSPOTS.csv',rows)
csv_write('FACTION-UNIT-ROLE-COVERAGE.csv',detail)
summary={'sha256':{p.name:hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in [S,E,B,F,L]},'edu_units':len(defs),'registered_factions':len(fac),'active_named':len(a),'flags':dict(Counter(g for z in a for g in z['flags'].split('; ') if g)),'edb_pool_rows':dict(pool_cases),'unknown_pool_unit_ids':dict(missing_pools),'opening_building_levels_not_matched_in_scanner':sorted(set.union(set(),*(v for rs in opening.values() for v in rs.values()))-all_levels),'most_limited_opening_candidate_factions':[{k:r[k] for k in ('faction','culture','opening_settlements','owned_definitions','opening_pool_units_total','flags')} for r in sorted(a,key=lambda x:(x['opening_pool_units_total'],x['owned_definitions']))[:30]]}
(W/'ROSTER-WEAKSPOTS.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2)[:14000])
