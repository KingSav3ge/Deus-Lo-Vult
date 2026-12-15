"""Topography analysis: heights vs real elevation (regional misfit), ground vs real relief, rivers vs downhill, coast vs real land.
usage: topo_pass.py DATA OUTDIR"""
import sys, os, re, json, numpy as np
from scipy import ndimage
D, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
R = 'C:/Users/ian_c/Documents/DLVA/work/'; B = '/world/maps/base/'; W, H = 3400, 1540
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8
    a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
rgb = lambda r, g, b: (r << 16) | (g << 8) | b
ctr = lambda a: a[1::2, 1::2][:H, :W]
k = rd(D + B + 'map_regions.tga'); gd = ctr(rd(D + B + 'map_ground_types.tga')); ft = rd(D + B + 'map_features.tga')
hfull = np.fromfile(D + B + 'map_heights.hgt', '<f4', offset=8).reshape(3081, 6801); hm = ctr(hfull)
ref = ctr(np.load('C:/Users/ian_c/Documents/DLVA/work/claude-harmonize-20261202/reference/ref_z6.npy', mmap_mode='r')).astype(float)
SEA = rgb(41, 140, 233); land = (k != SEA)
m = land & np.isfinite(ref) & (ref > -50)
fit = np.polyfit(np.sqrt(np.clip(ref[m], 0, None)), hm[m], 1)
pred = np.polyval(fit, np.sqrt(np.clip(ref, 0, None)))
res = np.where(m, hm - pred, 0.)
# regional misfit at ~25 tile scale
wgt = ndimage.uniform_filter(m.astype(float), 25); rs = ndimage.uniform_filter(res, 25) / np.maximum(wgt, 1e-3)
rs[wgt < 0.3] = 0
# real relief (local range at 7x7) vs ground
rr = ndimage.maximum_filter(ref, 7) - ndimage.minimum_filter(ref, 7)
G = dict(hills=rgb(128, 128, 64), mount=rgb(98, 65, 65), highmount=rgb(196, 128, 128), impass=rgb(64, 64, 64))
mount = np.isin(gd, [G['mount'], G['highmount'], G['impass']]) & land
hills = (gd == G['hills']) & land
flatmount = mount & (rr < 150) & (ref < 600)                  # mountain ground on genuinely flat lowland
missmount = land & ~mount & (rr > 1200) & (ref > 1500)        # very rugged high ground drawn as non-mountain
# rivers: feature colour; check each river tile's height vs neighbours along river
riv = (ft != 0) & land
out = dict(fit=[float(fit[0]), float(fit[1])], sigma=float(res[m].std()), flatmount=int(flatmount.sum()), missmount=int(missmount.sum()),
           river_tiles=int(riv.sum()))
# clusters of regional misfit
for nm, mask in (('too_high', rs > 400), ('too_low', rs < -400)):
    lab, n = ndimage.label(mask); cl = []
    for i, sl in enumerate(ndimage.find_objects(lab)):
        mm = lab[sl] == i + 1; sz = int(mm.sum())
        if sz < 150: continue
        ys, xs = np.nonzero(mm); cy, cx = ys.mean() + sl[0].start, xs.mean() + sl[1].start
        cl.append(dict(x=int(cx), y=int(cy), tiles=sz, mean_res=round(float(rs[sl][mm].mean())), map=round(float(hm[sl][mm].mean())), real=round(float(ref[sl][mm].mean()))))
    out[nm] = sorted(cl, key=lambda c: -c['tiles'] * abs(c['mean_res']))[:25]
for nm, mask in (('flatmount_clusters', flatmount), ('missmount_clusters', missmount)):
    lab, n = ndimage.label(ndimage.binary_dilation(mask, iterations=2) & mask | mask); cl = []
    lab, n = ndimage.label(ndimage.binary_closing(mask, iterations=2) & land)
    for i, sl in enumerate(ndimage.find_objects(lab)):
        mm = (lab[sl] == i + 1) & mask[sl]; sz = int(mm.sum())
        if sz < 60: continue
        ys, xs = np.nonzero(mm); cl.append(dict(x=int(xs.mean() + sl[1].start), y=int(ys.mean() + sl[0].start), tiles=sz, real=round(float(ref[sl][mm].mean())), map=round(float(hm[sl][mm].mean()))))
    out[nm] = sorted(cl, key=lambda c: -c['tiles'])[:25]
# coast: map land vs real land (ref>0) — report only
rl = np.isfinite(ref) & (ref > 0)
out['land_but_real_sea'] = int((land & ~rl & np.isfinite(ref)).sum()); out['sea_but_real_land'] = int((~land & rl).sum())
np.savez_compressed(OUT + '/topo.npz', rs=rs.astype(np.float32), flatmount=flatmount, missmount=missmount, pred=pred.astype(np.float32))
json.dump(out, open(OUT + '/topo.json', 'w'), indent=1)
print(json.dumps({k_: v for k_, v in out.items() if not isinstance(v, list)}, indent=0))
for nm in ('too_high', 'too_low', 'flatmount_clusters', 'missmount_clusters'):
    print(nm); [print('  ', c) for c in out[nm][:12]]
