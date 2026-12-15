"""Per faction: leader, heir, adult males in the leader's family tree. usage: heir_scan.py STRAT"""
import re, sys
L = open(sys.argv[1], encoding='latin-1').read().replace('\r', '').split('\n')
facs = []; cur = None
for l in L:
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: cur = {'f': m.group(1), 'named': {}, 'rec': {}, 'rel': []}; facs.append(cur); continue
    if not cur: continue
    m = re.match(r'character\t(?:sub_faction \w+, )?([^,]+), named character, (male|female), (.*)', l)
    if m:
        a = int(re.search(r'age (\d+)', m.group(3)).group(1))
        cur['named'][m.group(1).strip()] = (a, 'leader' in m.group(3).split(',')[0:2] or ' leader,' in ', ' + m.group(3), ' heir,' in ', ' + m.group(3))
    m = re.match(r'character_record\t([^,]+), (male|female), age (\d+), (alive|dead)', l)
    if m: cur['rec'][m.group(1).strip()] = (m.group(2), int(m.group(3)), m.group(4))
    m = re.match(r'relative\t(.*)', l)
    if m: cur['rel'].append([x.strip() for x in m.group(1).split(',') if x.strip() and x.strip() != 'end'])
bad = []
for F in facs:
    if not F['named']: continue
    ld = [n for n, v in F['named'].items() if v[1]]; hr = [n for n, v in F['named'].items() if v[2]]
    # union-find over relative lines
    par = {}
    def fd(x):
        par.setdefault(x, x)
        while par[x] != x: x = par[x]
        return x
    for r in F['rel']:
        for x in r[1:]: par[fd(x)] = fd(r[0])
    lead = ld[0] if ld else None
    if lead: fd(lead)
    tree = {x for x in list(par) if lead and fd(x) == fd(lead)} if lead else set()
    adults = [n for n in tree if n in F['named'] and n != lead]
    kids = [n for n in tree if n in F['rec'] and F['rec'][n][0] == 'male' and F['rec'][n][2] == 'alive']
    print('%-34s L=%s(%s) H=%s inTree=%s adultFam=%s boys=%s' % (F['f'], lead, F['named'][lead][0] if lead else '-', hr, [h in tree for h in hr], adults, kids))
