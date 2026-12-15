"""Make culture NEW behave and look like PARENT, then hand it factions.
usage: python clone_culture.py SRC_DATA OUT_DIR NEW PARENT [faction ...]
Writes OUT_DIR/data/<changed text files> and OUT_DIR/data/ui/NEW/... (copied art), plus OUT_DIR/CULTURE-<NEW>.json
with the base hashes of every text file changed and the list of new files.
- descr_cultures: copies PARENT's block as NEW (portrait_mapping stays PARENT) unless NEW already has a block
- export_descr_buildings: NEW added wherever PARENT is named in a `factions { }` list
- ancillaries/traits: NEW added to every ExcludeCultures line naming PARENT
- descr_offmap_models: PARENT's culture block copied as NEW
- ui/PARENT/{buildings,eventpics,interface,root files} copied to ui/NEW, #PARENT_ prefix renamed #NEW_
- descr_sm_factions: listed factions get `culture NEW`
Run on the output of a previous run (SRC_DATA = previous OUT_DIR/data overlaid on live) to chain cultures.
"""
import sys, os, re, json, shutil, hashlib
SRC, OUT, NEW, PAR = sys.argv[1:5]; FACS = sys.argv[5:]
D = os.path.join(OUT, 'data')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def src(rel):
    p = os.path.join(D, rel)
    return p if os.path.exists(p) else os.path.join(SRC, rel)
def rd(rel): return open(src(rel), encoding='utf-8', errors='surrogateescape', newline='').read()
base, new_files = {}, []
def wr(rel, t):
    if rel not in base and not os.path.exists(os.path.join(D, rel)): base['/' + rel.replace('\\', '/')] = sha(os.path.join(SRC, rel))
    p = os.path.join(D, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(t)
W = r'(?<![\w])%s(?![\w])'

# descr_cultures
t = rd('descr_cultures.txt')
if not re.search(r'(?m)^culture\s+%s\s*$' % NEW, t):
    m = re.search(r'(?ms)^culture\s+%s\s*$.*?(?=^culture\s|\Z)' % PAR, t)
    blk = re.sub(r'^culture(\s+)%s' % PAR, r'culture\g<1>%s' % NEW, m.group(0), count=1)
    nl = chr(13)+chr(10) if chr(13)+chr(10) in t else chr(10)
    t = t.rstrip() + nl + nl + blk.rstrip() + nl   # append: keeps existing culture indices
    wr('descr_cultures.txt', t)

# EDB factions lists
t = rd('export_descr_buildings.txt'); n = 0
def addlist(mm):
    global n
    body = mm.group(1)
    if re.search(W % PAR, body) and not re.search(W % NEW, body):
        n += 1; body = re.sub(W % PAR + r'\s*,', '%s, %s,' % (PAR, NEW), body, count=1)
    return 'factions {' + body + '}'
t2 = re.sub(r'factions\s*\{([^}]*)\}', addlist, t)
if n: wr('export_descr_buildings.txt', t2)
print('EDB lists +%s: %d' % (NEW, n))

# ExcludeCultures
for fn in ('export_descr_ancillaries.txt', 'export_descr_character_traits.txt'):
    t = rd(fn); k = 0
    def ex(mm):
        global k
        line = mm.group(0)
        if re.search(W % PAR, line) and not re.search(W % NEW, line): k += 1; return line.rstrip() + ', ' + NEW
        return line
    t2 = re.sub(r'(?m)^[ \t]*ExcludeCultures[^\r\n]*', ex, t)
    if k: wr(fn, t2)
    print(fn, 'ExcludeCultures +%s: %d' % (NEW, k))

# offmap models
t = rd('descr_offmap_models.txt')
if not re.search(r'(?m)^\s*culture\s+%s\s*$' % NEW, t):
    out, pos, k = [], 0, 0
    for m in re.finditer(r'(?m)^([ \t]*)culture\s+%s\s*$' % PAR, t):
        i = t.index('{', m.end()); depth, j = 0, i
        while True:
            if t[j] == '{': depth += 1
            elif t[j] == '}':
                depth -= 1
                if depth == 0: break
            j += 1
        blk = t[m.start():j + 1]
        out.append(t[pos:j + 1]); out.append('\n\n' + blk.replace('culture ' + PAR, 'culture ' + NEW, 1)); pos = j + 1; k += 1
    out.append(t[pos:]); wr('descr_offmap_models.txt', ''.join(out)); print('offmap blocks', k)

# ui art
us, ud = os.path.join(SRC, 'ui', PAR), os.path.join(D, 'ui', NEW)
live_ud = os.path.join(SRC, 'ui', NEW)
for root, dirs, files in os.walk(us):
    relroot = os.path.relpath(root, us)
    top = relroot.split(os.sep)[0]
    if top in ('portraits', 'cities'): continue
    for f in files:
        nf = f.replace('#%s_' % PAR, '#%s_' % NEW)
        rel = os.path.normpath(os.path.join(relroot, nf))
        if os.path.exists(os.path.join(live_ud, rel)): continue
        dst = os.path.join(ud, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(root, f), dst); new_files.append('/ui/%s/%s' % (NEW, rel.replace(os.sep, '/')))
print('ui files copied', len(new_files))

# factions
if FACS:
    t = rd('descr_sm_factions.txt'); done = []
    for f in FACS:
        m = re.search(r'(?ms)(^faction\s+%s\b[^\n]*\n(?:(?!^faction\s).)*?^culture[ \t]+)(\w+)' % re.escape(f), t)
        if m and m.group(2) != NEW: t = t[:m.start(2)] + NEW + t[m.end(2):]; done.append(f)
    if done: wr('descr_sm_factions.txt', t)
    print('factions ->', NEW, done)

rec = os.path.join(OUT, 'CULTURE-%s.json' % NEW)
json.dump({'base': base, 'new_files': new_files, 'factions': FACS}, open(rec, 'w'), indent=1)
