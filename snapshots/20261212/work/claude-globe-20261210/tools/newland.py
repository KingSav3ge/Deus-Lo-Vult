"""Terrain for land the live map never had: land/water, ground type and climate per node, from the local Victoria 3 province
terrain classes (shape only; its heights are stylised) plus latitude, longitude and height."""
import re, os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
V = 'C:/Program Files (x86)/Steam/steamapps/common/Victoria 3/game/map_data/'
CL = ['unknown', 'ocean', 'lakes', 'desert', 'plains', 'forest', 'hills', 'jungle', 'mountain', 'savanna', 'snow', 'tundra', 'wetland']
_c = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'vic3_class.npy')
def classmap():
    if os.path.exists(_c): return np.load(_c)
    P = np.asarray(Image.open(V + 'provinces.png').convert('RGB')); k = (P[..., 0].astype(np.int32) << 16) | (P[..., 1].astype(np.int32) << 8) | P[..., 2]
    t = {}
    for l in open(V + 'province_terrains.txt'):
        m = re.match(r'x([0-9A-Fa-f]{6})="(\w+)"', l)
        if m: t[int(m.group(1), 16)] = CL.index(m.group(2)) if m.group(2) in CL else 0
    u, inv = np.unique(k, return_inverse=True); c = np.array([t.get(int(v), 0) for v in u], np.uint8)[inv].reshape(k.shape); np.save(_c, c); return c
mil = lambda p: np.degrees(1.25 * np.log(np.tan(np.pi / 4 + 0.4 * np.radians(np.clip(p, -89, 89)))))
def cls_at(lon, lat):
    C = classmap(); s = C.shape[1] / 16384.0
    x = (((lon + 179.8905) / 0.043935) * 2 * s).astype(np.int64) % C.shape[1]; y = np.clip(((-22.85514 * mil(lat) + 2108.57) * 2 * s).astype(np.int64), 0, C.shape[0] - 1)
    return C[y, x]
def metres(v):
    """Victoria 3 height units above its sea level -> map metres. Fitted on known places; capped near the live map's own maximum."""
    v = np.maximum(v, 0); return np.where(v <= 12000, v * 0.2, 2400 + (v - 12000) * 0.18)
K = lambda k: (k & 255, (k >> 8) & 255, (k >> 16) & 255)      # 0xRRGGBB -> B, G, R
def ground(cls, h, lon, lat, shape):
    r = np.random.default_rng(11).random((shape[0] // 4 + 2, shape[1] // 4 + 2)).repeat(4, 0).repeat(4, 1)[:shape[0], :shape[1]]
    g = np.full(shape, 0x60a040, np.int32)                                             # plains: medium fertility
    g[(cls == 4) & (h < 160)] = 0x008000                                                # low river plains: high fertility
    g[(cls == 4) & (h < 160) & (r < 0.25)] = 0x60a040
    g[cls == 9] = 0x657c00; g[(cls == 3) | (cls == 11)] = 0
    g[(cls == 3) & (h > 1300)] = 0x808040
    g[cls == 6] = 0x808040; g[(cls == 6) & (r < 0.3)] = 0x60a040
    g[cls == 5] = 0x008080; g[(cls == 5) & (r < 0.4)] = 0x004000
    g[cls == 7] = 0x004000; g[(cls == 7) & (r < 0.45)] = 0x008080; g[(cls == 7) & (r > 0.85) & (h < 400)] = 0x008000
    g[cls == 12] = 0x008000; g[(cls == 12) & (r < 0.3)] = 0x00ff80
    g[cls == 8] = 0x624141; g[(cls == 8) & (h < 900) & (r < 0.5)] = 0x808040
    g[cls == 10] = 0; g[((cls == 8) | (cls == 10)) & (h > 2900)] = 0xc48080
    g[(h > 3400)] = 0xc48080
    hi = (h > 2400) & np.isin(g, [0x60a040, 0x008000, 0x657c00]); g[hi] = 0x808040; g[(h > 950) & (g == 0x00ff80)] = 0x60a040
    return g
def climate(cls, h, lon, lat, shape):
    c = np.full(shape, 0xed1c24, np.int32)                                             # grass steppe
    c[lat >= 52] = 0xf7941d                                                             # boreal forest
    c[(lat < 44) & (lon < 100)] = 0x0072bc                                              # semi-arid
    ind = (lon > 66) & (lon < 98) & (lat < 31)
    c[ind] = 0x0072bc; c[ind & (lat > 23)] = 0xf26522                                   # Deccan dry; Punjab and the Ganges plain humid
    c[ind & ((cls == 7) | (lon > 84) | (lat < 14) | ((lon < 77.2) & (lat < 21) & (h < 500)))] = 0x00a651   # monsoon forest
    c[(lon >= 98) & (lat < 27)] = 0x00a651; c[(lon >= 98) & (lat >= 27) & (lat < 36)] = 0xf26522
    c[cls == 3] = 0x92278f; c[(cls == 3) & (h < 1000)] = 0x662d91
    c[h > 1800] = 0x8dc63f; c[h > 3000] = 0x39b54a
    return c
