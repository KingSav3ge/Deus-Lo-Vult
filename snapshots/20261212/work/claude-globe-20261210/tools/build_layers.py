"""Pass 1: resample every live map layer onto the globe layout, and fill what the live map lacks from the Victoria 3 world
heightmap (land/sea and height only; ground, climate and regions of the new land come in later passes).
usage: build_layers.py LIVE_DATA OUT_DATA"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import globe as g, newland as nl
D, O = sys.argv[1:3]; B = '/world/maps/base/'; os.makedirs(O + B, exist_ok=True); os.makedirs(O + '/world/maps/campaign/imperial_campaign', exist_ok=True)
W, H = g.W, g.H; SH = g.SH; NW, NH = 2 * W + 1, 2 * H + 1; SNH = 2 * SH + 1; SEA = 0x298ce9
VH = np.load(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'vic3_h8k.npy'))
mil = lambda p: np.degrees(1.25 * np.log(np.tan(np.pi / 4 + 0.4 * np.radians(np.clip(p, -89, 89)))))
def vic(lon, lat):
    fx = ((lon + 179.8905) / 0.043935) % VH.shape[1]; fy = np.clip(-22.85514 * mil(lat) + 2108.57, 0, VH.shape[0] - 1.001)
    x0 = fx.astype(int) % VH.shape[1]; y0 = fy.astype(int); x1 = (x0 + 1) % VH.shape[1]; y1 = y0 + 1; tx = fx - np.floor(fx); ty = fy - y0
    v = (VH[y0, x0] * (1 - tx) + VH[y0, x1] * tx) * (1 - ty) + (VH[y1, x0] * (1 - tx) + VH[y1, x1] * tx) * ty
    return v - 4884.0
def rtga(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; bpp = b[16] // 8
    return bytearray(b[:18 + b[0]]), np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * bpp).reshape(h, w, bpp), b[18 + b[0] + w * h * bpp:]
def wtga(p, hd, a, tail=b''):
    hd = bytearray(hd); h, w = a.shape[:2]; hd[12:14] = w.to_bytes(2, 'little'); hd[14:16] = h.to_bytes(2, 'little'); open(p, 'wb').write(bytes(hd) + a.tobytes() + tail)
def src_tiles():
    """per target tile: source tile index (nearest), has-live mask, block, lon, lat"""
    Y, X = np.mgrid[0:H, 0:W]; sx, sy, blk, lon, lat, live = g.new_to_old(X, Y)
    return np.clip(np.rint(sx).astype(np.int32), 0, W - 1), np.clip(np.rint(sy).astype(np.int32), 0, SH - 1), live, blk, lon, lat
def src_nodes():
    """per target node (row i, col j): source node coords (float), has-live mask, block, lon, lat. node = 2*tile + 1"""
    out = [np.zeros((NH, NW), np.float32) for _ in range(2)] + [np.zeros((NH, NW), bool), np.zeros((NH, NW), np.uint8), np.zeros((NH, NW), np.float32), np.zeros((NH, NW), np.float32)]
    for i0 in range(0, NH, 256):
        I, J = np.mgrid[i0:min(NH, i0 + 256), 0:NW]; sx, sy, blk, lon, lat, live = g.new_to_old((J - 1) / 2.0, (I - 1) / 2.0)
        sl = slice(i0, i0 + I.shape[0]); out[0][sl] = 2 * sx + 1; out[1][sl] = 2 * sy + 1; out[2][sl] = live; out[3][sl] = blk; out[4][sl] = lon; out[5][sl] = lat
    return out
if __name__ == '__main__':
    tx, ty, tlive, tblk, tlon, tlat = src_tiles(); np.savez_compressed(O + '/TILES.npz', tx=tx, ty=ty, live=tlive, blk=tblk, lon=tlon.astype(np.float32), lat=tlat.astype(np.float32))
    nj, ni, nlive, nblk, nlon, nlat = src_nodes(); nji = np.clip(np.rint(nj).astype(np.int32), 0, NW - 1); nii = np.clip(np.rint(ni).astype(np.int32), 0, SNH - 1)
    np.savez_compressed(O + '/NODES.npz', live=nlive, blk=nblk, lon=nlon, lat=nlat)
    # heights (float32, bilinear from live; Vic3 elsewhere)
    raw = open(D + B + 'map_heights.hgt', 'rb').read(); hd = raw[:8]; hg = np.frombuffer(raw, np.float32, offset=8).reshape(SNH, NW); hd = NW.to_bytes(4, 'little') + NH.to_bytes(4, 'little')
    j0 = np.clip(np.floor(nj).astype(np.int32), 0, NW - 2); i0 = np.clip(np.floor(ni).astype(np.int32), 0, SNH - 2); fx = np.clip(nj - j0, 0, 1); fy = np.clip(ni - i0, 0, 1)
    hl = (hg[i0, j0] * (1 - fx) + hg[i0, j0 + 1] * fx) * (1 - fy) + (hg[i0 + 1, j0] * (1 - fx) + hg[i0 + 1, j0 + 1] * fx) * fy
    near = hg[nii, nji]; hl = np.where((np.sign(hg[i0, j0]) != np.sign(hg[i0 + 1, j0 + 1])) | (np.sign(hg[i0, j0 + 1]) != np.sign(hg[i0 + 1, j0])), near, hl)   # keep coasts crisp
    hv = vic(nlon, nlat)
    cls = nl.cls_at(nlon, nlat); water = np.where(cls == 0, hv <= 0, cls <= 2)        # land or water by Victoria 3 province class
    hf = np.where(water, np.where(cls == 2, -20.0, np.maximum(-3000.0, np.minimum(-25.0, hv * 0.6))), np.maximum(nl.metres(hv), 3.0))
    II, JJ = np.mgrid[0:NH, 0:NW]; cape = (nblk == 2) & (nlon > 14) & (nlon < 46) & (II >= NH - 14); nlive = nlive & ~cape; hf = np.where(cape, -60.0, hf)   # keep the Barents Sea open past the North Cape
    hnew = np.where(nlive, hl, np.where(nblk > 0, hf, -3122.256)).astype(np.float32)
    open(O + B + 'map_heights.hgt', 'wb').write(hd + hnew.tobytes()); np.save(O + '/FILLMASK.npy', (~nlive) & (nblk > 0))
    # categorical vertex layers
    fill = ~nlive; fl = fill & (hnew > 0); fw = fill & ~fl
    for f in ('map_ground_types.tga', 'map_climates.tga', 'map_heights.tga'):
        h0, a, tail = rtga(D + B + f); n = a[nii, nji].copy()
        if f == 'map_ground_types.tga':
            n[(nblk == 1) & g.waste(nlon, nlat) & (hnew > 0)] = nl.K(0x404040)   # wasteland: impassable
            gk = nl.ground(cls, hnew, nlon, nlat, hnew.shape); n[fl] = np.stack(nl.K(gk), -1).astype(np.uint8)[fl]; n[fw] = nl.K(0x800000); n[fw & (cls == 2)] = nl.K(0xc40000)
        if f == 'map_climates.tga':
            ck = nl.climate(cls, hnew, nlon, nlat, hnew.shape); n[fl] = np.stack(nl.K(ck), -1).astype(np.uint8)[fl]; n[fw] = nl.K(0xf26522)
        if f == 'map_heights.tga':
            gv = np.clip(hnew / 40.0 + 1, 1, 255).astype(np.uint8); n[fl] = np.stack([gv, gv, gv], -1)[fl]; n[fw] = (40, 0, 0)
        wtga(O + B + f, h0, n, tail)
    h0, a, tail = rtga(D + B + 'map_roughness.tga'); wtga(O + B + 'map_roughness.tga', h0, a[np.clip(nii[:2 * H, :2 * W], 0, a.shape[0] - 1), np.clip(nji[:2 * H, :2 * W], 0, a.shape[1] - 1)].copy(), tail)
    # tile layers: regions (new land gets a holding colour 0x010203 until regions are drawn), features (cliffs only for now)
    h0, a, tail = rtga(D + B + 'map_regions.tga'); K = (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
    from scipy import ndimage
    mk = K == 0; idx = ndimage.distance_transform_edt(mk | (K == 0xffffff) | (K == SEA), return_distances=False, return_indices=True); K[mk] = K[idx[0][mk], idx[1][mk]]; K[K == 0xffffff] = SEA
    tlive = tlive & nlive[1::2, 1::2][:H, :W]
    k = K[ty, tx]; hc = hnew[1::2, 1::2][:H, :W]; k[~tlive] = SEA; k[(~tlive) & (tblk > 0) & (hc > 0)] = 0x010203
    out = np.stack([k & 255, (k >> 8) & 255, (k >> 16) & 255], -1).astype(np.uint8); wtga(O + B + 'map_regions.tga', h0, out, tail)
    h0, a, tail = rtga(D + B + 'map_features.tga'); f = a[ty, tx].copy(); cl = (f[..., 0] == 0) & (f[..., 1] == 255) & (f[..., 2] == 0) & tlive; f[:] = 0; f[cl] = (0, 255, 0); wtga(O + B + 'map_features.tga', h0, f, tail)
    h0, a, tail = rtga(D + B + 'map_trade_routes.tga'); n = a[np.clip(ty, 0, a.shape[0] - 1), np.clip(tx, 0, a.shape[1] - 1)].copy(); n[~tlive] = a[0, 0]; wtga(O + B + 'map_trade_routes.tga', h0, n, tail)
    h0, a, tail = rtga(D + B + 'map_fog.tga'); wtga(O + B + 'map_fog.tga', h0, a[nii, nji].copy(), tail)
    import json; WC = W; json.dump(dict(WC=WC), open(O + '/WC.json', 'w')); print('east cut at column', WC)   # Ian's line on globe-v10 (preview x 1497 of 1700)
    print('tiles: live', int(tlive.sum()), 'new land', int((k == 0x010203).sum()), 'land total', int((k != SEA).sum()))
