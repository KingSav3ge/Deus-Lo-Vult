"""Bring back what DLV / DLV BB cut from vanilla + Kingdoms (Ian 2026-12-05: items 2,3,5,6,7,8; not 1; 4 only if it fits).
Builds on LIVE; writes OUTDIR/data/... + BASE.json + REPORT.txt. Install with install_restore.py.
  2  11 Native American chains (Kingdoms Americas)           -> new EDB chains, culture nativeindian
  3  6 Lithuanian temple chains (Kingdoms Teutonic)          -> new EDB chains, faction lithuania, exclusive with temple_pagan
  5  17 Kingdoms artefact ancillaries + their triggers
  6  general Kingdoms/vanilla traits + their triggers
  7  stage_games / income_bonus come in with the chains above
  8  merchant recruitment for every faction DLV's 70-faction lists leave out
Units the Kingdoms buildings recruit are not in DLVA's EDU: those recruit lines are dropped (reported).
Kingdoms tech counters: hunters/raiders/pagan_lithuania gates dropped; horses/guns gates -> event_counter dlva_americas_contact,
set by dlva_tech when any faction learns americas_contact_adaptation.
usage: python build_restore.py OUTDIR"""
import sys, os, re, json, hashlib, shutil, glob
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(GAME, r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
X = r'D:\DLVA-pack-extract-20261205'
K = {'van': X + r'\base0\data', 'teut': X + r'\teutonic\mods\teutonic\data', 'crus': X + r'\crusades\mods\crusades\data',
     'brit': X + r'\british_isles\mods\british_isles\data', 'amer': X + r'\americas\mods\americas\data'}
REF = r'C:\Users\ian_c\Documents\DLVA\M2EX'
KT = {'van': REF + r'\data\text\english', 'teut': REF + r'\mods\teutonic\data\text\english', 'crus': REF + r'\mods\crusades\data\text\english',
      'brit': REF + r'\mods\british_isles\data\text\english', 'amer': REF + r'\mods\americas\data\text\english'}
OUT = sys.argv[1]
NAT = 'armour_tipi dance_circle farmers_tent gun_tent hogan horse_tent hunters_tent medicine_tent raiders_tent sweat_lodge traders_tent'.split()
TEM = 'temple_dievas temple_dievas_castle temple_giltine temple_giltine_castle temple_perkunas temple_perkunas_castle'.split()
TRAITS = 'AstronomerCheck Astronomy NaturalExplorer NaturalGuide Nomad Sport Conquistador PaganPriest Prestige InquisitorSuccess MesoPriestLevel NativePriestLevel Sacrifice ManagementStarter'.split()
ANCS = 'badianus_manuscript captive_poison_frog ceremonial_tomahawk codex copper_axe crystal_skull dream_catcher excalibur_relic gold_medallion hand_gun human_skull metal_widget obsidian_dagger peace_pipe sword_of_mohammed tlapitzalli wise_man'.split()
FMAP = {'aztecs': 'mexica'}
DROP_CTR = re.compile(r'indian_hunters_\d|indian_raiders_\d|pagan_lithuania')
CONTACT_CTR = re.compile(r'indian_(?:horses|guns)_\d')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
def rd(p):
    b = open(p, 'rb').read()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'): return b.decode('utf-16')
    try: return b.decode('utf-8-sig')
    except UnicodeDecodeError: return b.decode('latin-1')
def nocom(t): return re.sub(r';[^\n]*', '', t)
rep, base, writes = [], {}, {}
def out(rel, data, enc):   # rel under data/
    writes[rel] = (data, enc); base['data/' + rel.replace('\\', '/')] = sha(os.path.join(D, rel))

smf_txt = rd(os.path.join(D, 'descr_sm_factions.txt'))
FACS = re.findall(r'(?m)^faction\s+(\w+)', smf_txt)
CULT, cur = {}, None
for l in smf_txt.splitlines():
    m = re.match(r'^faction\s+(\w+)', l)
    if m: cur = m.group(1)
    m = re.match(r'^\s*culture\s+(\w+)', l)
    if m and cur: CULT[cur] = m.group(1)
CULTS = set(CULT.values())
EDU = {l.split(None, 1)[1].strip() for l in rd(os.path.join(D, 'export_descr_unit.txt')).splitlines() if re.match(r'type\s', l)}
def fixfac(s):
    for a, b in FMAP.items(): s = re.sub(r'\b%s\b' % a, b, s)
    return s

# ------------------------------------------------------------------ 2/3/8 EDB
edb_p = os.path.join(D, 'export_descr_buildings.txt'); edb_raw = open(edb_p, 'rb').read(); edb = edb_raw.decode('latin-1')
nl = '\r\n' if '\r\n' in edb else '\n'
live_chains = set(re.findall(r'(?m)^building\s+(\w+)', nocom(edb)))
def block(t, name):
    m = re.search(r'(?ms)^building\s+%s\b.*?(?=^building\s|\Z)' % re.escape(name), t)
    return m.group(0).rstrip() + '\n' if m else None
dropped_units, new_blocks, levels_added = set(), [], []
for src, names in (('amer', NAT), ('teut', TEM)):
    kt = rd(os.path.join(K[src], 'export_descr_buildings.txt'))
    for n in names:
        if n in live_chains: rep.append('skip chain %s (already live)' % n); continue
        b = block(kt, n).replace('\r\n', '\n')
        b = fixfac(b)
        keep = []
        for l in b.split('\n'):
            m = re.search(r'recruit_pool\s+"([^"]+)"', l)
            if m and m.group(1) not in EDU: dropped_units.add(m.group(1)); continue
            keep.append(l)
        b = '\n'.join(keep)
        b = re.sub(r'\s+and\s+(?:not\s+)?event_counter\s+(?:%s)\s+\d+' % DROP_CTR.pattern, '', b)
        b = re.sub(r'requires\s+event_counter\s+(?:%s)\s+\d+\s+and\s+' % DROP_CTR.pattern, 'requires ', b)
        b = CONTACT_CTR.sub('dlva_americas_contact', b)
        if DROP_CTR.search(b): sys.exit('counter left in ' + n)
        if src == 'teut':
            b = re.sub(r'(?m)^([ \t]+\w+[ \t]+(?:city|castle)[ \t]+requires[^\n]*?)[ \t]*$', lambda m: m.group(1) + ' and not building_present temple_pagan', b)
        lv = re.search(r'(?m)^\s*levels\s+(.+)$', b).group(1).split()
        levels_added += lv
        new_blocks.append(b.strip('\n'))
        rep.append('chain %-24s levels %s' % (n, ' '.join(lv)))
# every faction / culture named must exist
for b in new_blocks:
    for m in re.findall(r'factions\s*\{([^}]*)\}', b):
        for f in m.replace(',', ' ').split():
            if f not in FACS and f not in CULTS and f != 'all': sys.exit('unknown faction/culture %s' % f)
# merchants
covered = set()
for l in re.findall(r'(?m)^\s*agent\s+merchant[^\n]*', nocom(edb)):
    m = re.search(r'factions\s*\{([^}]*)\}', l)
    if m: covered |= set(m.group(1).replace(',', ' ').split())
missing = [f for f in FACS if f != 'slave' and f not in covered and CULT.get(f) not in covered]
lines = edb.split(nl); out_lines = []; done_levels = 0; in_cap = False
i = 0
# add one line after the LAST merchant line of each capability block that has merchant lines
idx = [k for k, l in enumerate(lines) if re.match(r'^\s*agent\s+merchant\b', l)]
groups, g = [], []
for k in idx:
    if g and k != g[-1] + 1 and any(re.match(r'^\s*[}{]', lines[j]) for j in range(g[-1] + 1, k)): groups.append(g); g = []
    g.append(k)
if g: groups.append(g)
ins = {}
for g in groups:
    ind = re.match(r'^(\s*)', lines[g[-1]]).group(1)
    ins[g[-1]] = ind + 'agent merchant  0  requires factions { %s, }   ; DLVA 2026-12-05: factions added after DLV' % ', '.join(missing)
new_lines = []
for k, l in enumerate(lines):
    new_lines.append(l)
    if k in ins: new_lines.append(ins[k])
edb2 = nl.join(new_lines).rstrip() + nl + nl + '; ==== DLVA 2026-12-05: Kingdoms chains DLV had cut (Native American, Lithuanian temples) ====' + nl
edb2 += (nl + nl).join(b.replace('\n', nl) for b in new_blocks) + nl
out('export_descr_buildings.txt', edb2, 'latin-1')
rep.append('merchants: %d factions had none; line added to %d building levels' % (len(missing), len(ins)))
rep.append('recruit lines dropped (units not in DLVA EDU): ' + ', '.join(sorted(dropped_units)))

# ------------------------------------------------------------------ text helpers
def text_keys(path):
    t = rd(path); return t, dict(re.findall(r'(?m)^\{([^}]+)\}(.*)$', t))
def add_text(rel, keys_from, wanted_prefixes=None, wanted=None):
    p = os.path.join(D, 'text', 'english', rel); t, have = text_keys(p)
    add = []
    for src in keys_from:
        st, sk = text_keys(os.path.join(KT[src], rel))
        for k, v in sk.items():
            ok = (wanted is not None and k in wanted) or (wanted_prefixes and any(k == w or k.startswith(w + '_') for w in wanted_prefixes))
            if ok and k not in have and k not in dict(add): add.append((k, v.rstrip('\r')))
    if add:
        t2 = t.rstrip('\r\n') + '\r\n' + ''.join('{%s}%s\r\n' % kv for kv in add)
        out(os.path.join('text', 'english', rel), t2, 'utf-16')
    rep.append('text %s: %d keys added' % (rel, len(add)))
    return add
add_text('export_buildings.txt', ['amer', 'teut'], wanted_prefixes=levels_added + ['c_' + l for l in levels_added])

# ------------------------------------------------------------------ art
copied = 0
for cult, levels, src in (('nativeindian', levels_added, 'amer'), ('eastern_european', levels_added, 'teut')):
    for lv in levels:
        for f in glob.glob(os.path.join(K[src], 'ui', cult, 'buildings', '**', '#%s_%s*.tga' % (cult, lv)), recursive=True):
            rel = os.path.relpath(f, K[src])
            if not os.path.exists(os.path.join(D, rel)) and rel not in writes:
                writes[rel] = (f, 'copy'); base['data/' + rel.replace('\\', '/')] = None; copied += 1
rep.append('building pictures copied: %d' % copied)

# ------------------------------------------------------------------ 5/6 traits + ancillaries
edct_p = os.path.join(D, 'export_descr_character_traits.txt'); edct = rd(edct_p)
eda_p = os.path.join(D, 'export_descr_ancillaries.txt'); eda = rd(eda_p)
live_traits = set(re.findall(r'(?m)^Trait\s+(\w+)', nocom(edct)))
live_ancs = set(re.findall(r'(?m)^Ancillary\s+(\w+)', nocom(eda)))
SETTS = set(re.findall(r'(?m)^\s*settlement\b[^\n]*\n\s*\{[^}]*?\n\s*region\s+(\w+)', rd(os.path.join(D, r'world\maps\campaign\imperial_campaign\descr_strat.txt'))))
def find_src(fname, kw, n):
    for s in ('amer', 'teut', 'brit', 'crus', 'van'):
        t = rd(os.path.join(K[s], fname))
        if re.search(r'(?m)^%s\s+%s\s*$' % (kw, n), t): return s, t
    return None, None
def entity(t, kw, n):
    m = re.search(r'(?ms)^%s\s+%s\s*\n.*?(?=^(?:Trait|Ancillary|Trigger)\s|^;-{5,}|\Z)' % (kw, n), t)
    return m.group(0).rstrip() + '\n'
def triggers(t, verb, n):
    return [x.rstrip() + '\n' for x in re.findall(r'(?ms)^Trigger\s+\S+.*?(?=^Trigger\s|^;-{5,}|\Z)', t) if re.search(r'\b%s\s+%s\b' % (verb, n), x)]
new_traits = [n for n in TRAITS if n not in live_traits]
new_ancs = [n for n in ANCS if n not in live_ancs]
ALL_T = live_traits | set(new_traits); ALL_A = live_ancs | set(new_ancs)
def refs_ok(x):
    bad = [r for r in re.findall(r'\bTrait\s+(\w+)', x) if r not in ALL_T] + [r for r in re.findall(r'\b(?:HasAncillary|AcquireAncillary|RemoveAncillary)\s+(\w+)', x) if r not in ALL_A]
    bad += [f for f in re.findall(r'\bFactionType\s+(\w+)', x) if f not in FACS]
    bad += [c for c in re.findall(r'\bFactionCultureType\s+(\w+)', x) if c not in CULTS]
    return bad
def strip_anti(b, known):
    def fix(m):
        names = [n.strip() for n in m.group(2).split(',') if n.strip() in known]
        return (m.group(1) + ', '.join(names)) if names else ''
    return re.sub(r'(?m)^(\s*(?:AntiTraits|ExcludedAncillaries)\s+)([^\n]+)$', fix, b)
T_out, A_out, trig_t, trig_a, skipped = [], [], [], [], []
textkeys_v, textkeys_a = {}, {}
for n in new_traits:
    s, t = find_src('export_descr_character_traits.txt', 'Trait', n)
    b = strip_anti(fixfac(entity(t, 'Trait', n)), ALL_T); T_out.append(b)
    for k in re.findall(r'(?m)^\s*(?:Level|Description|EffectsDescription|GainMessage|LoseMessage|Epithet)\s+(\w+)', b): textkeys_v.setdefault(s, set()).add(k)
    for x in triggers(t, 'Affects', n):
        x = fixfac(x); bad = refs_ok(x)
        if bad: skipped.append('trait trigger for %s needs %s' % (n, ', '.join(sorted(set(bad))))); continue
        if x not in trig_t: trig_t.append(x)
for n in new_ancs:
    s, t = find_src('export_descr_ancillaries.txt', 'Ancillary', n)
    b = strip_anti(fixfac(entity(t, 'Ancillary', n)), ALL_A); A_out.append(b)
    for k in re.findall(r'(?m)^\s*(?:Description|EffectsDescription)\s+(\w+)', b): textkeys_a.setdefault(s, set()).add(k)
    textkeys_a.setdefault(s, set()).add(n)
    img = re.search(r'(?m)^\s*Image\s+(\S+)', b)
    if img:
        for cand in glob.glob(os.path.join(K[s], 'ui', '**', img.group(1)), recursive=True):
            rel = os.path.relpath(cand, K[s])
            if not os.path.exists(os.path.join(D, rel)) and not os.path.exists(os.path.join(GAME, 'data', rel)) and rel not in writes:
                writes[rel] = (cand, 'copy'); base['data/' + rel.replace('\\', '/')] = None
            break
    for x in triggers(t, 'AcquireAncillary', n):
        x = fixfac(x); bad = refs_ok(x)
        sn = re.findall(r'\bSettlementName\s+(\w+)', x)
        if bad: skipped.append('ancillary trigger for %s needs %s' % (n, ', '.join(sorted(set(bad))))); continue
        if x not in trig_a: trig_a.append(x)
def splice(text, kw, ents, trigs, tag):
    # entities go before the first Trigger block, triggers at the end
    m = re.search(r'(?m)^Trigger\s', text)
    head, tail = (text[:m.start()], text[m.start():]) if m else (text, '')
    ent = ';------------------------------------------\n; %s 2026-12-05: Kingdoms/vanilla entries DLV had cut\n' % tag + '\n'.join(ents) + '\n'
    tr = '\n;------------------------------------------\n; %s 2026-12-05 triggers\n' % tag + '\n'.join(trigs)
    nl2 = '\r\n' if '\r\n' in text else '\n'
    return (head.rstrip() + '\n\n' + ent + '\n' + tail.rstrip() + '\n' + tr).replace('\r\n', '\n').replace('\n', nl2)
def enc_of(p):
    b = open(p, 'rb').read(2); return 'utf-16' if b in (b'\xff\xfe', b'\xfe\xff') else 'latin-1'
if T_out: out('export_descr_character_traits.txt', splice(edct, 'Trait', T_out, trig_t, 'DLVA'), enc_of(edct_p))
if A_out: out('export_descr_ancillaries.txt', splice(eda, 'Ancillary', A_out, trig_a, 'DLVA'), enc_of(eda_p))
rep.append('traits added %d (%s), triggers %d' % (len(T_out), ' '.join(new_traits), len(trig_t)))
rep.append('ancillaries added %d, triggers %d' % (len(A_out), len(trig_a)))
rep += ['skipped ' + s for s in skipped]
want_v = set().union(*textkeys_v.values()) if textkeys_v else set()
want_a = set().union(*textkeys_a.values()) if textkeys_a else set()
add_text('export_VnVs.txt', ['amer', 'teut', 'brit', 'crus', 'van'], wanted=want_v)
add_text('export_ancillaries.txt', ['amer', 'teut', 'brit', 'crus', 'van'], wanted=want_a)

# ------------------------------------------------------------------ write
for rel, (data, enc) in writes.items():
    p = os.path.join(OUT, 'data', rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    if enc == 'copy': shutil.copy2(data, p)
    elif enc == 'utf-16': open(p, 'wb').write(b'\xff\xfe' + data.lstrip('\ufeff').encode('utf-16-le'))
    else: open(p, 'wb').write(data.encode(enc))
json.dump(base, open(os.path.join(OUT, 'BASE.json'), 'w'), indent=1)
open(os.path.join(OUT, 'REPORT.txt'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
print('\n'.join(rep)); print('files:', len(writes))
