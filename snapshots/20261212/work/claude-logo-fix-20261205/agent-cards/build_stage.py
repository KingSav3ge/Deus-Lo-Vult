"""Stage agent cards/infos for every DLVA faction from inventory.json.
Missing -> add; wrong (another culture/religion's known art, or a unit card) -> replace (install.py backs up).
Writes stage/data/ui/..., AGENT-CARDS-REPORT.md, agent-cards-plan.json."""
import os, sys, json, shutil, collections
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader
HERE = os.path.dirname(os.path.abspath(__file__))
inv = json.load(open(os.path.join(HERE, 'inventory.json')))
AG = ['spy', 'assassin', 'diplomat', 'admiral', 'merchant', 'priest', 'princess']
KIND = {'card': ('units', '%s.tga'), 'info': ('unit_info', '%s_info.tga')}

# source folders by look (non-priest agents) and by faith (priest)
LOOK = {
    'northern_european': ['england', 'france', 'hre', 'scotland', 'denmark', 'normans'],
    'southern_european': ['sicily', 'spain', 'milan', 'venice', 'portugal', 'papal_states'],
    'eastern_european': ['poland', 'hungary', 'russia'],
    'eastern_orthodox': ['russia', 'novgorod', 'kiev'],
    'eastern_pagan': ['lithuania', 'lit'],
    'greek': ['byzantium'],
    'middle_eastern': ['egypt', 'turks', 'moors'],
    'middle_eastern_christian': ['armenia', 'egypt', 'turks'],
    'steppe': ['mongols', 'cumans', 'timurids'],
    'steppe_islam': ['timurids', 'mongols'],
    'african': ['moors', 'egypt'],
    'mesoamerican': ['aztecs', 'mayans', 'tlaxcalans', 'tarascans', 'chichimeca'],
    'nativeindian': ['apachean', 'chichimeca'],
}
FAITH = {
    'catholic': ['england', 'france', 'hre', 'spain', 'sicily'], 'protestant': ['england', 'hre'], 'heretic': ['england', 'france'],
    'orthodox': ['byzantium', 'russia'],
    'islam': ['egypt', 'turks', 'moors'], 'shia': ['egypt', 'turks'], 'ibadi': ['moors', 'egypt'],
    'tengriism': ['mongols', 'cumans'], 'oriental': ['mongols'], 'pagan': ['lithuania', 'lit', 'cumans'],
    'sun': ['aztecs', 'mayans', 'tlaxcalans'], 'spirit': ['apachean', 'chichimeca'],
    'african': [],   # no African traditional-faith priest art exists in any source
}
SRC_ORDER = ['vanilla-pack', 'kingdoms-americas', 'kingdoms-crusades', 'vku', 'dlv60', 'rocss']

def look_key(c, r):
    if c == 'eastern_european' and r == 'orthodox': return 'eastern_orthodox'
    if c == 'eastern_european' and r == 'pagan': return 'eastern_pagan'
    if c == 'middle_eastern' and r in ('orthodox', 'catholic'): return 'middle_eastern_christian'
    if c == 'steppe' and r in ('islam', 'shia'): return 'steppe_islam'
    return c

pool = inv['pool']
by = collections.defaultdict(list)
for e in pool:
    by[(e['folder'], e['kind'], e['agent'])].append(e)
for v in by.values():
    v.sort(key=lambda e: SRC_ORDER.index(e['src']) if e['src'] in SRC_ORDER else 99)
hash_folders = collections.defaultdict(set)
for e in pool:
    hash_folders[e['hash']].add(e['folder'])

def pick(folders, kind, agent):
    for f in folders:
        if by.get((f, kind, agent)): return by[(f, kind, agent)][0]
    return None

packs = {}
def read(e):
    if '|' in e['ref']:
        p, k = e['ref'].split('|')
        if p not in packs: packs[p] = packreader.Pack(p)
        return packs[p].read(k)
    return open(e['ref'], 'rb').read()

ST = os.path.join(HERE, 'stage', 'data', 'ui')
if os.path.isdir(os.path.join(HERE, 'stage')): shutil.rmtree(os.path.join(HERE, 'stage'))
plan = []; per_c = collections.defaultdict(collections.Counter); gaps = collections.defaultdict(set)
for f, meta in sorted(inv['factions'].items()):
    c, r = meta.get('culture'), meta.get('religion')
    lk = look_key(c, r)
    for kind, (sub, pat) in KIND.items():
        for a in AG:
            st = inv['state'][f][kind + ':' + a]
            want = FAITH.get(r, []) if a == 'priest' else LOOK.get(lk, [])
            why = None
            if st['where'] == 'missing':
                why = 'missing'
            elif st['where'] == 'loose':
                h = st['hash']
                if h in inv['unit_hash']: why = 'is a unit card (%s)' % inv['unit_hash'][h]
                elif hash_folders.get(h) and f.lower() not in hash_folders[h] and not (hash_folders[h] & set(want + LOOK.get(lk, []))):
                    why = 'wrong art (from %s)' % ','.join(sorted(hash_folders[h]))
            if not why: continue
            e = pick(want, kind, a)
            if not e and kind == 'info' and a == 'admiral':   # no admiral info art exists anywhere (admirals are not recruited)
                continue
            if not e and a == 'priest':   # no art for this faith
                gaps[c].add('%s priest (%s)' % (kind, r)); per_c[c]['still_missing'] += 1; continue
            if not e:
                gaps[c].add('%s %s' % (kind, a)); per_c[c]['still_missing'] += 1; continue
            rel = '%s/%s/%s' % (sub, f, pat % a)
            out = os.path.join(ST, *rel.split('/')); os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'wb').write(read(e))
            plan.append({'file': 'ui/' + rel, 'faction': f, 'culture': c, 'religion': r, 'why': why,
                         'replace': st['where'] == 'loose', 'source': '%s:%s' % (e['src'], e['folder'])})
            per_c[c]['replaced' if st['where'] == 'loose' else 'added'] += 1
json.dump(plan, open(os.path.join(HERE, 'agent-cards-plan.json'), 'w'), indent=1)
src_by_c = collections.defaultdict(collections.Counter)
for p in plan: src_by_c[p['culture']][p['source']] += 1
L = ['# Agent cards stage (spy, assassin, diplomat, admiral, merchant, priest, princess)', '',
     'The game loads ui/units/<faction>/<agent>.tga and ui/unit_info/<faction>/<agent>_info.tga (descr_cultures.txt). '
     'Vanilla-named factions get them from the packs; almost every DLVA faction had none, so the engine showed placeholder helmets.', '',
     '| culture | added | replaced (wrong) | still missing | sources used |', '|---|---|---|---|---|']
for c in sorted(per_c):
    L.append('| %s | %d | %d | %d | %s |' % (c, per_c[c]['added'], per_c[c]['replaced'], per_c[c]['still_missing'],
             ', '.join('%s %d' % kv for kv in src_by_c[c].most_common())))
L += ['', '## Still missing (no art in any allowed source)']
for c in sorted(gaps): L.append('- %s: %s' % (c, '; '.join(sorted(gaps[c]))))
L += ['', '## Replacements'] + ['- %s: %s -> %s' % (p['file'], p['why'], p['source']) for p in plan if p['replace']]
open(os.path.join(HERE, 'AGENT-CARDS-REPORT.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('\n'.join(L[:40]))
print('files', len(plan), 'replace', sum(p['replace'] for p in plan))
