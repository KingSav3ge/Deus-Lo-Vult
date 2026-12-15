"""Table of the regions re-homed on the eastern strip: region, settlement, rgb, seat tile, lon, lat -> strip_regions.tsv"""
import json, re, sys
sys.path.insert(0, 'tools'); import globe as g
m = json.load(open('markers.json'))
dr = [l.split(';')[0].rstrip() for l in open('C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/descr_regions.txt', encoding='latin-1').read().splitlines()]; dr = [l for l in dr if l.strip()]
col2 = {}
for j in range(len(dr) - 6):
    if dr[j].startswith((' ', '\t')): continue
    o = 1 if dr[j + 1].strip().startswith('legion') else 0
    if re.match(r'^\s*\d+\s+\d+\s+\d+\s*$', dr[j + 4 + o]):
        r, gg, b = map(int, dr[j + 4 + o].split()); col2[(r << 16) | (gg << 8) | b] = (dr[j].strip(), dr[j + 1 + o].strip(), f'{r} {gg} {b}')
rem = set(m['removed']); rows = []
for c, (x, y) in m['city_pos'].items():
    nm = col2.get(int(c))
    if nm and nm[0] in rem: _, lo, la = g.inv(x, y); rows.append((nm[0], nm[1], nm[2], x, y, round(float(lo), 2), round(float(la), 2)))
rows.sort(key=lambda r: (-r[6], r[5]))
open('strip_regions.tsv', 'w').write('region\tsettlement\trgb\tseat_x\tseat_y\tlon\tlat\n' + '\n'.join('\t'.join(map(str, r)) for r in rows) + '\n'); print(len(rows), 'strip regions')
