"""Pictures, the baptism fix, name checks and BASE.json for the BCBuff events stage."""
import hashlib, json, os, re, shutil, sys
W = r'C:\Users\ian_c\Documents\DLVA\work\claude-bcbuff-events-20261212'
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MODREL = r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
D = os.path.join(G, MODREL)
B = r'C:\Users\ian_c\Documents\DLVA\Sources\BCBuff\data\ui'
S = os.path.join(W, 'stage')
sys.path.insert(0, os.path.join(W, 'tools'))
NUT = os.path.join(S, r'script\modules\dlva_stories.nut')

# story picture -> BCBuff pictures, first found wins
PICS = {'bulgaria': ['bulgarian'], 'latins': ['latin_supremacy'], 'revolt': ['military_revolt'], 'trebizond': ['trebizond'],
        'marriage': ['marriage_celebrations'], 'nubia': ['beja_migration'], 'steppe': ['kypchak_horde'], 'delhi': ['MUSLIM_DELHI'],
        'naiman': ['khitan_naiman_arrive'], 'prester': ['khitan_latin2'], 'latin_city': ['latin_constantinople'],
        'baghdad': ['muslim_baghdad'], 'barbarossa': ['CRUSADE_LAUNCHED_BARBAROSSA'], 'frederick': ['CRUSADE_LAUNCHED_FREDERICK'],
        'louis': ['CRUSADE_LAUNCHED_LOUIS'], 'fateh': ['fateh_constantinople'], 'jerusalem': ['JERUSALEM_CAPTURED'],
        'mecca': ['latin_mecca'], 'cairo': ['latin_qahira'], 'armenia': ['armenia_notice']}
from PIL import Image, ImageOps
src = open(NUT, encoding='utf-8').read()
used = set(re.findall(r'"dlva_story_(\w+)"', src))
assert used == set(PICS), used ^ set(PICS)
shutil.rmtree(os.path.join(S, 'mods'), ignore_errors=True)
cultures = [c for c in os.listdir(os.path.join(D, 'ui')) if os.path.isdir(os.path.join(D, 'ui', c, 'eventpics'))]
for name, cands in PICS.items():
    hit = None
    for cand in cands:
        for c in ('greek', 'eastern_european', 'middle_eastern', 'african', 'northern_european', 'southern_european', 'mesoamerican'):
            p = os.path.join(B, c, 'eventpics', cand + '.tga')
            if hit is None and os.path.exists(p): hit = p
    assert hit, name
    im = Image.open(hit)
    im = im.convert('RGBA')
    if im.size != (367, 148): print(name, im.size, 'fitted'); im = ImageOps.fit(im, (367, 148), centering=(0.5, 0.35))
    for c in cultures:
        o = os.path.join(S, MODREL, 'ui', c, 'eventpics'); os.makedirs(o, exist_ok=True)
        im.save(os.path.join(o, 'dlva_story_' + name + '.tga'))      # uncompressed 32-bit, like POINTS.tga
print(len(PICS), 'pictures x', len(cultures), 'cultures')

# The engine's own example is "England pagan 50 catholic" (from, percent, to); baptism had it backwards.
bap = open(os.path.join(G, r'script\modules\dlva_baptism.nut'), 'rb').read()
old, new = b'lit.name + " catholic " + CONVERT_PCT + " pagan"', b'lit.name + " pagan " + CONVERT_PCT + " catholic"'
assert bap.count(old) == 1
open(os.path.join(S, r'script\modules\dlva_baptism.nut'), 'wb').write(bap.replace(old, new))

# names
sys.argv = ['x', D]
import places; places.D = D
R = places.load()
regs = set(re.findall(r'"(\w+_(?:Province|Region))"', src))
miss = [r for r in regs if r not in R or R[r][3] == '-']
print(len(regs), 'regions, missing:', miss)
t = open(os.path.join(D, 'export_descr_unit.txt'), encoding='latin-1').read()
own = {}
for b in re.split(r'(?=^type\s)', t, flags=re.M)[1:]:
    o = re.search(r'^ownership\s+(.*)', b, re.M); own[re.search(r'^type\s+(.*)', b)[1].strip()] = {x.strip() for x in (o[1] if o else '').split(',')}
facs = set(re.findall(r'^faction\s+(\w+)', open(os.path.join(D, r'world\maps\campaign\imperial_campaign\descr_strat.txt'), encoding='latin-1').read(), re.M))
bad = []
def need(units, fs):
    for u in units:
        for f in fs:
            if u not in own: bad.append((u, 'unknown'))
            elif f not in own[u] and 'all' not in own[u]: bad.append((u, f))
def arr(n): return re.findall(r'"([^"]+)"', re.search(r'local ' + n + r' = \[(.*?)\]\n', src)[1])
need(arr('GREEK_REBELS'), ['slave']); need(arr('GREEK_LOYAL'), ['byzantine_empire']); need(arr('BULGAR_REBELS'), ['slave'])
need(arr('BULGAR_ARMY'), ['bulgaria']); need(arr('KIPCHAK_REBELS'), ['slave']); need(arr('STEPPE'), ['slave'])
need(arr('EGYPT_ARMY'), ['ayyubids']); need(arr('NUBIAN'), ['makuria'])
for m in re.finditer(r'who = \[(.*?)\].*?units = \[(.*?)\]', src): need(re.findall('"(.*?)"', m[2]), re.findall('"(.*?)"', m[1]))
FOR = {'troops(b, TARNOVO': 'bulgaria', 'troops(m, "Dong': 'makuria', 'troops(F(d), "Urg': 'khwarezm', 'troops(k, "Urg': 'khwarezm',
       'troops(F(d), ""': 'ghurids', 'troops(k, "DLVA9': 'qara_khitai'}
for k, f in FOR.items():
    ls = [l for l in src.splitlines() if k in l]; assert ls, k
    for l in ls: need(re.findall(r'"([^"]+)"', l[l.index(k):].split('[', 1)[1].split(']')[0]), [f])
print('unit problems:', bad)
for f in set(re.findall(r'(?:live|byName)\("(\w+)"\)', src)) | {x for m in re.findall(r'who = \[(.*?)\]', src) for x in re.findall('"(.*?)"', m)}:
    if f not in facs: print('NO FACTION', f)

base = {}
for dp, _, fs in os.walk(S):
    for f in fs:
        if f == 'BASE.json': continue
        rel = os.path.relpath(os.path.join(dp, f), S); lp = os.path.join(G, rel)
        base[rel] = hashlib.sha256(open(lp, 'rb').read()).hexdigest() if os.path.exists(lp) else None
json.dump(base, open(os.path.join(S, 'BASE.json'), 'w'), indent=1)
print(len(base), 'files,', [k for k, v in base.items() if v])
