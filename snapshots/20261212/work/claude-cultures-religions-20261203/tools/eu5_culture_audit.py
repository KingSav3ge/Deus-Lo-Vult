"""Suggest a DLVA culture for every live faction from the EU5 1337 cultures of the regions it holds.
usage: py -3.13 eu5_culture_audit.py OUT.csv
Reads live descr_strat (settlement regions per faction), live descr_sm_factions (current culture),
work/eu5-reference/dlva_regions_vs_eu5.csv (1337 majority culture + pop per region) and eu5_cultures.csv (gfx tags).
1337 is 157 years after 1180: Anatolia, Nubia, the steppe and Iberia moved; treat as evidence, not a verdict."""
import csv, re, sys, collections, os
LIVE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
REF = r'C:\Users\ian_c\Documents\DLVA\work\eu5-reference'
OUT = sys.argv[1]
# gfx tag -> DLVA culture, most specific first
RULES = [
    ('steppe', {'turkic_gfx', 'mongol_gfx', 'mongolian_coa_gfx', 'altai_coa_gfx', 'central_asian_gfx'}),
    ('african', {'mande_gfx', 'bantu_gfx', 'east_african_gfx', 'nubian_gfx', 'african_gfx', 'saharan_gfx'}),
    ('mesoamerican', {'aztec_gfx', 'maya_coa_gfx', 'aztec_coa_gfx', 'central_american_coa_gfx', 'mixtec_coa_gfx',
                      'huastec_coa_gfx', 'purepecha_coa_gfx', 'totonac_coa_gfx', 'chichimec_coa_gfx'}),
    ('nativeindian', {'north_american_gfx', 'iroquois_gfx', 'pueblo_coa_gfx', 'eastern_woodlands_coa_gfx',
                      'gulf_mississippi_coa_gfx', 'central_plains_coa_gfx', 'sinaloa_coa_gfx'}),
    ('mesoamerican', {'south_american_gfx', 'amazonian_gfx', 'caribbean_coa_gfx'}),   # no South American culture yet
    ('eastern_european', {'slavic_gfx', 'east_slavic_gfx', 'west_slavic_gfx', 'south_slavic_gfx', 'ruthenian_gfx', 'russian_gfx',
                          'polish_gfx', 'czech_gfx', 'ukrainian_gfx', 'belarusian_gfx', 'baltic_gfx', 'finnish_gfx',
                          'hungarian_gfx', 'romanian_gfx', 'ugrian_coa_gfx', 'eastern_european_gfx'}),
    ('greek', {'greek_gfx', 'east_mediterranean_gfx', 'caucasian_gfx'}),
    ('middle_eastern', {'persianate_gfx', 'persian_gfx', 'arabian_gfx', 'maghrebi_gfx', 'amazigh_gfx', 'egyptian_gfx',
                        'levantine_gfx', 'middle_east_gfx', 'turkish_gfx', 'eastern_mediterranean_and_turkish_gfx', 'afrasian_gfx'}),
    ('southern_european', {'iberian_gfx', 'castilian_gfx', 'portuguese_gfx', 'catalan_gfx', 'andalusi_gfx', 'basque_gfx',
                           'north_italian_gfx', 'south_italian_gfx', 'occitan_gfx', 'west_mediterranean_gfx', 'mediterranean_gfx'}),
    ('northern_european', {'german_gfx', 'north_german_gfx', 'south_german_gfx', 'french_gfx', 'british_gfx', 'english_gfx',
                           'celtic_gfx', 'gaelic_gfx', 'irish_gfx', 'scottish_gfx', 'welsh_gfx', 'swedish_gfx', 'norwegian_gfx',
                           'danish_gfx', 'icelandic_gfx', 'dutch_gfx', 'frisian_gfx', 'breton_gfx', 'norman_gfx', 'sami_gfx',
                           'western_european_gfx', 'european_gfx'}),
]
def dlva_culture(tags):
    tags = set(tags.split())
    GENERIC = {'afrasian_gfx', 'european_gfx', 'eastern_mediterranean_and_turkish_gfx', 'mediterranean_gfx', 'middle_east_gfx',
               'african_gfx', 'eastern_european_gfx', 'western_european_gfx', 'east_mediterranean_gfx', 'west_mediterranean_gfx'}
    for pool in (tags - GENERIC, tags):
        for c, s in RULES:
            if pool & s: return c
    return ''
cult = {r['culture']: r for r in csv.DictReader(open(os.path.join(REF, 'eu5_cultures.csv'), encoding='utf-8'))}
reg = {r['region']: r for r in csv.DictReader(open(os.path.join(REF, 'dlva_regions_vs_eu5.csv'), encoding='utf-8'))}
sm = open(os.path.join(LIVE, 'descr_sm_factions.txt'), encoding='utf-8', errors='replace').read()
cur = {}
for b in re.split(r'(?m)^(?=faction\s)', sm):
    m = re.match(r'faction\s+([^\s,]+)', b)
    if m:
        c = re.search(r'(?m)^\s*culture\s+(\S+)', b); r = re.search(r'(?m)^\s*religion\s+(\S+)', b)
        cur[m.group(1)] = (c.group(1), r.group(1))
st = open(os.path.join(LIVE, 'world/maps/campaign/imperial_campaign/descr_strat.txt'), encoding='utf-8', errors='replace').read()
held = collections.defaultdict(list); fac = None
for m in re.finditer(r'(?m)^\s*faction\s+([^\s,]+)|^\s*settlement(?:\s+castle)?\s*\{[^}]*?^\s*region\s+(\S+)', st):
    if m.group(1): fac = m.group(1)
    elif fac: held[fac].append(m.group(2))
rows = []
for f, (c0, r0) in sorted(cur.items()):
    if f == 'slave': continue
    w = collections.Counter(); dl = collections.Counter(); tot = 0.0
    for rg in held.get(f, []):
        r = reg.get(rg)
        if not r or not r['culture_1337']: continue
        p = float(r['pop_1337'] or 0) or 0.1
        w[r['culture_1337']] += p; tot += p
        dl[dlva_culture(cult.get(r['culture_1337'], {}).get('gfx_tags', ''))] += p
    if not tot:
        rows.append([f, c0, r0, len(held.get(f, [])), '', '', '', '', 'no EU5 match']); continue
    top = w.most_common(3); best, bp = dl.most_common(1)[0]
    flag = '' if best == c0 else ('CHANGE?' if bp / tot >= 0.6 else 'mixed')
    rows.append([f, c0, r0, len(held[f]), best, round(100 * bp / tot), '; '.join('%s %d%%' % (cult.get(k, {}).get('name', k), 100 * v / tot) for k, v in top),
                 cult.get(top[0][0], {}).get('culture_group_names', ''), flag])
with open(OUT, 'w', newline='', encoding='utf-8') as fh:
    wr = csv.writer(fh); wr.writerow(['faction', 'culture_now', 'religion_now', 'settlements', 'eu5_suggests', 'share_pct', 'eu5_cultures_1337', 'eu5_group', 'flag']); wr.writerows(rows)
c = collections.Counter(r[-1] for r in rows); print(c)
for r in rows:
    if r[-1] in ('CHANGE?', 'mixed', 'no EU5 match'): print(' | '.join(map(str, r)))
