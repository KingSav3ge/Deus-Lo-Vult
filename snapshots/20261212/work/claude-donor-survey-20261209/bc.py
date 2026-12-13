"""BCBuff 3.0 variant B ('data (1)') vs DLVA: role-strength comparison per matching faction. Read-only.
For each BC faction that exists in DLVA and each battle role, compare how strong that faction is relative to its own mod's
median for the role (BC rel vs DLVA rel). Where BC rates the faction's arm clearly differently (>= 10 points), propose moving
DLVA's units of that role toward BC's view, capped so every unit stays inside DLVA's role median +-20%, and only where the move
fits the faction's DLVA playstyle (a strength is not weakened, a listed weakness is not turned into a strength beyond median).
py -3.13 bc.py -> bcbuff_roles.csv, bcbuff_units.csv"""
import os, re, sys, csv, json, statistics as S, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import importlib.util
src = open(os.path.join(HERE, 'survey.py'), encoding='utf-8').read().split('# ---------- 1. Tsardoms')[0]   # parsers + live EDU only
ns = {'__file__': os.path.join(HERE, 'survey.py')}; exec(compile(src, 'survey-head', 'exec'), ns)
edu, power, role, LIVE, fac, owners_of = ns['edu'], ns['power'], ns['role'], ns['LIVE'], ns['fac'], ns['owners']
BC = os.path.join(ns['SRC'], 'data (1)', 'data')
BCU = edu(os.path.join(BC, 'export_descr_unit.txt'))
BCMAP = {'byzantium': 'byzantine_empire', 'turks': 'rum', 'egypt': 'ayyubids', 'france': 'jerusalem', 'poland': 'cilicia', 'scotland': 'makuria',
         'england': 'georgia', 'portugal': 'cumans', 'moors': 'abbasids', 'denmark': 'nabhani', 'yemen': 'hamdanids', 'kievan_rus': 'vladimir',
         'spain': 'khwarezm', 'milan': 'ghurids', 'mongols': 'mongols', 'timurids': 'zengids_mosul', 'normans': 'uyunids', 'hre': 'persians',
         'saxons': 'qara_khitai', 'cumans': 'volga_bulgaria', 'fars': 'salghurids', 'kyiv': 'kyiv', 'bavandid': 'bavandids'}
BCNAME = {'russia': 'Seljuks of Iraq (no DLVA faction)', 'venice': 'Ghaznavids (no DLVA faction)', 'hungary': 'Sindh (India off-map)',
          'sicily': 'Paramara Rajputs (India off-map)', 'aztecs': 'Chauhan Rajputs (India off-map)'}
PS = {r['faction']: r for r in csv.DictReader(open(os.path.join(HERE, '..', 'claude-roster-parity-20261207', 'templates', 'PLAYSTYLES.csv'), encoding='utf-8-sig'))}
ROLES = lambda u: u['cat'] in ('infantry', 'cavalry') and 'general_unit' not in u['attrs'] and 'mercenary_unit' not in u['attrs']
def by_fac(units, own):
    d = collections.defaultdict(lambda: collections.defaultdict(list)); g = collections.defaultdict(list)
    for u in units.values():
        if not ROLES(u): continue
        for f in own(u):
            d[f][role(u)].append(u)
        g[role(u)].append(power(u))
    return d, {r: S.median(p) for r, p in g.items()}
DL, DMED = by_fac(LIVE, lambda u: u['own'])
BF, BMED = by_fac(BCU, lambda u: {o.rstrip(',') for o in u['owners']})
rows, units = [], []
for bf, df in BCMAP.items():
    for r in sorted(set(DL[df]) & set(BF[bf])):
        dp = S.median(power(u) for u in DL[df][r]); bp = S.median(power(u) for u in BF[bf][r])
        drel = 100 * dp / DMED[r]; brel = 100 * bp / BMED[r]
        gap = brel - drel
        ps = PS.get(df, {}); strong = r.split()[-1] in ps.get('strengths', '') or (r.startswith('cavalry') and 'cavalry' in ps.get('strengths', '')) \
             or (r.startswith('infantry') and 'foot' in ps.get('strengths', ''))
        weak = (r.startswith('cavalry') and 'cavalry' in ps.get('weaknesses', '')) or ('missile' in r and 'missile' in ps.get('weaknesses', ''))
        if abs(gap) < 10: verdict = 'keep (BC agrees within 10 points)'
        else:
            target = max(80, min(120, drel + gap / 2))   # halfway toward BC, inside +-20%
            if gap < 0 and strong: verdict = 'keep (playstyle strength; BC rates it lower)'
            elif gap > 0 and weak and target > 100: verdict = 'cap at median (playstyle weakness)'; target = min(target, 100)
            else: verdict = 'adjust toward BC'
            if verdict != 'keep (playstyle strength; BC rates it lower)' and round(target) != round(drel):
                k = DMED[r] * target / 100 - dp
                lever = ('+%d armour or skill, +%d morale' % (max(1, round(k / 2)), max(1, round(k / 4)))) if k > 0 else \
                        ('-%d armour or skill, -%d morale' % (max(1, round(-k / 2)), max(1, round(-k / 4))))
                for u in DL[df][r]:
                    np_ = power(u) + k; lo, hi = 0.8 * DMED[r], 1.2 * DMED[r]
                    units.append({'dlva_faction': df, 'role': r, 'unit': u['type'], 'power_now': power(u), 'power_proposed': round(min(hi, max(lo, np_)), 1),
                                  'shared_with': len(u['own']) - 1, 'note': 'shared record: change affects %d other factions; prefer a faction variant or skip' % (len(u['own']) - 1) if len(u['own']) > 1 else ''})
            else: lever = ''
        rows.append({'bc_faction': bf, 'dlva_faction': df, 'role': r, 'dlva_units': len(DL[df][r]), 'bc_units': len(BF[bf][r]),
                     'dlva_rel_%': round(drel), 'bc_rel_%': round(brel), 'gap': round(gap), 'playstyle': '%s/%s' % (ps.get('tag', ''), ps.get('secondary_tag', '')),
                     'verdict': verdict, 'target_rel_%': round(target) if abs(gap) >= 10 else '', 'lever': lever if abs(gap) >= 10 else ''})
for name, path, data in (('bcbuff_roles.csv', None, rows), ('bcbuff_units.csv', None, units)):
    with open(os.path.join(HERE, name), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, list(data[0])); w.writeheader(); w.writerows(data)
c = collections.Counter(r['verdict'].split(' (')[0] for r in rows)
print('pairs', len(rows), dict(c), '| units touched', len(units), 'of which shared records', sum(1 for u in units if u['shared_with']))
print('not mapped:', BCNAME)
