import csv,json,sys,hashlib,shutil,pathlib
from pathlib import Path
mod,game,w,ro,wi=map(Path,sys.argv[1:]); d=mod/'data'; donor=game/'data'; src=w/'integrated'; asset_stage=w/'asset-stage'/'data'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def check(p,h):assert sha(p)==h, (p,h,sha(p))
receipt=json.loads((ro/'MAKURIA-STARTER-RECEIPT.json').read_text('utf-8-sig'))
assets=json.loads((w/'ASSET-STAGE-MANIFEST.json').read_text('utf-8'))
for rel,e in receipt['base and upgrade donor requirements'].items():
 if (d/rel).is_file():check(d/rel,e['sha256']);continue
 p=donor/rel;q=asset_stage/rel;check(p,e['sha256'])
 q.parent.mkdir(parents=True,exist_ok=True)
 if not q.exists():shutil.copyfile(p,q)
 check(q,e['sha256'])
 assets[rel]={'bytes':e['size'],'sha256':e['sha256'],'source':'local game data at exact relative path'}
for rel,e in assets.items():
 p=asset_stage/rel;check(p,e['sha256']);assert p.stat().st_size==e['bytes'];assert not (d/rel).exists()
assert all((d/rel).is_file() for rel in receipt['cards verified'])
newdb=ro/'stage-makuria-starter'/'data'/'export_descr_buildings.txt'
check(d/'export_descr_buildings.txt',receipt['source live SHA256']);check(newdb,receipt['candidate SHA256'])
live=d/'world/maps/campaign/imperial_campaign/descr_strat.txt'
check(live,'6b6656b347de9d44eb0122b417d195530fa5d1b66b23a9a4a017dbfa4ad48676')
final=src/'descr_strat.INTEGRATED-CANDIDATE.txt'
for rel,p in {'data/world/maps/campaign/imperial_campaign/descr_strat.txt':final,'data/export_descr_unit.txt':d/'export_descr_unit.txt','data/text/english/export_units.txt':d/'text/english/export_units.txt','data/descr_sm_factions.txt':d/'descr_sm_factions.txt'}.items():
 q=wi/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
staged_db=src/'export_descr_buildings.CANDIDATE.txt';shutil.copyfile(newdb,staged_db)
(w/'ASSET-STAGE-MANIFEST.json').write_text(json.dumps(assets,indent=2),encoding='utf-8')
print(json.dumps({'scene':sha(final),'edb':sha(staged_db),'donor_files':len(assets),'donor_bytes':sum(v['bytes'] for v in assets.values())},indent=2))
