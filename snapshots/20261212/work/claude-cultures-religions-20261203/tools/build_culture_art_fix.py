"""Copy the parent culture's pack-only building pictures to a cloned culture (new files only).
usage: python build_culture_art_fix.py OUT CULTURE:PARENT [...]"""
import sys, os, re, json, shutil
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
V = r'C:\Users\ian_c\Documents\DLVA\tests\native-20261113-installed650-01\game\data'
OUT = sys.argv[1]; new = []
for pair in sys.argv[2:]:
    c, p = pair.split(':')
    for sub in ['buildings', 'buildings/construction']:
        src = os.path.join(V, 'ui', p, *sub.split('/'))
        if not os.path.isdir(src): continue
        for fn in os.listdir(src):
            if not fn.lower().startswith('#%s_' % p) or not fn.lower().endswith('.tga'): continue
            dfn = '#%s_' % c + fn[len(p) + 2:]
            rel = '/ui/%s/%s/%s' % (c, sub, dfn)
            if os.path.exists(D + rel) or os.path.exists(D + '/ui/%s/%s/%s' % (p, sub, fn)): continue   # mod art wins
            os.makedirs(os.path.dirname(OUT + '/data' + rel), exist_ok=True)
            shutil.copy2(os.path.join(src, fn), OUT + '/data' + rel); new.append(rel)
json.dump({'base': {}, 'new_files': new}, open(OUT + '/BASE.json', 'w'), indent=1)
print(len(new), 'new files')
