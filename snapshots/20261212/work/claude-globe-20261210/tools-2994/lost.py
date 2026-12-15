import sys, re, numpy as np
sys.path.insert(0, 'tools'); import globe as g
D = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
W, H = 3400, 1540
b = open(D + 'map_regions.tga', 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=W * H * 3).reshape(H, W, 3)
K = (a[..., 2].astype(int) << 16) | (a[..., 1].astype(int) << 8) | a[..., 0]
names = {}; L = [l.split(';')[0].strip() for l in open(D + 'descr_regions.txt', encoding='latin1')]; L = [l for l in L if l]
i = 0
while i < len(L):
    if re.fullmatch(r'\d+ \d+ \d+', L[i]) and i >= 4:
        r, gg, bb = map(int, L[i].split()); names[(r << 16) | (gg << 8) | bb] = (L[i - 4], L[i - 3])
    i += 1
for sh in [float(v) for v in sys.argv[1:]] or [0.0]:
    yc = sh; lost = []; edge = []
    for y, x in np.argwhere(K == 0):
        nb = [K[y + dy, x + dx] for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= y + dy < H and 0 <= x + dx < W]; nb = [v for v in nb if v not in (0, 0xffffff, 0x298ce9)]
        if not nb: continue
        X, Y, ok = g.old_to_new(x, y); nm = names.get(max(set(nb), key=nb.count), ('?', '?'))
        if not ok: lost.append(nm[1])
        elif X < 12 or Y < 12 or X > W - 12 or Y > H - 12: edge.append(nm[1])
    print('Americas yc', yc, 'settlements off the map:', len(lost)); print('  ', ', '.join(sorted(lost))); print('  within 12 tiles of the edge:', ', '.join(sorted(edge)))
