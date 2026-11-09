"""Pinned Americas map admission delta. Never installs or edits a receiver."""
from pathlib import Path
from io import BytesIO
import argparse,collections,json,re,hashlib
import numpy as np
from PIL import Image
from current_map_composite import replay,digest,sha,validate_plan,apply_operations,invert_operations
W=Path(__file__).resolve().parent
PLAN_SHA='ad661e1ea55e3cdffd71fc904d95aaec0f53a4b1ccc11a6474a34aa020fbcb15'
CONSUMER_SHA='7da9492634d61bd5d973dd40b30306eb7a45c6e449b03ff59b8153a2903c948e'
BASE='data/world/maps/base/'
CW='RUNTIME-REGION-CROSSWALK.json'
CAMPAIGNS=('imperial_campaign','Ascendance_Editing')
PASSIVE={f'data/world/maps/campaign/{c}/descr_regions_and_settlement_name_lookup.txt' for c in CAMPAIGNS}
CONSUMERS={'data/'+n for n in ['export_descr_buildings.txt','export_descr_character_traits.txt','export_descr_ancillaries.txt','export_descr_guilds.txt','export_descr_advice.txt']}
CONSUMERS|={f'data/world/maps/campaign/{c}/{n}' for c in CAMPAIGNS for n in ['campaign_script.txt','descr_events.txt','descr_mercenaries.txt','descr_win_conditions.txt']}
CONSUMERS|=PASSIVE

def require(ok,msg):
 if not ok:raise ValueError(msg)
def parse_defs(raw,rows):
 lines=raw.splitlines(keepends=True); names={r['region'] for r in rows if r['native_definition_ordinal'] is not None}; at=0; starts=[]
 require(all(not r['active'] for r in rows if r['native_definition_ordinal'] is None),'Active definition missing')
 for line in lines:
  txt=line.split(b';',1)[0].strip().decode('utf-8-sig')
  if line and not chr(line[0]).isspace() and txt:
   require(txt in names,'Unknown definition record '+txt);starts.append((at,txt))
  at+=len(line)
 require(len(starts)==len(names) and len({n for _,n in starts})==len(names),'Missing/duplicate definitions')
 result={};by={r['region']:r for r in rows}
 for i,(start,name) in enumerate(starts):
  end=starts[i+1][0] if i+1<len(starts) else len(raw); block=raw[start:end]
  tokens=[l.split(b';',1)[0].strip().decode('utf-8-sig') for l in block.splitlines()];tokens=[l for l in tokens if l and not l.startswith('legion:')]
  require(tokens[0]==name,'Definition parsing mismatch');r=by[name]
  require(r['native_definition_ordinal']==i+1,'Definition ordinal mismatch')
  if name=='Wasteland':require(len(tokens)==3 and tokens[1]=='wasteland','Wasteland grammar changed');rgb=tokens[2]
  else:
   require(len(tokens)==9,'Native grammar changed '+name);require(tokens[1]==r['settlement'],'Settlement identity mismatch');rgb=tokens[4]
  require(list(map(int,rgb.split()))==r['rgb'],'Definition RGB mismatch')
  result[name]={'source_offset':start,'bytes':end-start,'sha256':digest(block),'native_definition_ordinal':i+1}
 return result

def check_map(raw,rows):
 im=np.asarray(Image.open(BytesIO(raw)));require(im.shape==(1540,3400,3),'Unexpected map frame')
 packed=(im[:,:,0].astype('uint32')<<16)+(im[:,:,1].astype('uint32')<<8)+im[:,:,2];v,n=np.unique(packed,return_counts=True);hist=dict(zip(map(int,v),map(int,n)));cities=[];ports=[]
 for r in rows:
  rgb=r['rgb'];area=hist.get((rgb[0]<<16)+(rgb[1]<<8)+rgb[2],0)
  if r['active']:
   area+=bool(r['city_game_xy'])+len(r['ports_game_xy'])
   if r['city_game_xy']:
    x,y=r['city_game_xy'];require(0<=x<3400 and 0<=y<1540 and np.all(im[1539-y,x]==0),'Missing city marker');cities.append((x,y))
   for x,y in r['ports_game_xy']:
    require(0<=x<3400 and 0<=y<1540 and np.all(im[1539-y,x]==255),'Missing port marker');ports.append((x,y))
  else:require(area==0 and not r['city_game_xy'] and not r['ports_game_xy'],'Nonempty tombstone')
  require(area==r['candidate_tiles'],'Crosswalk area mismatch')
 require(len(set(cities))==len(cities)==int(np.all(im==0,axis=2).sum()),'City marker cardinality mismatch')
 require(len(set(ports))==len(ports)==int(np.all(im==255,axis=2).sum()),'Port marker cardinality mismatch')
 return [sum(r['active'] for r in rows),len(cities),len(ports)]

def inspect_consumers(manifest,root,retired_tokens):
 require(set(manifest['files'])==CONSUMERS,'Finite consumer inventory differs')
 token=re.compile(r'\b(?:'+'|'.join(map(re.escape,sorted(retired_tokens)))+r')\b');out={}
 for rel,pin in manifest['files'].items():
  p=root.get(rel) if isinstance(root,dict) else root/rel
  if pin.get('absent'):
   require(p is None if isinstance(root,dict) else not p.exists(),'Previously absent consumer appeared: '+rel);out[rel]={'status':'ABSENT_PINNED'};continue
  raw=p if isinstance(root,dict) else p.read_bytes();require(len(raw)==pin['bytes'] and digest(raw)==pin['sha256'],'Consumer fingerprint mismatch: '+rel)
  text=raw.decode('utf-16') if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else raw.decode('latin-1')
  hits=[{'line':i+1,'tokens':sorted(set(token.findall(line)))} for i,line in enumerate(text.splitlines()) if token.search(line.split(';',1)[0])]
  require(rel in PASSIVE or not hits,'Retired identity in active consumer: '+rel)
  out[rel]={'status':'PASSIVE_ALIASES_RETAINED' if rel in PASSIVE else 'NO_RETIRED_IDENTITIES','matches':hits,'sha256':pin['sha256']}
 return out

def build(plan_raw,source,receiver,consumer_raw):
 plan,consumers=load_pinned(plan_raw,consumer_raw)
 require(plan['selection']=='americas','Only Americas admission supported')
 require(sha(receiver/'BUILD-RECEIPT.json')==plan['receiver_receipt_sha256'],'Receiver receipt mismatch')
 buffers=replay(plan,source)
 # Source pin plus live identity binds all changed and unchanged map consumers.
 for rel,rec in {**plan['files'],**plan['guard_files']}.items():
  expected=rec.get('source_sha256',rec.get('sha256'));require(sha(receiver/rel)==expected,'Receiver map drift: '+rel)
 source_files={rel:(source/rel).read_bytes() for rel in set(plan['files'])|set(plan['guard_files'])}
 require(all(not (receiver/rel).exists() or (receiver/rel).is_file() for rel in CONSUMERS),'Nonregular consumer target')
 consumer_bytes={rel:((receiver/rel).read_bytes() if (receiver/rel).is_file() else None) for rel in CONSUMERS}
 return build_from_bytes(plan_raw,source_files,consumer_raw,consumer_bytes)

def load_pinned(plan_raw,consumer_raw):
 require(isinstance(plan_raw,bytes) and digest(plan_raw)==PLAN_SHA,'Americas plan pin mismatch')
 require(isinstance(consumer_raw,bytes) and digest(consumer_raw)==CONSUMER_SHA,'Consumer manifest pin mismatch')
 return json.loads(plan_raw),json.loads(consumer_raw)

def build_from_bytes(plan_raw,source_files,consumer_raw,consumer_bytes):
 """Portable builder adapter: exact pinned bytes in; candidate bytes plus admission out."""
 plan,consumers=load_pinned(plan_raw,consumer_raw)
 validate_plan(plan);require(plan['selection']=='americas','Only Americas admission supported');buffers={}
 require(set(source_files)==set(plan['files'])|set(plan['guard_files']),'Source byte inventory differs')
 for rel,rec in plan['guard_files'].items():
  raw=source_files[rel];require(len(raw)==rec['bytes'] and digest(raw)==rec['sha256'],'Guard fingerprint mismatch: '+rel)
 for rel,rec in plan['files'].items():
  raw=source_files[rel];require(len(raw)==rec['source_bytes'] and digest(raw)==rec['source_sha256'],'Source fingerprint mismatch: '+rel)
  post,ops=apply_operations(raw,rec['operations']);require(digest(post)==rec['postimage_sha256'] and ops==rec['operations'],'Postimage mismatch')
  require(invert_operations(post,ops)==raw,'Inverse mismatch');buffers[rel]=post
 before=json.loads(source_files[CW]);after=json.loads(buffers[CW]);old={r['index']:r for r in before};new={r['index']:r for r in after}
 require(len(old)==len(before) and set(old)==set(new) and len(after)==len(before),'Stable ID inventory differs')
 retired={i for g in plan['semantic_groups'] for i in g['retire']};require(len(retired)==64,'Americas retirement count differs')
 require({i for i in old if old[i]['active'] and not new[i]['active']}==retired,'Unexpected active transitions')
 for i in old:
  require(all(old[i].get(k)==new[i].get(k) for k in set(old[i])-{'active','candidate_tiles','city_game_xy','ports_game_xy'}),'Identity/owner/ordinal changed')
 rawdefs=source_files[BASE+'descr_regions.txt'];defs=parse_defs(rawdefs,before)
 counts=check_map(buffers[BASE+'map_regions.tga'],after);require(counts==[1618,1613,568],'Candidate counts differ')
 retired_tokens={old[i][k] for i in retired for k in ('region','settlement')}
 for c in CAMPAIGNS:
  rel=f'data/world/maps/campaign/{c}/descr_strat.txt';raw=buffers[rel];regions=re.findall(rb'(?m)^\s*region\s+([A-Za-z_][A-Za-z0-9_]*)\s*$',raw);keys=[k.decode() for k in regions]
  require(len(keys)==len(set(keys)),'Duplicate scenario settlement');require(set(keys)<={r['region'] for r in after if r['active']},'Scenario references inactive/unknown region')
  if c=='imperial_campaign':require(len(keys)==1613,'Imperial city count differs')
 consumer_report=inspect_consumers(consumers,consumer_bytes,retired_tokens)
 active=[{'stable_id':r['index'],'region':r['region'],'settlement':r['settlement'],'native_definition_ordinal':r['native_definition_ordinal'],'wasteland':r['wasteland']} for r in after if r['active']]
 tombstones=[{**r,'definition':defs.get(r['region']),'newly_retired':r['index'] in retired} for r in after if not r['active']]
 mapping=[{'retired_id':i,'retired_region':old[i]['region'],'keeper_id':g['keep'],'keeper_region':old[g['keep']]['region']} for g in plan['semantic_groups'] for i in g['retire']]
 outputs={rel:raw for rel,raw in buffers.items() if plan['files'][rel]['operations']};outputs[BASE+'descr_regions.txt']=rawdefs
 manifest={'schema':'dlva-americas-native-admission/1','counts':counts,'definition_count':len(defs),'active_definition_count':len(active),'tombstone_count':len(tombstones),'new_retirements':len(retired),'native_definitions_policy':'PRESERVE_ALL_ROWS_AND_ORDINALS_EXACT; inactive IDs have no map color/marker or scenario settlement','active_definitions':active,'tombstones':tombstones,'retirement_mapping':mapping,'finite_consumer_review':consumer_report,'definition_source_sha256':digest(rawdefs),'native_tested':False,'canonical_or_runtime_writes':0,'holds':['Native editor/compiler and campaign qualification required on complete assembled successor','Passive names preserved; no historical authority reassigned','Finite consumer closure only; any additional activated module requires its own admission']}
 return outputs,manifest

def main():
 p=argparse.ArgumentParser();p.add_argument('--plan',required=True);p.add_argument('--source',required=True);p.add_argument('--receiver',required=True);p.add_argument('--consumer-manifest',required=True);p.add_argument('--consumer-sha256',required=True);p.add_argument('--output-new');args=p.parse_args()
 require(sha(args.plan)==PLAN_SHA,'Americas plan pin mismatch');require(sha(args.consumer_manifest)==args.consumer_sha256,'Consumer manifest pin mismatch')
 outputs,manifest=build(Path(args.plan).read_bytes(),Path(args.source),Path(args.receiver),Path(args.consumer_manifest).read_bytes())
 manifest['plan_sha256']=PLAN_SHA;manifest['consumer_manifest_sha256']=args.consumer_sha256;manifest['files']={rel:{'bytes':len(raw),'sha256':digest(raw)} for rel,raw in outputs.items()}
 if args.output_new:
  out=Path(args.output_new).resolve();require(not out.exists() and out.parent.is_dir() and all(not out.is_relative_to(Path(r).resolve()) and not Path(r).resolve().is_relative_to(out) for r in [args.source,args.receiver]),'Output must be new isolated workspace directory')
  out.mkdir()
  for rel,raw in outputs.items():
   dest=out/rel;dest.parent.mkdir(parents=True,exist_ok=True)
   with dest.open('xb') as f:f.write(raw)
   require(sha(dest)==manifest['files'][rel]['sha256'],'Output readback mismatch')
  with (out/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2);f.write('\n')
 print(json.dumps({'status':'PASS','counts':manifest['counts'],'definitions':manifest['definition_count'],'tombstones':manifest['tombstone_count'],'new_retirements':64,'files':manifest['files'],'native_tested':False},indent=2))
if __name__=='__main__':main()
