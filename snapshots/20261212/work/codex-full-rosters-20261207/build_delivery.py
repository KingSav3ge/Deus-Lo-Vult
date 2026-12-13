import csv,json,sys
from pathlib import Path
w=Path(sys.argv[1])
rec=json.loads((w/'FULL-ROSTER-INSTALL-RECEIPT.json').read_text())
rows=list(csv.DictReader((w/'FULL-ROSTER-DISPOSITION.csv').open(encoding='utf-8-sig')))
assert len(rows)==156
with (w/'DLVA-1180-Roster-Pass.csv').open('w',encoding='utf-8-sig',newline='') as f:
 fields=('Faction','Culture','Starting settlements','Existing opening recruits (static)','Installed starter','Starter building','Recruitment condition','Preplaced roles','Owned signatures','Later army options (source only)','Matched opening peers','Pass disposition')
 out=csv.DictWriter(f,fieldnames=fields);out.writeheader()
 for r in rows:
  fct=r['faction']; k=rec['proposed'].get(fct,{})
  note='Installed; in-game access not yet verified' if k else (r['disposition'].capitalize())
  out.writerow(dict(zip(fields,(fct,r['culture'],r['settlements'],r['opening_units'],k.get('unit',''),'/'.join(k.get('key',[])),k.get('gate',''),r['preplaced_role'],r['owned_signatures'],r['later_path_examples'],r['mirror_peers'],note))))
print(len(rows),len(rec['proposed']),len(rec['held']))
