"""virgin_soil hidden resource for dlva_tech's contact epidemic (dlva_tech sets/clears it per region).
usage: python build_virgin_soil.py OUT
- EDB hidden_resources + virgin_soil (60 of 64).
- Every core wall/castle level (the 10 that carry the rich_res lines): population_growth_bonus -4 and happiness_bonus -3
  while the region has virgin_soil. Villages without walls get only dlva_tech's own garrison loss."""
import sys, os, re, json, hashlib
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
OUT = sys.argv[1]; P = '/export_descr_buildings.txt'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
edb = open(D + P, encoding='utf-8', errors='surrogateescape', newline='').read()
m = re.search(r'(?m)^hidden_resources[ \t]+([^\r\n]*)', edb); have = m.group(1).split()
if 'virgin_soil' in have: sys.exit('already declared')
if len(have) + 1 > 64: sys.exit('no hidden slot left')
edb = edb[:m.start()] + 'hidden_resources ' + ' '.join(have + ['virgin_soil']) + edb[m.end():]
n = 0
def add(mm):
    global n; n += 1
    ind, eol = mm.group(1), mm.group(3)
    return mm.group(0) + ind + 'population_growth_bonus bonus -4 requires hidden_resource virgin_soil' + eol + ind + 'happiness_bonus bonus -3 requires hidden_resource virgin_soil' + eol
edb = re.sub(r'(?m)^([ \t]+)(trade_base_income_bonus bonus \d+ requires hidden_resource rich_res_3)([ \t]*\r?\n)', add, edb)
if n != 10: sys.exit('expected 10 core levels, got %d' % n)
os.makedirs(OUT + '/data', exist_ok=True)
open(OUT + '/data' + P, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(edb)
json.dump({'base': {P: sha(D + P)}, 'new_files': [], 'report': {'hidden': len(have) + 1, 'core_levels': n}}, open(OUT + '/BASE.json', 'w'), indent=1)
print(json.load(open(OUT + '/BASE.json'))['report'])
