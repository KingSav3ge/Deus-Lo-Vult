prefix=(__import__('pathlib').Path(__file__).parent/'read_progression.py').read_text().split('\ndef render')[0]
exec(prefix)
asset_sources={}
for u,k in U.items():
 if not u.startswith('DLVA ') or len(p:=u.split(' ',2))<3:continue
 _,f,donor=p
 if f not in active or donor not in U or not own(f,u):continue
 t=U[donor];dic=k.get('dictionary','');don=t.get('dictionary','')
 if not dic.startswith('DLVA_Sig_') or not don:continue
 if any(k.get(z)!=t.get(z) for z in ['soldier','armour_ug_models','mount','category','class']):continue
 base=k['soldier'].split(',')[0].strip()
 issues=[]
 for name in dict.fromkeys([base]+[i.strip() for i in k.get('armour_ug_models','').split(',') if i.strip()]):
  if st:=art_model(f,name):issues.append(st)
 local={}
 for a,b,y in [('units','#'+don+'.tga','#'+dic+'.tga'),('unit_info',don+'_info.tga',dic+'_info.tga')]:
  for z in (f,F[f]):
   src=D/'ui'/a/z/b
   if src.is_file():
    raw=src.read_bytes()
    if len(raw)>18 and raw[2] in (2,10):
     dest=D/'ui'/a/f/y
     if not dest.is_file():local[str(dest.relative_to(D))]=(str(src.relative_to(D)),sha(raw))
     break
 print(f,u, len(local), ';'.join(issues),sep=' | ')
 if local and not issues and all(strings.get(dic+s,'').strip() for s in ('','_descr','_descr_short')):
  asset_sources[u]=local
print('---Levels---')
for f in ('aragon','abbasids','genoa','toulouse','novgorod','jerusalem','portugal','venice','perm','mordvins','mixtec','tututepec','mayans','miskito'):
 print(f, sorted(starts.get(f,{})), sep=': ')
 for unit in ['Woodsmen','Aztec Spear Throwers','Heavy Atlatl Warriors','Caucasian Mountaineers','Americas Spear Warriors','Americas Dart Throwers']:
  if unit in U and own(f,unit):
   x=U[unit];print(unit,roles(unit),cost(unit),x.get('ownership',''),assets(f,unit),'|'.join('/'.join(r[1]) for r in eligible_pools(f) if r[2]==unit)[:200])
(O/'ELIGIBLE-SIGNATURE-ART.json').write_text(json.dumps(asset_sources,indent=2))

