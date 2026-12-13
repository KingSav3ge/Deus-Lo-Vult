"""Paint the empty interior of folded wasteland regions impassable (ground 404040) and clear objects there.
Interior = absorbed tiles >= 5 tiles from sea, >= 3 from a river, >= 10 from any settlement.
usage: paint_wasteland.py STAGE_DATA PREMERGE_DATA FOLDS.txt   (rewrites STAGE map_ground_types + descr_strat; writes STAGE/WASTE.json)"""
import sys, re, json, numpy as np
from scipy import ndimage
SD, OV, FOLDS = sys.argv[1:4]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
def rdraw(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; off = 18 + b[0]
    return b, off, np.frombuffer(b, np.uint8, offset=off, count=w * h * 3).reshape(h, w, 3).copy()
def key(a): return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
def cols(p):
    dr = open(p, encoding='latin-1').read().split('\n'); col = {}
    for i, l in enumerate(dr):
        m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?', l)
        if m:
            j = i - 1
            while dr[j].startswith(('\t', ' ')): j -= 1
            col[dr[j].strip()] = (int(m.group(1)) << 16) | (int(m.group(2)) << 8) | int(m.group(3))
    return col
k0 = key(rdraw(OV + B + 'map_regions.tga')[2]); k = key(rdraw(SD + B + 'map_regions.tga')[2])
feat = key(rdraw(OV + B + 'map_features.tga')[2])
c0 = cols(OV + B + 'descr_regions.txt'); c1 = cols(SD + B + 'descr_regions.txt')
folds = [l.split() for l in open(FOLDS) if l.strip()]
sea = (k == 0x298ce9) | (k == 0xffffff)
far = (ndimage.distance_transform_edt(~sea) >= 5) & (ndimage.distance_transform_edt(feat == 0) >= 3) & (ndimage.distance_transform_edt(k != 0) >= 10)
paint = np.zeros(k.shape, bool); rep = {'folds': []}
for a, kp in folds:
    m = (k0 == c0[a]) & (k == c1[kp])
    p = m & far; paint |= p
    rep['folds'].append({'absorbed': a, 'keeper': kp, 'tiles': int(m.sum()), 'impassable': int(p.sum())})
gb, go, ga = rdraw(SD + B + 'map_ground_types.tga')
ys, xs = np.nonzero(paint)
for y, x in zip(ys, xs): ga[2 * y:2 * y + 3, 2 * x:2 * x + 3] = 0x40
open(SD + B + 'map_ground_types.tga', 'wb').write(gb[:go] + ga.tobytes() + gb[go + ga.size:])
S = SD + C + 'descr_strat.txt'; st = open(S, encoding='latin-1', newline='').read()
cnt = {'resource': 0, 'watchtower': 0, 'fort': 0, 'character': 0}
def hit(x, y): return paint[int(y), int(x)]
def obj(m):
    if hit(m.group(2), m.group(3)): cnt[m.group(1)] += 1; return ''
    return m.group(0)
st = re.sub(r'(?m)^(resource)\s+\w+,\s*(\d+),\s*(\d+)[^\n]*\n', obj, st)
st = re.sub(r'(?m)^(watchtower)\s+(\d+)\s+(\d+)[^\n]*\n', obj, st)
st = re.sub(r'(?m)^(fort)\s+(\d+)\s+(\d+)[^\n]*\n', obj, st)
CH = re.compile(r'(?ms)^character\b[^\r\n]*?x\s+(\d+),\s*y\s+(\d+)[^\r\n]*\r?\n.*?(?=^\s*\r?$|^character\b|^character_record\b|^relative\b|^faction\b)')
gone = []
def chr_(m):
    if hit(m.group(1), m.group(2)): gone.append(m.group(0).split('\n')[0][:80]); return ''
    return m.group(0)
st = CH.sub(chr_, st); cnt['character'] = len(gone)
open(S, 'w', encoding='latin-1', newline='').write(st)
rep['removed'] = cnt; rep['characters'] = gone; rep['impassable_tiles'] = int(paint.sum())
json.dump(rep, open(SD + '/WASTE.json', 'w'), indent=1); print(json.dumps(rep)[:1500])
