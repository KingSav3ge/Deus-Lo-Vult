"""Stage unit cards / info pictures for MISSING-UNIT-ART rows from the vanilla packs and Kingdoms campaign folders.
For each row faction: skip if the game already finds the file (loose in MOD, or pack art in that faction's own folder).
Also stages loose spain/portugal Conquistadores copies (so the mod doesn't depend on the packs for them).
Writes only stage/ and PACK-UNIT-ART-REPORT.csv / .json. Usage: py -3.13 stage_pack_unit_art.py"""
import os, sys, csv, json, glob, shutil
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(GAME, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.join(HERE, 'stage', 'data')
KINDS = {'card': ('units', '#%s.tga'), 'info': ('unit_info', '%s_info.tga')}
FORCE_LOOSE = {('Conquistadores', 'spain'), ('Conquistadores', 'portugal')}

# index: (sub, faction, lowername) -> source
pack = {}
for p in sorted(glob.glob(os.path.join(GAME, 'packs', 'data_*.pack'))):
    P = packreader.Pack(p)
    for k in P.entries:
        parts = k.split('/')
        if len(parts) == 5 and parts[1] == 'ui' and parts[2] in ('units', 'unit_info'):
            pack.setdefault((parts[2], parts[3], parts[4]), ('pack', P, k))
king = {}
for camp in ['americas', 'british_isles', 'crusades', 'teutonic']:
    root = os.path.join(GAME, 'mods', camp, 'data', 'ui')
    for sub in ('units', 'unit_info'):
        base = os.path.join(root, sub)
        if not os.path.isdir(base): continue
        for fac in os.listdir(base):
            fd = os.path.join(base, fac)
            if os.path.isdir(fd):
                for n in os.listdir(fd):
                    king.setdefault((sub, fac.lower(), n.lower()), ('kingdoms:' + camp, None, os.path.join(fd, n)))
loose_idx = {}
def loose(sub, fac, name):
    k = (sub, fac)
    if k not in loose_idx:
        d = os.path.join(D, 'ui', sub, fac)
        loose_idx[k] = {n.lower() for n in os.listdir(d)} if os.path.isdir(d) else set()
    return name.lower() in loose_idx[k]

def find(sub, name, prefer):
    nm = name.lower()
    hits = [(k, v) for idx in (pack, king) for k, v in idx.items() if k[0] == sub and k[2] == nm]
    if not hits: return None
    hits.sort(key=lambda kv: (kv[0][1] not in prefer, not kv[1][0].startswith('pack'), kv[0][1]))
    return hits[0]

rows = list(csv.DictReader(open(os.path.join(HERE, 'MISSING-UNIT-ART-20261204.csv'), encoding='utf-8')))
out_rows, staged = [], []
for r in rows:
    d = r['dictionary']; facs = [f.strip() for f in r['factions'].split(';') if f.strip()]
    rep = {'dictionary': d}; srcs = []
    for kind, (sub, pat) in KINDS.items():
        name = pat % d
        hit = find(sub, name, facs)
        rep[kind + '_found'] = 'yes' if hit else 'no'
        need = []
        for f in facs:
            if loose(sub, f, name): continue
            if (sub, f.lower(), name.lower()) in pack and (d, f) not in FORCE_LOOSE: continue
            if not hit: need.append(f); continue
            (_, srcfac, _), (tier, P, src) = hit
            if (d, f) in FORCE_LOOSE and (sub, f.lower(), name.lower()) in pack:
                (_, srcfac, _), (tier, P, src) = ((sub, f.lower(), name.lower()), pack[(sub, f.lower(), name.lower())])
            out = os.path.join(ST, 'ui', sub, f, name)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            if P: open(out, 'wb').write(P.read(src))
            else: shutil.copyfile(src, out)
            staged.append({'file': 'ui/%s/%s/%s' % (sub, f, name), 'from': '%s:%s' % (tier, srcfac)})
            srcs.append('%s %s:%s' % (kind, tier, srcfac))
        rep['still_needs_' + kind] = '; '.join(need)
    rep['source'] = '; '.join(sorted(set(srcs)))
    out_rows.append(rep)
cols = ['dictionary', 'card_found', 'info_found', 'source', 'still_needs_card', 'still_needs_info']
with open(os.path.join(HERE, 'PACK-UNIT-ART-REPORT.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(out_rows)
json.dump({'staged': staged}, open(os.path.join(HERE, 'PACK-UNIT-ART-STAGED.json'), 'w'), indent=1)
full = [x for x in out_rows if not x['still_needs_card'] and not x['still_needs_info']]
nc = sum(1 for x in out_rows if x['still_needs_card']); ni = sum(1 for x in out_rows if x['still_needs_info'])
print('rows', len(out_rows), 'fully covered', len(full), 'files staged', len(staged))
print('units still needing card', nc, 'files', sum(len(x['still_needs_card'].split('; ')) for x in out_rows if x['still_needs_card']))
print('units still needing info', ni, 'files', sum(len(x['still_needs_info'].split('; ')) for x in out_rows if x['still_needs_info']))
print('units with any pack/kingdoms hit', sum(1 for x in out_rows if 'yes' in (x['card_found'], x['info_found'])))
