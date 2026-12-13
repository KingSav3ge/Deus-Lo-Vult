"""Minimap images on the new layout: resample the live radar maps through the globe transform; land and sea the live radar
never showed are coloured from the staged ground types, matched to the live radar's own colours. usage: radar.py LIVE OUT"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import globe as g
D, O = sys.argv[1:3]; C = '/world/maps/campaign/imperial_campaign/'; W, H = g.W, g.H
def rd(p, w=None, h=None):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; n = b[16] // 8; o = 18 + b[0]
    a = np.frombuffer(b, np.uint8, offset=o, count=w * h * n).reshape(h, w, n); top = bool(b[17] & 0x20)
    return b[:o], (a[::-1] if top else a).copy(), b[o + w * h * n:], top
key = lambda a: (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
K0 = key(rd(D + '/world/maps/base/map_regions.tga')[1]); K1 = key(rd(O + '/world/maps/base/map_regions.tga')[1])
G0 = key(rd(D + '/world/maps/base/map_ground_types.tga')[1])[1::2, 1::2][:H, :W]; G1 = key(rd(O + '/world/maps/base/map_ground_types.tga')[1])[1::2, 1::2][:H, :W]
os.makedirs(O + C, exist_ok=True)
for nm in ('radar_map1.tga', 'radar_map2.tga'):
    hd, a, tail, top = rd(D + C + nm); h, w = a.shape[:2]; sx_, sy_ = W / w, H / h
    V, U = np.mgrid[0:h, 0:w]; X = (U + 0.5) * sx_ - 0.5; Y = (V + 0.5) * sy_ - 0.5
    ox, oy, blk, lon, lat, live = g.new_to_old(X, Y)
    u0 = np.clip(((ox + 0.5) / sx_).astype(int), 0, w - 1); v0 = np.clip(((oy + 0.5) * h / g.SH).astype(int), 0, h - 1); out = a[v0, u0].copy()
    # colour table from the live radar: mean colour per ground type (land) and for sea
    tx = np.clip(np.rint(X).astype(int), 0, W - 1); ty = np.clip(np.rint(Y).astype(int), 0, H - 1); ty0 = np.clip(np.rint((V + 0.5) * g.SH / h - 0.5).astype(int), 0, g.SH - 1)
    g0 = G0[ty0, tx]; s0 = K0[ty0, tx] == 0x298ce9; g1 = G1[ty, tx]; s1 = K1[ty, tx] == 0x298ce9
    seac = a[s0].mean(0); landc = a[~s0].mean(0); tab = {int(v): a[(g0 == v) & ~s0].mean(0) for v in np.unique(g0[~s0]) if ((g0 == v) & ~s0).sum() > 30}
    fill = ~live
    out[fill & s1] = seac.astype(np.uint8)
    for v in np.unique(g1[fill & ~s1]): out[fill & ~s1 & (g1 == v)] = tab.get(int(v), landc).astype(np.uint8)
    if a.shape[2] == 4: out[fill, 3] = int(np.median(a[..., 3]))
    open(O + C + nm, 'wb').write(hd + (out[::-1] if top else out).tobytes() + tail); print(nm, w, h, 'filled px', int(fill.sum()))
