"""Keep thin sea features (navigable rivers, narrow straits, channels) connected after the warp: every 4-adjacent pair of
old sea tiles that sit within 2 tiles of land is drawn as a 4-connected line at the new positions and painted sea
(never over markers or ports). Heights/ground are lowered on the painted tiles' nodes (water ground, ocean-ish depth).
usage: sea_channels.py DATA OUT"""
import sys, os, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__)); import warp as WP
D, O = sys.argv[1:3]; B = '/world/maps/base/'; W, H, NW, NH = 3400, 1750, 6801, 3501; SH = 1540; SEAK = 0x298ce9
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; bpp = b[16] // 8; o = 18 + b[0]
    return b[:o], np.frombuffer(b, np.uint8, offset=o, count=w * h * bpp).reshape(h, w, bpp).copy(), b[o + w * h * bpp:]
key = lambda a: (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
K0 = key(rd(D + B + 'map_regions.tga')[1]); hdr, A, tail = rd(O + B + 'map_regions.tga'); K = key(A)
gone = WP.west_mask().copy(); gone[:, -1] = True   # the live map carries a stray river down its last column
s0 = ((K0 == SEAK) | (K0 == 0xffffff)) & ~gone
thin = s0 & (ndimage.distance_transform_edt(s0) <= 2.5)
NX, NY = WP.NX2, WP.NY2
def line4(x0, y0, x1, y1):
    if abs(x1 - x0) + abs(y1 - y0) > 8: return
    x, y = x0, y0; yield x, y
    while (x, y) != (x1, y1):
        dx, dy = x1 - x, y1 - y
        if abs(dx) >= abs(dy) and dx: x += 1 if dx > 0 else -1
        else: y += 1 if dy > 0 else -1
        yield x, y
must = np.zeros((H, W), bool)
for y, x in np.argwhere(thin):
    must[NY[y, x], NX[y, x]] = True
    for dy, dx in ((0, 1), (1, 0)):
        if y + dy < SH and x + dx < W and s0[y + dy, x + dx]:
            for px, py in line4(NX[y, x], NY[y, x], NX[y + dy, x + dx], NY[y + dy, x + dx]): must[py, px] = True
# every old river mouth keeps its sea tile
F0 = key(rd(D + B + 'map_features.tga')[1]); r0 = np.isin(F0, [0xff, 0xffff, 0xffffff]) & ~gone
for y, x in np.argwhere(r0):
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        yy, xx = y + dy, x + dx
        if 0 <= yy < SH and 0 <= xx < W and s0[yy, xx]:
            ny, nx = NY[yy, xx], NX[yy, xx]
            if (NY[y, x], NX[y, x]) == (ny, nx):            # squeezed onto the river tile itself: step outward
                ny = min(H - 1, max(0, ny + dy)); nx = min(W - 1, max(0, nx + dx))
            must[ny, nx] = True
mark = (K == 0) | (K == 0xffffff)
paint = must & ~mark & (K != SEAK)
# never paint the 4-neighbour of a settlement marker (keeps the settlement tile on land with a land approach)
paint &= ~ndimage.binary_dilation((K == 0) | (K == 0xffffff), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
K[paint] = SEAK
A[paint] = (233, 140, 41)
open(O + B + 'map_regions.tga', 'wb').write(hdr + A.tobytes() + tail)
# lower nodes of painted tiles: copy a typical shallow-water node from the old map (thin sea median)
hb = open(O + B + 'map_heights.hgt', 'rb').read(); hh = np.frombuffer(hb, '<f4', offset=8).reshape(NH, NW).copy()
h0 = np.frombuffer(open(D + B + 'map_heights.hgt', 'rb').read(), '<f4', offset=8).reshape(2 * SH + 1, NW)
c0 = h0[1::2, 1::2][:SH, :W]; shallow = float(np.median(c0[thin & (K0 == SEAK)]))
nodes = np.zeros((NH, NW), bool)
for dy in (0, 1, 2):
    for dx in (0, 1, 2): nodes[dy:dy + 2 * H:2, dx:dx + 2 * W:2][:H, :W] |= paint
hh[nodes] = np.minimum(hh[nodes], shallow)
open(O + B + 'map_heights.hgt', 'wb').write(hb[:8] + hh.astype('<f4').tobytes())
_, g0, _ = rd(D + B + 'map_ground_types.tga'); _, ht0, _ = rd(D + B + 'map_heights.tga')
ys, xs = np.argwhere(thin & (K0 == SEAK))[0]
for nm, src in (('map_ground_types.tga', g0), ('map_heights.tga', ht0)):
    h2, dst, t2 = rd(O + B + nm); dst[nodes] = src[2 * ys + 1, 2 * xs + 1]; open(O + B + nm, 'wb').write(h2 + dst.tobytes() + t2)
print('thin sea tiles', int(thin.sum()), 'painted sea', int(paint.sum()), 'shallow depth', shallow)
