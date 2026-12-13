"""Terrain-coloured whole-map preview: before (live) over after (stage). usage: terrain_preview.py LIVE_DATA STAGE_DATA OUT.png"""
import sys, numpy as np
from PIL import Image, ImageDraw
W, H = 3400, 1540
def rd(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
PAL = {0x657c00: (150, 160, 90), 0x60a040: (120, 160, 80), 0x008000: (90, 140, 60), 0: (190, 170, 120), 0x004000: (40, 90, 40),
       0x008080: (90, 130, 90), 0x808040: (150, 140, 100), 0x624141: (130, 110, 100), 0xc48080: (235, 235, 235), 0x00ff80: (90, 130, 110),
       0xffffff: (230, 220, 180), 0x404040: (200, 200, 205)}
def render(D):
    B = D + '/world/maps/base/'
    k = rd(B + 'map_regions.tga', W, H); g = rd(B + 'map_ground_types.tga', 6801, 3081)[1::2, 1::2][:H, :W]
    f = rd(B + 'map_features.tga', W, H)
    img = np.zeros((H, W, 3), np.uint8); img[:] = (70, 110, 160)
    land = k != 0x298ce9
    for v, c in PAL.items(): img[land & (g == v)] = c
    img[land & ~np.isin(g, list(PAL))] = (170, 160, 120)
    img[np.isin(f, [0xff, 0xffff, 0xffffff])] = (60, 100, 190)
    e = (k[:, 1:] != k[:, :-1]) & land[:, 1:] & land[:, :-1]; img[:, 1:][e] = (img[:, 1:][e] * 0.6).astype(np.uint8)
    img[(k == 0)] = (200, 30, 30)
    return Image.fromarray(img[::-1]).resize((W // 2, H // 2), Image.LANCZOS)
a, b = render(sys.argv[1]), render(sys.argv[2])
c = Image.new('RGB', (W // 2, H + 30), 'white'); c.paste(a, (0, 0)); c.paste(b, (0, H // 2 + 30))
d = ImageDraw.Draw(c); d.text((10, H // 2 + 8), 'Above: live map.  Below: re-projected stage (110W cut, Atlantic ~35% narrower, Europe/Med/Near East ~30% bigger, east strip free; olive band in the east = the 55 cut-off regions, parked)', fill=(0, 0, 0))
c.save(sys.argv[3])
