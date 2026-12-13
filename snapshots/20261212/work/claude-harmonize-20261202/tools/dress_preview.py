"""Before/after preview of ground types for a box of tiles. usage: dress_preview.py GROUND_BEFORE GROUND_AFTER X0 X1 Y0 Y1 OUT.png"""
import sys, numpy as np
from PIL import Image
A, Bf, x0, x1, y0, y1, OUT = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7]), sys.argv[7]
def rd(p):
    b = open(p, 'rb').read(); off = 18 + b[0]
    a = np.frombuffer(b, np.uint8, offset=off, count=6801 * 3081 * 3).reshape(3081, 6801, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
P = {0x657c00: (200, 200, 120), 0x60a040: (170, 205, 120), 0x008000: (120, 180, 80), 0: (150, 140, 110), 0x004000: (20, 80, 30),
     0x008080: (70, 130, 70), 0x808040: (185, 160, 100), 0x624141: (125, 95, 85), 0xc48080: (235, 235, 235), 0x00ff80: (90, 150, 140),
     0xffffff: (240, 225, 170), 0x404040: (60, 60, 60)}
def img(g):
    s = g[2 * y0:2 * y1, 2 * x0:2 * x1][::-1]
    out = np.full(s.shape + (3,), (70, 110, 170), np.uint8)
    for c, col in P.items(): out[s == c] = col
    return out
a, b = img(rd(A)), img(rd(Bf))
sep = np.full((a.shape[0], 6, 3), 255, np.uint8)
im = Image.fromarray(np.concatenate([a, sep, b], 1)); im = im.resize((im.width * 2, im.height * 2), Image.NEAREST); im.save(OUT)
