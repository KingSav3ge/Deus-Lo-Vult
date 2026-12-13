"""Sector preview: overview with changed spots marked, plus before/after zooms of the busiest spots.
usage: preview.py BEFORE_DIR AFTER_DIR SECTOR SECTOR_NPY OUT.png"""
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
A, B, SEC, SNPY, OUT = sys.argv[1:6]
W, H = 3400, 1540; NW, NH = 6801, 3081
def rdk(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return a[::-1, :, ::-1]          # top-down RGB
def hgt(p): return np.fromfile(p, '<f4', offset=8, count=NW * NH).reshape(NH, NW)[::-1]
PAL = {(101,124,0):(196,190,120),(96,160,64):(170,190,110),(0,128,0):(140,180,90),(0,0,0):(150,140,110),(0,64,0):(30,80,35),
 (0,128,128):(80,125,60),(128,128,64):(150,125,90),(98,65,65):(120,100,90),(196,128,128):(235,235,240),(0,255,128):(90,120,100),
 (255,255,255):(230,215,160),(64,0,0):(20,40,90),(128,0,0):(30,60,120),(196,0,0):(70,120,180),(64,64,64):(90,90,90),(0,0,64):(15,25,60)}
def pal(a):
    k = (a[...,0].astype(np.int32)<<16)|(a[...,1].astype(np.int32)<<8)|a[...,2]
    o = np.zeros(a.shape, np.uint8) + 128
    for c, v in PAL.items(): o[k == ((c[0]<<16)|(c[1]<<8)|c[2])] = v
    return o
ga, gb = pal(rdk(A + '/map_ground_types.tga', NW, NH)), pal(rdk(B + '/map_ground_types.tga', NW, NH))
ha, hb = hgt(A + '/map_heights.hgt'), hgt(B + '/map_heights.hgt')
reg = rdk(B + '/map_regions.tga', W, H)
sec = (np.load(SNPY) == sorted(['centre', 'east', 'west', 'north', 'south']).index(SEC))[::-1]
chg = (ga != gb).any(-1) | (ha != hb)
ys, xs = np.where(sec)
y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
def shade(g, h):
    img = g.astype(np.float32)
    land = h >= 0
    gy, gx = np.gradient(np.where(land, h, 0))
    s = np.clip(1 - 0.004 * (gx - gy), 0.6, 1.3)
    img[land] *= s[land, None]
    return np.clip(img, 0, 255).astype(np.uint8)
# overview at tile res
ov = shade(gb[1::2, 1::2][:H, :W], hb[1::2, 1::2][:H, :W])[y0:y1, x0:x1].copy()
c = chg[1::2, 1::2][:H, :W] | chg[0::2, 0::2][:H, :W]
cd = ndimage.binary_dilation(c, np.ones((5, 5), bool))[y0:y1, x0:x1]
ov[cd] = (255, 0, 255)
ov[~sec[y0:y1, x0:x1]] = (ov[~sec[y0:y1, x0:x1]] * 0.35).astype(np.uint8)
mk = (reg == 0).all(-1)[y0:y1, x0:x1]; ov[mk] = (255, 40, 40)
scale = min(1.0, 1500 / ov.shape[1])
ovi = Image.fromarray(ov).resize((int(ov.shape[1] * scale), int(ov.shape[0] * scale)), Image.NEAREST)
# zooms: 3 busiest 60x60-tile windows
cnt = ndimage.uniform_filter(c.astype(np.float32), 60) * sec
zooms = []
for _ in range(3):
    j = np.unravel_index(np.argmax(cnt), cnt.shape)
    if cnt[j] <= 0: break
    zooms.append(j); cnt[max(j[0] - 60, 0):j[0] + 60, max(j[1] - 60, 0):j[1] + 60] = 0
tiles = []
for (ty, tx) in zooms:
    ny0, nx0 = max(2 * ty - 60, 0), max(2 * tx - 60, 0)
    pa = shade(ga[ny0:ny0 + 120, nx0:nx0 + 120], ha[ny0:ny0 + 120, nx0:nx0 + 120])
    pb = shade(gb[ny0:ny0 + 120, nx0:nx0 + 120], hb[ny0:ny0 + 120, nx0:nx0 + 120])
    r = reg[ny0 // 2:ny0 // 2 + 60, nx0 // 2:nx0 // 2 + 60]
    for p in (pa, pb):
        m = np.repeat(np.repeat((r == 0).all(-1) | (r == 255).all(-1), 2, 0), 2, 1)[:p.shape[0], :p.shape[1]]
        p[m] = (255, 40, 40)
    pair = np.concatenate([pa, np.full((pa.shape[0], 4, 3), 255, np.uint8), pb], 1)
    tiles.append((Image.fromarray(pair).resize((pair.shape[1] * 3, pair.shape[0] * 3), Image.NEAREST),
                  'tile %d,%d (strat y %d): before | after' % (tx, ty, H - 1 - ty)))
Wd = max(ovi.width, max([t.width for t, _ in tiles] + [0]))
Ht = 30 + ovi.height + sum(t.height + 24 for t, _ in tiles)
can = Image.new('RGB', (Wd, Ht), (24, 24, 24)); d = ImageDraw.Draw(can)
d.text((6, 8), '%s sector: magenta = changed this pass, red = settlements/ports' % SEC, fill=(255, 255, 255))
can.paste(ovi, (0, 30)); yy = 30 + ovi.height
for t, lab in tiles:
    d.text((6, yy + 5), lab, fill=(255, 255, 255)); can.paste(t, (0, yy + 22)); yy += t.height + 24
can.save(OUT); print(OUT, can.size)
