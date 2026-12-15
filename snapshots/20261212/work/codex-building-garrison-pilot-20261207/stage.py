import difflib, hashlib, json, re, sys
from pathlib import Path

work=Path(__file__).resolve().parent
game=Path(sys.argv[1])
mod=game/'mods'/'Deus_Lo_Vult_Ascendance_Beta_1180'
expected={
'strat':'f3a1e185fab0fd033c24f569c2db98e578a6220c9a4583aad9f0bf61e5f4178d',
'edu':'97794884dbfe895866b0130030424f50cd4afcbd44ead4c95ad3259671f307cf',
'edb':'5b7ead6082789e3e193d75eccab9e294f62df3968459fb0d5926d4b2f2300eff',
'realm':'8f63dc17455c133fe160cf895219ceb6bb53ba4b18417c300c96e91cb11218f7'}
files=dict(strat=mod/'data/world/maps/campaign/imperial_campaign/descr_strat.txt',
           edu=mod/'data/export_descr_unit.txt',edb=mod/'data/export_descr_buildings.txt',
           realm=game/'script/modules/dlva_realm.nut')
raw={k:v.read_bytes() for k,v in files.items()}
sha=lambda s:hashlib.sha256(s).hexdigest()
assert {k:sha(v) for k,v in raw.items()}==expected
units=dict((x.group(1).strip(),x.group()) for x in re.finditer(rb'(?ms)^type[ \t]+([^\r\n]+)(?:\r?\n).*?(?=^type[ \t]+|\Z)',raw['edu']))
lines=raw['strat'].splitlines(keepends=True)
staged=list(lines)
edb=raw['edb'].decode('cp1252',errors='replace')
site_data=[
("Canterbury","Kent_Province","england",(2347,1123),"Robert",1,["Town Militia","Town Militia","Archer Militia"],["Archer Militia","Spear Militia"],{"barracks":"town_watch"},"city"),
("Kerak","Karak_Province","jerusalem",(2958,775),"Arnolf",2,["Town Militia","Spear Militia","Crossbow Militia","Sergeant Spearmen"],["Crossbowmen"],{"castle_barracks":"garrison_quarters","missiles":"bowyer","core_castle_building":"castle"},"castle")]
for town,reg,faction,(x,y),name,n,base,extra,chains,kind in site_data:
    q=[i for i,line in enumerate(lines) if re.match(fr'^character\s+{name}, .*x\s+{x},\s*y\s+{y}\s*$'.encode(),line)]
    assert len(q)==1
    i=q[0]
    entries=[line for line in lines[:i] if re.match(rb'^faction[ \t]+',line)]
    assert re.match(fr'^faction\s+{faction},'.encode(),entries[-1]),entries[-1]
    for j in range(i+1,i+8):
        if lines[j].strip()==b'army': break
    else: raise AssertionError('no army')
    old=lines[j+1:j+1+n]
    assert all(re.match(rb'^unit\s+Peasants\s+exp 0 armour 0 weapon_lvl 0\s*$',u) for u in old)
    assert not lines[j+1+n].startswith(b'unit')
    start=[pos for pos,line in enumerate(lines) if line.strip()==f'region {reg}'.encode() and line.startswith(b'\t')]
    assert len(start)==1
    p=start[0]
    assert lines[p-3].strip()==(b'settlement castle' if kind=='castle' else b'settlement')
    seg=b''.join(lines[p:p+80]).split(b'\r\n}',1)[0].split(b'\n}',1)[0]
    for chain,level in chains.items():
        assert f'type {chain} {level}'.encode() in seg
        assert re.search(rf'(?ms)^building\s+{chain}\b[^\r\n]*\r?\n(?:(?!^building\s).)*?^\s*levels[^\r\n]*\b{level}\b',edb),(chain,level)
    for unit in set(base+extra):
        d=units[unit.encode()]
        owners=re.search(rb'(?m)^ownership[ \t]+([^\r\n]+)',d).group(1)
        assert faction.encode() in re.split(rb'\s*,\s*',owners)
        assert re.search(rb'(?m)^category[ \t]+infantry\b',d)
        assert not re.search(rb'\bis_peasant\b',d)
    prefix=re.match(rb'^(unit\s+)Peasants(\s+exp[^\r\n]*)(\r?\n)$',old[0])
    assert prefix
    staged[j+1:j+1+n]=[b''.join(prefix[1]+u.encode()+prefix[2]+prefix[3] for u in base)]+[b'']*(n-1)

old=raw['realm']
target=b'    foreach (st in settlements(f)) {'
start=old.index(b'local function militiaStep(f)')
pos=old.index(target,start)+len(target)
nl=b'\r\n' if old[pos:pos+2]==b'\r\n' else b'\n'
guard=(b'        if ("dlvaBuildingReservePilotOwns" in getroottable() && ::dlvaBuildingReservePilotOwns(st)) continue')
candidate={'strat':b''.join(staged),'realm':old[:pos]+nl+guard+old[pos:]}
diffs=[]
for k,s in candidate.items():
    nm=files[k].name
    (work/(nm+'.candidate')).write_bytes(s)
    diffs+=list(difflib.diff_bytes(difflib.unified_diff,raw[k].splitlines(keepends=True),s.splitlines(keepends=True),
               fromfile=('before/'+nm).encode(),tofile=('after/'+nm).encode()))
(work/'NATIVE-PILOT.diff').write_bytes(b''.join(diffs))
assert all(sha(files[k].read_bytes())==v for k,v in expected.items())
print(json.dumps({'inputs':expected,'candidates':{k:sha(v) for k,v in candidate.items()},'sites':[p[0] for p in site_data]},indent=2))
