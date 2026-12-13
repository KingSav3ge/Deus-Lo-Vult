from pathlib import Path
import sys,os,re,json,subprocess,hashlib,time,uuid
mod,w=map(Path,sys.argv[1:]); d=mod/'data'; e=d/'export_descr_buildings.txt'
assert os.environ['COMPUTERNAME'].casefold()=='msi' and mod.name=='Deus_Lo_Vult_Ascendance_Beta_1180'
h=lambda b:hashlib.sha256(b).hexdigest()
function_receipt=w/'FULL-ROSTER-INSTALL-RECEIPT.json'
r=json.loads(function_receipt.read_text())
assert len(r['proposed'])==35 and len(r['held'])==9
old=e.read_bytes();assert h(old)==r['candidate']=='69404f3fbe4d06a768507c49f95f750888c5a03a625e2c89885d47551c62c680'
for k,v in r['inputs'].items():
 if k!='export_descr_buildings.txt':assert h((d/k).read_bytes())==v
txt=old.decode('latin1')
u='Turkish Horse Archers'
assert not any('cumans' in line and u in line and 'rcg_3' in line for line in txt.splitlines())
resources=set(re.search(r'(?m)^hidden_resources\s+([^\r\n]+)',txt)[1].split())
assert {'rcg_3','rcs_7'}<=resources
base=json.loads((w/'UNFILTERED-STARTER-SCREEN.json').read_text())['proposed']['cumans']
assert base['unit']==u and base['key']==['core_building','wooden_pallisade'] and len(base['regions'])==23
decl=(d/'world/maps/base/descr_regions.txt').read_text('latin1').splitlines()
hits={}
for reg in base['regions']:
 idx=[i for i,l in enumerate(decl) if l==reg];assert len(idx)==1
 flags=set(re.split(r'\s*,\s*',decl[idx[0]+6].strip()))
 hits[reg]=sorted(flags)
places=sorted(k for k,v in hits.items() if {'rcg_3','rcs_7'}<=set(v))
assert places==['Gelonus_Province','Idrae_Province','Ojum_Province','Sarbacum_Province']
assert re.search(r'(?m)^\s*recruit_pool\s+"Turkish Horse Archers"[^;\r\n]+[{,]\s*cumans,\s*[^}\r\n]*\}',txt)
assert not re.search(r'(?mi)^ *[;#]?.*Turkish Horse Archers.*cumans.*hidden_resource rcg_3',txt)
head=re.search(r'(?ms)^building core_building[ \t]*\r?\n.+?^\s*wooden_pallisade city requires[^\r\n]*\r?\n\s*\{\s*\r?\n[ \t]*capability[ \t]*\r?\n[ \t]*\{[ \t]*(\r?\n)',txt)
assert head
nl=head[1]
line='                recruit_pool "Turkish Horse Archers" 1 0.20 1 0 requires factions { cumans, } and hidden_resource rcg_3 and hidden_resource rcs_7'+nl
new=(txt[:head.end()]+line+txt[head.end():]).encode('latin1')
assert new.replace(line.encode('latin1'),b'',1)==old
assert new.splitlines().count(line.strip('\r\n').encode())==1
def closed():
 out=subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower()
 assert all(v not in out for v in (b'"m2ex.exe"',b'"medieval2.exe"',b'"kingdoms.exe"')),'Game running'
def sv():
 return {str(p.relative_to(mod)):h(p.read_bytes()) for p in (mod/'saves').rglob('*') if p.is_file()}
def write(data):
 t=e.with_name(e.name+'.cuman-'+uuid.uuid4().hex+'.tmp')
 try:
  with t.open('xb') as z:z.write(data);z.flush();os.fsync(z.fileno())
  os.replace(t,e)
 finally:
  if t.exists():t.unlink()
closed();saves=sv()
ts=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime());b=w/('rollback-cumans-'+ts)
b.mkdir();(b/e.name).write_bytes(old);assert h((b/e.name).read_bytes())==h(old)
try:
 closed();assert e.read_bytes()==old
 write(new);assert e.read_bytes()==new and sv()==saves
except BaseException:
 if e.is_file() and e.read_bytes()==new:write(old)
 raise
r['second_batch']={'before':h(old),'after':h(new),'utc':ts,'rollback':str(b),'opening_regions':places,'stock_cap':1,'replenishment':0.2,'save_hashes_unchanged':len(saves)}
r['proposed']['cumans']={**base,'regions':places,'gate':'and hidden_resource rcg_3 and hidden_resource rcs_7'}
r['held'].pop('cumans');r['opening_zero_after']=8;r['installed_sha_final']=h(new)
function_receipt.write_text(json.dumps(r,indent=2))
(b/'receipt.json').write_text(json.dumps(r['second_batch'],indent=2))
print(json.dumps(r['second_batch'],indent=2))
