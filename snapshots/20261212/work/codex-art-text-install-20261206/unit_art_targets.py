from pathlib import Path
import re,collections,json
m=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180')/'data'
e=(m/'export_descr_unit.txt').read_bytes().decode('latin1')
targets=set("Afarrr_Camel_Spearmens Bhevyhr Monaspa_Lancers Arabc_Gunners Arabguard Abbysini_Tribesmen Jihadawwi'a Abid_Al_Javelinmenn Yemani_Javelinmen Ahdath_Militiaa Bedouinspearmen Teulu Mesnaderos Mubarizun Heavy_Atlatl_Warriors Bronze_Axe_Nobles Sinew_Backed_Archers War_Chief_Guard Woodland_Stalkers".split())
u={}
for block in re.split(r'(?m)^type[ \t]+',e)[1:]:
 parts={}
 for ln in block.splitlines()[1:]:
  line=ln.split(';')[0].strip()
  ps=line.split(None,1)
  if len(ps)==2: parts[ps[0]]=ps[1]
 d=parts.get('dictionary')
 if d in targets: u[d]={'type':block.splitlines()[0].strip(),**{k:parts.get(k) for k in ('category','class','soldier','mount','stat_pri','stat_sec','stat_pri_armour','ownership','armour_ug_models')}}
for d in sorted(targets):
 paths={t:[f.relative_to(m).as_posix() for f in (m/'ui'/t).glob('*/'+('' if t=='unit_info' else '#')+d+('_info' if t=='unit_info' else '')+'.tga')] for t in ('units','unit_info')}
 print(d,json.dumps(u.get(d)), {k:len(v) for k,v in paths.items()})
 if d in u: u[d]['paths']=paths
(Path(__file__).parent/'UNIT-ART-TARGETS.json').write_text(json.dumps(u,indent=2),encoding='utf-8')