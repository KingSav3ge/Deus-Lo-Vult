from pathlib import Path
import sys
exec((Path(__file__).parent/'read_progression.py').read_text().split('\ndef render')[0])
assert len(active)==158 
assert sha(inputs[EB])=='1a19c0327fec849ecc65ecfb4418cd73b934c4dedf97c9b9d68816e456ecb71b'
assert sha(inputs[EU])=='c2fe74896999d7955b751887d27fbf9a74252bcaabbac9a4a1dcc5666ed502a1'
assert sha(inputs[SB])=='a0e882077aa0bc9afe0d376e12d62d8159bfadbd395bb595268e6d65bb40e8d2'
alias=json.loads((O/'ELIGIBLE-SIGNATURE-ART.json').read_text())
valid_art={}
edlines=edb.splitlines(keepends=True)
newlines=collections.defaultdict(list);removed=set();changes=[];site_limits={}
neutral='Americas Spear Warriors'
pair=('mixtec','tututepec')
def paths(f,u):
 return [r for r in eligible_pools(f) if r[2]==u]
def sourced(f,u,source):
 rows=[r for r in paths(f,u) if r[1]==source and r[3]=={f}]
 assert len(rows)==1,(f,u,source,rows)
 return rows[0]
def append(f,u,where,vals,cond='',replaces=None,reason=''):
 assert where in insertions,(f,where)
 assert edlines[insertions[where]-1].strip()=='{'
 current=[r for r in native if r[1]==where and r[2]==u and (r[3] is None or {f,F[f]}&r[3])]
 assert not current,(u,f,where,current)
 if replaces is not None:removed.add(replaces)
 pos=insertions[where];nl='\r\n' if edlines[pos-1].endswith('\r\n') else '\n'
 newlines[pos].append('                recruit_pool "'+u+'" '+vals+' requires factions { '+f+', }'+(' '+cond if cond else '')+nl)
 changes.append(dict(faction=f,unit=u,key='/'.join(where),stock=vals,conditions=cond,prior_line=(replaces+1 if replaces is not None else None),opening_regions=sorted(starts[f].get(where,[])),reason=reason))
policies=[
 ('aragon','DLVA aragon Almughavars',('castle_barracks','drill_square'),('castle_barracks','garrison_quarters'),'1 0.30 2 0',False,'Earlier castle-based light infantry route; later trained stock unchanged.'),
 ('toulouse','DLVA toulouse Aventurier',('missiles','marksmans_range'),('missiles','archery_range'),'1 0.25 1 0',False,'One limited specialist slot before the final archery range.'),
 ('genoa','DLVA genoa Genoese Crossbowmen',('missiles','practice_range'),('port','shipwright'),'1 0.30 1 0',True,'Move the first slot to shipwrights; advanced range route remains.'),
 ('novgorod','DLVA novgorod Woodsmen',('castle_barracks','garrison_quarters'),('sea_trade','merchants_wharf'),'1 0.25 1 0',False,'Small commercial river-raiding branch alongside the castle path.')
]
for f,u,source,target,vals,move,reason in policies:
 assert u in alias and len(alias[u])==2 and own(f,u)
 r=sourced(f,u,source)
 assert (not r[4] or re.fullmatch(r'and region_religion \w+ \d+',r[4])),(u,r[4])
 append(f,u,target,vals,r[4],replaces=r[0] if move else None,reason=reason)
for f in ('perm','mordvins'):
 u='Woodsmen';k=('core_building','wooden_pallisade')
 assert own(f,u) and not paths(f,u) and not assets(f,u) and k in starts[f] and 0<len(starts[f][k])<=4
 assert not open_pools(f)
 append(f,u,k,'1 0.30 2 0',reason='Existing neutral woodland infantry, not Baltic-labelled troops.')
# Use the existing neutrally labelled regional line kit; do not add an Aztec-labelled unit or clone its stats.
a=U[neutral];b=U['Aztec Spearmen']
assert all(a.get(k)==b.get(k) for k in ('soldier','armour_ug_models','category','class','stat_pri','stat_pri_armour'))
own0=toks(a['ownership'])
assert not set(pair)&own0
assert all(r[3] is not None and not (set(pair)|{F[f] for f in pair})&r[3] for r in native if r[2]==neutral)
dic=a['dictionary'];old=b['dictionary']
assert all(strings.get(dic+s,'').strip() for s in ('','_descr','_descr_short'))
for f in pair:
 k=('core_building','wooden_pallisade')
 assert not open_pools(f) and k in starts[f] and 0<len(starts[f][k])<=3
 assert own(f,'Aztec Spearmen') and not assets(f,'Aztec Spearmen')
 for p,src,dst in [('units','#'+old+'.tga','#'+dic+'.tga'),('unit_info',old+'_info.tga',dic+'_info.tga')]:
  matching=[D/'ui'/p/o/src for o in (f,F[f])]
  donor=next(j for j in matching if j.is_file())
  raw=donor.read_bytes();assert raw[2] in (2,10)
  out=D/'ui'/p/f/dst
  if not out.exists():valid_art[str(out.relative_to(D))]=(str(donor.relative_to(D)),sha(raw))
 append(f,neutral,k,'1 0.30 2 0',reason='Neutral regional spear foundation; existing local spear assets, with the Aztec-named line unchanged.')
new_edu,n=re.subn(r'(?m)(^ownership[ \t]+[^\r\n]*)(?=\r?$)',lambda q:q[0],edu) # immutable anchor check below
rx=re.compile(r'(?ms)(^type[ \t]+Americas Spear Warriors[ \t]*\r?\n.*?^ownership[ \t]+)([^\r\n]+)')
def sub(q):
 assert toks(q[2])==own0
 return q[1]+q[2].rstrip()+', mixtec, tututepec'
new_edu,n=rx.subn(sub,edu);assert n==1
assert new_edu.replace(', mixtec, tututepec','',0)!=edu
changed=[(a,b) for a,b in zip(edu.splitlines(),new_edu.splitlines()) if a!=b]
assert len(changed)==1 and changed[0][1]==changed[0][0].rstrip()+', mixtec, tututepec'
# Keep all usable exact matching portrait/info aliases; no model or texture modifications in this pass.
for u,arr in alias.items():
 for dest,v in arr.items():
  assert dest not in valid_art;valid_art[dest]=v
new=''.join(''.join(newlines[i])+('' if i in removed else l) for i,l in enumerate(edlines))
nrows,_=collect(new)
assert len(nrows)==len(native)+len(changes)-len(removed)
role_stages=[]
for f in active:
 pools=eligible_pools(f,nrows)
 sig=[x for x in pools if x[2].startswith('DLVA '+f+' ')]
 early=[x for x in pools if x[1] in starts[f] and x[5]>0]
 relevant=[x for x in pools if roles(x[2]) in good_roles]
 extra=[x for x in changes if x['faction']==f]
 role_stages.append(dict(faction=f,culture=F[f],opening_roles='; '.join(sorted(set(roles(x[2]) for x in early if roles(x[2]) in good_roles)|{'line infantry' for x in extra if x['unit']==neutral})),later_roles='; '.join(sorted(set(roles(x[2]) for x in relevant if x not in early))),named_units_owned='; '.join(canon_unit(x) for x in dict.fromkeys(z[2] for z in sig)),named_recruitment_paths='; '.join('/'.join(z[1])+': '+canon_unit(z[2]) for z in sig),in_this_batch='; '.join(x['reason'] for x in extra)))
with (O/'DLVA-158-faction-progression.csv').open('w',encoding='utf-8-sig',newline='') as io:
 wr=csv.DictWriter(io,fieldnames=list(role_stages[0]));wr.writeheader();wr.writerows(role_stages)
(O/'export_descr_unit.candidate.txt').write_bytes(new_edu.encode('latin1'))
(O/'export_descr_buildings.candidate.txt').write_bytes(new.encode('latin1'))
for f,x,y in [('units',edu,new_edu),('buildings',edb,new)]:
 diff=''.join(difflib.unified_diff(x.splitlines(keepends=True),y.splitlines(keepends=True),fromfile='before/'+f,tofile='after/'+f))
 (O/(f+'.diff')).write_bytes(diff.encode('latin1'))
r={'inputs':{p:sha(b) for p,b in inputs.items()},'outputs':{EB:sha(new.encode('latin1')),EU:sha(new_edu.encode('latin1'))},'factions_reviewed':len(active),'recipe_changes':changes,'paths_removed':len(removed),'art':valid_art}
(O/'PROGRESSION-RECEIPT.json').write_text(json.dumps(r,indent=2))
print(json.dumps({k:v for k,v in r.items() if k!='art'}));print('Exact signature images',len(valid_art))
