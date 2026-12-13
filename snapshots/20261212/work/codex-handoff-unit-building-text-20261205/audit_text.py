"""Read-only audit of DLVA English unit and building text, for the Codex writing handoff.
Writes UNITS.csv, BUILDINGS.csv, summary.json next to this script."""
import os, re, csv, json, collections
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
T = os.path.join(D, 'text', 'english')
HERE = os.path.dirname(os.path.abspath(__file__))
NEW8 = {'teulu', 'mesnaderos', 'mubarizun', 'heavy_atlatl_warriors', 'bronze_axe_nobles', 'sinew_backed_archers',
        'war_chief_guard', 'woodland_stalkers'}

def load(n):
    t = open(os.path.join(T, n), 'rb').read().decode('utf-16')
    d, orig = {}, {}; key = None
    for line in t.splitlines():
        m = re.match(r'\s*\{([^}]+)\}(.*)', line)
        if m:
            key = m.group(1).lower(); orig[key] = m.group(1); d[key] = m.group(2).strip()
        elif key is not None and line.strip() and not line.lstrip().startswith('\u00ac'):
            d[key] += ' ' + line.strip()
    return d, orig
U, Uo = load('export_units.txt')
B, Bo = load('export_buildings.txt')
PH = re.compile(r'do not translate|placeholder|\btodo\b|\btbd\b|lorem|_descr\b|\bdescr\b', re.I)
ANACH = re.compile(r'\b(musket|arquebus|pike and shot|renaissance|ottoman|janissar|1[4-9]\d\d)\b', re.I)

fac, fac_rel = {}, {}; cur = None
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = None
    elif len(w) > 1 and w[0] == 'culture' and cur and fac[cur] is None: fac[cur] = w[1]
cultures = sorted(set(fac.values()))
def expand(tokens):
    out = []
    for t in tokens:
        t = t.strip().rstrip(',')
        if not t: continue
        if t in cultures: out += [f for f, c in fac.items() if c == t]
        elif t in fac: out.append(t)
    return list(dict.fromkeys(out))

def dup_index(d, suffix):
    ix = collections.defaultdict(list)
    for k, v in d.items():
        if k.endswith(suffix) and len(v) > 40: ix[re.sub(r'\s+', ' ', v.lower())].append(k[:-len(suffix)])
    return ix

# ---------------- units
udup = dup_index(U, '_descr')
edu = open(os.path.join(D, 'export_descr_unit.txt'), encoding='latin-1').read()
urows = []
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', edu):
    b = m.group(0)
    def g(k):
        mm = re.search(r'(?m)^%s\s+(.+)$' % k, b)
        return mm.group(1).split(';')[0].strip() if mm else ''
    d = g('dictionary')
    if not d: continue
    dk = d.lower()
    owners = expand(g('ownership').split(','))
    cults = sorted({fac[o] for o in owners})
    name, de, ds = U.get(dk), U.get(dk + '_descr'), U.get(dk + '_descr_short')
    notes = []
    if name is None and de is None and ds is None: status = 'missing'
    elif not (name or '').strip() or not (de or '').strip() or not (ds or '').strip():
        status = 'missing' if (name is None or de is None or ds is None) else 'empty'
        notes.append('missing keys: ' + ', '.join(k for k, v in (('name', name), ('descr', de), ('descr_short', ds)) if v is None or not v.strip()))
    elif PH.search(de) or PH.search(ds) or PH.search(name): status = 'placeholder'
    else:
        status = 'OK'
        others = [o for o in udup.get(re.sub(r'\s+', ' ', de.lower()), []) if o != dk]
        if others: status = 'copy'; notes.append('descr identical to: ' + ', '.join(others[:4]))
        elif de.strip().lower() == name.strip().lower() or len(de) < 60: status = 'weak'; notes.append('descr under 60 chars or equals name')
        elif ds.strip().lower() == name.strip().lower(): status = 'weak'; notes.append('short descr equals name')
    if de and ANACH.search(de): notes.append('check period: mentions "%s"' % ANACH.search(de).group(0))
    if dk in NEW8: notes.append('NEW UNIT (12-04): currently borrowed donor text' if status != 'missing' else 'NEW UNIT (12-04)')
    if dk.startswith('dlva_sig_'): notes.append('signature unit: display name set at runtime by dlva_local_names.nut; still needs descr text')
    urows.append({'dictionary': d, 'edu_type': m.group(1).strip(), 'category': g('category'), 'class': g('class'),
                  'factions': ', '.join(owners), 'cultures': ', '.join(cults), 'current_name': name or '',
                  'current_descr': de or '', 'current_short': ds or '', 'status': status, 'notes': '; '.join(notes)})
# new units: donor copies count as 'copy' even if the wording was lightly edited
for r in urows:
    if r['dictionary'].lower() in NEW8 and r['status'] == 'OK':
        r['status'] = 'review'
with open(os.path.join(HERE, 'UNITS.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, fieldnames=list(urows[0].keys())); w.writeheader(); w.writerows(urows)

# ---------------- buildings
bdup = dup_index(B, '_desc')
edb = open(os.path.join(D, 'export_descr_buildings.txt'), encoding='latin-1').read()
brows = []
TAGS = [('landmark', re.compile(r'landmark|wonder|great_work|gw_', re.I)), ('faith/temple', re.compile(r'temple|church|mosque|monast|abbey|hermit|synagog|shrine|ordo_|cathedral|madrasa', re.I)),
        ('tech', re.compile(r'tech|school|univers|scholar|academ', re.I))]
for bm in re.finditer(r'(?ms)^building\s+(\S+)\s*$(.*?)(?=^building\s|\Z)', edb):
    tree, body = bm.group(1), bm.group(2)
    lv = re.search(r'(?m)^\s*levels\s+(.+)$', body)
    if not lv: continue
    levels = lv.group(1).split(';')[0].split()
    for L in levels:
        hdr = re.search(r'(?m)^\s*%s\s+(?:city|castle)?\s*requires(.*)$' % re.escape(L), body)
        req = hdr.group(1) if hdr else ''
        fm = re.search(r'factions\s*\{([^}]*)\}', req)
        who = expand(fm.group(1).split(',')) if fm else list(fac)
        cults = sorted({fac[f] for f in who}) or cultures
        lk = L.lower(); per = []; keys_used = set(); worst = 'OK'; notes = []
        rank = ['OK', 'weak', 'copy', 'placeholder', 'empty', 'missing']
        for c in cults:
            cand = [('%s_%s' % (lk, c), '%s_%s_desc' % (lk, c), '%s_%s_desc_short' % (lk, c)), (lk, lk + '_desc', lk + '_desc_short')]
            got = next((k for k in cand if k[1] in B), cand[1])
            keys_used.add(got[1].replace('_desc', ''))
            nm, de, ds = B.get(got[0]), B.get(got[1]), B.get(got[2])
            if de is None and nm is None: st = 'missing'
            elif not (de or '').strip() or not (ds or '').strip() or not (nm or '').strip(): st = 'missing' if de is None or ds is None else 'empty'
            elif PH.search(de) or PH.search(ds): st = 'placeholder'
            else:
                others = [o for o in bdup.get(re.sub(r'\s+', ' ', de.lower()), []) if not o.startswith(lk)]
                st = 'copy' if others else ('weak' if len(de) < 60 else 'OK')
                if others: notes.append('desc identical to %s' % others[0])
            if st != 'OK': per.append('%s:%s' % (c, st))
            if rank.index(st) > rank.index(worst): worst = st
        tags = [t for t, rx in TAGS if rx.search(tree + ' ' + L)]
        cur_key = sorted(keys_used)[0]
        brows.append({'tree': tree, 'level': L, 'cultures': ', '.join(cults), 'keys': ' / '.join('{%s}{%s_desc}{%s_desc_short}' % (k, k, k) for k in sorted(keys_used)),
                      'current_name': B.get(cur_key, ''), 'current_desc': B.get(cur_key + '_desc', ''), 'current_short': B.get(cur_key + '_desc_short', ''),
                      'status': worst, 'notes': '; '.join(tags + (['per culture: ' + ' '.join(per)] if per and worst != 'OK' else []) + sorted(set(notes))[:2])})
with open(os.path.join(HERE, 'BUILDINGS.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, fieldnames=list(brows[0].keys())); w.writeheader(); w.writerows(brows)
s = {'units': len(urows), 'unit_status': collections.Counter(r['status'] for r in urows),
     'building_levels': len(brows), 'building_status': collections.Counter(r['status'] for r in brows),
     'new8': {r['dictionary']: r['status'] for r in urows if r['dictionary'].lower() in NEW8},
     'signature_units': sum(1 for r in urows if r['dictionary'].lower().startswith('dlva_sig_')),
     'tagged': collections.Counter(t for r in brows if r['status'] != 'OK' for t in ('landmark', 'faith/temple', 'tech') if t in r['notes'])}
json.dump(s, open(os.path.join(HERE, 'summary.json'), 'w'), indent=1, default=dict)
print(json.dumps(s, indent=1, default=dict))
