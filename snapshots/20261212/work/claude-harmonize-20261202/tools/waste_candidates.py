"""Rank empty rebel regions by how uninhabitable they are, to fold into neighbours as impassable wasteland.
usage: waste_candidates.py DATA ADJ.json OUT.json"""
import sys, json, csv, re, numpy as np
sys.path.insert(0, '../claude-map-dressing-20261201/tools-20261202'); import georef as gr
D, ADJ, OUT = sys.argv[1:4]
W, H, NW, NH = 3400, 1540, 6801, 3081
def rd(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
reg = rd(D + '/world/maps/base/map_regions.tga', W, H)
cli = rd(D + '/world/maps/base/map_climates.tga', NW, NH)[1::2, 1::2][:H, :W]
gnd = rd(D + '/world/maps/base/map_ground_types.tga', NW, NH)[1::2, 1::2][:H, :W]
hg = np.fromfile(D + '/world/maps/base/map_heights.hgt', '<f4', offset=8, count=NW * NH).reshape(NH, NW)[1::2, 1::2][:H, :W]
yy, xx = np.mgrid[0:H, 0:W]; lon, lat = gr.from_logical(xx.astype(float), yy.astype(float))
def rgb(r, g, b): return (r << 16) | (g << 8) | b
sandy = cli == rgb(102, 45, 145)
arctic = np.abs(lat) >= 66
imp = np.isin(gnd, [0x404040, 0x000040, 0xc48080])
dr = open(D + '/world/maps/base/descr_regions.txt', encoding='latin-1').read().split('\n'); col = {}
for i, l in enumerate(dr):
    m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?', l)
    if m:
        j = i - 1
        while dr[j].startswith(('\t', ' ')): j -= 1
        col[dr[j].strip()] = rgb(*map(int, m.groups()))
A = json.load(open(ADJ))
E = {r['region']: r for r in csv.DictReader(open('../eu5-reference/dlva_regions_vs_eu5.csv', encoding='utf-8'))}
keys = reg.ravel(); order = np.argsort(keys, kind='stable'); ks = keys[order]
cuts = np.flatnonzero(np.diff(ks)) + 1; st = np.r_[0, cuts]; en = np.r_[cuts, len(ks)]
idx = {int(ks[s]): (s, e) for s, e in zip(st, en)}
out = []
for r, o in A['owner'].items():
    if o != 'slave' or A['level'].get(r) != 'village' or r not in col or col[r] not in idx: continue
    s, e = idx[col[r]]; px = order[s:e]
    e5 = E.get(r, {}); pop = float(e5.get('pop_1337') or 0); towns = int(e5.get('towns_1337') or 0)
    waste = sum(int(n) for n in re.findall(r'wasteland\((\d+)\)', e5.get('topography', '')))
    desert = sum(int(n) for n in re.findall(r'desert\((\d+)\)', e5.get('vegetation', '')))
    nloc = int(e5.get('eu5_locations') or 0)
    f = dict(region=r, tiles=len(px), lat=round(float(np.median(lat.ravel()[px])), 1), lon=round(float(np.median(lon.ravel()[px])), 1),
             sandy=round(float(sandy.ravel()[px].mean()), 2), arctic=round(float(arctic.ravel()[px].mean()), 2),
             impass=round(float(imp.ravel()[px].mean()), 2), high=round(float((hg.ravel()[px] > 3000).mean()), 2),
             eu5_locs=nloc, eu5_waste=waste, eu5_desert=desert, pop1337=pop, towns1337=towns,
             nbrs=A['adj'].get(r, {}))
    harsh = max(f['sandy'], f['arctic'], f['impass'], (waste + desert) / nloc if nloc else 0)
    f['harsh'] = round(harsh, 2); f['pop_per_100tiles'] = round(100 * pop / len(px), 2) if nloc else None
    out.append(f)
out.sort(key=lambda f: (-f['harsh'], f['pop_per_100tiles'] if f['pop_per_100tiles'] is not None else 0))
json.dump(out, open(OUT, 'w'), indent=1)
for f in out[:60]:
    print('%-50s t%5d lat%6.1f lon%7.1f sandy%.2f arc%.2f imp%.2f eu5 %2d/%2dw/%2dd pop%6.1f harsh%.2f nb%d' % (f['region'][:50], f['tiles'], f['lat'], f['lon'], f['sandy'], f['arctic'], f['impass'], f['eu5_locs'], f['eu5_waste'], f['eu5_desert'], f['pop1337'], f['harsh'], len(f['nbrs'])))
print(len(out), 'slave villages;', sum(f['harsh'] >= 0.6 for f in out), 'harsh>=0.6')
