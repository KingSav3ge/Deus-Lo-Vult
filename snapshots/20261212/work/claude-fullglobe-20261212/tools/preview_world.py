"""Full-globe preview: Miller cylindrical (left and right edges meet, as a wrap would need), terrain from the local Victoria 3
province classes, seam in the Bering Strait, with the live map's 950 seats and coverage overlaid. usage: preview_world.py W OUT.jpg"""
import sys, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, 'C:/Users/ian_c/Documents/DLVA/work/claude-globe-20261210/tools'); import globe as g
GD = 'C:/Users/ian_c/Documents/DLVA/work/claude-globe-20261210/'
W = int(sys.argv[1]); LON0 = -169.0; TOP, BOT = 74.0, -56.0
mil = lambda p: np.degrees(1.25 * np.log(np.tan(np.pi / 4 + 0.4 * np.radians(p)))); inv = lambda m: np.degrees((np.arctan(np.exp(0.8 * np.radians(m))) - np.pi / 4) / 0.4)
H = int(round((mil(TOP) - mil(BOT)) * W / 360 / 10.0)) * 10
PX = lambda lo: ((np.asarray(lo, float) - LON0) % 360) * W / 360; PY = lambda la: (mil(TOP) - mil(np.asarray(la, float))) * W / 360
C = np.load(GD + 'vic3_class.npy'); w2, h2 = W // 4, H // 4
X, Y = np.meshgrid((np.arange(w2) + .5) * 4, (np.arange(h2) + .5) * 4); lo = (X * 360 / W + LON0 + 180) % 360 - 180; la = inv(mil(TOP) - Y * 360 / W)
c = C[np.clip((-22.85514 * mil(la) + 2108.57).astype(int), 0, C.shape[0] - 1), ((lo + 179.8905) / 0.043935).astype(int) % C.shape[1]]
PAL = [(70, 110, 160), (70, 110, 160), (70, 110, 160), (205, 185, 130), (120, 160, 80), (60, 110, 60), (150, 140, 100), (40, 90, 40), (130, 110, 100), (160, 165, 90), (230, 230, 235), (185, 180, 150), (90, 130, 110)]
img = np.array(PAL, np.uint8)[c]; land = c > 2
nx, ny = g.fwd(lo, la); b, _, _ = g.inv(nx, ny); cov = (nx > 0) & (nx < g.W) & (ny > 0) & (ny < g.H) & (b > 0)
cosw = np.cos(np.radians(la)); a = cosw / (np.cosh(1) * 0 + 1); area = np.cos(np.radians(la)) / (1 / np.cos(0.8 * np.radians(la)))   # true area per pixel in Miller
hab = land & (la < 72); print('W x H', W, H, 'Mtiles', round(W * H / 1e6, 1), '| land already on the live map %.0f%%' % (100 * (area * (hab & cov)).sum() / (area * hab).sum()))
print('km/tile at 48N', round(40075 * np.cos(np.radians(48)) / W, 2), '| Virginia-Lisbon tiles', round(float(PX(-9.1) - PX(-76))), '| California-Japan across the seam', round(float((PX(-124) - PX(140)) % W)))
img[land & ~cov] = (img[land & ~cov] * 0.55 + np.array([215, 120, 70]) * 0.45).astype(np.uint8)
im = Image.fromarray(img); d = ImageDraw.Draw(im); L = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/map_regions.tga'
bb = open(L, 'rb').read(); rr = np.frombuffer(bb, np.uint8, offset=18 + bb[0], count=g.W * g.H * 3).reshape(g.H, g.W, 3); ys, xs = np.nonzero((rr == 0).all(-1)); _, lo1, la1 = g.inv(xs, ys)
for x, y in zip(PX(lo1) / 4, PY(la1) / 4): d.point((x, y), fill=(200, 20, 20)); d.point((x + 1, y), fill=(200, 20, 20))
im.save(sys.argv[2], quality=88); print('preview', im.size, 'seats', len(xs))
