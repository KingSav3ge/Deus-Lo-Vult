"""Regional culture tags stage (also the hidden-resource cap test).
usage: py -3.13 build_regional_tags.py OUT [regional-cultures-1180.csv]
- EDB: 9 group tags rcg_1..9 and 9 slot tags rcs_1..9 appended to the hidden_resources line (8 dead RTW/guild tags dropped,
  59 of the 64 allowed); a culture = its group tag AND its slot tag (codes in BASE.json; order = regional_cultures_list.py).
  OLD (pre-pair) notes below kept for history:
  test tree dlva_rc_test (one level, any culture, needs hidden_resource rc_check).
- descr_regions: each tagged region's resource line gets ", rc_<culture>, rc_check".
- text (root + english export_buildings) and icons (synagogue art) for the test building.
rc_check is declared LAST, far beyond the vanilla 64: if the Regional Culture Test building can be built in any of your
cities (and only there, not in an untagged region) the engine takes more than 64 hidden resources.
"""
import sys, os, re, csv, json, shutil, hashlib
LIVE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
OUT = sys.argv[1]; CSV = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'regional-cultures-1180.csv')
CR = chr(13) + chr(10)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
EDB_P, REG_P = '/export_descr_buildings.txt', '/world/maps/base/descr_regions.txt'
TXT_P = ['/text/export_buildings.txt', '/text/english/export_buildings.txt']
rows = [r for r in csv.DictReader(open(CSV, encoding='utf-8')) if r['rc']]
import importlib.util
spec = importlib.util.spec_from_file_location('rcmod', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'regional_cultures_list.py'))
rcmod = importlib.util.module_from_spec(spec); spec.loader.exec_module(rcmod)
order = [k for k in rcmod.RC]                     # geographic order; chunks of 9 share a group tag
code = {k: ('rcg_%d' % (i // 9 + 1), 'rcs_%d' % (i % 9 + 1)) for i, k in enumerate(order)}
tags = sorted({r['rc'] for r in rows})
missing = [k for k in tags if k not in code]
if missing: sys.exit('no code for ' + ', '.join(missing))
tag_of = {r['region']: ', '.join(code[r['rc']]) for r in rows}
DROP = ['sparta', 'rome', 'italy', 'woodsmens_guild', 'teutonic_knights_chapter_house', 'knights_of_santiago_chapter_house',
        'explorers_guild', 'swordsmiths_guild']   # declared, used by no region, no EDB condition and no script
base, new_files = {}, []
def out_write(rel, data, binary=False):
    p = OUT + '/data' + rel; os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(data) if binary else open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(data)

# EDB
EDB_SRC = os.environ.get('EDB_SRC') or (LIVE + EDB_P)   # e.g. a cultures stage EDB to stack on
edb = open(EDB_SRC, encoding='utf-8', errors='surrogateescape', newline='').read()
NL = CR if CR in edb else chr(10)
m = re.search(r'(?m)^hidden_resources[ \t]+([^\r\n]*)', edb)
have = m.group(1).split()
RETAG = any(t.startswith(('rcg_', 'rcs_')) for t in have)   # tags live: only (re)tag descr_regions, leave the EDB alone
for d in ([] if RETAG else DROP):
    if re.search(r'hidden_resource\s+%s\b' % d, edb): sys.exit('drop tag still used: ' + d)
groups = sorted({g for g, s in code.values()}, key=lambda x: int(x[4:])); slots = ['rcs_%d' % i for i in range(1, 10)]
decl = have if RETAG else [h for h in have if h not in DROP] + groups + slots
if len(decl) > 64: sys.exit('too many hidden resources: %d' % len(decl))
edb = edb[:m.start()] + 'hidden_resources ' + ' '.join(decl) + edb[m.end():]
cults = re.findall(r'(?m)^culture\s+(\w+)', open(LIVE + '/descr_cultures.txt', encoding='utf-8', errors='replace').read())
TREE = '''building dlva_rc_test
{
    levels dlva_rc_test
    {
        dlva_rc_test city requires factions { %s, } and hidden_resource rc_check
        {
            capability
            {
                happiness_bonus bonus 1
            }
            material wooden
            construction  1
            cost  100
            settlement_min village
            upgrades
            {
            }
        }
    }
    plugins
    {
    }
}
''' % ', '.join(cults)
if not RETAG: out_write(EDB_P, edb); base[EDB_P] = sha(LIVE + EDB_P)

# descr_regions
reg = open(LIVE + REG_P, encoding='utf-8', errors='surrogateescape', newline='').read()
lines = reg.splitlines(True); done = 0; i = 0
while i < len(lines):
    name = lines[i].strip()
    if name in tag_of and not lines[i].startswith((' ', chr(9))):
        for j in range(i + 1, min(i + 9, len(lines) - 1)):
            if re.match(r'^\s*\d+\s+\d+\s+\d+\s*$', lines[j]):
                k = j + 1; line = lines[k]; eol = line[len(line.rstrip(CR)):]
                body = line.rstrip(CR); ind = body[:len(body) - len(body.lstrip())]
                res = ', '.join(x.strip() for x in body.split(',') if x.strip() and not re.match(r'rc[gs]_\d+$', x.strip()))
                add = tag_of[name]
                lines[k] = ind + (add if res in ('', 'none') else res + ', ' + add) + eol; done += 1
                break
    i += 1
out_write(REG_P, ''.join(lines)); base[REG_P] = sha(LIVE + REG_P)

json.dump({'base': base, 'new_files': new_files,
           'report': {'retag_only': RETAG, 'hidden_before': len(have), 'hidden_after': len(decl), 'dropped': DROP, 'regional_cultures': len(tags),
                      'regions_tagged': done}, 'codes': {k: list(v) for k, v in code.items()}}, open(OUT + '/BASE.json', 'w'), indent=1)
print(json.dumps(json.load(open(OUT + '/BASE.json'))['report']))
