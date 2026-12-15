"""Stage unit cards + info pictures for chimor, wanka, cajamarca (no unit_info folder in the mod).
Same idea as cards/card_info_fix.py, but writes into stage/data/ui (installed add-only by install.py).
Source order per gap: another owner of the same unit (mesoamerican culture first), then any other owner,
then same-culture factions, then any folder. Usage: py -3.13 stage_andes_ui.py"""
import os, re, json, shutil
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(GAME, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.join(HERE, 'stage', 'data')
TARGETS = ['chimor', 'wanka', 'cajamarca']
edu = open(os.path.join(D, 'export_descr_unit.txt'), encoding='latin-1').read()
cult = {}; cur = None
for line in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    s = line.split(';')[0].strip()
    m = re.match(r'faction\s+(\S+)$', s)
    if m: cur = m.group(1); continue
    m = re.match(r'culture\s+(\S+)$', s)
    if m and cur and cur not in cult: cult[cur] = m.group(1)
cultures = set(cult.values())
KIND = {'card': ('units', '#%s.tga'), 'info': ('unit_info', '%s_info.tga')}
idx = {}
def files(kind, f, root=D):
    k = (kind, f, root)
    if k not in idx:
        p = os.path.join(root, 'ui', KIND[kind][0], f)
        idx[k] = {n.lower(): n for n in os.listdir(p)} if os.path.isdir(p) else {}
    return idx[k]
def folders(kind):
    return sorted(os.listdir(os.path.join(D, 'ui', KIND[kind][0])))
res = {'staged': [], 'still_missing': []}
for blk in re.split(r'\n(?=type\s)', edu):
    m = re.match(r'type\s+(.+)', blk); dm = re.search(r'\ndictionary\s+(\S+)', blk); om = re.search(r'\nownership\s+(.+)', blk)
    if not (m and dm and om): continue
    d = dm.group(1); owners = []
    for o in [x.strip() for x in om.group(1).split(';')[0].split(',') if x.strip()]:
        owners += [f for f, c in cult.items() if c == o] if o in cultures else [o]
    for f in TARGETS:
        if f not in owners: continue
        for kind, (sub, pat) in KIND.items():
            name = pat % d
            if name.lower() in files(kind, f) or name.lower() in files(kind, f, ST): continue
            others = [g for g in owners if g != f and g not in TARGETS]
            order = [g for g in others if cult.get(g) == 'mesoamerican'] + others + \
                    [g for g in cult if cult[g] == cult.get(f) and g != f] + [g for g in folders(kind) if g != f]
            src = next((g for g in order if name.lower() in files(kind, g)), None)
            if not src:
                res['still_missing'].append([f, kind, m.group(1).strip(), d]); continue
            s = os.path.join(D, 'ui', sub, src, files(kind, src)[name.lower()]); t = os.path.join(ST, 'ui', sub, f, name)
            os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copyfile(s, t)
            files(kind, f, ST)[name.lower()] = name
            res['staged'].append({'faction': f, 'kind': kind, 'unit': m.group(1).strip(), 'file': 'ui/%s/%s/%s' % (sub, f, name), 'from': src})
json.dump(res, open(os.path.join(HERE, 'ANDES-UI-REPORT.json'), 'w'), indent=1)
for f in TARGETS:
    st = [x for x in res['staged'] if x['faction'] == f]
    print(f, cult.get(f), 'info', sum(x['kind'] == 'info' for x in st), 'cards', sum(x['kind'] == 'card' for x in st),
          'missing', sum(x[0] == f for x in res['still_missing']))
print('total staged', len(res['staged']), 'still missing', len(res['still_missing']), res['still_missing'][:10])
