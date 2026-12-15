from pathlib import Path
import ast,csv,difflib,hashlib,json,re,sys
M,W=map(Path,sys.argv[1:]); S=M/'data/world/maps/campaign/imperial_campaign/descr_strat.txt'; src=S.read_bytes();h=lambda b:hashlib.sha256(b).hexdigest()
base=json.loads((W/'OPENING-FORCES-BASELINE.json').read_text())
assert h(src)==base['hashes']['descr_strat.txt']
for k,rel in [('export_descr_unit.txt','data/export_descr_unit.txt'),('export_units.txt','data/text/english/export_units.txt'),('descr_sm_factions.txt','data/descr_sm_factions.txt')]:
 assert h((M/rel).read_bytes())==base['hashes'][k]
text=src.decode('latin1');lines=text.splitlines(keepends=True)
rows=list(csv.DictReader((W/'PEASANT-REPLACEMENT-QUEUE.csv').open(encoding='utf-8-sig')))
stacks=list(csv.DictReader((W/'OPENING-STACKS.csv').open(encoding='utf-8-sig')))
sites={z['region']:z for z in csv.DictReader((W/'SETTLEMENT-GARRISON-DESIGN.csv').open(encoding='utf-8-sig'))}
fields={
 ('england','William Marshal','2359','1011'):'Levy Spearmen',
 ('almohads','Asad','2575','818'):'Berber Spearmen'}
garrisons={'Kent_Province':('england',1),'Konigsberg_Province':('poland',1),'Aksehir_Province':('rum',2)}
edu=(M/'data/export_descr_unit.txt').read_text('latin1')
e={}
for b in re.split(r'(?m)(?=^type[ \t])',edu):
 def get(k):
  m=re.search(r'(?m)^'+k+r'[ \t]+([^;\r\n]+)',b);return m[1].strip() if m else ''
 if k:=get('type'): e[k]={'owners':set(x.strip() for x in get('ownership').split(',')),'class':get('class'),'category':get('category'),'size':int(get('soldier').split(',')[1]) if ',' in get('soldier') and get('soldier').split(',')[1].strip().isdigit() else None,'cost_upkeep':tuple(int(t.strip()) for t in get('stat_cost').split(',')[1:3]) if get('stat_cost') else ()}
edits=[]
for r in rows:
 owner,region,actor=r['owner'],r['region'],r['actor']; coord=r['x'],r['y'];k=(owner,actor,*coord)
 if region in garrisons and owner==garrisons[region][0]:
  assert r['disposition']=='pilot eligible (staging only)'; kind='resident';new=r['exact_town_militia_candidate']
 elif k in fields:
  assert r['disposition']=='field';kind='field';new=fields[k];assert e[new]['class']=='spearmen'
 else:continue
 i=int(r['line'])-1;old=r['current_unit']; assert owner in e[new]['owners'] & e[old]['owners'] and e[new]['category']==e[old]['category']=='infantry'
 if kind=='resident':assert e[old]['size']==e[new]['size']
 pattern=r'^(\s*unit[ \t]+)'+re.escape(old)+r'([ \t]+exp[ \t]+0[ \t]+armour[ \t]+0[ \t]+weapon_lvl[ \t]+0[ \t]*(?:\r?\n)?)$'
 m=re.match(pattern,lines[i]);assert m,(i,lines[i])
 lines[i]=m[1]+new+m[2]
 edits.append(dict(line=i+1,context=kind,faction=owner,settlement=sites[region]['settlement'] if region else None,region=region or None,actor=actor,xy=list(map(int,coord)),old=old,new=new,soldiers_delta=e[new]['size']-e[old]['size'],recruitment_value_delta=e[new]['cost_upkeep'][0]-e[old]['cost_upkeep'][0],upkeep_delta=e[new]['cost_upkeep'][1]-e[old]['cost_upkeep'][1]))
assert len(edits)==6
assert {r:sum(z['region']==r for z in edits) for r in garrisons}=={r:v[1] for r,v in garrisons.items()}
out=''.join(lines); beforelines=text.splitlines(keepends=True)
changed=[i+1 for i,(a,b) in enumerate(zip(beforelines,lines)) if a!=b]
assert changed==[z['line'] for z in edits] and len(lines)==len(beforelines)
assert [x for x in beforelines if not re.match(r'^\s*unit\s',x)]==[x for x in lines if not re.match(r'^\s*unit\s',x)]
cand=out.encode('latin1');(W/'descr_strat.OPENING-FORCES-PILOT.txt').write_bytes(cand)
diff=''.join(difflib.unified_diff(text.splitlines(),out.splitlines(),fromfile='live/descr_strat.txt',tofile='review-only/descr_strat.txt',lineterm='\n',n=2)).replace('\n\n','\n')
# Write standard unified diff with newline preserved for each body line.
(W/'OPENING-FORCES-PILOT.diff').write_text(''.join(difflib.unified_diff(text.replace('\r\n','\n').splitlines(True),out.replace('\r\n','\n').splitlines(True),fromfile='live/descr_strat.txt',tofile='review-only/descr_strat.txt',n=2)),encoding='utf-8')
(W/'OPENING-FORCES-PILOT.json').write_text(json.dumps(dict(status='STAGED_NOT_INSTALLED',baseline_sha256=h(src),candidate_sha256=h(cand),edits=edits,verified=['exact six unit-line replacements','EDU ownership and infantry category','four resident companies keep nominal strength','same actor/coordinate/army lines and stack sizes','all factions/settlements/scripts untouched','no live writes'],holds=['same-receiver runtime QA and campaign lane coordination','not a complete tier or field-army rebalance','do not combine transparently with Jiroft candidate; rebase separately with both exact receipts']),indent=2),encoding='utf-8')
assert h(S.read_bytes())==h(src)
print(h(cand))
for z in edits:print(z)
