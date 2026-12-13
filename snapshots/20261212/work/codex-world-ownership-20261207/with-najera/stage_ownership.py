"""Rebase six independent historical transfers; always write only staging output."""
from pathlib import Path
from PIL import Image
from collections import Counter
import argparse,csv,difflib,hashlib,json,re
arg=argparse.ArgumentParser()
arg.add_argument("mod",type=Path)
arg.add_argument("previous_inventory",type=Path)
arg.add_argument("--source",type=Path,help="Explicit later candidate; validates unchanged transfer inputs and actor mechanics independently.")
arg.add_argument("--expect")
arg.add_argument("--output",type=Path,default=Path(__file__).resolve().parent)
a=arg.parse_args()
base=a.mod/'data/world/maps/base'
live=a.mod/'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
source=a.source or live
def sha(data): return hashlib.sha256(data).hexdigest()
def digest(p): return sha(p.read_bytes())
raw=source.read_bytes()
assert sha(raw)==(a.expect or '6b6656b347de9d44eb0122b417d195530fa5d1b66b23a9a4a017dbfa4ad48676')
assert a.expect or not a.source
assert digest(base/'map_regions.tga')=='c852610b877af5ee7b0550926a74cf9a1b74e587ba1036e1233877f5e68bbbec'
assert digest(base/'descr_regions.txt')=='bef23e99f2910304015daf82bae8206e1273be91c3d36a90a5d075029e016106'
old=raw.decode('latin1')
scene,sep,tail=old.partition('; >>>> start of regions section')
assert sep
nl='\r\n' if '\r\n' in scene else '\n'
moves=[
 ('Jiroft_Province','hormuz','kerman_seljuks'),
 ('Iguvium_Province','slave','holy_roman_empire'),
 ('Barce_Province','slave','ayyubids'),
 ('Darnis_Province','slave','ayyubids'),
 ('Split_Province','hungary','byzantine_empire'),
 ('Segida_Province','navarre','castile')
]
# Retain the original names, owning factions, traits, and armies for the three relocations.
reloc=[
 ('hormuz','Ali Hurmuzi',(3299,723),(3294,702),'Hormuz_Province',(128,128,64),18),
 ('slave','Benedictus',(2559,976),(2539,977),'Cosa_Province',(128,128,64),4),
 ('hungary','Barnabas',(2606,990),(2588,1025),'Zagreb_Province',(96,160,64),6)
]
# Cape commanders already have Ayyubid sub_faction IDs. Reaffiliate the existing local native actors.
affiliations=[
 ('Abu_Kathir',(2730,795)),
 ('Abu_Ndrah',(2755,799))
]
def blocks(s):
 fs=list(re.finditer(r'(?m)^faction (\w+),[^\r\n]+',s))
 return s[:fs[0].start()],{f[1]:s[f.start():fs[i+1].start() if i+1<len(fs) else len(s)] for i,f in enumerate(fs)}
def sites(s):
 for x in re.finditer(r'(?m)^settlement(?:[ \t]+castle)?[ \t]*\r?\n',s):
  end=re.search(r'(?m)^\}\r?$',s[x.end():])
  assert end
  y=x.end()+end.end()+1
  leaf=s[x.start():y]
  regs=re.findall(r'(?m)^\s*region[ \t]+(\w+)',leaf)
  assert len(regs)==1
  yield regs[0],x.start(),y,leaf
def owners(d):
 pairs=[(r[0],f) for f,p in d.items() for r in sites(p)]
 assert len(pairs)==len(dict(pairs))==950
 return dict(pairs)
def actor(s, who, xy):
 x,y=xy
 hits=list(re.finditer(r'(?m)^character[ \t]+(?:sub_faction \w+, )?'+re.escape(who)+r', general, male, age \d+, x '+str(x)+r', y '+str(y)+r'\r?\n',s))
 assert len(hits)==1,(who,xy,len(hits))
 p=hits[0]
 match=re.match(r'(?m)^(?:traits[^\r\n]*\r?\n)?(?:ancillaries[^\r\n]*\r?\n)?army\r?\n(?:unit[ \t][^\r\n]*\r?\n)+',s[p.end():])
 assert match
 y=p.end()+match.end()
 return p.start(),y,s[p.start():y]
def unitlist(s):return re.findall(r'(?m)^unit[ \t][^\r\n]*',s)
def actorlist(s):return re.findall(r'(?m)^character[ \t][^\r\n]*',s)
def caps(d): return {f:next(sites(p),(None,))[0] for f,p in d.items()}
pre,original=blocks(scene)
states=original.copy()
own0=owners(original)
caps0=caps(original)
site_payload={}
for region,oldowner,newowner in moves:
 assert own0[region]==oldowner and caps0[oldowner]!=region and caps0[newowner]
 k,x,y,fragment=next(row for row in sites(states[oldowner]) if row[0]==region)
 assert k==region
 site_payload[region]=fragment
 states[oldowner]=states[oldowner][:x]+states[oldowner][y:]
 _,_,end,_=list(sites(states[newowner]))[-1]
 states[newowner]=states[newowner][:end]+nl+fragment+states[newowner][end:]
data=list(csv.DictReader(a.previous_inventory.open(encoding='utf-8-sig',newline='')))
from ast import literal_eval
rows={r['name']:r for r in data}
im={k:Image.open(base/f'map_{k}.tga').convert('RGB') for k in ('regions','features','ground_types','heights')}
def px(k,x,y,scale=1):
 return im[k].getpixel((x*scale,im[k].height-1-y*scale))
expected_actors=Counter(actorlist(scene))
locations=[]
for faction,who,oldxy,newxy,land,ground,z in reloc:
 start,end,record=actor(states[faction],who,oldxy)
 x,y=newxy
 assert not re.search(r'\bx\s+'+str(x)+r',\s*y\s+'+str(y)+r'\b',old)
 assert not re.search(r'(?m)^\s*(?:watchtower|fort)\s+'+str(x)+r'\s+'+str(y)+r'\b',old)
 assert rows[land]['owner']==faction
 assert px('regions',x,y)==literal_eval(rows[land]['rgb'])
 assert px('features',x,y)==(0,0,0)
 assert px('ground_types',x,y,2)==ground and px('heights',x,y,2)==(z,z,z)
 original_text=f'x {oldxy[0]}, y {oldxy[1]}'
 replacement=f'x {newxy[0]}, y {newxy[1]}'
 assert record.count(original_text)==1
 changed=record.replace(original_text,replacement,1)
 states[faction]=states[faction][:start]+changed+states[faction][end:]
 expected_actors[actorlist(record)[0]]-=1
 expected_actors[actorlist(changed)[0]]+=1
 locations.append(dict(faction=faction,actor=who,from_xy=oldxy,to_xy=newxy,receiving_region=land,ground=ground,height=z))
aff=[]
for who, xy in affiliations:
 start,end,record=actor(states['slave'],who,xy)
 prefix='character\tsub_faction ayyubids, '
 assert record.startswith(prefix)
 changed='character\t'+record[len(prefix):]
 states['slave']=states['slave'][:start]+states['slave'][end:]
 target=states['ayyubids']
 at=re.search(r'(?m)^character_record\b',target).start()
 states['ayyubids']=target[:at]+changed+nl+target[at:]
 assert unitlist(record)==unitlist(changed)
 expected_actors[actorlist(record)[0]]-=1
 expected_actors[actorlist(changed)[0]]+=1
 aff.append(dict(from_faction='slave',to_faction='ayyubids',actor=who,xy=xy,preserved_unit_lines=unitlist(changed)))
assert actor(states['castile'],'Alvar',(2346,970))[2]==actor(original['castile'],'Alvar',(2346,970))[2]
assert caps0['navarre']=='Pamplona_Province' and caps0['castile']=='Burgos_Province'
own1=owners(states)
assert {r:(own0[r],own1[r]) for r in own0 if own0[r]!=own1[r]}=={r:(x,y) for r,x,y in moves}
assert caps(states)==caps0
for reg,oldowner,newowner in moves:
 assert next(r[3] for r in sites(states[newowner]) if r[0]==reg)==site_payload[reg]
changed_scope={'hormuz','kerman_seljuks','slave','holy_roman_empire','ayyubids','hungary','byzantine_empire','navarre','castile'}
assert {f for f in states if states[f]!=original[f]}==changed_scope
next_scene=pre+''.join(states.values())
assert Counter(unitlist(next_scene))==Counter(unitlist(scene))
assert Counter(actorlist(next_scene))==expected_actors
assert Counter(re.findall(r'(?m)^(?:character_record|relative)\b[^\r\n]*',next_scene))==Counter(re.findall(r'(?m)^(?:character_record|relative)\b[^\r\n]*',scene))
out=(next_scene+sep+tail).encode('latin1')
assert source.read_bytes()==raw
a.output.mkdir(parents=True,exist_ok=True)
dest=a.output/'descr_strat.OWNERSHIP-CANDIDATE.txt'
assert dest.resolve()!=source.resolve() and dest.resolve()!=live.resolve()
dest.write_bytes(out)
diff=b''.join(difflib.diff_bytes(difflib.unified_diff,raw.splitlines(keepends=True),out.splitlines(keepends=True),
    fromfile=b'live/descr_strat.txt',tofile=b'staging/descr_strat.txt',n=3))
(a.output/'WORLD-OWNERSHIP-REVIEW.diff').write_bytes(diff)
receipt=dict(status='STAGED_ONLY',before=sha(raw),candidate=sha(out),map_regions=digest(base/'map_regions.tga'),
             descr_regions=digest(base/'descr_regions.txt'),all_regions=len(own1),all_actor_rows=sum(expected_actors.values()),
             all_maiden_capital_orders_preserved=True,unit_rows_preserved=len(unitlist(scene)),
             explicit_transfers=[{'region':r,'before':x,'after':y} for r,x,y in moves],
             actor_relocations=locations,actor_reaffiliations=aff,
             same_owner_garrison_needed=['Jiroft_Province','Iguvium_Province','Split_Province'],
             owner_counts_before=dict(sorted(Counter(own0.values()).items())),
             owner_counts_after=dict(sorted(Counter(own1.values()).items())))
(a.output/'WORLD-OWNERSHIP-RECEIPT.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
print(receipt['candidate'],len(own1),len(unitlist(scene)),sum(expected_actors.values()),len(diff))

