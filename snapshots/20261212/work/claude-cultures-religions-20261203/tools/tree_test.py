"""129th building tree launch test (also tests a temple tree for a new religion key).
Adds tree `dlva_tree_test` (religion shia, one cheap city level for the five Old World cultures) to whatever EDB is live,
adds its text lines, and copies the synagogue icons under the new level name. Patches the live files in place,
so it does not conflict with other stages; backs up first.
usage: python tree_test.py apply      (game closed)
       python tree_test.py rollback   (restores EDB + text from backup, deletes the copied icons)
"""
import sys, os, shutil, hashlib, json, subprocess, datetime, re
MOD = os.environ.get('MODDATA') or r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BK = os.path.join(HERE, 'tree-test-backup')
EDB = os.path.join(MOD, 'export_descr_buildings.txt')
TXT = os.path.join(MOD, 'text', 'export_buildings.txt')
CULTS = ['northern_european', 'southern_european', 'eastern_european', 'greek', 'middle_eastern']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def running():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    return any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex'))
TREE = '''building dlva_tree_test
{
    religion shia
    levels dlva_tree_test
    {
        dlva_tree_test city requires factions { northern_european, southern_european, eastern_european, greek, middle_eastern, }
        {
            capability
            {
                religion_level bonus 3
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
'''
TEXT = ('\r\n{dlva_tree_test}Tree Test Shrine\r\n'
        '{dlva_tree_test_desc}Test building for the 129th building tree. Pushes Shia Islam in the settlement.\r\n'
        '{dlva_tree_test_desc_short}Tree Test Shrine\r\n'
        '{dlva_tree_test_name}Tree Test Shrine\r\n')
def icons():
    for c in CULTS:
        d = os.path.join(MOD, 'ui', c, 'buildings')
        for suf in ('', '_CONSTRUCTED'):
            yield os.path.join(d, '#%s_synagogue%s.TGA' % (c, suf)), os.path.join(d, '#%s_dlva_tree_test%s.tga' % (c, suf.lower()))
if running(): sys.exit('game is running: close it first')
if sys.argv[1] == 'apply':
    t = open(EDB, encoding='utf-8', errors='surrogateescape', newline='').read()
    if 'building dlva_tree_test' in t: sys.exit('already applied')
    n = len(re.findall(r'^building\s', t, re.M))
    os.makedirs(BK, exist_ok=True)
    shutil.copy2(EDB, os.path.join(BK, 'export_descr_buildings.txt')); shutil.copy2(TXT, os.path.join(BK, 'export_buildings.txt'))
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.rstrip() + nl + nl + TREE.replace('\n', nl)
    open(EDB, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(t)
    raw = open(TXT, 'rb').read(); assert raw[:2] == b'\xff\xfe'
    open(TXT, 'wb').write(raw + TEXT.encode('utf-16-le'))
    made = []
    for src, dst in icons():
        if os.path.exists(src) and not os.path.exists(dst): shutil.copy2(src, dst); made.append(dst)
    json.dump({'icons': made, 'trees_before': n, 'edb_before': sha(os.path.join(BK, 'export_descr_buildings.txt')),
               'edb_after': sha(EDB), 'text_after': sha(TXT), 'time': datetime.datetime.now().isoformat()},
              open(os.path.join(BK, 'RECEIPT.json'), 'w'), indent=1)
    print('trees %d -> %d; EDB %s -> %s; %d icons' % (n, n + 1, sha(os.path.join(BK, 'export_descr_buildings.txt'))[:8], sha(EDB)[:8], len(made)))
elif sys.argv[1] == 'rollback':
    r = json.load(open(os.path.join(BK, 'RECEIPT.json')))
    if sha(EDB) == r['edb_after']: shutil.copy2(os.path.join(BK, 'export_descr_buildings.txt'), EDB)
    else:   # EDB changed since (later stages): cut just the test tree out
        t = open(EDB, encoding='utf-8', errors='surrogateescape', newline='').read()
        nl = chr(13) + chr(10) if chr(13) + chr(10) in t else chr(10)
        i = t.index('building dlva_tree_test'); j = re.compile(r'(?m)^\}').search(t, t.index('    plugins', i)).start()
        t = t[:i].rstrip() + nl + t[j + 1:].lstrip(chr(13) + chr(10))
        open(EDB, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(t)
    if sha(TXT) == r['text_after']: shutil.copy2(os.path.join(BK, 'export_buildings.txt'), TXT)
    else:
        raw = open(TXT, 'rb').read(); enc = TEXT.encode('utf-16-le')
        if enc in raw: open(TXT, 'wb').write(raw.replace(enc, b''))
    for p in r['icons']:
        if os.path.exists(p): os.remove(p)
    print('rolled back; EDB', sha(EDB)[:8])
