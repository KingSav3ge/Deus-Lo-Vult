"""Before/after region-border previews per sector. usage: preview_merge.py BEFORE_REGIONS AFTER_REGIONS SECTOR_NPY OUTDIR"""
import sys, os, numpy as np
from PIL import Image, ImageDraw
A, B, SNPY, OUT = sys.argv[1:5]
W, H = 3400, 1540
def rd(p):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=W * H * 3).reshape(H, W, 3)[::-1]
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
SEA = 0x298ce9
def render(k):
    sea = k == SEA; mk = (k == 0) | (k == 0xffffff)
    land = ~sea & ~mk
    img = np.zeros((H, W, 3), np.uint8); img[sea] = (70, 110, 160)
    rng = np.random.default_rng(3); u, inv = np.unique(k, return_inverse=True)
    pal = rng.integers(150, 235, (len(u), 3)).astype(np.uint8); col = pal[inv.reshape(k.shape)]
    img[land] = col[land]
    edge = np.zeros_like(land)
    edge[:, 1:] |= (k[:, 1:] != k[:, :-1]) & land[:, 1:] & land[:, :-1]
    edge[1:, :] |= (k[1:, :] != k[:-1, :]) & land[1:, :] & land[:-1, :]
    img[edge] = (60, 50, 40)
    img[k == 0] = (200, 0, 0); img[k == 0xffffff] = (255, 255, 255)
    return img
ka, kb = rd(A), rd(B)
ia, ib = render(ka), render(kb)
sec = np.load(SNPY)[::-1]
SECS = sorted(['centre', 'east', 'west', 'north', 'south'])
os.makedirs(OUT, exist_ok=True)
for s in ['centre', 'east', 'west', 'north', 'south']:
    ys, xs = np.where(sec == SECS.index(s))
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    pa, pb = ia[y0:y1, x0:x1], ib[y0:y1, x0:x1]
    n0 = len(set(np.unique(ka[y0:y1, x0:x1][sec[y0:y1, x0:x1] == SECS.index(s)]).tolist()) - {SEA, 0, 0xffffff})
    n1 = len(set(np.unique(kb[y0:y1, x0:x1][sec[y0:y1, x0:x1] == SECS.index(s)]).tolist()) - {SEA, 0, 0xffffff})
    sc = min(2.0, 1400 / (2 * pa.shape[1] + 8))
    im = Image.fromarray(np.concatenate([pa, np.full((pa.shape[0], 8, 3), 20, np.uint8), pb], 1))
    im = im.resize((int(im.width * sc), int(im.height * sc)), Image.NEAREST)
    can = Image.new('RGB', (im.width, im.height + 26), (20, 20, 20)); can.paste(im, (0, 26))
    ImageDraw.Draw(can).text((6, 7), '%s: before (%d regions) | after (%d regions). Red dots = settlements' % (s, n0, n1), fill=(255, 255, 255))
    can.save(OUT + '/merge-%s.png' % s); print(s, can.size, n0, n1)
