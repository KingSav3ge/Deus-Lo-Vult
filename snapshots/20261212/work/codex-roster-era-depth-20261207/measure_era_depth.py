import csv,sys,re,hashlib,json,collections,statistics
from pathlib import Path
d,w=map(Path,sys.argv[1:]); output=w/'codex-roster-era-depth-20261207'; output.mkdir(exist_ok=True)
sys.argv=[sys.argv[0],str(d),str(output)]
p=w/'codex-full-rosters-20261207'/'full_roster.py'
exec(p.read_text().split('\nwith_open=')[0].replace('==156 and',' and'))
# Compare mechanical kits, not ownership aliases, art, display names or repeated pools.
keys=('category','class','soldier','mount','engine','ship','attributes','formation','stat_health','stat_pri','stat_pri_attr','stat_sec','stat_sec_attr','stat_pri_armour','stat_sec_armour','stat_heat','stat_ground','stat_mental','stat_charge_dist','stat_fire_delay','stat_food','stat_cost','stat_stl')
def norm(s):return re.sub(r'\s*,\s*',',',re.sub(r'\s+',' ',s.strip())).lower()
def mech(u):return tuple(norm(U[u].get(k,'')) for k in keys)
def eligible(u):
 v=U[u]
 return roles(u) in good_roles|{'siege'} and not any(x in toks(v.get('attributes','')) for x in ('mercenary_unit','general_unit','is_peasant'))
def tokens(text):return set(re.findall(r'(?i)(?:event_counter|major_event)\s+(\w+)',text))
era_events={'gunpowder_discovered','world_is_round'}
level_gates={};t=''
for line in edb.splitlines():
 if q:=re.match(r'^building\s+(\w+)',line):t=q[1]
 if q:=level_rx.match(line):level_gates[t,q[1]]=line.strip()
def gate(r):
 v=tokens(r[4])|tokens(level_gates.get(r[1],''))
 return 'era' if v&era_events else ('other' if v else 'none')
def route(r):
 return '/'.join(r[1])+':'+str(r[0]+1)
def groups(rows):
 out=collections.defaultdict(list)
 for r in rows:out[mech(r[2])].append(r)
 return out
fields=['faction','culture','opening_ungated','opening_conditional_only','no_explicit_era_gate_any_path','explicit_era_gate_only','other_event_gates_only','potential_distinct_total','new_era_kit_examples']
results=[]; detail=[]
for f in active:
 rows=[r for r in eligible_pools(f) if eligible(r[2])]
 options=groups(rows)
 gs={k:{gate(r) for r in rs} for k,rs in options.items()}
 opening=groups(r for r in rows if r[1] in starts[f] and r[5]>0)
 unrestricted={k for k,rs in opening.items() if any(not r[4] and not tokens(level_gates.get(r[1],'')) for r in rs)}
 epoch=[k for k,v in gs.items() if v=={'era'}]
 gated_other=[k for k,v in gs.items() if v=={'other'}]
 no_era=set(options)-set(epoch)
 examples='; '.join(sorted({canon_unit(rs[0][2]) for k,rs in options.items() if k in epoch})[:6])
 results.append(dict(zip(fields,[f,F[f],len(unrestricted),len(opening)-len(unrestricted),len(no_era),len(epoch),len(gated_other),len(options),examples])))
 for k,rs in options.items():
  detail.append((f,'; '.join(sorted({r[2] for r in rs})),','.join(sorted(gs[k])),'; '.join(sorted({route(r) for r in rs})), '; '.join(sorted({r[4] for r in rs if r[4]}))))
with (output/'DLVA-1180-roster-depth.csv').open('w',encoding='utf-8-sig',newline='') as fp:
 c=csv.DictWriter(fp,fields);c.writeheader();c.writerows(results)
with (output/'DLVA-1180-roster-routes.csv').open('w',encoding='utf-8-sig',newline='') as fp:
 c=csv.writer(fp);c.writerow(['faction','equivalent_engine_unit_ids','gate_classes','local_building_record_lines','pool_conditions']);c.writerows(detail)
campaigns={}
for p in sorted((d/'world/maps/campaign').glob('*/descr_strat.txt')):
 v=p.read_text(encoding='latin1'); m=re.search(r'(?ms)^playable[ \t]*\r?\n(.*?)^end\b',v)
 campaigns[p.parent.name]={'date_headers':re.findall(r'(?m)^(?:start_date|end_date)\s+[^\r\n]+',v),'playable':len(m[1].split()) if m else None}
result={'playable_rows':len(results),'campaign_sources':campaigns,'source_hashes':{k:sha(v) for k,v in inputs.items()},'record_limits':'Ownership plus faction-gated recipes is static potential, not proven technology/date/religion/area/building reachability. Opening counts strip pool conditions and declared building event conditions only; presence of an opening building may override the prerequisite for constructing it. Do not assign bookmark eras based on building tier. No general bodyguards, mercenary-only entries, fleets or peasants in the principal count. Identical parsed combat/economic profiles and soldier/engine combine; actual loadout variants can be distinct. No installed set of nine era-specific campaigns inferred.'}
for k in fields[2:-1]:
 vs=[r[k] for r in results]
 result[k]={'min':min(vs),'median':statistics.median(vs),'max':max(vs),'zero':vs.count(0)}
(output/'AUDIT.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result))
for r in sorted(results,key=lambda r:r['potential_distinct_total'])[:12]+[r for r in results if r['faction'] in ('england','france','castile','aragon','navarre','genoa','novgorod','alania','mixtec','tututepec','zapotecs','culhuacan','cholula')]:
 print(*[r[k] for k in fields[:-1]],sep='|')
