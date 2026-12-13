from pathlib import Path
from collections import Counter,defaultdict
import sys,re,json,hashlib,csv
import numpy as np
from PIL import Image
M,W,C=map(Path,sys.argv[1:])
B=M/'data/world/maps/base'; P=M/'data/world/maps/campaign/imperial_campaign'; S=W.parent/'descr_strat.OWNERSHIP-CANDIDATE.txt'; D=B/'descr_regions.txt'; T=B/'map_regions.tga'; F=M/'data/descr_sm_factions.txt'
def hashf(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
def lex(line): return line.partition(';')[0].strip()
def strat(f):
 s=f.read_bytes().decode('latin1'); p=re.search(r'(?mi)^;.*\bstart of regions section\b',s)
 if not p: p=re.search(r'(?mi)^\s*faction_relationships\b',s)
 body=s[:p.start()] if p else s; rows=defaultdict(list); facs={}; order=[]; errors=[]; current=None; active=None
 for num,raw in enumerate(body.splitlines(),1):
  l=lex(raw)
  if not l:continue
  if g:=re.match(r'^faction\s+(\w+)',l):
   current=g[1]; order.append(current); facs.setdefault(current,{'dead':False,'capital':None,'line':num,'settlements':0});continue
  if l=='dead_until_resurrected' and current and active is None: facs[current]['dead']=True
  if re.fullmatch(r'settlement(?:\s+castle)?(?:\s*\{)?',l):
   assert active is None,(num,l); assert current,(num,l)
   active=[num,l.count('{'),l.count('{')>0,[]];continue
  if active is None:continue
  active[1]+=l.count('{')-l.count('}');active[2]|='{' in l
  if g:=re.fullmatch(r'region\s+(\S+)',l):active[3].append(g[1])
  if active[2] and active[1]==0:
   if len(active[3])!=1:errors.append([current,active[0],active[3]])
   else:
    reg=active[3][0];facs[current]['settlements']+=1;facs[current]['capital']=facs[current]['capital'] or reg;rows[reg].append({'owner':current,'strat_line':active[0]})
   active=None
 assert active is None
 return s,rows,facs,order,errors
text,ownership,facs,faction_order,parse_errors=strat(S)
defs=defaultdict(list); section='Unlabelled'; entry=None
for no,raw in enumerate(D.read_bytes().decode('latin1').splitlines(),1):
 if g:=re.match(r'^;\s+(\d+\.\s+\w.*)',raw):section=g[1].strip()
 l=lex(raw)
 if not l:continue
 if not raw[0].isspace():
  entry=[no,section,[]];defs[l].append(entry)
 else:
  assert entry,(no,l)
  entry[2].append(l)
R={}; odd=[]
for name,ds in defs.items():
 for no,sec,ls in ds:
  if ls and ls[0].startswith('legion:'):ls=ls[1:]
  pos=[i for i,l in enumerate(ls) if re.fullmatch(r'\d+\s+\d+\s+\d+',l)]
  if len(pos)!=1 or pos[0] not in (1,3):odd.append([name,no,pos]); continue
  i=pos[0]; rgb=tuple(map(int,ls[i].split()));assert all(0<=v<=255 for v in rgb)
  R[name]={'name':name,'definition_line':no,'section':sec,'settlement':ls[0],'creator':ls[1] if i==3 else '', 'rebels_subtype':ls[2] if i==3 else '', 'rgb':rgb, 'owner':ownership.get(name,[{}])[0].get('owner',''), 'strat_line':ownership.get(name,[{}])[0].get('strat_line','')}
im=Image.open(T);a=np.asarray(im.convert('RGB'),dtype=np.uint32); ids=(a[:,:,0]*65536+a[:,:,1]*256+a[:,:,2]);H,WIDTH=ids.shape
del a
uc,counts=np.unique(ids,return_counts=True);numpix=dict(zip(uc.tolist(),counts.tolist()))
def rgbid(t):return t[0]*65536+t[1]*256+t[2]
bycol=defaultdict(list)
for k,v in R.items():bycol[rgbid(v['rgb'])].append(k)
cities=defaultdict(list); ports=defaultdict(list); ambiguous=[]; orphan=[]
for code,dest,label in [(0,cities,'town'),(0xffffff,ports,'port')]:
 for y,x in np.argwhere(ids==code):
  n=set()
  for dx,dy in [(0,1),(0,-1),(1,0),(-1,0)]:
   xx,yy=int(x)+dx,int(y)+dy
   if 0<=xx<WIDTH and 0<=yy<H and int(ids[yy,xx]) in bycol: n.update(bycol[int(ids[yy,xx])])
  xyz=[int(x),int(H-1-y)]; batch=[label,*xyz,sorted(n)]
  if len(n)>1:ambiguous.append(batch)
  if not n:orphan.append(batch)
  for k in n:dest[k].append(xyz)
listed=set(re.findall(r'(?m)^\s*faction\s+(\w+)(?:\s*,[^\r\n;]+)?[ \t]*(?:;[^\r\n]*)?$',F.read_text('latin1')))
L=M/'data/text/english/imperial_campaign_regions_and_settlement_names.txt'
labels=dict(re.findall(r'(?m)^\{([^}\r\n]+)\}([^\r\n]*)',L.read_bytes().decode('utf-16')))
for r in R.values():
 r['settlement_display']=labels.get(r['settlement'],r['settlement']).strip()
 r['region_display']=labels.get(r['name'],r['name']).strip()
 k=r['name']; r['pixels']=numpix.get(rgbid(r['rgb']),0);r['city_marks']=len(cities[k]);r['port_marks']=len(ports[k]);r['city_xy']=';'.join(f'{x},{y}' for x,y in cities[k]);r['port_xy']=';'.join(f'{x},{y}' for x,y in ports[k])
 r['class']='map_only' if not r['owner'] and not r['city_marks'] and r['pixels'] else 'no_map_color' if not r['pixels'] else 'city_without_owner' if not r['owner'] else 'owned_no_city' if not r['city_marks'] else 'independents' if r['owner']=='slave' else 'faction'
liveowners=dict(Counter(row['owner'] for rr in ownership.values() for row in rr))
plans=[]
for path in C.glob('stage-*/MOVES.json'):
 o=json.loads(path.read_text('utf-8'))
 for move in o.get('moves',[]):
  if not isinstance(move,dict) or not {'region','to'}<=move.keys(): continue
  k=move['region']; actual=R.get(k,{}).get('owner','');expect=move['to']
  plans.append({'receipt':path.parent.name,'region':k,'settlement':move.get('settlement',''),'planned_owner':expect,'live_owner':actual,'status':'matches' if actual==expect else 'live_region_missing' if k not in R else 'owner_differs','city_marks':len(cities[k])})
occupied=[r for r in R.values() if r['owner']]
summary={'hashes':{f.name:hashf(f) for f in (S,D,T,F,L)},'map_size':[WIDTH,H],'active_rows':sum(map(len,ownership.values())),'definitions':len(defs),'described_rows':len(R),'class':dict(Counter(r['class'] for r in R.values())),'open_factions_with_territory':sum(f!='slave' and bool(n) for f,n in liveowners.items()),'owners':liveowners,'faction_state':facs,'defined_faction_ids':len(listed),'duplicate_faction_sections':[x for x,n in Counter(faction_order).items() if n>1], 'unrecognized_owners':sorted(set(ownership[k][0]['owner'] for k in ownership)-listed),'duplicate_definition':[k for k,v in defs.items() if len(v)>1],'duplicate_strat_regions':{k:v for k,v in ownership.items() if len(v)>1},'duplicate_colours':[v for v in bycol.values() if len(v)>1],'unparsed_definitions':odd,'settlement_parse_errors':parse_errors,'strat_regions_without_definition':sorted(set(ownership)-set(R)), 'unassigned_city_rows':[r['name'] for r in R.values() if r['class']=='city_without_owner'],'owned_no_cities':[r['name'] for r in occupied if not r['city_marks']],'owned_duplicate_cities':[r['name'] for r in occupied if r['city_marks']>1],'missing_colours':[r['name'] for r in R.values() if not r['pixels']],'unlisted_raster_colours':[(f'{u:06x}',n) for u,n in numpix.items() if u not in bycol], 'ambiguous_marks':ambiguous,'orphan_marks':orphan, 'active_dead_with_settlements':[f for f,v in facs.items() if v['dead'] and v['settlements']], 'plan_receipts':len(plans),'plan_discrepancies':[p for p in plans if p['status']!='matches'],'creator_not_owner_count':sum(bool(r['creator']) and r['creator']!=r['owner'] for r in occupied),'creator_not_owner_non_slave':sum(bool(r['creator']) and r['creator']!=r['owner'] and r['owner']!='slave' for r in occupied)}
for name,rows in [('REGION-OWNERSHIP.csv',R.values()),('CLAUDE-OWNERSHIP-COMPARISON.csv',plans)]:
 rows=list(rows)
 if rows:
  with (W/name).open('w',newline='',encoding='utf-8-sig') as f:
   z=csv.DictWriter(f,fieldnames=list(rows[0]));z.writeheader();z.writerows(rows)
(W/'OWNERSHIP-BASELINE.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k not in ('faction_state','owners','ambiguous_marks','orphan_marks')},indent=1))
print('ambiguous',len(ambiguous),ambiguous[:12]);print('orphan',len(orphan),orphan[:12])

