"""Stage the EBII units on the live files (nothing is written to the mod).  py -3.13 -B build_units.py
-> stage/data/{export_descr_unit.txt, export_descr_buildings.txt, unit_models/battle_models.modeldb, descr_mount.txt, text/english/export_units.txt}
   plus the EB art files they use, and stage/PARITY.csv, stage/MANIFEST.json"""
import os, re, sys, json, csv, shutil, hashlib, statistics as S, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import units as U
ST = os.path.join(HERE, 'stage', 'data')
sha = lambda b: hashlib.sha256(b).hexdigest()
R = lambda rel: open(os.path.join(U.D, rel), 'rb').read()
FILES = {'edu': 'export_descr_unit.txt', 'edb': 'export_descr_buildings.txt', 'mdb': 'unit_models/battle_models.modeldb',
         'mount': 'descr_mount.txt', 'text': 'text/english/export_units.txt'}

def build(live):
    """live: {key: bytes} -> ({key: bytes}, art [(src, rel)], notes)"""
    edu_t = live['edu'].decode('latin-1')
    edu2 = U.apply_edu(edu_t)
    edb2, _ = U.apply_edb(live['edb'].decode('latin-1'), edu2)
    mdb2, files = U.apply_modeldb(live['mdb'].decode('latin-1'), U.ebmodels())
    mount2 = U.apply_mount(live['mount'].decode('latin-1'))
    text2 = U.apply_text(live['text'].decode('utf-16'))
    out = {'edu': edu2.encode('latin-1'), 'edb': edb2.encode('latin-1'), 'mdb': mdb2.encode('latin-1'), 'mount': mount2.encode('latin-1'),
           'text': b'\xff\xfe' + text2.lstrip('﻿').encode('utf-16-le')}
    import glob
    spr = sorted({x for x in files if x.endswith('.spr')}); files = [f for f in files if not f.endswith('.spr')]
    sprites = []
    for x in spr:   # EB sprites: the .spr and its _000/_001 textures, copied to the holding folder first
        for src in glob.glob(os.path.join(U.E, x[:-4] + '*')):
            rel = 'unit_sprites/' + os.path.basename(src); h = os.path.join(U.HOLD, rel)
            if not os.path.exists(h): os.makedirs(os.path.dirname(h), exist_ok=True); shutil.copy2(src, h)
            sprites.append((h, rel))
    art = [(os.path.join(U.HOLD, f), f) for f in files] + sprites + U.ui_files()
    miss = [s for s, _ in art if not os.path.exists(s)]
    return out, art, miss

if __name__ == '__main__':
    live = {k: R(v) for k, v in FILES.items()}
    out, art, miss = build(live)
    if miss: raise SystemExit('missing art in holding: %s' % miss[:5])
    shutil.rmtree(os.path.join(HERE, 'stage'), ignore_errors=True)
    for k, rel in FILES.items():
        p = os.path.join(ST, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(out[k])
    for s, rel in art:
        p = os.path.join(ST, rel); os.makedirs(os.path.dirname(p), exist_ok=True); shutil.copy2(s, p)
    # parity: each new unit's power against DLVA's role median (same formula as the donor survey)
    ns = {'__file__': os.path.join(HERE, '..', 'claude-donor-survey-20261209', 'survey.py')}
    src = open(ns['__file__'], encoding='utf-8').read().split('LIVE = edu(')[0]; exec(compile(src, 'survey-head', 'exec'), ns)
    new = ns['edu'](os.path.join(ST, FILES['edu'])); old = ns['edu'](os.path.join(U.D, FILES['edu']))
    med = collections.defaultdict(list)
    for u in old.values():
        if u['cat'] in ('infantry', 'cavalry') and 'general_unit' not in u['attrs']: med[ns['role'](u)].append(ns['power'](u))
    rows = []
    for spec in U.UNITS:
        u = new[spec[0]]; r = ns['role'](u); m = S.median(med[r]); p = ns['power'](u)
        rows.append({'unit': spec[0], 'eb_model': spec[1], 'donor': spec[2], 'owners': ' '.join(spec[3]), 'role': r, 'power': p, 'role_median': m,
                     'pct_of_median': round(100 * p / m), 'in_band_80_120': 80 <= 100 * p / m <= 120, 'cost': u['cost']})
    with open(os.path.join(HERE, 'stage', 'PARITY.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    man = {'base': {k: sha(v)[:8] for k, v in live.items()}, 'stage': {k: sha(v)[:8] for k, v in out.items()},
           'new_units': len(U.UNITS), 'replace_art': [x[0] for x in U.REPLACE_ART], 'art_files': len(art),
           'art_mb': round(sum(os.path.getsize(s) for s, _ in art) / 1e6, 1), 'out_of_band': [r['unit'] for r in rows if not r['in_band_80_120']]}
    json.dump(man, open(os.path.join(HERE, 'stage', 'MANIFEST.json'), 'w'), indent=1)
    print(json.dumps(man, indent=1))
    for r in rows: print('%-30s %-26s %5.1f / %5.1f = %3d%%' % (r['unit'], r['role'], r['power'], r['role_median'], r['pct_of_median']))
