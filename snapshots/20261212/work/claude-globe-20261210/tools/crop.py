"""Final step: cut the map at the east line (column WC from WC.json). Every raster is sliced, headers updated, the minimap
rebuilt and cropped (kept at its original pixel size), and the start file and scripts are checked for anything east of the cut.
usage: crop.py LIVE OUT SCRIPTS_OUT"""
import sys, os, re, json, glob, subprocess, numpy as np
from PIL import Image
D, O, SO = sys.argv[1:4]; B = O + '/world/maps/base/'; C = O + '/world/maps/campaign/imperial_campaign/'; W, H = 3400, 1750
WC = json.load(open(O + '/WC.json'))['WC']
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'radar.py'), D, O], check=True)
def crop_tga(p, wnew, wold):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; n = b[16] // 8; o = 18 + b[0]; assert w == wold, (p, w)
    a = np.frombuffer(b, np.uint8, offset=o, count=w * h * n).reshape(h, w, n)[:, :wnew]; hd = bytearray(b[:o]); hd[12:14] = wnew.to_bytes(2, 'little')
    open(p, 'wb').write(bytes(hd) + a.tobytes() + b[o + w * h * n:])
for f in ('map_regions.tga', 'map_features.tga', 'map_trade_routes.tga'): crop_tga(B + f, WC, W)
for f in ('map_ground_types.tga', 'map_climates.tga', 'map_heights.tga', 'map_fog.tga'): crop_tga(B + f, 2 * WC + 1, 2 * W + 1)
crop_tga(B + 'map_roughness.tga', 2 * WC, 2 * W)
b = open(B + 'map_heights.hgt', 'rb').read(); a = np.frombuffer(b, '<f4', offset=8).reshape(2 * H + 1, 2 * W + 1)[:, :2 * WC + 1]
open(B + 'map_heights.hgt', 'wb').write(int(2 * WC + 1).to_bytes(4, 'little') + b[4:8] + a.tobytes())
for nm in ('radar_map1.tga', 'radar_map2.tga'):
    b = open(C + nm, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; n = b[16] // 8; o = 18 + b[0]
    a = np.frombuffer(b, np.uint8, offset=o, count=w * h * n).reshape(h, w, n); im = Image.fromarray(a[:, :int(round(w * WC / W))]).resize((w, h), Image.LANCZOS)
    open(C + nm, 'wb').write(b[:o] + np.asarray(im).tobytes() + b[o + w * h * n:])
st = open(C + 'descr_strat.txt', encoding='latin-1').read()
xs = [int(x) for x in re.findall(r'(?m)^character\s.*?x\s+(\d+),', st)] + [int(x) for x in re.findall(r'(?m)^(?:watchtower|fort)\s+(\d+)', st)] + [int(x) for x in re.findall(r'(?m)^resource\s+\w+,\s*(\d+)', st)]
print('east cut at column', WC, '| start-file objects east of it:', sum(x >= WC - 1 for x in xs), '| furthest east object x', max(xs))
for p in glob.glob(SO + '/*.nut'):
    t = open(p, encoding='utf-8').read(); c = [int(x) for x in re.findall(r'home = \[(\d+),', t)] + [int(x) for x in re.findall(r'\{ x=(\d+),', t)]
    print(os.path.basename(p), 'coords east of cut:', sum(x >= WC - 1 for x in c))
