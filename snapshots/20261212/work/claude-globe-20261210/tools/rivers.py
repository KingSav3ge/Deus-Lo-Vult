"""Rebuild map_features rivers on the re-projected map: each 4-adjacent pair of old river tiles becomes a 4-connected line
between their new positions; sources and fords keep their role at their new tile; point features (yellow land bridges,
red volcanoes) are moved. Then: trim river tiles that landed on sea/markers, thin 2x2 blocks, re-attach mouths.
usage: rivers.py DATA OUT"""
import sys, os, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__)); import warp as WP
D, O = sys.argv[1:3]; B = '/world/maps/base/'; W, H = 3400, 1750; SH = 1540; SEAK = 0x298ce9
def rd(p):
    b = open(p, 'rb').read(); o = 18 + b[0]; hh_ = b[14] | b[15] << 8; return b[:o], np.frombuffer(b, np.uint8, offset=o, count=W * hh_ * 3).reshape(hh_, W, 3).copy(), b[o + W * hh_ * 3:]
key = lambda a: (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
_, f0, _ = rd(D + B + 'map_features.tga'); F0 = key(f0)
hdr, f1, tail = rd(O + B + 'map_features.tga'); F1 = key(f1)
K = key(rd(O + B + 'map_regions.tga')[1]); sea = K == SEAK; mark = (K == 0) | (K == 0xffffff)
gone = WP.west_mask().copy(); gone[:, -1] = True   # the live map carries a stray river down its last column
net0 = np.isin(F0, [0xff, 0xffff, 0xffffff]) & ~gone
NX, NY = WP.NX2, WP.NY2
riv = np.zeros((H, W), bool)
def line4(x0, y0, x1, y1):
    if abs(x1 - x0) + abs(y1 - y0) > 8: return []
    pts = [(x0, y0)]; x, y = x0, y0
    while (x, y) != (x1, y1):
        dx, dy = x1 - x, y1 - y
        if abs(dx) >= abs(dy) and dx: x += 1 if dx > 0 else -1
        else: y += 1 if dy > 0 else -1
        pts.append((x, y))
    return pts
ys, xs = np.nonzero(net0)
for y, x in zip(ys, xs):
    riv[NY[y, x], NX[y, x]] = True
    for dy, dx in ((0, 1), (1, 0)):
        if y + dy < SH and x + dx < W and net0[y + dy, x + dx]:
            for px, py in line4(NX[y, x], NY[y, x], NX[y + dy, x + dx], NY[y + dy, x + dx]): riv[py, px] = True
# extend every old mouth across any land row the stretch inserted between it and its sea tile
s0 = np.isin(key(rd(D + B + 'map_regions.tga')[1]), [SEAK]) & ~gone
for y, x in zip(ys, xs):
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        yy, xx = y + dy, x + dx
        if 0 <= yy < SH and 0 <= xx < W and s0[yy, xx]:
            ex, ey = NX[y, x], NY[y, x]; tx, ty = NX[yy, xx], NY[yy, xx]
            if not sea[ty, tx]:
                win = sea[max(0, ey - 4):ey + 5, max(0, ex - 4):ex + 5]; c = np.argwhere(win)
                if not len(c): continue
                c = c + [max(0, ey - 4), max(0, ex - 4)]; d = np.abs(c[:, 0] - ey) + np.abs(c[:, 1] - ex); ty, tx = c[d.argmin()]
            for px, py in line4(ex, ey, int(tx), int(ty))[:-1]: riv[py, px] = True
src = np.zeros((H, W), bool); ford = np.zeros((H, W), bool)
for code, arr in ((0xffffff, src), (0xffff, ford)):
    for y, x in np.argwhere((F0 == code) & ~gone): arr[NY[y, x], NX[y, x]] = True
riv &= ~sea & ~mark
K4 = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
nb = lambda m: ndimage.convolve(m.astype(np.int8), K4, mode='constant')
# thin 2x2 blocks: drop the corner with the most river neighbours that is not a source/ford
for _ in range(6):
    blk = riv[:-1, :-1] & riv[1:, :-1] & riv[:-1, 1:] & riv[1:, 1:]
    if not blk.any(): break
    n = nb(riv)
    for y, x in np.argwhere(blk):
        if not (riv[y, x] and riv[y + 1, x] and riv[y, x + 1] and riv[y + 1, x + 1]): continue
        c = [(y, x), (y + 1, x), (y, x + 1), (y + 1, x + 1)]; c = [p for p in c if not src[p] and not ford[p]]
        if c: riv[min(c, key=lambda p: n[p])] = False
seaadj = nb(sea) > 0
# re-attach components that lost their mouth: shortest land path from the component to a sea-adjacent tile
import heapq
lab, nlab = ndimage.label(riv, structure=K4)
hasm = np.zeros(nlab + 1, bool); hasm[np.unique(lab[riv & seaadj])] = True
dsea = ndimage.distance_transform_edt(~seaadj)
block = sea | mark | ndimage.binary_dilation(mark, K4.astype(bool))
fixed = dropped = 0
for i in range(1, nlab + 1):
    if hasm[i]: continue
    m = lab == i
    if m.sum() <= 2: riv[m] = False; dropped += 1; continue
    other = riv & ~m; onb = nb(other) > 0; forbid = block | other
    ys_, xs_ = np.nonzero(m)
    pq = [(0.0, int(y), int(x)) for y, x in zip(ys_, xs_)]; heapq.heapify(pq); prev = {(int(y), int(x)): None for y, x in zip(ys_, xs_)}; goal = None
    while pq:
        d, y, x = heapq.heappop(pq)
        if m[y, x] and seaadj[y, x]: goal = (y, x); break
        if d > 150: break
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W and (yy, xx) not in prev and not forbid[yy, xx]:
                prev[(yy, xx)] = (y, x)
                if onb[yy, xx] or seaadj[yy, xx]: goal = (yy, xx); pq = []; break
                if nb(other[max(0,yy-1):yy+2, max(0,xx-1):xx+2]).any() if False else False: continue
                heapq.heappush(pq, (d + 1, yy, xx))
        if goal: break
    if goal is None: continue
    p = goal
    while p is not None: riv[p] = True; p = prev[p]
    fixed += 1
src &= riv
# thin again after re-attaching: drop the corner with the most river neighbours that is not a source/ford
for _ in range(6):
    blk = riv[:-1, :-1] & riv[1:, :-1] & riv[:-1, 1:] & riv[1:, 1:]
    if not blk.any(): break
    n = nb(riv)
    for y, x in np.argwhere(blk):
        if not (riv[y, x] and riv[y + 1, x] and riv[y, x + 1] and riv[y + 1, x + 1]): continue
        c = [(y, x), (y + 1, x), (y, x + 1), (y + 1, x + 1)]; c = [p for p in c if not src[p] and not ford[p]]
        if c: riv[min(c, key=lambda p: n[p])] = False
print('mouths re-attached', fixed, 'tiny dropped', dropped)
lab, nlab = ndimage.label(riv, structure=K4); hasm = np.zeros(nlab + 1, bool); hasm[np.unique(lab[riv & seaadj])] = True
sz = np.bincount(lab.ravel(), minlength=nlab + 1); drop = ((~hasm) & (sz <= 25)) | (sz <= 2); drop[0] = False
print('small mouthless dropped', int(drop.sum())); riv &= ~drop[lab]; src &= riv; ford &= riv
out = np.zeros((H, W, 3), np.uint8)
out[riv] = (255, 0, 0)                          # BGR blue
n = nb(riv)
fd = ford & riv & (n == 2); fd &= ~(nb(fd) > 0) | (np.random.default_rng(1).random((H, W)) < 0)
out[fd] = (255, 255, 0)
sc = src & riv & (n == 1); out[sc] = (255, 255, 255)
# dead ends that are neither a source nor at the sea become sources
de = riv & (n == 1) & ~sc & ~seaadj; out[de] = (255, 255, 255)
cl = F1 == 0x00ff00; out[cl & ~riv] = (0, 255, 0)
for code, bgr in ((0xffff00, (0, 255, 255)), (0xff0000, (0, 0, 255))):
    for y, x in np.argwhere((F0 == code) & ~gone): out[NY[y, x], NX[y, x]] = bgr
open(O + B + 'map_features.tga', 'wb').write(hdr + out.tobytes() + tail)
print('river tiles', int(riv.sum()), 'old', int(net0.sum()), 'sources', int((sc | de).sum()), 'fords', int(fd.sum()))
