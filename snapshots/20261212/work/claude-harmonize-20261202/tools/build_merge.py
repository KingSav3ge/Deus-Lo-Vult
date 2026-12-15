"""Apply a merge PLAN.json to copies of the live files.
usage: build_merge.py DATA_DIR INVENTORY.json PLAN.json OUT_DATA_DIR
Writes OUT/world/maps/base/{map_regions.tga,descr_regions.txt} and
OUT/world/maps/campaign/imperial_campaign/{descr_strat.txt,descr_regions_and_settlement_name_lookup.txt,
campaign_script.txt,descr_win_conditions.txt}, plus MERGE-REPORT.json."""
import sys, os, re, json, collections, hashlib
import numpy as np
D, INV, PLAN, O = sys.argv[1:5]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
os.makedirs(O + B, exist_ok=True); os.makedirs(O + C, exist_ok=True)
inv = json.load(open(INV)); E = {e['region']: e for e in inv['entries']}
plan = json.load(open(PLAN))
parent = {m['absorbed']: m['keeper'] for m in plan['merges']}
def root(r):
    while r in parent: r = parent[r]
    return r
absorbed = set(parent)
kids = collections.defaultdict(list)
for a in absorbed: kids[root(a)].append(a)
W, H = 3400, 1540
def ck(e): return (e['rgb'][0] << 16) | (e['rgb'][1] << 8) | e['rgb'][2]
rep = {'absorbed': len(absorbed)}
# ---- map_regions
b = bytearray(open(D + B + 'map_regions.tga', 'rb').read()); off = 18 + b[0]
a = np.frombuffer(bytes(b), np.uint8, offset=off, count=W * H * 3).reshape(H, W, 3).copy()
key = (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
def paint(mask, e): a[mask] = (e['rgb'][2], e['rgb'][1], e['rgb'][0])
has_port = {k: bool(E[k].get('ports')) for k in kids}
ports_removed = ports_kept = 0
for k, lst in kids.items():
    ke = E[k]
    for r in lst:
        re_ = E[r]
        paint(key == ck(re_), ke)
        x, y = re_['city']; paint(np.zeros_like(key, bool) | ((np.arange(H)[:, None] == y) & (np.arange(W)[None, :] == x)), ke)
        for px, py in re_.get('ports', []):
            if has_port[k]:
                a[py, px] = (ke['rgb'][2], ke['rgb'][1], ke['rgb'][0]); ports_removed += 1
            else:
                has_port[k] = True; ports_kept += 1
rep['ports_removed'] = ports_removed; rep['ports_inherited'] = ports_kept
b[off:off + W * H * 3] = a.tobytes()
open(O + B + 'map_regions.tga', 'wb').write(bytes(b))
# ---- descr_regions (drop absorbed entries, keeper takes the union of hidden resource tags)
txt = open(D + B + 'descr_regions.txt', encoding='latin-1', newline='').read()
nl = '\r\n' if '\r\n' in txt else '\n'
lines = txt.split(nl)
out = []; i = 0; order = []
while i < len(lines):
    l = lines[i]
    if l and not l.startswith((';', '\t', ' ')) and l.strip() in E:
        j = i + 1
        while j < len(lines) and lines[j].strip() and lines[j].startswith(('	', ' ')): j += 1
        name = l.strip()
        if name in absorbed:
            i = j + (1 if j < len(lines) and not lines[j].strip() else 0); continue
        blk = lines[i:j]
        if name in kids:
            ri = 6 if blk[1].strip().startswith('legion:') else 5
            tags = [t.strip() for t in blk[ri].split(',') if t.strip() and t.strip() != 'none']
            for r in kids[name]:
                for t in E[r]['resources'].split(','):
                    t = t.strip()
                    if t and t != 'none' and t not in tags: tags.append(t)
            blk[ri] = '\t' + (', '.join(tags) if tags else 'none')
        out += blk; order.append(name); i = j
    else:
        out.append(l); i += 1
open(O + B + 'descr_regions.txt', 'w', encoding='latin-1', newline='').write(nl.join(out))
lk = open(D + C + 'descr_regions_and_settlement_name_lookup.txt', encoding='latin-1', newline='').read()
lnl = '\r\n' if '\r\n' in lk else '\n'
open(O + C + 'descr_regions_and_settlement_name_lookup.txt', 'w', encoding='latin-1', newline='').write(
    lnl.join(x for n in order for x in (n, E[n]['settlement'])) + lnl)
rep['regions_after'] = len(order)
# ---- descr_strat
st = open(D + C + 'descr_strat.txt', encoding='latin-1', newline='').read()
snl = '\r\n' if '\r\n' in st else '\n'
removed = 0
def drop(m):
    global removed
    rg = re.search(r'^\s*region\s+(\S+)', m.group(0), re.M)
    if rg and rg.group(1) in absorbed: removed += 1; return ''
    return m.group(0)
st = re.sub(r'^settlement\b[^{]*\{.*?^\}[ \t]*(?:\r?\n)?(?:[ \t]*\r?\n)?', drop, st, flags=re.M | re.S)
rep['strat_settlements_removed'] = removed
moveto = {tuple(E[r]['city']): tuple(E[root(r)]['city']) for r in absorbed}
moved = []
def mv(m):
    p = (int(m.group(2)), int(m.group(4)))
    if p in moveto and not os.environ.get('KEEP_CHARS'):
        q = moveto[p]; moved.append([m.group(0)[:60], p, q])
        return '%s%d%s%d' % (m.group(1), q[0], m.group(3), q[1])
    return m.group(0)
st = re.sub(r'^(character\b[^\n]*?x\s+)(\d+)(\s*,\s*y\s+)(\d+)', mv, st, flags=re.M)
rep['characters_moved_to_keeper'] = len(moved)
# watchtower section: rename absorbed region headers to keeper, then fold duplicate headers together
k0 = st.find('start of regions section')
if k0 >= 0:
    head, sect = st[:k0], st[k0:]
    blocks = re.split(r'(?m)^(?=region\s+\S+)', sect)
    pre, regs = blocks[0], collections.OrderedDict()
    tail = ''
    for blk in blocks[1:]:
        m = re.match(r'region\s+(\S+)', blk); name = root(m.group(1))
        body = blk.split(snl, 1)[1] if snl in blk else ''
        sm = re.search(r'(?m)^script\b', body)
        if sm: tail = body[sm.start():]; body = body[:sm.start()]
        tw = re.findall(r'(?m)^watchtower[^\r\n]*', body)
        if name not in regs: regs[name] = {'body': body, 'extra': []}
        else: regs[name]['extra'] += tw
    sect = pre
    for name, v in regs.items():
        body = v['body']
        if v['extra']:
            body = body.rstrip('\r\n') + snl + snl.join(v['extra']) + snl + snl
        sect += 'region ' + name + snl + body
    st = head + sect + tail
open(O + C + 'descr_strat.txt', 'w', encoding='latin-1', newline='').write(st)
# ---- scripts: absorbed region names -> keeper
for f in ('campaign_script.txt', 'descr_win_conditions.txt'):
    t = open(D + C + f, encoding='latin-1', newline='').read()
    n0 = 0
    def sub(m):
        global n0
        if m.group(0) in absorbed: n0 += 1; return root(m.group(0))
        return m.group(0)
    t = re.sub(r'\b[A-Za-z0-9_]+\b', sub, t)
    if f == 'descr_win_conditions.txt':      # de-duplicate names inside hold_regions lines
        t = re.sub(r'(?m)^([ \t]*(?:\w+[ \t]+)?hold_regions)([^\r\n]*)',
                   lambda m: m.group(1) + ' ' + ' '.join(dict.fromkeys(m.group(2).split())), t)
    open(O + C + f, 'w', encoding='latin-1', newline='').write(t)
    rep['renamed_in_' + f] = n0
for p in (B + 'map_regions.tga', B + 'descr_regions.txt', C + 'descr_strat.txt', C + 'campaign_script.txt',
          C + 'descr_win_conditions.txt', C + 'descr_regions_and_settlement_name_lookup.txt'):
    rep.setdefault('in', {})[p] = hashlib.sha256(open(D + p, 'rb').read()).hexdigest()[:8]
    rep.setdefault('out', {})[p] = hashlib.sha256(open(O + p, 'rb').read()).hexdigest()[:8]
json.dump(rep, open(O + '/MERGE-REPORT.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
