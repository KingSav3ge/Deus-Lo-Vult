"""Add new DLVA units by cloning a donor record. Usage: python3 build_new_units.py <live data dir> <out data dir>
Ownership of each new unit = donor ownership intersected with the wanted factions (so every owner already has the donor's model textures).
EDB: each donor recruit_pool line is duplicated for the new unit, limited to the new owners. Text: UTF-16 export_units entries added.
Also refreshes the culture fix: ownership lines with middle_eastern get african and steppe."""
import re,sys,os,json,codecs
I,O=sys.argv[1].rstrip('/\\')+'/',sys.argv[2].rstrip('/\\')+'/'
NEW=[ # type, dictionary, donor, wanted owners (None = donor owners minus slave), stat tweaks, name, descr
 dict(t='Teulu',d='Teulu',donor='Armored Swordsmen',want=['wales'],name='Teulu',
  descr='The household warband of a Welsh prince: well-armed, mailed retainers sworn to their lord, who fight on foot or ride to battle with him.'),
 dict(t='Mesnaderos',d='Mesnaderos',donor='Mailed Knights',want=['aragon','navarre'],name='Mesnaderos',
  descr='Knights of the royal mesnada, the household host of the Aragonese and Navarrese kings. Paid and kept close by the crown, they are its most dependable heavy horse.'),
 dict(t='Mubarizun',d='Mubarizun',donor='Dismounted Ghulams',want=None,name='Mubarizun',
  stats={'stat_mental':(0,'+2')},
  descr='Champions who step out before the battle lines to challenge enemy heroes to single combat. Heavily armoured and fearless, their victories lift the whole army.'),
 dict(t='Heavy Atlatl Warriors',d='Heavy_Atlatl_Warriors',donor='Aztec Spear Throwers',want=None,name='Heavy Atlatl Warriors',
  stats={'stat_pri_armour':(1,'+2')},
  descr='Dart throwers in thick quilted cotton armour, fed by the chinampa harvests. Their atlatl darts strike hard, and they can hold their own when the lines close.'),
 dict(t='Bronze Axe Nobles',d='Bronze_Axe_Nobles',donor='Cuahchiqueh',want=None,name='Bronze Axe Nobles',
  stats={'stat_pri':(0,'+2')},
  descr='Nobles armed with tin-bronze axes, the finest metal weapons of the Americas. The bronze edge bites through quilted armour that turns obsidian.'),
 dict(t='Sinew-Backed Archers',d='Sinew_Backed_Archers',donor='Americas Bowmen',want=None,name='Sinew-Backed Archers',
  stats={'stat_pri':(0,'+1'),'stat_pri__range':(3,'+20')},
  descr='Woodland archers with sinew-backed bows, more powerful than simple self bows. Their arrows reach further and pierce deeper.'),
 dict(t='War Chief Guard',d='War_Chief_Guard',donor='Americas Veteran Warriors',want=None,name='War Chief Guard',
  stats={'stat_pri_armour':(1,'+2'),'stat_mental':(0,'+2')},
  descr='Proven warriors of a confederacy war chief, in wooden slat armour with heavy war clubs. They fight beside the chief and do not break easily.'),
 dict(t='Woodland Stalkers',d='Woodland_Stalkers',donor='Americas Dart Throwers',want=None,name='Woodland Stalkers',
  attrs=['hide_forest','hide_long_grass','can_withdraw'],
  descr='Skirmishers trained in deep-forest ambush. They lie hidden among trees and grass, strike, and vanish before a formed enemy can reach them.'),
]
# woodland units: nativeindian-culture factions only (read from live descr_sm_factions)
_cult={};_cur=None
for _l in open(I+'descr_sm_factions.txt',encoding='latin-1'):
    _w=_l.split(';')[0].split()
    if len(_w)>1 and _w[0]=='faction': _cur=_w[1].rstrip(',')
    elif len(_w)>1 and _w[0]=='culture' and _cur: _cult[_cur]=_w[1]
NATIVEINDIAN=sorted(f for f,c in _cult.items() if c=='nativeindian')
for u in NEW:
    if u['t'] in ('Sinew-Backed Archers','War Chief Guard','Woodland Stalkers'): u['want']=NATIVEINDIAN
edu=open(I+'export_descr_unit.txt',encoding='latin-1',newline='').read()
edb=open(I+'export_descr_buildings.txt',encoding='latin-1',newline='').read()
txt=open(I+'text/english/export_units.txt',encoding='utf-16',newline='').read()
nl='\r\n' if '\r\n' in edu else '\n'
recs={m.group(1).strip():(m.start(),m.end()) for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)',edu)}
rep={'units':[],'culture_fix':[]}
def num_adj(s,i,delta):
    parts=[p.strip() for p in s.split(',')]
    v=float(parts[i])+float(delta); parts[i]=str(int(v)) if v==int(v) else str(v)
    return ', '.join(parts)
blocks=[]
for u in NEW:
    assert u['t'] not in recs, u['t']+' exists'
    s,e=recs[u['donor']]; rec=edu[s:e]
    m=re.search(r'(?m)^ownership\s+(.+?)\s*$',rec); down=[x.strip() for x in m.group(1).split(',') if x.strip()]
    owners=[f for f in down if f!='slave' and (u['want'] is None or f in u['want'])]
    assert owners,u
    rec=re.sub(r'(?m)^type\s+.+$','type             '+u['t'],rec,count=1)
    rec=re.sub(r'(?m)^dictionary\s+\S+.*$','dictionary       %s      ; %s'%(u['d'],u['t']),rec,count=1)
    rec=re.sub(r'(?m)^ownership\s+.+?(\r?)$',lambda mm:'ownership        '+', '.join(owners)+mm.group(1),rec,count=1)
    for k in ('era 0','era 1','era 2'):
        rec=re.sub(r'(?m)^'+k+r'\s+.+?(\r?)$',lambda mm:k+'            '+', '.join(owners)+mm.group(1),rec)
    for key,(idx,delta) in u.get('stats',{}).items():
        line=key.split('__')[0]
        mm=re.search(r'(?m)^('+line+r'\s+)([^;\r\n]+?)(\s*(;[^\r\n]*)?)(\r?)$',rec)
        rec=rec[:mm.start()]+mm.group(1)+num_adj(mm.group(2),idx,delta)+mm.group(3)+mm.group(5)+rec[mm.end():]
    if u.get('attrs'):
        mm=re.search(r'(?m)^(attributes\s+)(.+?)(\r?)$',rec); have=[x.strip() for x in mm.group(2).split(',')]
        add=[a for a in u['attrs'] if a not in have]
        if add: rec=rec[:mm.start()]+mm.group(1)+', '.join(have+add)+mm.group(3)+rec[mm.end():]
    if not rec.endswith(nl+nl): rec=rec.rstrip('\r\n')+nl+nl
    blocks.append(rec); u['owners']=owners
    rep['units'].append(dict(type=u['t'],dictionary=u['d'],donor=u['donor'],owners=owners))
edu=edu.rstrip('\r\n')+nl+nl+''.join(blocks)
# culture fix on live
def cfix(mm):
    facs=[x.strip() for x in mm.group(2).split(',') if x.strip()]
    if 'middle_eastern' in facs:
        add=[c for c in ('african','steppe') if c not in facs]
        if add: rep['culture_fix'].append(add); return mm.group(1)+', '.join(facs+add)+mm.group(3)
    return mm.group(0)
edu=re.sub(r'(?m)^(ownership\s+)(.+?)(\r?)$',cfix,edu)
# EDB
lines=edb.split('\n'); out=[]; cnt={}
for ln in lines:
    out.append(ln)
    mm=re.match(r'(\s*recruit_pool\s+")([^"]+)(".*?requires\s+factions\s*\{)([^}]*)(\}.*)$',ln)
    if not mm: continue
    for u in NEW:
        if mm.group(2)!=u['donor']: continue
        facs=[x.strip() for x in mm.group(4).replace(',',' ').split()]
        keep=[f for f in facs if f in u['owners']]
        if not keep: continue
        out.append(mm.group(1)+u['t']+mm.group(3)+' '+', '.join(keep)+', '+mm.group(5))
        cnt[u['t']]=cnt.get(u['t'],0)+1
edb='\n'.join(out)
for u in NEW: assert cnt.get(u['t']),'no recruit line '+u['t']
rep['edb_lines']=cnt
# text
tnl='\r\n'
add=''.join('{%s}%s%s{%s_descr}%s%s{%s_descr_short}%s%s'%(u['d'],u['name'],tnl+tnl,u['d'],u['descr'],tnl+tnl,u['d'],u['descr'],tnl+tnl) for u in NEW)
for u in NEW: assert '{'+u['d']+'}' not in txt
txt=txt.rstrip('\r\n')+tnl+tnl+add
os.makedirs(O+'text/english',exist_ok=True)
open(O+'export_descr_unit.txt','w',encoding='latin-1',newline='').write(edu)
open(O+'export_descr_buildings.txt','w',encoding='latin-1',newline='').write(edb)
open(O+'text/english/export_units.txt','w',encoding='utf-16',newline='').write(txt)
json.dump(rep,open(O+'../NEW-UNITS-REPORT.json','w'),indent=1)
print(json.dumps(rep,indent=1))
