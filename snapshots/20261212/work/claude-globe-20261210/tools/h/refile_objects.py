"""Refile watchtower/fort lines in descr_strat's regions section under the region they actually stand in
(the engine skips a fort filed under another region). usage: refile_objects.py DATA STRAT_IN [STRAT_OUT]
No STRAT_OUT = check only (exit 1 if any misfiled)."""
import sys, re, numpy as np
D, SIN = sys.argv[1:3]; SOUT = sys.argv[3] if len(sys.argv) > 3 else None
b = open(D + '/world/maps/base/map_regions.tga', 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8
a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
k = (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
dr = open(D + '/world/maps/base/descr_regions.txt', encoding='latin-1').read().split('\n'); inv = {}
for i, l in enumerate(dr):
    m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?', l)
    if m:
        j = i - 1
        while dr[j].startswith(('\t', ' ')): j -= 1
        inv[(int(m.group(1)) << 16) | (int(m.group(2)) << 8) | int(m.group(3))] = dr[j].strip()
st = open(SIN, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in st else '\n'
sec = st.find('start of regions section'); head, body = st[:sec], st[sec:]
lines = body.split('\n'); cur = None; moves = []; keep = []
for ln in lines:
    m = re.match(r'region\s+(\S+)', ln)
    if m: cur = m.group(1)
    m2 = re.match(r'(fort|watchtower)\s+(\d+)[ ,]+(\d+)', ln)
    if m2 and cur:
        r = inv.get(int(k[int(m2.group(3)), int(m2.group(2))]))
        if r and r != cur: moves.append((r, ln, cur)); continue
    keep.append(ln)
for r, ln, cur in moves: print(ln.strip()[:60], ':', cur, '->', r)
print('misfiled objects:', len(moves))
if not SOUT: sys.exit(1 if moves else 0)
for r, ln, cur in moves:
    idx = next((i for i, l in enumerate(keep) if re.match(r'region\s+%s\s*\r?$' % re.escape(r), l)), None)
    if idx is None:      # no block yet: add one before the script line
        sidx = next(i for i, l in enumerate(keep) if re.match(r'script\b', l))
        keep[sidx:sidx] = ['region ' + r + ('\r' if nl == '\r\n' else ''), 'farming_level 0' + ('\r' if nl == '\r\n' else ''), 'famine_threat 0' + ('\r' if nl == '\r\n' else ''), ln, '\r' if nl == '\r\n' else '']
        continue
    j = idx + 1
    while j < len(keep) and keep[j].strip(): j += 1
    keep.insert(j, ln)
open(SOUT, 'w', encoding='latin-1', newline='').write(head + '\n'.join(keep))
