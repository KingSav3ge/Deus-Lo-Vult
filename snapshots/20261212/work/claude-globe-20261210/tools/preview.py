"""Terrain preview of the staged map (run before the crop). usage: preview.py OUT_DATA OUT.jpg"""
import sys, json, numpy as np
from PIL import Image
O, OUT = sys.argv[1:3]; W, H = 3400, 1750; WC = json.load(open(O + '/WC.json'))['WC']
def rd(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3); return (a[..., 2].astype(int) << 16) | (a[..., 1].astype(int) << 8) | a[..., 0]
B = O + '/world/maps/base/'; k = rd(B + 'map_regions.tga', W, H); g = rd(B + 'map_ground_types.tga', 6801, 3501)[1::2, 1::2][:H, :W]; f = rd(B + 'map_features.tga', W, H)
PAL = {0x657c00: (150, 160, 90), 0x60a040: (120, 160, 80), 0x008000: (90, 140, 60), 0: (205, 185, 130), 0x004000: (40, 90, 40), 0x008080: (90, 130, 90), 0x808040: (150, 140, 100), 0x624141: (130, 110, 100), 0xc48080: (235, 235, 235), 0x00ff80: (90, 130, 110), 0xffffff: (230, 220, 180), 0x404040: (120, 120, 125)}
img = np.zeros((H, W, 3), np.uint8); img[:] = (70, 110, 160); land = k != 0x298ce9
for v, c in PAL.items(): img[land & (g == v)] = c
img[np.isin(f, [0xff, 0xffff, 0xffffff])] = (60, 100, 190)
e = (k[:, 1:] != k[:, :-1]) & land[:, 1:] & land[:, :-1]; img[:, 1:][e] = (img[:, 1:][e] * 0.6).astype(np.uint8)
e = (k[1:] != k[:-1]) & land[1:] & land[:-1]; img[1:][e] = (img[1:][e] * 0.6).astype(np.uint8)
img[k == 0] = (200, 30, 30); im = Image.fromarray(img[::-1][:, :WC]); im.resize((WC // 2, H // 2), Image.LANCZOS).save(OUT, quality=88)
im.crop((WC - 560, 0, WC, 1000)).save(OUT.replace('.jpg', '-east.jpg'), quality=85)
