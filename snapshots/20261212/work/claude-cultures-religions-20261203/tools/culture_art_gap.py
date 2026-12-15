"""Building pictures a culture can show: loose mod art, else vanilla pack art (unpacked copy).
usage: python culture_art_gap.py CULTURE PARENT  -> levels the parent has a picture for (loose or pack) but CULTURE lacks."""
import sys, os, re
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
V = r'C:\Users\ian_c\Documents\DLVA\tests\native-20261113-installed650-01\game\data'
c, p = sys.argv[1], sys.argv[2]
edb = open(os.path.join(D, 'export_descr_buildings.txt'), encoding='utf-8', errors='replace').read()
levels = sorted(set(re.findall(r'(?m)^\s{8}(\w+)\s+(?:city|castle)?\s*requires', edb)))
def has(root, cult, lv): return os.path.exists(os.path.join(root, 'ui', cult, 'buildings', '#%s_%s.tga' % (cult, lv)))
gap = [lv for lv in levels if not has(D, c, lv) and (has(D, p, lv) or has(V, p, lv))]
only_pack = [lv for lv in gap if not has(D, p, lv)]
print(len(levels), 'levels;', len(gap), 'missing for', c, '(', len(only_pack), 'parent art only in vanilla packs )')
print(' '.join(gap[:80]))
