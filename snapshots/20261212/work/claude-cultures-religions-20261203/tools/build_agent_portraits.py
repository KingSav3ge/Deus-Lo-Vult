"""Stopgap young agent portraits for cultures the log reports missing (new files only; art chat to replace).
usage: python build_agent_portraits.py OUT"""
import sys, os, json, shutil
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
V = r'C:\Users\ian_c\Documents\DLVA\tests\native-20261113-installed650-01\game\data'
OUT = sys.argv[1]
PLAN = [  # (culture, folder, source culture) - nearest culture that has the folder
    ('middle_eastern', 'witches', 'southern_european'), ('middle_eastern', 'inquisitors', 'southern_european'), ('middle_eastern', 'heretics', 'greek'),
    ('mesoamerican', 'witches', 'southern_european'), ('mesoamerican', 'inquisitors', 'southern_european'),
    ('mesoamerican', 'heretics', 'southern_european'), ('mesoamerican', 'princesses', 'southern_european'),
    ('greek', 'witches', 'southern_european'), ('greek', 'inquisitors', 'eastern_european'),
    ('eastern_european', 'witches', 'southern_european'), ('eastern_european', 'heretics', 'greek'),
]
new, rows = [], []
for c, f, s in PLAN:
    src = None
    for root in (D, V):
        p = os.path.join(root, 'ui', s, 'portraits', 'portraits', 'young', f)
        if os.path.isdir(p): src = p; break
    if src is None: sys.exit('no source for %s %s from %s' % (c, f, s))
    if os.path.isdir(os.path.join(D, 'ui', c, 'portraits', 'portraits', 'young', f)): continue
    n = 0
    for fn in sorted(os.listdir(src)):
        rel = '/ui/%s/portraits/portraits/young/%s/%s' % (c, f, fn)
        os.makedirs(os.path.dirname(OUT + '/data' + rel), exist_ok=True); shutil.copy2(os.path.join(src, fn), OUT + '/data' + rel); new.append(rel); n += 1
    rows.append('%s young %s: %d files cloned from %s (stopgap)' % (c, f, n, s))
json.dump({'base': {}, 'new_files': new, 'report': rows}, open(OUT + '/BASE.json', 'w'), indent=1)
open(OUT + '/ART-REQUEST.txt', 'w').write('Young agent portraits needed (currently stopgap clones):\n' + '\n'.join(rows) + '\n')
print(len(new), 'files'); print('\n'.join(rows))
