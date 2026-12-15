from pathlib import Path
import re,sys,hashlib,json
m,w=map(Path,sys.argv[1:]); d=m/'data';db=(d/'unit_models/battle_models.modeldb').read_text(encoding='latin1').splitlines()
paths=[]
for model in ('javelinmen','javelinmen_ug1','javelinmen_ug2'):
 q=[i for i,l in enumerate(db) if re.match(fr'^\d+ {model}\s',l,re.I)]
 assert len(q)==1, (model,q)
 i=q.pop()
 meshes=[re.search(r'(unit_models/.*?\.mesh)\s',l,re.I)[1] for l in db[i+1:i+5]]
 q=[i+j+5 for j,l in enumerate(db[i+5:i+67]) if re.fullmatch(r'\s*7 navarre\s*',l)]
 assert q
 z=q[0]
 skin=[re.search(r'(unit_(?:models|sprites)/.+)$',l.strip(),re.I)[1] for l in db[z+1:z+4]]
 assert all((d/p).is_file() and (d/p).stat().st_size>0 for p in meshes+skin),(model,[p for p in meshes+skin if not (d/p).is_file()])
 sp=d/skin[-1];pages=sorted(sp.parent.glob(sp.stem+'_*.texture'))
 assert pages and all(p.stat().st_size>0 for p in pages),model
 paths+=meshes+skin+[str(p.relative_to(d)) for p in pages]
assets={
 'ui/units/navarre/#Javelinmen.tga':'ui/units/navarre/#DLVA_Sig_navarre_Javelinmen.tga',
 'ui/unit_info/navarre/Javelinmen_info.tga':'ui/unit_info/navarre/DLVA_Sig_navarre_Javelinmen_info.tga'}
report=[]
for old,new in assets.items():
 b=(d/old).read_bytes()
 assert len(b)>18 and b[2] in (2,10) and int.from_bytes(b[12:14],'little')>0 and int.from_bytes(b[14:16],'little')>0
 assert not (d/new).exists();report.append(dict(source=old,target=new,sha256=hashlib.sha256(b).hexdigest()))
(w/'NAVARRE-ASSET-RECEIPT.json').write_text(json.dumps({'battle_paths':sorted(set(paths)), 'art':report},indent=2))
print('Model, texture, sprite and distant pages: '+str(len(set(paths)))+' exact paths.')
print('Two matching Navarre art copies eligible.')

