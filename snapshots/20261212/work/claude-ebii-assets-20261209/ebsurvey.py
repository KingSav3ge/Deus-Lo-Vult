"""Read-only: EBII camel / elephant / steppe / Indian / Arabian / African kit vs DLVA. py -3.13 ebsurvey.py -> ebii_kit.csv"""
import os, re, csv, glob, collections, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'roundtrip'))
from roundtrip import parse, rd
E = r'C:\Users\ian_c\Documents\DLVA\Sources\ebii\data'
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
FOLDERS = {'eb_african_regionals': 'African', 'eb_arabian_regionals': 'Arabian', 'eb_nabatu': 'Arabian', 'eb_sabaean': 'Arabian/South Arabian',
           'eb_officer_arabian': 'Arabian', 'eb_officer_ethiopian': 'African', 'eb_caucasian_regionals': 'Caucasian', 'eb_eastern_steppe': 'Steppe',
           'eb_western_steppe': 'Steppe', 'eb_sakan': 'Steppe', 'eb_sauromatian': 'Steppe', 'eb_officer_steppe': 'Steppe', 'eb_officer_sauromatae': 'Steppe',
           'eb_indian': 'Indian', 'eb_officer_indian': 'Indian', 'eb_numidian': 'African/Berber', 'eb_officer_numidian': 'African/Berber',
           'camels': 'Camel mount', 'elephant': 'Elephant mount', 'horses': 'Horse mount'}
_, models, ok = parse(rd(os.path.join(E, 'unit_models', 'battle_models.modeldb')))
SKEL = {x.lower() for x in re.findall(r'(?m)^\s*type\s+(\S+)', rd(os.path.join(D, 'descr_skeleton.txt')))}
DMOUNT = {x.strip().lower() for x in re.findall(r'(?m)^type\s+([^\r\n;]+)', rd(os.path.join(D, 'descr_mount.txt')))}
# EB EDU: model -> units, unit -> dict, mount, owners
edu = rd(os.path.join(E, 'export_descr_unit.txt')); units = collections.defaultdict(list); emount = {}
for m in re.finditer(r'(?ms)^type\s+([^\r\n]+?)\s*$.*?(?=^type\s|\Z)', edu):
    b = m.group(0); f = lambda k: (re.search(r'(?m)^%s\s+([^\r\n;]*)' % k, b) or [None, ''])[1].strip()
    u = {'type': m.group(1).strip(), 'dict': f('dictionary'), 'mount': f('mount'), 'cat': f('category'), 'cls': f('class'), 'own': f('ownership')}
    for mn in [f('soldier').split(',')[0].strip()] + [x.split(';')[0].strip() for x in re.findall(r'(?m)^officer\s+([^\r\n]+)', b)]:
        units[mn.lower()].append(u)
    if u['mount']: emount[u['type']] = u['mount']
EMOUNT = {}
for b in re.split(r'(?m)^(?=type\s)', rd(os.path.join(E, 'descr_mount.txt'))):
    t = re.match(r'type\s+([^\r\n;]+)', b)
    if t: EMOUNT[t.group(1).strip().lower()] = ((re.search(r'(?m)^class\s+(\S+)', b) or [0, ''])[1], (re.search(r'(?m)^model\s+(\S+)', b) or [0, ''])[1])
cards = {os.path.basename(p).lower() for p in glob.glob(os.path.join(E, 'ui', 'units', '*', '#*.tga'))}
infos = {os.path.basename(p).lower() for p in glob.glob(os.path.join(E, 'ui', 'unit_info', '*', '*_info.tga'))}
rows = []
for md in models:
    paths = [f for f, _ in md['lods']] + [t[1] for t in md['tex']]
    fold = next((p.replace(chr(92), '/').split('/')[2].lower() for p in paths if p.lower().startswith('unit_models/') and len(p.split('/')) > 3
                 and p.replace(chr(92), '/').split('/')[2].lower() in FOLDERS), None)
    if not fold: continue
    files = {p.replace(chr(92), '/') for p in paths + [t[2] for t in md['tex']] + [x for a in md['att'] for x in a[1:3]] if p}
    size = sum(os.path.getsize(os.path.join(E, p)) for p in files if os.path.exists(os.path.join(E, p)))
    skel = sorted({s for mt in md['mounts'] for s in [mt[1], mt[2]] + mt[3] + mt[4] if s and s.lower() not in SKEL})
    us = units.get(md['name'].lower(), [])
    rows.append({'model': md['name'], 'folder': fold, 'group': FOLDERS[fold], 'eb_units': ' | '.join(sorted({u['type'] for u in us}))[:200],
                 'eb_dict': ' '.join(sorted({u['dict'] for u in us}))[:120], 'class': ' '.join(sorted({u['cat'] + '/' + u['cls'] for u in us})),
                 'mount': ' '.join(sorted({u['mount'] for u in us if u['mount']})),
                 'mount_class': ' '.join(sorted({EMOUNT.get(u['mount'].lower(), ('?',))[0] for u in us if u['mount']})),
                 'card': 'yes' if any(('#%s.tga' % u['dict']).lower() in cards for u in us) else 'no',
                 'info': 'yes' if any(('%s_info.tga' % u['dict']).lower() in infos for u in us) else 'no',
                 'files': len(files), 'mb': round(size / 1e6, 1), 'skeletons_not_in_dlva': ' '.join(skel), 'mount_types': ' '.join(sorted({mt[0] for mt in md['mounts']}))})
with open(os.path.join(HERE, 'ebii_kit.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(sorted(rows, key=lambda r: (r['group'], r['model'])))
print('parsed ok', ok, '| kit models', len(rows), collections.Counter(r['group'] for r in rows))
print('missing skeletons overall', sorted({s for r in rows for s in r['skeletons_not_in_dlva'].split()}))
print('camel/elephant mounts in EB:', {k: v for k, v in EMOUNT.items() if v[0] in ('camel', 'elephant')})
