"""Fixes from the 12-08 launch log (descr_strat): 3 characters under age_of_manhood 18, 7 priests skipped as
duplicate names, timber on an invalid edge tile. usage: launchfix2.py LIVE_DATA OUT_DATA"""
import re, sys, os
L, O = sys.argv[1:3]
C = '/world/maps/campaign/imperial_campaign/descr_strat.txt'
t = open(L + C, encoding='latin-1', newline='').read(); lines = t.split('\n'); log = []
# 1) age_of_manhood is 18 in descr_campaign_db; these three were skipped and broke their families
AGES = {'Knud Estridsen': 18,      # b. 1163, crowned co-king 1170; 17 in 1180
        'Renier Monferratos': 18,  # b. 1162, Caesar, husband of Maria Porphyrogenita
        'as-Salih_Ismail': 18}     # b. 1163, ruler of Aleppo, d. Dec 1181
for i, l in enumerate(lines):
    m = re.match(r'character\t([^,]+), named character,', l)
    if m and m.group(1) in AGES:
        lines[i] = re.sub(r'age \d+', 'age %d' % AGES[m.group(1)], l); log.append('age ' + m.group(1))
# 2) priests whose single name repeats another character's name in the same faction
pools = {}
dn = open(L + '/descr_names.txt', encoding='latin-1').read().replace('\r', '')
for blk in re.split(r'(?m)^faction:\s*', dn)[1:]:
    f = blk.split('\n')[0].strip(); cur = None; ch = []
    for x in blk.split('\n')[1:]:
        s = x.strip()
        if s in ('characters', 'surnames', 'women'): cur = s; continue
        if cur == 'characters' and s and not s.startswith(';'): ch.append(s)
    pools[f] = ch
# the 7 priests the engine skipped ("duplicated character name in this faction"), by 4777ae0a line number
SKIPPED = {4944: 'Andronikos', 7277: 'Turan-Shah', 9017: 'Albert', 14966: 'Asad', 32510: 'Zhilugu',
           34132: 'Begtimur', 35734: 'Toghan-Shah'}
fac = None; facof = {}; taken = {}
for i, l in enumerate(lines):
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: fac = m.group(1)
    facof[i] = fac
    m = re.match(r'character	(?:sub_faction \w+, )?([^,]+),', l)
    if m: nm = m.group(1).strip(); taken.setdefault(fac, set()).update({nm, nm.split(' ')[0]})
for ln, nm in SKIPPED.items():
    i = ln - 1; assert lines[i].startswith('character	%s, priest,' % nm), (ln, lines[i][:60])
    f = facof[i]; new = next(x for x in pools[f] if x not in taken[f]); taken[f].add(new)
    lines[i] = lines[i].replace('character	%s,' % nm, 'character	%s,' % new, 1)
    log.append('priest %s %s -> %s (line %d)' % (f, nm, new, ln))
# 3) timber on the map's edge row
for i, l in enumerate(lines):
    if re.match(r'resource\s+timber,\s*2859,\s*2\s*$', l.rstrip('\r')):
        lines[i] = l.replace('2859, 2', '2859, 8'); log.append('timber 2859,2 -> 2859,8')
os.makedirs(os.path.dirname(O + C), exist_ok=True)
open(O + C, 'w', encoding='latin-1', newline='').write('\n'.join(lines))
print('\n'.join(log))
