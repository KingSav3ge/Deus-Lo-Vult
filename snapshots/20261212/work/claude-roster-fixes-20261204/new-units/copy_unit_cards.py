"""Stage unit card + info pictures for the 8 new units by copying each donor's pictures per owner faction.
Source: live MOD loose file, else vanilla pack. Writes only into stage/data/ui. Usage: py -3.13 copy_unit_cards.py"""
import os, re, sys, json, collections
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader, glob
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'stage', 'data')
rep = json.load(open(os.path.join(HERE, 'stage', 'NEW-UNITS-REPORT.json')))
edu = open(os.path.join(MOD, 'export_descr_unit.txt'), encoding='latin-1').read()
dic = {m.group(1).strip(): re.search(r'(?m)^dictionary\s+(\S+)', m.group(0)).group(1)
       for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', edu)}
loose = {}
for root, _, names in os.walk(os.path.join(MOD, 'ui')):
    for n in names:
        loose[os.path.relpath(os.path.join(root, n), MOD).replace(os.sep, '/').lower()] = os.path.join(root, n)
packs = {}
for p in sorted(glob.glob(os.path.join(GAME, 'packs', 'data_*.pack'))):
    pk = packreader.Pack(p)
    for k in pk.entries:
        if k.startswith('data/ui/units/') or k.startswith('data/ui/unit_info/'):
            packs.setdefault(k[5:], pk)
res = {'copied': [], 'missing': [], 'skipped_existing': []}
for u in rep['units']:
    dd = dic[u['donor']]
    for f in u['owners']:
        for src, dst in ((f'ui/units/{f}/#{dd}.tga', f'ui/units/{f}/#{u["dictionary"]}.tga'),
                         (f'ui/unit_info/{f}/{dd}_info.tga', f'ui/unit_info/{f}/{u["dictionary"]}_info.tga')):
            if dst.lower() in loose:
                res['skipped_existing'].append(dst); continue
            out = os.path.join(OUT, *dst.split('/'))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            if src.lower() in loose:
                data = open(loose[src.lower()], 'rb').read(); where = 'mod'
            elif src.lower() in packs:
                data = packs[src.lower()].read('data/' + src.lower()); where = 'pack'
            else:
                alt = next((loose[src.replace('/' + f + '/', '/' + g + '/').lower()] for g in u['owners']
                            if src.replace('/' + f + '/', '/' + g + '/').lower() in loose), None)
                if alt:
                    open(out, 'wb').write(open(alt, 'rb').read())
                    res['copied'].append({'unit': u['type'], 'faction': f, 'file': dst, 'from': 'other-owner', 'src': alt}); continue
                res['missing'].append({'unit': u['type'], 'faction': f, 'donor_file': src}); continue
            open(out, 'wb').write(data)
            res['copied'].append({'unit': u['type'], 'faction': f, 'file': dst, 'from': where, 'src': src})
json.dump(res, open(os.path.join(HERE, 'UNIT-CARDS-REPORT.json'), 'w'), indent=1)
c = collections.Counter((r['unit'], r['from']) for r in res['copied'])
m = collections.Counter(r['unit'] for r in res['missing'])
for u in rep['units']:
    t = u['type']; print(t, 'donor', dic[u['donor']], 'owners', len(u['owners']), 'mod', c[(t, 'mod')], 'pack', c[(t, 'pack')], 'other-owner', c[(t, 'other-owner')], 'missing', m[t])
print('skipped existing', len(res['skipped_existing']))
