"""Consistency checks for a merged stage. usage: validate_merge.py STAGE_DATA LIVE_DATA"""
import sys, re, collections
import numpy as np
O, L = sys.argv[1], sys.argv[2]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
W, H = 3400, 1540
def rd(p):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=W * H * 3).reshape(H, W, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
reg = rd(O + B + 'map_regions.tga')
SEA, PORT, CITY = 0x298ce9, 0xffffff, 0
txt = open(O + B + 'descr_regions.txt', encoding='latin-1').read().split('\n')
dr = {}
i = 0
while i < len(txt):
    l = txt[i].rstrip('\r')
    if l and not l.startswith((';', '\t', ' ')):
        j = i + 1; blk = []
        while j < len(txt) and txt[j].strip() and txt[j].startswith(('	', ' ')): blk.append(txt[j].strip()); j += 1
        if blk and blk[0].startswith('legion:'): blk.pop(0)
        rl = next(x for x in blk if re.fullmatch(r'\d+\s+\d+\s+\d+', x))
        r, g, b = (int(v) for v in rl.split()); dr[l.strip()] = (r << 16) | (g << 8) | b; i = j
    else: i += 1
k2 = {v: n for n, v in dr.items()}
prob = collections.defaultdict(list)
cols = set(np.unique(reg).tolist()) - {SEA, PORT, CITY}
for c in cols - set(k2): prob['map colour not in descr_regions'].append('%06x' % c)
for n, c in dr.items():
    if c not in cols: prob['descr_regions entry not on map'].append(n)
if len(set(dr.values())) != len(dr): prob['duplicate colours'].append('yes')
def touch(y, x): return {k2.get(int(reg[y + dy, x + dx])) for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))} - {None}
mk = collections.Counter(); mpos = {}
for y, x in zip(*np.where(reg == CITY)):
    t = touch(y, x)
    if len(t) != 1: prob['marker not inside one region'].append((int(x), int(y), sorted(t)))
    for n in t: mk[n] += 1; mpos[n] = (int(x), int(y))
pc = collections.Counter()
for y, x in zip(*np.where(reg == PORT)):
    t = touch(y, x)
    if len(t) != 1: prob['port touches %d regions' % len(t)].append((int(x), int(y)))
    for n in t: pc[n] += 1
for n, c in pc.items():
    if c > 1: prob['region with >1 port'].append(n)
S = open(O + C + 'descr_strat.txt', encoding='latin-1').read(); S0 = open(L + C + 'descr_strat.txt', encoding='latin-1').read()
sr = re.findall(r'^\s*region\s+(\w+)', S[:S.find('start of regions section')], re.M)
if len(sr) != len(set(sr)): prob['duplicate strat settlement'].append([n for n, c in collections.Counter(sr).items() if c > 1])
for n in sr:
    if n not in dr: prob['strat settlement region missing in descr_regions'].append(n)
    elif mk[n] != 1: prob['strat settlement without exactly one marker'].append((n, mk[n]))
for n in mk:
    if n not in sr: prob['marker without strat settlement'].append(n)
tw = re.findall(r'(?m)^region\s+(\S+)', S[S.find('start of regions section'):])
for n in tw:
    if n not in dr: prob['tower section for missing region'].append(n)
if len(tw) != len(set(tw)): prob['duplicate tower region sections'].append('yes')
for t_, s_ in (('stage', S), ('live', S0)):
    if s_.count('{') != s_.count('}'): prob['unbalanced braces ' + t_].append((s_.count('{'), s_.count('}')))
if [l for l in S.splitlines() if l.startswith('faction')] != [l for l in S0.splitlines() if l.startswith('faction')]: prob['faction headers differ'].append('yes')
for pat in (r'^character\b', r'^character_record', r'^relative', r'^watchtower', r'^resource'):
    a_, b_ = len(re.findall(pat, S, re.M)), len(re.findall(pat, S0, re.M))
    if a_ != b_: prob['count changed ' + pat].append((b_, a_))
ch = [(int(a), int(b)) for a, b in re.findall(r'^character[^\n]*x\s+(\d+)\s*,\s*y\s+(\d+)', S, re.M)]
fs = collections.Counter(re.findall(r'^faction\s+(\w+)', S, re.M))
# every faction that had a settlement still has one
def owners(s):
    o = collections.Counter(); fac = None
    for m in re.finditer(r'^faction\s+(\w+)|^settlement\b', s, re.M):
        if m.group(1): fac = m.group(1)
        else: o[fac] += 1
    return o
o0, o1 = owners(S0), owners(S)
for f in o0:
    if o1[f] == 0: prob['faction lost every settlement'].append(f)
scr = open(O + C + 'campaign_script.txt', encoding='latin-1').read() + open(O + C + 'descr_win_conditions.txt', encoding='latin-1').read()
live_names = set(open(L + B + 'descr_regions.txt', encoding='latin-1').read().split())
for w in set(re.findall(r'\b\w+_[Pp]rovince\b|\bDLVA\w*_Region\b', scr)):
    if w in live_names and w not in dr: prob['script names a removed region'].append(w)
print('regions', len(dr), '| strat settlements', len(sr), '| markers', sum(mk.values()), '| ports', sum(pc.values()), '| towers', len(re.findall(r'^watchtower', S, re.M)))
print('settlements per faction (top):', o1.most_common(12))
print('PROBLEMS' if prob else 'NO PROBLEMS')
for k, v in prob.items(): print(' ', k, len(v), v[:6])
