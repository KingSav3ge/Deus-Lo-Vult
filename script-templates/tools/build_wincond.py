"""TEMPLATE: build descr_win_conditions.txt for EVERY faction from a short override table plus the live map.
DLVA has ~190 factions; hand-writing win conditions does not scale and goes stale whenever the map changes.
This tool derives sensible defaults from where each faction starts, and lets you override any faction.

usage: python build_wincond.py OUTFILE MOD_DATA_DIR SETTLEMENTS.csv TABLE.txt [VASSALS.txt]

SETTLEMENTS.csv  columns region,lon,lat (any coordinates; lon/lat are used for distance).
TABLE.txt        faction | tier | short hold | long hold | short outlive | long outlive
                 tier = great|major|strong|minor (or your own, see NUM). Empty cell = derive. '-' = none.
                 Region cells accept @lon,lat which resolves to the nearest settled region.
VASSALS.txt      key | vassal | master | ...   a vassal never gets its master or a fellow vassal as a target.
Fails (exit 1) on any unknown region, faction or region without a display name: a bad name in this file
crashes the faction picker, so the tool refuses to write it.
Rebuild this file whenever descr_strat, factions or vassals change (DLVA rule)."""
import sys, os, re, csv, math, collections
OUT, D, SETT, TAB = sys.argv[1:5]; VAS = sys.argv[5] if len(sys.argv) > 5 else None
CAMPAIGN = r'world\maps\campaign\imperial_campaign'          # <your campaign folder>
NAMES = r'text\imperial_campaign_regions_and_settlement_names.txt'
# tier -> (short take, long take, short hold count, long hold count, long outlive count)
NUM = dict(great=(60, 140, 4, 10, 2), major=(40, 90, 3, 8, 2), strong=(25, 50, 2, 6, 1), minor=(15, 30, 2, 5, 1))
RANGE = 12.0      # rival capitals further than this (in your coordinate units) are not automatic targets
def rd(p):
    b = open(p, 'rb').read()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'): return b.decode('utf-16')
    try: return b.decode('utf-8-sig')
    except UnicodeDecodeError: return b.decode('latin-1')
def nocom(t): return '\n'.join(l.split(';')[0] for l in t.splitlines())
err = []
SMF = re.findall(r'^faction\s+(\w+)', nocom(rd(os.path.join(D, 'descr_sm_factions.txt'))), re.M)
strat = nocom(rd(os.path.join(D, CAMPAIGN, 'descr_strat.txt')))
parts = re.split(r'^(faction\s+\w+.*)$', strat, flags=re.M)
OWN = collections.OrderedDict(); LVL = {}
for i in range(1, len(parts), 2):                       # settlements per faction, in file order (first = capital)
    fid = parts[i].split()[1].rstrip(',')
    OWN[fid] = []
    for m in re.finditer(r'^settlement[^\n]*\n\{(.*?)^\}', parts[i + 1], re.M | re.S):
        r = re.search(r'^\s*region\s+(\S+)', m.group(1), re.M).group(1)
        OWN[fid].append(r); LVL[r] = re.search(r'^\s*level\s+(\S+)', m.group(1), re.M).group(1)
ALIVE = {f for f, rs in OWN.items() if rs and f != 'slave'}
RNAME = dict(re.findall(r'^\{([^}]+)\}\s*(.*?)\s*$', rd(os.path.join(D, NAMES)), re.M))
POS = {r['region']: (float(r['lon']), float(r['lat'])) for r in csv.DictReader(open(SETT, encoding='utf-8'))}
LAND = set(POS)
def dist(a, b):
    (x1, y1), (x2, y2) = POS[a], POS[b]
    return math.hypot((x1 - x2) * math.cos(math.radians((y1 + y2) / 2)), y1 - y2)
def nearest(lon, lat):
    return min(LAND, key=lambda r: math.hypot((POS[r][0] - lon) * math.cos(math.radians(lat)), POS[r][1] - lat))
TABLE = {}
for l in open(TAB, encoding='utf-8'):
    l = l.strip()
    if not l or l.startswith('#'): continue
    f = [x.strip() for x in l.split('|')] + [''] * 6
    TABLE[f[0]] = dict(tier=f[1], sh=f[2], lh=f[3], so=f[4], lo=f[5])
MASTER = {}
if VAS:
    for l in open(VAS, encoding='utf-8'):
        if l.strip() and not l.startswith('#'): _k, v, m, *_ = l.split('|'); MASTER[v.strip()] = m.strip()
def friendly(a, b): return MASTER.get(a) == b or MASTER.get(b) == a or (a in MASTER and MASTER.get(a) == MASTER.get(b))
CAP = {f: rs[0] for f, rs in OWN.items() if rs and f != 'slave'}
def toks(s, fid):
    out = []
    s = re.sub(r'@(-?[\d.]+),(-?[\d.]+)', lambda m: nearest(float(m.group(1)), float(m.group(2))), s)
    for t in [x.strip() for x in s.split(',') if x.strip()]:
        if t not in LAND: err.append(fid + ': region ' + t + ' not on map')
        elif not RNAME.get(t): err.append(fid + ': region ' + t + ' has no display name')
        elif t not in out: out.append(t)
    return out
RANK = {'huge_city': 0, 'large_city': 1, 'city': 2, 'large_town': 3, 'town': 4, 'village': 5}
blocks = []
for fid in SMF:
    if fid == 'slave': continue
    row = TABLE.get(fid, {}); tier = row.get('tier') or 'minor'
    if tier not in NUM: err.append(fid + ': bad tier ' + tier); continue
    ts, tl, nsh, nlh, nlo = NUM[tier]
    own = OWN.get(fid, []); start = len(own)
    core = own[:1] + sorted(own[1:], key=lambda r: (RANK.get(LVL.get(r), 9), dist(r, own[0])))   # capital, then best towns nearby
    sh = toks(row['sh'], fid) if row.get('sh') else core[:nsh]
    if row.get('lh'): lh = toks(row['lh'], fid)
    else:
        lh = list(sh) + [r for r in core if r not in sh][:max(0, nlh // 2 - len(sh))]
        if own:
            friendland = {r for f, rs in OWN.items() if f != fid and friendly(fid, f) for r in rs}
            rivals = [f for f in sorted((f for f in CAP if f != fid and not friendly(fid, f)), key=lambda f: dist(CAP[f], own[0])) if dist(CAP[f], own[0]) <= RANGE]
            for f in rivals[:max(1, nlh // 3)]:
                if len(lh) < nlh and CAP[f] not in lh: lh.append(CAP[f])
            near = sorted((r for r in LAND if r not in own and r not in lh and r not in friendland),
                          key=lambda r: dist(r, own[0]) * (1.0 if LVL.get(r, 'village') != 'village' else 1.6))
            lh += near[:max(0, nlh - len(lh))]
    if not sh and not own: err.append(fid + ': dormant faction with no hold regions in the table')
    def outl(s, auto_n):
        if s == '-': L = []
        elif s: L = [x.strip() for x in s.split(',') if x.strip()]
        elif auto_n and own:
            L = [f for f in sorted((f for f in CAP if f != fid and not friendly(fid, f)), key=lambda f: dist(CAP[f], own[0])) if dist(CAP[f], own[0]) <= RANGE][:auto_n]
        else: L = []
        for x in L:
            if x not in SMF: err.append(fid + ': outlive ' + x + ' is not a faction')
        return [x for x in L if x in ALIVE and not friendly(fid, x)]
    so, lo = outl(row.get('so', ''), 0), outl(row.get('lo', ''), 1)
    s_take = max(ts, start + 10); l_take = max(tl, 3 * start, s_take + 10)
    b = [fid, 'hold_regions ' + ' '.join(lh), 'take_regions %d' % l_take]
    if lo: b.append('outlive ' + ' '.join(lo))
    b += ['short_campaign hold_regions ' + ' '.join(sh), 'take_regions %d' % s_take]
    if so: b.append('outlive ' + ' '.join(so))
    blocks.append('\r\n'.join(b))
if err: print('\n'.join('ERROR ' + e for e in err)); sys.exit(1)
open(OUT, 'wb').write(('\r\n\r\n'.join(blocks) + '\r\n').encode('ascii'))
print('wrote %s: %d factions' % (OUT, len(blocks)))
