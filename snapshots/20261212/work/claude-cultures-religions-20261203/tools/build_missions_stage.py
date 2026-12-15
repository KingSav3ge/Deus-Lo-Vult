"""Missions stage: dlva_missions.nut (Reformation + colonial missions) with region lists from the regional culture table.
usage: py -3.13 build_missions_stage.py OUT [regional-cultures-1180.csv]"""
import sys, os, csv, json
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1]; CSV = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'regional-cultures-1180.csv')
PROT = {'high_german', 'low_german', 'czech', 'english', 'norse', 'sami', 'finnic', 'baltic'}
AMER = {'amazonian', 'caribbean', 'mississippian', 'subarctic', 'southwest', 'arctic', 'chibchan', 'eastern_woodlands', 'maya',
        'oaxacan', 'andean', 'pacific_nw', 'plains', 'nahua'}
rows = [r for r in csv.DictReader(open(CSV, encoding='utf-8')) if r['rc']]
used = {r['rc'] for r in rows}
for k in PROT | AMER:
    if k not in used: sys.exit('regional culture not in table: ' + k)
prot = sorted({r['region'] for r in rows if r['rc'] in PROT}); amer = sorted({r['region'] for r in rows if r['rc'] in AMER})
lst = lambda xs: '[' + ', '.join('"%s"' % x for x in xs) + ']'
t = open(os.path.join(HERE, 'script', 'dlva_missions.template.nut'), encoding='utf-8').read()
t = t.replace('/*PROTESTANT_ZONE*/[]', lst(prot)).replace('/*AMERICAS*/[]', lst(amer))
os.makedirs(OUT + '/game-script/modules', exist_ok=True)
open(OUT + '/game-script/modules/dlva_missions.nut', 'w', encoding='utf-8', newline='\n').write(t)
json.dump({'base': {}, 'new_files': [], 'report': {'protestant_zone': len(prot), 'americas': len(amer)}}, open(OUT + '/BASE.json', 'w'), indent=1)
print(json.load(open(OUT + '/BASE.json'))['report'])
