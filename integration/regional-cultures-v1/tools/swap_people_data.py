"""Write this folder's people data into a DLVA file, and change nothing else in it.

  py -3.13 -I swap_people_data.py nut     LIVE.nut  OUT.nut  [descr_regions.txt]
  py -3.13 -I swap_people_data.py edb     LIVE.txt  OUT.txt
  py -3.13 -I swap_people_data.py regions LIVE.txt  OUT.txt

It reads only ../data/peoples.csv, ../data/regions.csv and the file it is given.
nut:     the two tables, the header text and the screen's words. Engine code, regiments and culture families are kept.
edb:     the effect lines gated on a people's tag pair. Recruit pools are kept.
regions: the rcg_/rcs_ tags. A tagged region that is missing from regions.csv stops the run.
People number i (from 0, in the order of peoples.csv) has the tags rcg_(i//9+1) and rcs_(i%9+1)."""
import csv, os, re, sys, hashlib
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
rd = lambda n: list(csv.DictReader(open(os.path.join(D, n), encoding='utf-8')))
PEOPLE = rd('peoples.csv'); REGION = {r['key']: r for r in rd('regions.csv')}
ORDER = [p['key'] for p in PEOPLE]
TAG = {k: ('rcg_%d' % (i // 9 + 1), 'rcs_%d' % (i % 9 + 1)) for i, k in enumerate(ORDER)}; BY = {v: k for k, v in TAG.items()}
ENGINE = {'braver recruits': 'recruits_morale_bonus bonus 1', 'healthier towns': 'population_health_bonus bonus 1', 'contentment': 'happiness_bonus bonus 1',
    'law and order': 'law_bonus bonus 1', 'stronger faith': 'religion_level bonus 1', 'growth': 'population_growth_bonus bonus 1',
    'cheaper stone building': 'construction_cost_bonus_stone bonus 10', 'trade income': 'trade_base_income_bonus bonus 1',
    'seasoned cavalry recruits': 'cavalry_bonus 1', 'seasoned archer recruits': 'archer_bonus 1', 'seasoned recruits': 'recruits_exp_bonus bonus 1'}
EFF = {p['key']: [p['character_effect'], p['effect1'], p['effect2'], p['effect3']] for p in PEOPLE}
assert len(ORDER) == 77 and all(len(set(e)) == 4 and set(e) <= set(ENGINE) for e in EFF.values())
cap = lambda s: s[0].upper() + s[1:]

def edb(t):
    pat = re.compile(r'^([ \t]*)(\S[^{}]*?)( requires hidden_resource )(rcg_\d+)( and hidden_resource )(rcs_\d+)([ \t]*\r?)$')
    out, n, seen = [], 0, {}
    known = set(ENGINE.values())
    for line in t.split('\n'):
        m = pat.match(line)
        if m and m[2] in known:
            k = BY[(m[4], m[6])]; i = seen.get(k, 0); seen[k] = i + 1
            line = m[1] + ENGINE[EFF[k][i % 4]] + ''.join(m.group(3, 4, 5, 6, 7)); n += 1
        elif m: sys.exit('unknown effect: ' + line)
        elif line.strip() == '}' and seen:      # end of a building level: every people must have had its four lines
            bad = {k: v for k, v in seen.items() if v != 4}
            if bad or len(seen) != 77: sys.exit('uneven effect lines in one level: %d peoples %s' % (len(seen), bad))
            seen = {}
        out.append(line)
    if seen: sys.exit('effect lines after the last level')
    return '\n'.join(out), n

def regions(t):
    out, cur, n = [], None, 0
    for line in t.split('\n'):
        if re.match(r'[^\s;]', line): cur = line.split(';')[0].strip()
        if 'rcg_' in line:
            if cur not in REGION: sys.exit('no people chosen for region ' + str(cur))
            g, s = TAG[REGION[cur]['people']]
            if len(re.findall(r'\brcg_\d+', line)) != 1 or len(re.findall(r'\brcs_\d+', line)) != 1: sys.exit('not one tag pair: ' + cur)
            line = re.sub(r'\brcs_\d+', s, re.sub(r'\brcg_\d+', g, line)); n += 1
        out.append(line)
    return '\n'.join(out), n

def nut(t, keys):
    q = lambda s: '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
    crlf = '\r\n' in t; t = t.replace('\r\n', '\n')
    def block(name):
        a = t.index('local %s = {' % name); return a, t.index('\n}', a) + 2
    a, b = block('RC'); old = t[a:b]
    keep = {}
    for m in re.finditer(r'(?m)^    (\w+) = \{ .*?regiment = ("[^"]*"), family = ("[^"]*")', old): keep[m[1]] = (m[2], m[3])
    if list(keep) != ORDER: sys.exit('the people list of this script differs from peoples.csv')
    rows = ['local RC = {']
    for p in PEOPLE:
        k = p['key']; r, f = keep[k]
        customs = p['custom1'] + ', ' + ', '.join(c[0].lower() + c[1:] if c.split()[0] not in PROPER and not c.startswith('Red Sea') else c for c in (p['custom2'], p['custom3']))
        rows.append('    %s = { name = %s, character = %s, customs = %s, effects = %s, regiment = %s, family = %s, desc = %s },' % (
            k, q(p['name']), q(cap(p['character'])), q(customs), q(', '.join(EFF[k])), r, f, q(p['description'])))
    t = t[:a] + '\n'.join(rows + ['}']) + t[b:]
    a, b = block('REGION_RC')
    ks = sorted(k for k in REGION if k in keys); L = ['local REGION_RC = {']
    for i in range(0, len(ks), 6): L.append('    ' + ', '.join('[%s] = %s' % (q(k), q(REGION[k]['people'])) for k in ks[i:i + 6]) + ',')
    t = t[:a] + '\n'.join(L + ['}']) + t[b:]
    def sub(x, y):
        nonlocal t
        if t.count(x) != 1: sys.exit('text found %d times: %s' % (t.count(x), x[:70]))
        t = t.replace(x, y)
    a = t.index('// DLVA Culture depth'); b = t.index('// Culture clash:')
    t = t[:a] + HEAD + t[b:]
    sub('an ethos and traditions that shape its towns', 'a character and customs that shape its towns')
    sub('subtitle = "Regional peoples, traditions, and mood"', 'subtitle = "Regional peoples, customs, and mood"')
    sub('tip = "The regional peoples you rule, their traditions and their mood"', 'tip = "The regional peoples you rule, their customs and their mood"')
    sub('d.ethos + (d.traditions != "" ? ".  " + d.traditions : "")', 'd.character + ".  " + d.customs')
    sub('function dlva_peoples_toggle() { try { return ::dlvaUI.kit.toggle("peoples") } catch (e) { return false } }',
        '// a plain function at file level cannot be reached from the console\n::dlva_peoples_toggle <- function() { try { return ::dlvaUI.kit.toggle("peoples") } catch (e) { return false } }')
    sub('function dlva_peoples_probe() {', '::dlva_peoples_probe <- function() {')
    return (t.replace('\n', '\r\n') if crlf else t), len(ks)
PROPER = {'Usatges', "Barcelona's", 'Premonstratensian', 'Caves', 'Karimi', 'Kairouan', 'Maliki', 'Hilalian', 'Qipchaq', 'Almohad', 'Atlantic', 'Cistercian', 'Fuero', 'Pyrenean',
    'Lake', 'Nilometer'}
HEAD = '''// DLVA Culture depth - the peoples of the realm. M2EX script module.
// The two tables below are GENERATED by integration/regional-cultures-v1/tools/swap_people_data.py from
// regional-cultures-v1/data (peoples.csv, regions.csv). Edit the data, not the tables.
//
// Each of the 77 regional peoples has a character and three customs, chosen from history for 1180 (sources in
// the data folder). They act as building effects in the people's own regions (EDB, core buildings, gated on the
// region's rcg/rcs tags), beside a regiment recruited there by realms that own the unit.
'''
if __name__ == '__main__':
    mode, src, dst = sys.argv[1:4]
    raw = open(src, 'rb').read(); enc = 'utf-8' if mode == 'nut' else 'latin-1'; t = raw.decode(enc)
    if mode == 'nut':
        keys = {k for k, r in REGION.items() if r['map'] == 'on map'}
        if len(sys.argv) > 4: keys = {b.split()[0] for b in re.split(r'(?m)^(?=[^\s;])', open(sys.argv[4], encoding='latin-1').read()) if 'rcg_' in b}
        if keys - set(REGION): sys.exit('no people chosen for ' + ', '.join(sorted(keys - set(REGION))))
        o, n = nut(t, keys)
    else: o, n = {'edb': edb, 'regions': regions}[mode](t)
    o = o.encode(enc); open(dst, 'wb').write(o)
    print(mode, hashlib.sha256(raw).hexdigest()[:8], '->', hashlib.sha256(o).hexdigest()[:8], n, 'lines or regions')
