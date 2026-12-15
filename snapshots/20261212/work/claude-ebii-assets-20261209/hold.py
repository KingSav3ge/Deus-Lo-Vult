"""Copy the shortlisted EBII art into holding-needs-EB-permission/ (work folder only, never the mod) and list every file. py -3.13 hold.py"""
import os, re, csv, glob, shutil, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'roundtrip'))
from roundtrip import parse, rd
E = r'C:\Users\ian_c\Documents\DLVA\Sources\ebii\data'; H = os.path.join(HERE, 'holding-needs-EB-permission')
SHORT = ['bedouin_camelry', 'mount_n_arabiancamel', 'bedouin_archer', 'bedouin_axeman', 'bedouin_cavalry', 'arabian_slinger',
         'sabaean_highlanders_early', 'sabaean_communal_levy', 'sabean_archer', 'ethiopian_archer', 'ethiopian_spearman', 'ethiopian_skirmisher',
         'garamantes_cavalry', 'garamantes_infantry', 'gaetulian_cavalry', 'maures_infantry', 'alan_riders', 'circassian',
         'sarmatian_horse_archer', 'turan_riders']
M = {m['name'].lower(): m for m in parse(rd(os.path.join(E, 'unit_models', 'battle_models.modeldb')))[1]}
edu = rd(os.path.join(E, 'export_descr_unit.txt')); dicts = collections.defaultdict(set)
for m in re.finditer(r'(?ms)^type\s+([^\r\n]+?)\s*$.*?(?=^type\s|\Z)', edu):
    b = m.group(0); s = re.search(r'(?m)^soldier\s+([^,\r\n]+)', b); d = re.search(r'(?m)^dictionary\s+(\S+)', b)
    if s and d: dicts[s.group(1).strip().lower()].add(d.group(1))
rows = []
def take(rel, model, kind):
    src = os.path.join(E, rel)
    if not os.path.exists(src): rows.append({'model': model, 'kind': kind, 'source': 'Sources/ebii/data/' + rel, 'copied': 'missing in EBII'}); return
    dst = os.path.join(H, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst): shutil.copy2(src, dst)
    rows.append({'model': model, 'kind': kind, 'source': 'Sources/ebii/data/' + rel.replace(chr(92), '/'), 'copied': 'yes', 'bytes': os.path.getsize(src)})
for n in SHORT:
    md = M[n]
    for f in dict.fromkeys([f for f, _ in md['lods']] + [x for t in md['tex'] + md['att'] for x in t[1:3] if x]): take(f, n, 'mesh' if f.endswith('.mesh') else 'texture')
    shutil.copy2(os.path.join(HERE, 'reference', 'modeldbxml', 'mounts' if n.startswith('mount_') else 'soldiers', n + '.xml'), os.path.join(H, n + '.modeldb.xml')) if os.path.exists(os.path.join(HERE, 'reference', 'modeldbxml', 'mounts' if n.startswith('mount_') else 'soldiers', n + '.xml')) else None
    for d in sorted(dicts.get(n, ())):
        for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
            hits = sorted(glob.glob(os.path.join(E, 'ui', sub, '*', pat % d)))
            if hits: take(os.path.relpath(hits[0], E), n, 'card' if sub == 'units' else 'info picture')
for r in rows: r.update({'author': 'Europa Barbarorum II team', 'licence': 'none published (all rights reserved)', 'release_status': 'needs-EB-permission'})
with open(os.path.join(H, 'FILES.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, ['model', 'kind', 'source', 'copied', 'bytes', 'author', 'licence', 'release_status']); w.writeheader(); w.writerows(rows)
print(len(rows), 'files', round(sum(r.get('bytes', 0) for r in rows) / 1e6, 1), 'MB', collections.Counter(r['kind'] for r in rows), 'missing', sum(r['copied'] != 'yes' for r in rows))
