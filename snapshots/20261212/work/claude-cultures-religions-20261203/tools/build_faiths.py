"""Build the faith stage from whatever is live (or from BASE_DATA): religion keys, lookup, names, pips,
faction religions, and descr_regions shares.
usage: python build_faiths.py OUT_DIR [SETTLEMENTS.csv]
Writes OUT_DIR/data/... (only changed files) and OUT_DIR/BASE.json for install_stage.py.
Culture switches in faction-faiths-1180.txt are NOT applied here (cultures stage comes later).
EDB temple changes are a separate step (depend on the 129th-tree test).
"""
import sys, os, re, json, hashlib, colorsys, shutil
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'tools'))
import region_faiths as RF
MOD = os.environ.get('BASE_DATA') or r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
OUT = sys.argv[1]
CSV = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', 'claude-faction-placement-20261203', 'settlements-live-named.csv')
NEW = ['african', 'ibadi', 'nestorian']
NAMES = {'catholic': 'Catholic', 'orthodox': 'Orthodox', 'islam': 'Sunni Islam', 'pagan': 'Baltic and Finnic Old Faiths',
         'heretic': 'Heresy (Cathar and Bogomil)', 'judaism': 'Judaism', 'shia': 'Shia Islam', 'oriental': 'Oriental Churches',
         'tengriism': 'Tengri', 'spirit': 'Local Spirit Traditions', 'sun': 'Sun Worship', 'protestant': 'Protestant',
         'african': 'African Traditional Faiths', 'ibadi': 'Ibadi Islam', 'nestorian': 'Church of the East'}
# pip source + hue shift (0..1) + saturation factor
PIPS = {'african': ('pip_sun.tga', -0.08, 0.8), 'ibadi': ('pip_shia.tga', 0.18, 1.0), 'nestorian': ('pip_oriental.tga', 0.0, 1.0)}
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def rd(rel): return open(os.path.join(MOD, rel), encoding='utf-8', errors='surrogateescape', newline='').read()
def wr(rel, text):
    p = os.path.join(OUT, 'data', rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(text); return p
base, made = {}, []
def track(rel): base['/' + rel.replace('\\', '/')] = sha(os.path.join(MOD, rel))

# 1 descr_religions + lookup
rel = 'descr_religions.txt'; t = rd(rel); nl = '\r\n' if '\r\n' in t else '\n'
have = re.findall(r'^\s*(\w+)\s*$', t.split('{', 1)[1].split('}', 1)[0], re.M)
assert set(have) <= set(RF.KEYS), have
add = [k for k in RF.KEYS if k not in have]
head, rest = t.split('}', 1)
head = head.rstrip() + nl + ''.join('\t%s%s' % (k, nl) for k in add)
rest = rest.rstrip() + nl + ''.join('%sreligion %s%s{%s\tpip_path ui/pips/pip_%s.tga%s}%s' % (nl, k, nl, nl, k, nl, nl) for k in add)
track(rel); wr(rel, head + '}' + rest)
rel = 'descr_religions_lookup.txt'; t = rd(rel)
track(rel); wr(rel, t.rstrip() + nl + nl.join(add) + nl)

# 2 text/religions.txt (UTF-16LE with BOM)
rel = os.path.join('text', 'religions.txt'); raw = open(os.path.join(MOD, rel), 'rb').read(); assert raw[:2] == b'\xff\xfe'
txt = raw[2:].decode('utf-16-le')
for k, v in NAMES.items():
    if re.search(r'\{%s\}' % k, txt): txt = re.sub(r'\{%s\}[^\r\n]*' % k, '{%s}%s' % (k, v), txt)
    else: txt = txt.rstrip() + '\r\n{%s}%s\r\n' % (k, v)
track(rel); p = os.path.join(OUT, 'data', rel); os.makedirs(os.path.dirname(p), exist_ok=True)
open(p, 'wb').write(b'\xff\xfe' + txt.encode('utf-16-le'))

# 3 pips (new files: base hash = none)
from PIL import Image
for k, (src, dh, sf) in PIPS.items():
    im = Image.open(os.path.join(MOD, 'ui', 'pips', src)).convert('RGBA'); px = im.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            r, g, b, a = px[x, y]; h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if k == 'nestorian': h, s = 0.78, max(s, 0.5) if v > 0.15 else s
            elif k == 'african': h, v = (0.07 if h < 0.12 or h > 0.9 else 0.12), v * (0.62 if h < 0.1 or h > 0.9 else 1.0)
            else: h = (h + dh) % 1; s = min(1, s * sf)
            r, g, b = colorsys.hsv_to_rgb(h, s, v); px[x, y] = (int(r * 255), int(g * 255), int(b * 255), a)
    p = os.path.join(OUT, 'data', 'ui', 'pips', 'pip_%s.tga' % k); os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p); made.append('/ui/pips/pip_%s.tga' % k)

# 4 faction religions
rel = 'descr_sm_factions.txt'; t = rd(rel)
table = [l.split('|') for l in open(os.path.join(HERE, 'faction-faiths-1180.txt'), encoding='utf-8') if l.strip() and not l.startswith('#')]
changed = []
for fid, relg, cult in table:
    if not relg.strip(): continue
    m = re.search(r'(^faction\s+%s\b.*?^religion[ \t]+)(\w+)' % re.escape(fid.strip()), t, re.M | re.S)
    if not m: continue
    nxt = re.search(r'^faction\s', t[m.start() + 8:m.end()], re.M)
    if nxt: continue   # religion line belongs to a later faction block
    if m.group(2) != relg.strip():
        changed.append('%s %s->%s' % (fid, m.group(2), relg.strip())); t = t[:m.start(2)] + relg.strip() + t[m.end(2):]
track(rel); wr(rel, t)

# 5 descr_regions
rel = os.path.join('world', 'maps', 'base', 'descr_regions.txt')
track(rel); os.makedirs(os.path.join(OUT, 'data', 'world', 'maps', 'base'), exist_ok=True)
RF.main(os.path.join(MOD, rel), CSV, os.path.join(OUT, 'data', rel), os.path.join(OUT, 'faiths-report.csv'))

# 6 trait and ancillary copies for shia/ibadi/oriental
import subprocess
for fn in ('export_descr_ancillaries.txt', 'export_descr_character_traits.txt'): track(fn)
subprocess.run([sys.executable, os.path.join(HERE, 'tools', 'patch_triggers.py'), MOD, os.path.join(OUT, 'data')], check=True)

# 7 faith-module traits + text, and the script module (game-wide script folder, outside the mod)
p = os.path.join(OUT, 'data', 'export_descr_character_traits.txt')
t = open(p, encoding='utf-8', errors='surrogateescape', newline='').read()
if 'Trait DLVA_FaithHead' not in t:
    nl2 = '\r\n' if '\r\n' in t else '\n'
    block = open(os.path.join(HERE, 'faith-traits.txt'), encoding='utf-8').read().replace('\n', nl2)
    m = re.search(r'(?m)^Trigger\s', t)
    t = t[:m.start()] + block + nl2 + t[m.start():]
    open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(t)
rel = os.path.join('text', 'export_VnVs.txt'); raw = open(os.path.join(MOD, rel), 'rb').read(); assert raw[:2] == b'\xff\xfe'
vt = raw[2:].decode('utf-16-le')
if '{DLVA_FaithHead_1}' not in vt:
    vt = vt.rstrip() + '\r\n' + open(os.path.join(HERE, 'faith-traits-text.txt'), encoding='utf-8').read().replace('\n', '\r\n')
track(rel); p = os.path.join(OUT, 'data', rel); os.makedirs(os.path.dirname(p), exist_ok=True)
open(p, 'wb').write(b'\xff\xfe' + vt.encode('utf-16-le'))
os.makedirs(os.path.join(OUT, 'game-script', 'modules'), exist_ok=True)
shutil.copy2(os.path.join(HERE, 'script', 'dlva_faiths.nut'), os.path.join(OUT, 'game-script', 'modules', 'dlva_faiths.nut'))

json.dump({'base': base, 'new_files': made, 'faction_changes': changed}, open(os.path.join(OUT, 'BASE.json'), 'w'), indent=1)
print('faction religion changes (%d):' % len(changed), ', '.join(changed))
print('stage files:', len(base), '+', len(made), 'new pips')
