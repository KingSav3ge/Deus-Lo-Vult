from pathlib import Path
import collections,difflib,hashlib,json,re,sys,subprocess,os,time,uuid
D,old=map(Path,sys.argv[1:3])
out=old.parent/'codex-roster-regional-20261207'
h=lambda b: hashlib.sha256(b).hexdigest()
prev=json.loads((old/'WIDER-ROSTER-INSTALL-RECEIPT.json').read_text())
E,B='export_descr_unit.txt','export_descr_buildings.txt'
names={**prev['inputs'],**prev['outputs']}
before={k:(D/k).read_bytes() for k in names}
assert {k:h(v) for k,v in before.items()}==names,'Live campaign files no longer match the prior roster checkpoint'
assert prev['status']=='installed'
edu=before[E].decode('latin1');edb=before[B].decode('latin1')
scene=before['world/maps/campaign/imperial_campaign/descr_strat.txt'].decode('latin1')
units={m[1].strip():m[0] for m in re.finditer(r'(?ms)^type[ \t]+([^\r\n]+)\r?\n.*?(?=^type[ \t]|\Z)',edu)}
def field(u,k):
 return re.search(r'(?m)^'+k+r'[ \t]+([^;\r\n]+)',units[u])[1].strip()
def owners(u): return set(re.findall(r'[\w]+',field(u,'ownership')))
base='wooden_pallisade';mid='wooden_wall';high='stone_wall'
spear='Americas Spear Warriors'; bow='Americas Bowmen'; dart='Americas Dart Throwers'; club='Americas Club Warriors'
# Small initial stocks; troops unlocked by different civic upgrade paths rather than blanket counters.
rules=[
 ('alania','Eri Militia',base,'1 0.30 2 0','Existing affordable Caucasus militia; no high-tier cavalry acceleration.'),
 ('zapotecs',spear,base,'1 0.35 2 0','Shared regional spear foundation.'),
 ('culhuacan',spear,base,'1 0.30 2 0','Shared regional spear foundation.'),
 ('cholula',spear,base,'1 0.25 2 0','Shared regional spear foundation.'),
 ('zapotecs',bow,mid,'1 0.25 1 0','Defensive bow option after civic upgrade; no earlier dart or assault branch.'),
 ('culhuacan',spear,mid,'1 0.50 3 0','More sustainable spear line; no earlier missile branch.'),
 ('cholula',club,high,'1 0.35 2 0','Later, deeper assault infantry option; no early long-range unlock.'),
 ('mixtec',dart,mid,'1 0.25 1 0','Limited close-range skirmish option after civic upgrade, not an opening elite.'),
 ('tututepec',club,mid,'1 0.20 1 0','Earlier but smaller assault contingent, no parallel ranged unlock.')
]
donors={spear:'Aztec Spearmen',bow:'Aztec Archers',dart:'Aztec Spear Throwers',club:'Aztec Warriors'}
addown=collections.defaultdict(set)
assets={}; stages=collections.defaultdict(list)
def art(f,u):
 dic=field(u,'dictionary')
 return [Path('ui/units')/f/('#'+dic+'.tga'),Path('ui/unit_info')/f/(dic+'_info.tga')]
for f,u,level,stock,design in rules:
 faction=re.search(r'(?ms)^faction[ \t]+'+f+r'(?:,|\s).*?(?=^faction[ \t]|\Z)',scene)
 assert faction and re.search(r'(?m)^\s*type[ \t]+core_building[ \t]+wooden_pallisade\b',faction[0]),f
 if u not in donors:
  assert f in owners(u) and all((D/p).is_file() for p in art(f,u))
 else:
  donor=donors[u]
  assert f in owners(donor)
  for k in ('soldier','armour_ug_models','category','class','stat_pri','stat_pri_armour','stat_cost'):
   assert field(u,k)==field(donor,k),(u,k)
  if f not in owners(u):
   addown[u].add(f)
  for target,source in zip(art(f,u),art(f,donor)):
   raw=(D/source).read_bytes()
   assert len(raw)>18 and raw[2] in (2,10)
   if not (D/target).exists():assets[str(target)]=(str(source),h(raw))
   else:assert (D/target).read_bytes()==raw,(f,u,target)
 stages[level].append((f,u,stock))
# Neutral units have only explicit faction gates; no accidental older pools from granting ownership.
culture={'alania':'greek','zapotecs':'mesoamerican','culhuacan':'mesoamerican','cholula':'mesoamerican','mixtec':'mesoamerican','tututepec':'mesoamerican'}
for u,fs in addown.items():
 for l in edb.splitlines():
  if not re.match(r'^\s*recruit_pool "'+re.escape(u)+r'" ',l):continue
  m=re.search(r'requires factions \{([^}]+)\}',l)
  assert m and not (fs|{culture[f] for f in fs})&set(re.findall(r'\w+',m[1])),(u,l)
 oldline=re.search(r'(?m)^ownership[ \t]+[^\r\n]+',units[u])[0]
 newblock=units[u].replace(oldline,oldline.rstrip()+', '+', '.join(sorted(fs)),1)
 assert edu.count(units[u])==1
 edu=edu.replace(units[u],newblock,1)
tree=re.search(r'(?ms)^building core_building\b.*?(?=^building\s|\Z)',edb)[0]
newtree=tree
for level,changes in stages.items():
 rx=re.compile(r'(?m)^([ \t]+'+level+r'[ \t]+city\b[^\r\n]*\r?\n[ \t]*\{\r?\n[ \t]*capability[ \t]*\r?\n[ \t]*\{(\r?\n))')
 m=rx.search(newtree);assert m,(level,newtree[:2400])
 end=re.search(r'(?m)^[ \t]*\}',newtree[m.end():]).start()+m.end()
 capability=newtree[m.end():end]
 for f,u,_ in changes:
  assert not any(('recruit_pool "'+u+'"' in l and (not (q:=re.search(r'requires factions \{([^}]+)\}',l)) or {f,culture[f]}&set(re.findall(r'\w+',q[1])))) for l in capability.splitlines()),(f,u,level)
 rows=''.join(f'                recruit_pool "{u}" {stock} requires factions {{ {f}, }}'+m[2] for f,u,stock in changes)
 newtree=newtree[:m.end()]+rows+newtree[m.end():]
edb_new=edb.replace(tree,newtree,1)
after={E:edu.encode('latin1'),B:edb_new.encode('latin1')}
for k,expected in ((E,len(addown)),(B,len(rules))):
 delta=list(difflib.unified_diff(before[k].decode('latin1').splitlines(),after[k].decode('latin1').splitlines()))
 added=[l[1:] for l in delta if l.startswith('+') and not l.startswith('+++')]
 deleted=[l[1:] for l in delta if l.startswith('-') and not l.startswith('---')]
 assert len(added)==expected and len(deleted)==(expected if k==E else 0)
 assert all(l.startswith('ownership') if k==E else l.strip().startswith('recruit_pool') for l in added)
 out.mkdir(exist_ok=True)
 (out/(k+'.candidate')).write_bytes(after[k])
 (out/(k+'.diff')).write_text('\n'.join(delta)+'\n',encoding='utf8')
r={'inputs':names,'outputs':{k:h(v) for k,v in after.items()},'rules':rules,'ownership':{k:sorted(v) for k,v in addown.items()},'art':assets}
(out/'STAGE.json').write_text(json.dumps(r,indent=2),encoding='utf8')
print('STAGED',len(rules),'recipes',len(assets),'art files',r['outputs'])
if '--install' not in sys.argv:sys.exit(0)
def closed():
 q=subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower()
 assert not any(v in q for v in (b'"m2ex.exe"',b'"medieval2.exe"',b'"kingdoms.exe"')),'Game still running; no install'
def put(p,blob,new=False):
 assert p.resolve().is_relative_to(D.resolve())
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_name(p.name+'.dlva-'+uuid.uuid4().hex+'.tmp')
 try:
  with tmp.open('xb') as f:f.write(blob);f.flush();os.fsync(f.fileno())
  (os.rename if new else os.replace)(tmp,p)
 finally:
  if tmp.exists():tmp.unlink()
def saves():
 return {str(p):h(p.read_bytes()) for p in (D.parent/'saves').rglob('*') if p.is_file()}
closed()
assert all(h((D/k).read_bytes())==v for k,v in names.items())
snap=saves();artbytes={k:(D/src).read_bytes() for k,(src,digest) in assets.items()}
assert all(h(v)==assets[k][1] and not (D/k).exists() for k,v in artbytes.items())
rollback=out/('rollback-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime()));rollback.mkdir()
for k in after:(rollback/k).write_bytes(before[k]);assert (rollback/k).read_bytes()==before[k]
writes={**artbytes,**after};done=[]
try:
 for k,v in writes.items():
  if k in after:closed();assert (D/k).read_bytes()==before[k]
  put(D/k,v,k not in after);done.append(k)
 assert all((D/k).read_bytes()==v for k,v in writes.items())
 assert saves()==snap and all(h((D/k).read_bytes())==v for k,v in names.items() if k not in after)
 r.update(status='installed',rollback=str(rollback),saves_unchanged=len(snap),runtime='not run')
 (out/'INSTALL.json').write_text(json.dumps(r,indent=2),encoding='utf8')
except BaseException:
 for k in reversed(done):
  p=D/k
  if p.is_file() and p.read_bytes()==writes[k]:
   if k in after:put(p,before[k])
   else:p.unlink()
 raise
print('INSTALLED',len(rules),'recruitment recipes;',len(assets),'art files;',len(snap),'saves unchanged')
