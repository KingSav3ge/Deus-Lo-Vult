"""Move watchtowers and forts the engine rejects ("positioned on an invalid tile") to the nearest valid tile in the
same region; drop any with no valid tile nearby. Engine rule (fitted on the 2026-12-03 launch log, 1262/1262 rejections
explained, 0 false positives): the tile's centre ground node must not be dense forest, mountains, high mountains,
impassable or water, and the tile must be 2+ tiles from any settlement or port marker.
usage: fix_invalid_objects.py STAGE_DATA LIVE_DATA      (rewrites STAGE descr_strat, writes STAGE/FIX-OBJECTS.json)"""
import sys, re, json
import numpy as np
from scipy import ndimage
O, L = sys.argv[1:3]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
W, H = 3400, 1750
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8
    a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
def base(f): return (O if __import__('os').path.exists(O + B + f) else L) + B + f
k = rd(base('map_regions.tga')); feat = rd(base('map_features.tga')); gn = rd(base('map_ground_types.tga'))
gc = gn[1::2, 1::2][:H, :W]
hg = np.fromfile(base('map_heights.hgt'), '<f4', offset=8, count=6801 * 3501).reshape(3501, 6801)[1::2, 1::2][:H, :W]
BADG = [0x004000, 0x624141, 0xc48080, 0x404040, 0x000040, 0xc40000, 0x800000, 0x400000]
SEA, PORT, CITY = 0x298ce9, 0xffffff, 0
mk = (k == CITY) | (k == PORT)
dmk = ndimage.distance_transform_edt(~mk)
engine_ok = ~np.isin(gc, BADG) & (dmk >= 2) & ~np.isin(k, [SEA, PORT, CITY])
# stricter for new spots: no river, land height, 3+ from markers
good = engine_ok & (feat == 0) & (hg > 0) & (dmk >= 3)
st = open(O + C + 'descr_strat.txt', encoding='latin-1', newline='').read()
occ = set()
for pat in (r'^\s*resource\s+\w+\s*,\s*(\d+)\s*,\s*(\d+)', r'x\s+(\d+)\s*,\s*y\s+(\d+)'):
    occ |= {(int(a), int(b)) for a, b in re.findall(pat, st, re.M)}
pat = re.compile(r'(?m)^(watchtower|fort)\s+(\d+)[ ,]+(\d+)')
allobj = [(m.start(), m.end(), m.group(1), int(m.group(2)), int(m.group(3))) for m in pat.finditer(st)]
placed = np.zeros((H, W), bool)
for _, _, t, x, y in allobj:
    if engine_ok[y, x]: placed[y, x] = True
om = np.zeros((H, W), bool)
for x, y in occ:
    if 0 <= y < H and 0 <= x < W: om[y, x] = True
moved, dropped = [], []
edits = []
for s, e, t, x, y in allobj:
    if engine_ok[y, x]: continue
    rad = 8 if t == 'fort' else 6; sp = 3 if t == 'fort' else 4
    y0, y1, x0, x1 = max(y - rad, 0), min(y + rad + 1, H), max(x - rad, 0), min(x + rad + 1, W)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    ok = good[y0:y1, x0:x1] & (k[y0:y1, x0:x1] == k[y, x]) & ~om[y0:y1, x0:x1]
    # spacing from already placed towers/forts
    pl = placed[max(y0 - sp, 0):y1 + sp, max(x0 - sp, 0):x1 + sp]
    if pl.any():
        dpl = ndimage.distance_transform_edt(~pl)[y0 - max(y0 - sp, 0):, x0 - max(x0 - sp, 0):][:y1 - y0, :x1 - x0]
        ok &= dpl >= sp
    d = (yy - y) ** 2 + (xx - x) ** 2; d = np.where(ok & (d <= rad * rad), d, 10 ** 9)
    j = np.unravel_index(np.argmin(d), d.shape)
    if d[j] >= 10 ** 9:
        dropped.append([t, x, y]); edits.append((s, e, None)); continue
    nx, ny = int(xx[j]), int(yy[j]); placed[ny, nx] = True
    moved.append([t, x, y, nx, ny]); edits.append((s, e, (t, nx, ny)))
for s, e, new in sorted(edits, key=lambda v: -v[0]):
    line_end = st.find('\n', e); line_end = len(st) if line_end < 0 else line_end + 1
    if new is None: st = st[:s] + st[line_end:]
    else:
        old = st[s:e]; t, nx, ny = new
        if t == 'watchtower': rep = 'watchtower \t%d %d' % (nx, ny)
        else: rep = re.sub(r'^fort\s+\d+[ ,]+\d+', 'fort %d %d' % (nx, ny), old)
        st = st[:s] + rep + st[e:]
# drop region headers left empty
nl = '\r\n' if '\r\n' in st else '\n'
st = re.sub(r'(?m)^region\s+\S+\r?\nfarming_level 0\r?\nfamine_threat 0\r?\n(?:\r?\n)+(?=region\s|script\b)', '', st)
open(O + C + 'descr_strat.txt', 'w', encoding='latin-1', newline='').write(st)
left = [(t, x, y) for t, x, y in ((m.group(1), int(m.group(2)), int(m.group(3))) for m in pat.finditer(st)) if not engine_ok[y, x]]
rep = {'invalid_before': len(edits), 'moved': len(moved), 'dropped': len(dropped), 'invalid_after': len(left),
       'moved_list': moved, 'dropped_list': dropped}
json.dump(rep, open(O + '/FIX-OBJECTS.json', 'w'), indent=1)
print({a: b for a, b in rep.items() if not a.endswith('list')},
      'forts moved', sum(1 for m in moved if m[0] == 'fort'), 'forts dropped', sum(1 for m in dropped if m[0] == 'fort'))
