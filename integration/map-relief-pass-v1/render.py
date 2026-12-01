import os, sys, numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = r'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
h = np.fromfile(M + 'map_heights.hgt', dtype='<f4', offset=8).reshape(3081, 6801)
ref = np.load(os.path.join(ROOT, 'reference', 'ref_z6.npy'))
def ds(a, f=4):
    H, W = a.shape; a = a[:H // f * f, :W // f * f]
    return a.reshape(H // f, f, W // f, f).mean(axis=(1, 3))
def colour(e):
    e = e[::-1]  # north up
    rgb = np.zeros(e.shape + (3,), np.uint8)
    sea = e <= 0
    t = np.clip(e / 3000, 0, 1)
    rgb[..., 0] = np.where(sea, 30, 60 + 180 * t); rgb[..., 1] = np.where(sea, 60, 140 + 80 * t - 120 * t * t); rgb[..., 2] = np.where(sea, 120, 60 + 150 * t)
    return rgb
def resid(a, b):
    d = (a - b)[::-1]; land = (a[::-1] > 0)
    rgb = np.full(d.shape + (3,), 40, np.uint8)
    p = np.clip(d / 800, -1, 1)
    rgb[..., 0] = np.where(land, 128 + 127 * np.clip(p, 0, 1) - 0 * p, 40).astype(np.uint8)
    rgb[..., 2] = np.where(land, 128 + 127 * np.clip(-p, 0, 1), 40).astype(np.uint8)
    rgb[..., 1] = np.where(land, 128 - 100 * np.abs(p), 40).astype(np.uint8)
    return rgb
f = int(sys.argv[1]) if len(sys.argv) > 1 else 4
H2, W2 = ds(h, f).shape
Image.fromarray(colour(ds(h, f))).save(os.path.join(ROOT, 'previews', 'installed.png'))
Image.fromarray(colour(ds(ref, f))).save(os.path.join(ROOT, 'previews', 'reference.png'))
Image.fromarray(resid(ds(h, f), ds(ref, f))).save(os.path.join(ROOT, 'previews', 'residual.png'))
print(W2, H2)
