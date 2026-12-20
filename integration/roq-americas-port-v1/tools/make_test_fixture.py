#!/usr/bin/env python3
"""Build a stand-in RoQ folder and a stand-in DLVA mod from the repository's
15 December snapshot, so port_roq.py can be tested without the real RoQ files.

  python make_test_fixture.py --snapshot snapshots/20261215/live-mod --out <new folder>

The stand-in RoQ clones DLVA's existing dn_WITW_ entries under the RoQ model
names in port-spec.json, with empty placeholder mesh, texture and picture files.
One look (chichimec_raider_zaca) gets its own mesh, to test the fallback, and
slingers use a projectile only RoQ defines, to test the projectile copy.
"""
import argparse, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import port_roq as P

DONOR = [('chichimec', 'dn_WITW_chichimec_scout_pame'), ('caxcan', 'dn_WITW_caxcan_warrior'),
         ('tecuexe', 'dn_WITW_tecuexe_spearmen'), ('', 'dn_WITW_lenca_light_spear')]
LIVE_FILES = [P.EDU, P.EDB, P.MDB, P.TXT, P.PROJ, P.SKEL, P.SMF]


def touch(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(b'placeholder')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--snapshot', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit('--out must be new')
    snap = os.path.join(a.snapshot, 'data')
    mod = os.path.join(a.out, 'mod', 'data'); roq = os.path.join(a.out, 'roq', 'data')
    for rel in LIVE_FILES:
        src = P.ipath(snap, rel); dst = os.path.join(mod, *rel.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
    spec = json.load(open(P.SPEC))
    lmdb = P.rd(os.path.join(mod, *P.MDB.split('/')))
    toks = lmdb.split()
    head = ' '.join(toks[:304]) + '\n'  # header and first entry, version tokens included
    entries = []
    for m in P.all_models(spec):
        donor = next(d for k, d in DONOR if k in m.lower())
        e = P.mdb_find(lmdb, donor)
        e['name'] = m
        mesh = 'unit_models/_Units/roq/%s_lod0.mesh' % m.lower()
        if m == 'chichimec_raider_zaca':
            mesh = 'unit_models/_Units/roq/own_mesh_lod0.mesh'
        elif re.search(r'_(guax|zaca)$', m) or m in ('chichimec_hunter', 'chichimec_slinger', 'chichimec_warrior_javlin', 'chichimec_warrior', 'chichimec_warrior_pame', 'guamare_spearmen'):
            base = re.sub(r'_(guax|zaca|pame)$', '', m.lower())
            mesh = 'unit_models/_Units/roq/%s_lod0.mesh' % base
        e['lods'] = [[mesh, d] for _, d in e['lods']]
        e['tex'] = [['slave', 'unit_models/_Units/roq/textures/%s.texture' % m.lower(),
                     'unit_models/_Units/roq/textures/%s_normal.texture' % m.lower(),
                     'unit_sprites/slave/%s_sprite.spr' % m.lower()]]
        e['att'] = [['slave', 'unit_models/_Units/roq/textures/%s_weapons.texture' % m.lower(), '', '']]
        for row in e['tex'] + e['att']:
            for f in row[1:]:
                if f:
                    touch(os.path.join(roq, *f.split('/')))
        touch(os.path.join(roq, 'unit_sprites', 'slave', '%s_sprite.texture' % m.lower()))
        touch(os.path.join(roq, *mesh.split('/')))
        entries.append(e)
    text = head
    m = re.match(r'(22 serialization::archive 3 0 0 0 0 )(\d+)', text)
    text = m.group(1) + '1' + text[m.end():]
    text = P.mdb_append(text, entries)
    P.wr(os.path.join(roq, *P.MDB.split('/')), text)
    # EDU: one record per default model, built on a DLVA record of the same job
    edu = P.rd(os.path.join(mod, P.EDU))
    spans = {t: edu[a:b] for t, a, b in P.edu_records(edu)}
    out = []
    for u in spec['units']:
        base = spans['Woodland Hunters'] if 'Archer' in u['type'] or 'Hunter' in u['type'] or 'Bowmen' in u['type'] else spans['Mound Temple Guard']
        r = re.sub(r'^type\s+.*$', 'type             RoQ %s' % u['default'], base, count=1, flags=re.M)
        r = re.sub(r'^dictionary\s+.*$', 'dictionary       roq_%s' % u['default'].lower(), r, count=1, flags=re.M)
        r = re.sub(r'^soldier\s+[^,]+', 'soldier          %s' % u['default'], r, count=1, flags=re.M)
        r = re.sub(r'^accent\s+.*\n', '', r, flags=re.M)
        r = re.sub(r'^ownership\s+.*$', 'officer          %s\nownership        aztecs, slave\nera 0            aztecs' % u['default'], r, count=1, flags=re.M)
        r = re.sub(r'^armour_ug_levels\s+.*$', 'armour_ug_levels 2, 4', r, count=1, flags=re.M)
        if 'Slinger' in u['type']:
            r = re.sub(r'^stat_pri\s+.*$', 'stat_pri         4, 2, roq_sling, 90, 30, missile, missile_mechanical, blunt, none, 0, 1', r, count=1, flags=re.M)
        out.append(r)
        for kind, fmt in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
            touch(os.path.join(roq, 'ui', kind, 'aztecs', fmt % ('roq_' + u['default'].lower())))
    P.wr(os.path.join(roq, P.EDU), ''.join(out))
    proj = P.rd(os.path.join(mod, P.PROJ))
    jav = P.projectile_blocks(proj)['javelin1'].replace('projectile javelin1', 'projectile roq_sling').replace('weapon_javelin_high.cas', 'roq_sling_stone.cas')
    P.wr(os.path.join(roq, P.PROJ), jav + '\n')
    touch(os.path.join(roq, 'models_missile', 'roq_sling_stone.cas'))
    print('fixture at', a.out)


if __name__ == '__main__':
    main()
