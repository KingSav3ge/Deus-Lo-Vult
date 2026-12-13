"""Unit card/info gaps for live units: ui/units/<f>/#<dict>.tga and ui/unit_info/<f>/<dict>_info.tga for every owner.
OK if loose in MOD, or in the base packs under the same faction folder, or staged by missing-files-restore-20261204.
Else fill (same dictionary, any faction) from: live MOD other factions (same culture first), base packs, Kingdoms campaigns
(loose + packs), other mods in GAME\\mods, Modding folder mods (VKU, ROCSS), DLV sources. Add-only stage + report."""
import os, re, sys, json, glob, csv, shutil, collections
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.join(HERE, 'stage', 'data')
OTHER = os.path.join(r'C:\Users\ian_c\Documents\DLVA\work\missing-files-restore-20261204', 'stage', 'data')
KIND = {'card': ('units', '#%s.tga'), 'info': ('unit_info', '%s_info.tga')}

fac = {}; cur = None
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = None
    elif len(w) > 1 and w[0] == 'culture' and cur and fac[cur] is None: fac[cur] = w[1]
cultures = set(fac.values())
edu = open(os.path.join(D, 'export_descr_unit.txt'), encoding='latin-1').read()
units = []
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', edu):
    b = m.group(0); dm = re.search(r'(?m)^dictionary\s+(\S+)', b); om = re.search(r'(?m)^ownership\s+(.+)$', b)
    if not (dm and om): continue
    owners = []
    for o in [x.strip() for x in om.group(1).split(';')[0].split(',') if x.strip()]:
        owners += [f for f, c in fac.items() if c == o] if o in cultures else [o]
    units.append((m.group(1).strip(), dm.group(1), [o for o in dict.fromkeys(owners) if o in fac]))

def tree_index(ui_root):
    idx = {}
    for kind, (sub, pat) in KIND.items():
        base = os.path.join(ui_root, sub)
        if not os.path.isdir(base): continue
        for f in os.listdir(base):
            fd = os.path.join(base, f)
            if os.path.isdir(fd):
                for n in os.listdir(fd): idx[(sub, f.lower(), n.lower())] = os.path.join(fd, n)
    return idx
def pack_index(paths):
    idx = {}
    for p in paths:
        P = packreader.Pack(p)
        for k in P.entries:
            s = k.split('/')
            if len(s) == 5 and s[1] == 'ui' and s[2] in ('units', 'unit_info'): idx.setdefault((s[2], s[3], s[4]), (P, k))
    return idx
live = tree_index(os.path.join(D, 'ui')); other = tree_index(os.path.join(OTHER, 'ui')) if os.path.isdir(OTHER) else {}
other = {k: v for k, v in other.items()}
other2 = tree_index(os.path.join(OTHER, 'UI'))
other.update(other2)
# also covered: the sources-reuse unit-cards stage (another thread) and loose files in the base game's data folder
REUSE = r'C:\Users\ian_c\Documents\DLVA\work\sources-reuse-20261205\unit-cards\manifest.json'
reuse = set()
for m in json.load(open(REUSE)):
    s_ = m['path'].lower().split('/')
    if len(s_) == 5 and s_[1] == 'ui': reuse.add((s_[2], s_[3], s_[4]))
gamedata = tree_index(os.path.join(G, 'data', 'ui'))
basepk = pack_index(sorted(glob.glob(os.path.join(G, 'packs', 'data_*.pack'))))
sources = [('mod', live, None)]
sources.append(('vanilla-pack', basepk, 'pack'))
for k in ['americas', 'crusades', 'british_isles', 'teutonic']:
    sources.append(('kingdoms-%s' % k, tree_index(os.path.join(G, 'mods', k, 'data', 'ui')), None))
    sources.append(('kingdoms-%s-pack' % k, pack_index(sorted(glob.glob(os.path.join(G, 'mods', k, 'packs', '*.pack')))), 'pack'))
MOD2 = r'C:\Users\ian_c\Documents\DLVA\Medieval 2 Total War Modding'
for n, r in [('vku', os.path.join(MOD2, 'vanilla_kingdoms_uncompromised', 'data', 'ui')), ('rocss', os.path.join(MOD2, 'ROCSS_om', 'data', 'ui')),
             ('dlvbb436', r'C:\Users\ian_c\Documents\DLVA\Sources\DLVBB4.36\DLVBB4.6\data\UI'),
             ('dlvbb435', r'C:\Users\ian_c\Documents\DLVA\Sources\DLVBB4.35\DLVBB4.35\data\UI'),
             ('dlv60', r'C:\Users\ian_c\Documents\DLVA\Sources\DLV 6.0\DLV 6.0\data\UI')]:
    sources.append((n, tree_index(r), None))
by_name = collections.defaultdict(list)   # (sub, lowername) -> [(srcname, folder, ref, kind)]
for sname, idx, typ in sources:
    for (sub, f, n), ref in idx.items():
        by_name[(sub, n)].append((sname, f, ref, typ))

if os.path.isdir(os.path.join(HERE, 'stage')): shutil.rmtree(os.path.join(HERE, 'stage'))
rows = []; staged = []; stats = collections.Counter(); blank = collections.defaultdict(list)
for t, d, owners in units:
    for kind, (sub, pat) in KIND.items():
        name = (pat % d).lower()
        for f in owners:
            key = (sub, f.lower(), name)
            if key in live: continue
            stats['gap_before_pack'] += 1
            if key in basepk: stats['ok_pack_same_faction'] += 1; continue
            if key in other: stats['covered_by_launcher_stage'] += 1; continue
            if key in reuse: stats['covered_by_sources_reuse_stage'] += 1; continue
            if key in gamedata: stats['ok_base_data_folder'] += 1; continue
            cands = [c for c in by_name.get((sub, name), []) if not (c[0] == 'mod' and c[1] == f.lower())]
            cands.sort(key=lambda c: ([s[0] for s in sources].index(c[0]), fac.get(c[1]) != fac[f], c[1]))
            if not cands:
                stats['still_blank'] += 1; blank[d].append('%s:%s' % (kind, f)); continue
            sname, sf, ref, typ = cands[0]
            out = os.path.join(ST, 'ui', sub, f, pat % d); os.makedirs(os.path.dirname(out), exist_ok=True)
            if typ == 'pack': open(out, 'wb').write(ref[0].read(ref[1]))
            else: shutil.copyfile(ref, out)
            live[key] = out
            stats['staged_' + sname.split('-pack')[0]] += 1
            staged.append({'file': 'ui/%s/%s/%s' % (sub, f, pat % d), 'unit': t, 'from': '%s:%s' % (sname, sf)})
json.dump({'stats': stats, 'staged': staged, 'still_blank': blank}, open(os.path.join(HERE, 'UNIT-ART-GAPS.json'), 'w'), indent=1)
with open(os.path.join(HERE, 'STILL-BLANK.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['dictionary', 'missing (kind:faction)'])
    for d in sorted(blank): w.writerow([d, '; '.join(blank[d])])
print(dict(stats)); print('units still blank', len(blank), 'files staged', len(staged))
