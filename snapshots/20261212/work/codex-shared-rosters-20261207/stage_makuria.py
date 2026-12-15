from pathlib import Path
import difflib,json,re,hashlib
W=Path(__file__).parent
G=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
M=G/'mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'
edb='export_descr_buildings.txt'
pre=(M/edb).read_bytes()
H=lambda x:hashlib.sha256(x).hexdigest()
assert H(pre)=='5b7ead6082789e3e193d75eccab9e294f62df3968459fb0d5926d4b2f2300eff'
t=pre.decode('cp1252')
sep='\r\n' if b'\r\n' in pre else '\n'
a=t.index('building barracks'+sep); b=t.index('        town_guard city ',a)
level=t[a:b]
assert 'town_watch city requires factions' in level
assert 'east_african' in level and 'and event_counter governor_present 1' in level
assert 'makuria' not in level
anchor='                recruit_pool "ME Town Militia"  1   0.5   4  0  requires factions { mongols, }  and region_religion tengriism 60   '+sep
assert level.count(anchor)==1
added='                recruit_pool "ME Spear Militia"  1   0.4   2  0  requires factions { makuria, }'+sep
after=(t[:a]+level.replace(anchor,anchor+added,1)+t[b:]).encode('cp1252')
assert after.replace(added.encode('ascii'),b'',1)==pre
u=(M/'export_descr_unit.txt').read_bytes().decode('cp1252')
block=re.search(r'(?ms)^type\s+ME Spear Militia[^\r\n]*\r?\n(.*?)(?=^type\s)',u)[1]
assert 'makuria' in re.search(r'(?m)^ownership\s+([^\r\n]+)',block)[1].split(', ')
assert 'is_peasant' not in block
assert 'ME_Spear_Militia' in block
f=(M/'descr_sm_factions.txt').read_bytes().decode('cp1252')
assert re.search(r'(?ms)^faction[ \t]+makuria\s+^culture[ \t]+east_african',f)
s=(M/'world/maps/campaign/imperial_campaign/descr_strat.txt').read_bytes().decode('cp1252')
faction=re.search(r'(?ms)^faction[ \t]+makuria,[^\r\n]+\r?\n(.*?)(?=^faction|\Z)',s)[1]
settlements=re.findall(r'(?ms)^settlement[^\r\n]*\r?\n(.*?)(?=^settlement|^character|^faction|\Z)',faction)
opened=[re.search(r'(?m)^\s*region[ \t]+(\w+)',x)[1] for x in settlements if re.search(r'(?m)^\s*type[ \t]+barracks[ \t]+town_watch\s*$',x)]
assert opened==['Dongola_Province','Tamania_Province','Primis_Province'],opened
files=[f'unit_models/_Units/ME_Light_Padded/me_spear_militia_lod{i}.mesh' for i in range(4)]+[f'unit_models/_Units/ME_Leather_Lamallae_Brigadine/me_spear_militia_ug1_lod{i}.mesh' for i in range(3)]+['unit_sprites/egypt_ME_Spear_Militia_sprite.spr','unit_sprites/egypt_ME_Spear_Militia_ug1_sprite.spr']
assets={}
for x in files:
 p=M/x if (M/x).is_file() else G/'data'/x
 assert p.is_file(), p
 assets[x]=dict(physical_source='mod' if p.is_relative_to(M) else 'installed game loose data; copy pending',size=p.stat().st_size,sha256=H(p.read_bytes()))
cards=['ui/units/makuria/#ME_Spear_Militia.tga','ui/unit_info/makuria/ME_Spear_Militia_info.tga']
for x in cards: assert (M/x).is_file(),x
stage=W/'stage-makuria-starter'/'data'
stage.mkdir(parents=True,exist_ok=True)
(stage/edb).write_bytes(after)
patch=''.join(difflib.unified_diff(t.splitlines(keepends=True),after.decode('cp1252').splitlines(keepends=True),'a/data/'+edb,'b/data/'+edb,n=4))
(W/'MAKURIA-STARTER.patch').write_bytes(patch.encode('cp1252'))
(W/'MAKURIA-STARTER-RECEIPT.json').write_text(json.dumps({'source live SHA256':H(pre),'candidate SHA256':H(after),'readback changed lines':1,'readback gate':'Town Watch, existing town minimum and governor-present condition unchanged','owners':['makuria'],'starter settlement source regions':opened,'base and upgrade donor requirements':assets,'cards verified':cards,'install status':'staged only; wait for exact local asset closure and reviewer'},indent=2),encoding='utf-8')
print('ok',opened,H(after),len(assets))

