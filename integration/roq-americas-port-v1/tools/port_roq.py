#!/usr/bin/env python3
"""Port 23 Rise of Quetzal units into Deus Lo Vult: Ascendance (DLVA).

Runs on the PC that holds the RoQ source and the installed DLVA mod. It never
writes into the mod until `install`, and `install` backs up every file first.

  python port_roq.py survey  --roq <RoQ root> --mod <DLVA mod root>
  python port_roq.py stage   --roq <RoQ root> --mod <DLVA mod root> --out <new folder> [--merc-pool NAME ...]
  python port_roq.py check   --stage <stage folder>
  python port_roq.py install --stage <stage folder> --mod <DLVA mod root>
  python port_roq.py rollback --stage <stage folder> --mod <DLVA mod root>

<RoQ root> and <DLVA mod root> may be the folder that holds data/ or data/ itself.
Spec: ../port-spec.json. Python 3.9+, standard library only.
"""
import argparse, hashlib, json, os, re, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = os.path.join(HERE, '..', 'port-spec.json')

EDU = 'export_descr_unit.txt'
EDB = 'export_descr_buildings.txt'
MDB = 'unit_models/battle_models.modeldb'
TXT = 'text/english/export_units.txt'
PROJ = 'descr_projectile.txt'
SKEL = 'descr_skeleton.txt'
MERC = 'descr_mercenaries.txt'
SMF = 'descr_sm_factions.txt'


# ---------------------------------------------------------------- helpers
def data_dir(root):
    root = os.path.abspath(root)
    if os.path.isfile(os.path.join(root, EDU)):
        return root
    d = os.path.join(root, 'data')
    if os.path.isfile(os.path.join(d, EDU)):
        return d
    sys.exit('No %s under %s' % (EDU, root))


def ipath(base, rel):
    """Case-insensitive path lookup under base (Windows mods mix case)."""
    p = os.path.join(base, *rel.replace('\\', '/').split('/'))
    if os.path.exists(p):
        return p
    cur = base
    for part in rel.replace('\\', '/').split('/'):
        if not part:
            continue
        try:
            names = os.listdir(cur)
        except OSError:
            return None
        hit = [n for n in names if n.lower() == part.lower()]
        if not hit:
            return None
        cur = os.path.join(cur, hit[0])
    return cur


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def rd(path):
    with open(path, 'rb') as f:
        return f.read().decode('latin-1')


def wr(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(text.encode('latin-1'))


def nl(text):
    return '\r\n' if '\r\n' in text[:20000] else '\n'


# ---------------------------------------------------------------- modeldb
class Tok:
    def __init__(self, toks, i=0):
        self.t, self.i = toks, i

    def s(self):
        n = int(self.t[self.i]); self.i += 1
        if n == 0:
            return ''
        v = self.t[self.i]; self.i += 1
        while len(v) < n:
            v += ' ' + self.t[self.i]; self.i += 1
        if len(v) != n:
            raise ValueError('string length mismatch at token %d: %r' % (self.i, v))
        return v

    def n(self):
        v = int(self.t[self.i]); self.i += 1
        return v

    def f(self):
        v = self.t[self.i]; float(v); self.i += 1
        return v


def mdb_entry(p):
    e = {'name': p.s(), 'scale': p.f()}
    k = p.n(); e['lods'] = [[p.s(), p.n()] for _ in range(k)]
    for key in ('tex', 'att'):
        k = p.n(); e[key] = [[p.s(), p.s(), p.s(), p.s()] for _ in range(k)]
    k = p.n(); e['mounts'] = []
    for _ in range(k):
        m = {'type': p.s(), 'skel': p.s(), 'skel2': p.s()}
        j = p.n(); m['prim'] = [p.s() for _ in range(j)]
        j = p.n(); m['sec'] = [p.s() for _ in range(j)]
        e['mounts'].append(m)
    e['torch'] = [p.n()] + [p.f() for _ in range(6)]
    return e


def S(v):
    return '%d %s' % (len(v), v) if v else '0'


def mdb_write(e, eol):
    L = ['%s %s %d' % (S(e['name']), e['scale'], len(e['lods']))]
    L += ['%s %d' % (S(m), d) for m, d in e['lods']]
    for key in ('tex', 'att'):
        L.append(str(len(e[key])))
        for row in e[key]:
            L += [S(x) for x in row]
    L.append(str(len(e['mounts'])))
    for m in e['mounts']:
        L.append('%s %s %s' % (S(m['type']), S(m['skel']), S(m['skel2'])))
        L.append(' '.join([str(len(m['prim']))] + [S(x) for x in m['prim']]))
        L.append(' '.join([str(len(m['sec']))] + [S(x) for x in m['sec']]))
    L.append(' '.join(str(x) for x in e['torch']))
    return eol.join(L) + eol


def mdb_find(text, name):
    """Parse the entry called `name` (case-insensitive) without parsing the whole file."""
    toks = text.split()
    low = name.lower()
    for i in range(1, len(toks)):
        if toks[i].lower() == low and toks[i - 1] == str(len(name)):
            try:
                e = mdb_entry(Tok(toks, i - 1))
            except (ValueError, IndexError):
                continue
            if e['lods'] and e['lods'][0][0].lower().endswith('.mesh'):
                return e
    return None


def mdb_names(text):
    """All entry names, by parsing from the second entry to the end (the first carries archive version tokens)."""
    toks = text.split()
    count = int(toks[7])
    for i in range(10, min(len(toks), 2000)):
        if toks[i].isdigit() and i + 1 < len(toks) and len(toks[i + 1]) == int(toks[i]):
            try:
                p = Tok(toks, i); e = mdb_entry(p)
            except (ValueError, IndexError):
                continue
            if not (e['lods'] and e['lods'][0][0].lower().endswith('.mesh')):
                continue
            names = [toks[11]]  # first entry's name
            names.append(e['name'])
            try:
                while p.i < len(toks):
                    names.append(mdb_entry(p)['name'])
            except (ValueError, IndexError):
                continue
            if len(names) == count:
                return names
    raise ValueError('could not parse modeldb entries (header count %d)' % count)


def mdb_append(text, entries):
    eol = nl(text)
    m = re.match(r'(\s*22 serialization::archive 3 0 0 0 0 )(\d+)', text)
    if not m:
        raise ValueError('unexpected modeldb header')
    n = int(m.group(2)) + len(entries)
    text = m.group(1) + str(n) + text[m.end():]
    if not text.endswith(('\n', '\r')):
        text += eol
    return text + ''.join(mdb_write(e, eol) for e in entries)


# ---------------------------------------------------------------- EDU
def edu_records(text):
    """[(type, start, end)] spans of each record in the EDU text."""
    spans, starts = [], [m for m in re.finditer(r'^type\s+(.+?)\s*$', text, re.M)]
    for k, m in enumerate(starts):
        end = starts[k + 1].start() if k + 1 < len(starts) else len(text)
        spans.append((m.group(1).split(';')[0].strip(), m.start(), end))
    return spans


def edu_field(lines, key):
    for ln in lines:
        s = ln.split(';')[0].strip()
        if s.split(None, 1)[:1] == [key]:
            return s.split(None, 1)[1] if ' ' in s or '\t' in s else ''
    return None


def roq_edu_for_model(roq_edu_text, model):
    """RoQ record whose soldier model is `model`: prefer one owned by slave or with fewest owners."""
    best = None
    for typ, a, b in edu_records(roq_edu_text):
        lines = roq_edu_text[a:b].splitlines()
        sol = edu_field(lines, 'soldier')
        if not sol or sol.split(',')[0].strip().lower() != model.lower():
            continue
        if edu_field(lines, 'mount'):
            continue
        own = (edu_field(lines, 'ownership') or '').replace(' ', '').split(',')
        score = (0 if 'slave' in own else 1, len(own))
        if best is None or score < best[0]:
            best = (score, typ, lines)
    return best and (best[1], best[2])


def build_edu_record(u, roq_lines, model_name, known_proj, eol):
    out, notes = [], []
    keep_after = False
    for ln in roq_lines:
        s = ln.split(';')[0].rstrip()
        key = s.split(None, 1)[0] if s.strip() else ''
        if key in ('type',):
            out.append('type             %s' % u['type']); continue
        if key == 'dictionary':
            out.append('dictionary       %s      ; %s' % (u['dictionary'], u['name'])); continue
        if key in ('officer', 'era', 'ownership', 'accent', 'mount', 'mount_effect', 'armour_ug_levels', 'armour_ug_models', 'info_pic_dir', 'card_pic_dir', 'unit_info'):
            if key == 'officer':
                notes.append('officer line dropped (officer models are not ported)')
            continue
        if key == 'soldier':
            parts = [p.strip() for p in s.split(None, 1)[1].split(',')]
            parts[0] = model_name
            out.append('soldier          ' + ', '.join(parts)); continue
        if key == 'voice_type':
            out.append(s); out.append('accent           Native'); continue
        if key in ('stat_pri', 'stat_sec', 'stat_ter'):
            parts = [p.strip() for p in s.split(None, 1)[1].split(',')]
            if len(parts) > 2 and parts[2] not in ('no', '') and parts[2] not in known_proj:
                notes.append('projectile %s not in DLVA: block to be copied from RoQ' % parts[2])
            out.append(s); continue
        if s.strip():
            out.append(s)
    # armour: DLVA's donor units use a single level and the unit's own model
    lv = edu_field(roq_lines, 'armour_ug_levels')
    first = int(lv.split(',')[0]) if lv and lv.split(',')[0].strip().isdigit() else 0
    out.append('armour_ug_levels %d' % (0 if first == 0 else 1))
    out.append('armour_ug_models %s' % model_name)
    out.append('ownership        %s' % ', '.join(u['owners']))
    if 'voice_type' not in ' '.join(o.split(None, 1)[0] for o in out if o.strip()):
        notes.append('RoQ record had no voice_type; accent not placed')
    return eol.join(out) + eol + eol, notes


# ---------------------------------------------------------------- EDB
def edb_add(text, u):
    eol = nl(text)
    lines = text.split(eol)
    out, added, done = [], 0, set()
    pat = re.compile(r'^(\s*recruit_pool\s+)"([^"]+)"(.*?requires\s+factions\s*\{)([^}]*)(\}.*)$')
    for ln in lines:
        out.append(ln)
        if re.match(r'^\s*capability\b', ln):
            done = set()  # one set of lines per building level
        m = pat.match(ln)
        if not m or m.group(2) not in u['anchors']:
            continue
        facs = [f.strip() for f in m.group(4).split(',') if f.strip()]
        keep = [f for f in facs if f in u['recruit'] and f not in done]
        if not keep:
            continue
        done.update(keep)
        out.append('%s"%s"%s %s, %s' % (m.group(1), u['type'], m.group(3), ', '.join(keep), m.group(5)))
        added += 1
    return eol.join(out), added


# ---------------------------------------------------------------- text
def txt_add(path_in, units):
    raw = open(path_in, 'rb').read()
    t = raw.decode('utf-16')
    eol = '\r\n' if '\r\n' in t else '\n'
    if not t.endswith(eol):
        t += eol
    for u in units:
        d = u['dictionary']
        if '{%s}' % d in t:
            continue
        t += '{%s}%s%s{%s_descr}%s%s{%s_descr_short}%s%s' % (d, u['name'], eol, d, u['descr'], eol, d, u['short'], eol)
    return t.encode('utf-16')  # adds BOM, little-endian on Windows and Linux


# ---------------------------------------------------------------- projectiles
def projectile_blocks(text):
    blocks, cur, name = {}, [], None
    for ln in text.splitlines():
        m = re.match(r'^projectile\s+(\S+)', ln)
        if m:
            if name:
                blocks[name] = '\n'.join(cur).rstrip()
            name, cur = m.group(1), [ln]
        elif name:
            cur.append(ln)
    if name:
        blocks[name] = '\n'.join(cur).rstrip()
    return blocks


def file_refs(block):
    return [m.group(0) for m in re.finditer(r'[A-Za-z0-9_\-./\\]+\.(?:cas|mesh|texture|tga|dds|spr|wav)', block)]


# ---------------------------------------------------------------- survey / stage
def load(args):
    spec = json.load(open(SPEC))
    roq = data_dir(args.roq)
    mod = data_dir(args.mod)
    return spec, roq, mod


def all_models(spec):
    seen = []
    for u in spec['units']:
        for m in [u['default']] + list(u['looks'].values()):
            if m.lower() not in [s.lower() for s in seen]:
                seen.append(m)
    return seen


def survey(args):
    spec, roq, mod = load(args)
    rmdb, lmdb = rd(ipath(roq, MDB)), rd(ipath(mod, MDB))
    redu = rd(ipath(roq, EDU))
    live_names = [n.lower() for n in mdb_names(lmdb)]
    print('Live modeldb: %d entries' % len(live_names))
    roq_like = [n for n in live_names if 'roq' in n or n.startswith('dn_witw_')]
    print('Live entries that look RoQ-derived (dn_WITW_/roq): %d' % len(roq_like))
    rep = {'already_live': [], 'missing_in_roq': [], 'missing_edu': [], 'ok': []}
    for m in all_models(spec):
        hits = [n for n in live_names if n.endswith(m.lower())]
        if hits:
            rep['already_live'].append((m, hits))
        if not mdb_find(rmdb, m):
            rep['missing_in_roq'].append(m)
        elif not roq_edu_for_model(redu, m) and any(u['default'] == m for u in spec['units']):
            rep['missing_edu'].append(m)
        else:
            rep['ok'].append(m)
    for k, v in rep.items():
        print('%s (%d):' % (k, len(v)))
        for x in v:
            print('   ', x)
    print('\nIf a model is already live under another name, remove its unit from port-spec.json before staging.')


def stage(args):
    spec, roq, mod = load(args)
    out = os.path.abspath(args.out)
    if os.path.exists(out):
        sys.exit('--out must be a new folder: %s exists' % out)
    od = os.path.join(out, 'data')
    receipt = {'made_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'roq': roq, 'mod': mod,
               'live_before': {}, 'changed': {}, 'new_files': {}, 'units': [], 'warnings': []}
    W = receipt['warnings']

    live = {}
    for rel in (EDU, EDB, MDB, TXT, PROJ, MERC):
        p = ipath(mod, rel)
        if p:
            live[rel] = p
            receipt['live_before'][rel] = sha(p)
    for rel in (EDU, EDB, MDB, TXT):
        if rel not in live:
            sys.exit('live mod is missing %s' % rel)

    rmdb_text = rd(ipath(roq, MDB)); redu = rd(ipath(roq, EDU))
    rproj = projectile_blocks(rd(ipath(roq, PROJ))) if ipath(roq, PROJ) else {}
    ledu = rd(live[EDU]); ledb = rd(live[EDB]); lmdb = rd(live[MDB])
    lproj_text = rd(live[PROJ]) if PROJ in live else ''
    lproj = projectile_blocks(lproj_text)
    live_types = {t for t, a, b in edu_records(ledu)}
    live_model_names = {n.lower() for n in mdb_names(lmdb)}
    eol_edu = nl(ledu)

    copied = {}  # roq rel path (lower) -> new rel path

    def take(rel, kind):
        """Copy a RoQ asset under the DLVA donor folder; return its new data-relative path."""
        if not rel:
            return rel
        key = rel.replace('\\', '/').lower()
        if key in copied:
            return copied[key]
        src = ipath(roq, rel)
        if not src:
            W.append('RoQ file not found, path kept as is: %s' % rel)
            copied[key] = rel
            return rel
        parts = rel.replace('\\', '/').split('/')
        sub = '/'.join(parts[1:]) if parts[0].lower() in ('unit_models', 'unit_sprites') else '/'.join(parts)
        base = spec['sprite_folder'] if kind == 'sprite' else spec['asset_folder']
        new = '%s/%s' % (base, sub)
        dst = os.path.join(od, *new.split('/'))
        livep = ipath(mod, new)
        if livep and sha(livep) != sha(src):
            sys.exit('refusing to overwrite a different live file: %s' % new)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        receipt['new_files'][new] = sha(dst)
        if kind == 'sprite':  # sprite companions share the stem
            stem = os.path.splitext(os.path.basename(src))[0].lower()
            for n in os.listdir(os.path.dirname(src)):
                if n.lower().startswith(stem) and os.path.join(os.path.dirname(src), n) != src:
                    d2 = os.path.join(os.path.dirname(dst), n)
                    shutil.copy2(os.path.join(os.path.dirname(src), n), d2)
                    receipt['new_files'][new.rsplit('/', 1)[0] + '/' + n] = sha(d2)
        copied[key] = new
        return new

    new_entries, new_edu, need_proj = [], [], set()
    for u in spec['units']:
        rec = {'type': u['type'], 'default': u['default'], 'looks_used': {}, 'notes': []}
        if u['type'] in live_types:
            W.append('skipped %s: type already in live EDU' % u['type']); continue
        name = spec['model_prefix'] + re.sub(r'[^A-Za-z0-9_]', '_', u['dictionary'][3:]).lower()
        if name.lower() in live_model_names:
            W.append('skipped %s: model %s already in live modeldb' % (u['type'], name)); continue
        base = mdb_find(rmdb_text, u['default'])
        hit = roq_edu_for_model(redu, u['default'])
        if not base or not hit:
            W.append('skipped %s: RoQ has no %s for %s' % (u['type'], 'model' if not base else 'EDU record', u['default'])); continue
        e = {'name': name, 'scale': base['scale'], 'lods': [[take(m, 'mesh'), d] for m, d in base['lods']],
             'mounts': base['mounts'], 'torch': base['torch'], 'tex': [], 'att': []}
        base_mesh = [m.lower() for m, d in base['lods']]
        for fac in u['owners'] + (['merc'] if 'merc' not in u['owners'] else []):
            look = u['looks'].get(fac, u['default'])
            src = base
            if look.lower() != u['default'].lower():
                le = mdb_find(rmdb_text, look)
                if not le:
                    rec['notes'].append('%s: look %s not in RoQ, default used' % (fac, look))
                elif [m.lower() for m, d in le['lods']] != base_mesh:
                    rec['notes'].append('%s: look %s has its own mesh, default used' % (fac, look))
                else:
                    src = le
            rec['looks_used'][fac] = look if src is not base or look == u['default'] else u['default']
            for key in ('tex', 'att'):
                rows = src[key]
                row = next((r for r in rows if r[0].lower() == 'slave'), rows[0] if rows else None)
                if row:
                    e[key].append([fac, take(row[1], 'tex'), take(row[2], 'tex'), take(row[3], 'sprite') if key == 'tex' else take(row[3], 'tex')])
        new_entries.append(e)
        typ, rl = hit
        text, notes = build_edu_record(u, rl, name, set(lproj), eol_edu)
        rec['roq_edu_type'] = typ
        rec['notes'] += notes
        for n in notes:
            m = re.match(r'projectile (\S+) not in DLVA', n)
            if m:
                need_proj.add(m.group(1))
        new_edu.append(text)
        receipt['units'].append(rec)
        # unit card and info picture, copied for every owner and the mercenary folder
        for kind, fmt in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
            roq_dict = edu_field(rl, 'dictionary').split()[0]
            src = None
            folder = ipath(roq, 'ui/' + kind)
            if folder:
                for fac in sorted(os.listdir(folder)):
                    s2 = ipath(folder, '%s/%s' % (fac, fmt % roq_dict))
                    if s2:
                        src = s2; break
            if not src:
                rec['notes'].append('no RoQ %s picture for %s' % (kind, roq_dict)); continue
            for fac in u['owners'] + ['mercs']:
                rel = 'ui/%s/%s/%s' % (kind, fac, fmt % u['dictionary'])
                dst = os.path.join(od, *rel.split('/'))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                receipt['new_files'][rel] = sha(dst)

    if not new_entries:
        sys.exit('nothing to stage: ' + '; '.join(W))

    # projectiles RoQ defines and DLVA lacks
    if need_proj:
        add = []
        for p in sorted(need_proj):
            if p not in rproj:
                W.append('projectile %s is in neither DLVA nor RoQ' % p); continue
            add.append(rproj[p])
            for ref in file_refs(rproj[p]):
                ref = ref.replace('\\', '/')
                ref = ref[5:] if ref.lower().startswith('data/') else ref
                if ipath(roq, ref) and not ipath(mod, ref):
                    dst = os.path.join(od, *ref.replace('\\', '/').split('/'))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(ipath(roq, ref), dst)
                    receipt['new_files'][ref.replace('\\', '/')] = sha(dst)
        if add:
            eol = nl(lproj_text)
            wr(os.path.join(od, PROJ), lproj_text.rstrip() + eol + eol + (eol + eol).join(b.replace('\n', eol) for b in add) + eol)

    # EDU, modeldb, EDB, text
    wr(os.path.join(od, EDU), ledu.rstrip() + eol_edu + eol_edu + ''.join(new_edu))
    wr(os.path.join(od, MDB), mdb_append(lmdb, new_entries))
    edb, total = ledb, 0
    staged_types = {r['type'] for r in receipt['units']}
    for u in spec['units']:
        if u['type'] in staged_types:
            edb, n = edb_add(edb, u)
            total += n
            next(r for r in receipt['units'] if r['type'] == u['type'])['recruit_lines'] = n
    wr(os.path.join(od, EDB), edb)
    tdst = os.path.join(od, *TXT.split('/'))
    os.makedirs(os.path.dirname(tdst), exist_ok=True)
    with open(tdst, 'wb') as f:
        f.write(txt_add(live[TXT], [u for u in spec['units'] if u['type'] in staged_types]))

    # mercenary pools named on the command line
    if args.merc_pool:
        if MERC not in live:
            W.append('no %s in the live mod; mercenaries skipped' % MERC)
        else:
            mt = rd(live[MERC]); eol = nl(mt); lines = mt.split(eol); res = []
            want = set(args.merc_pool); found = set()
            i = 0
            while i < len(lines):
                res.append(lines[i])
                m = re.match(r'^\s*pool\s+(\S+)', lines[i])
                if m and m.group(1) in want:
                    found.add(m.group(1))
                    j = i + 1
                    while j < len(lines) and not re.match(r'^\s*pool\s', lines[j]) and lines[j].strip():
                        res.append(lines[j]); j += 1
                    for u in spec['units']:
                        if u['type'] in staged_types and u['owners'][0] in ('chichimeca', 'tarascans'):
                            res.append('\tunit %s,\t\t\texp 0 cost 400 replenish 0.08 - 0.16 max 2 initial 1' % u['type'])
                    i = j; continue
                i += 1
            for p in want - found:
                W.append('mercenary pool %s not found' % p)
            wr(os.path.join(od, MERC), eol.join(res))

    for rel in (EDU, EDB, MDB, TXT, PROJ, MERC):
        p = os.path.join(od, *rel.split('/'))
        if os.path.exists(p):
            receipt['changed'][rel] = sha(p)
    receipt['recruit_lines'] = total
    json.dump(receipt, open(os.path.join(out, 'STAGE-RECEIPT.json'), 'w'), indent=1)
    print('Staged %d units, %d recruit lines, %d new files at %s' % (len(receipt['units']), total, len(receipt['new_files']), out))
    for w in W:
        print('WARNING', w)
    for r in receipt['units']:
        for n in r['notes']:
            print('NOTE %s: %s' % (r['type'], n))
    rc = check_stage(out, mod)
    sys.exit(rc)


# ---------------------------------------------------------------- check
def check_stage(out, mod=None):
    od = os.path.join(out, 'data')
    rc = json.load(open(os.path.join(out, 'STAGE-RECEIPT.json')))
    spec = json.load(open(SPEC))
    mod = mod or rc['mod']
    fails = []

    def ok(cond, msg):
        print(('PASS ' if cond else 'FAIL ') + msg)
        if not cond:
            fails.append(msg)

    edu = rd(os.path.join(od, EDU)); recs = edu_records(edu)
    types = [t for t, a, b in recs]
    ok(len(types) == len(set(types)), 'EDU: no duplicate unit types (%d records)' % len(types))
    mdb = rd(os.path.join(od, *MDB.split('/')))
    names = [n.lower() for n in mdb_names(mdb)]
    ok(len(names) == len(set(names)), 'modeldb: parses, %d entries, header count matches, no duplicate names' % len(names))
    smf = rd(ipath(mod, SMF)) if mod and ipath(mod, SMF) else ''
    facs = set(m.group(1).rstrip(',') for m in re.finditer(r'^faction\s+(\S+)', smf, re.M)) | {'slave', 'merc', 'mercs'}
    edb = rd(os.path.join(od, EDB))
    txt = open(os.path.join(od, *TXT.split('/')), 'rb').read().decode('utf-16')
    proj_text = rd(os.path.join(od, PROJ)) if os.path.exists(os.path.join(od, PROJ)) else rd(ipath(mod, PROJ))
    projs = set(projectile_blocks(proj_text))
    skel_p = ipath(mod, SKEL)
    skels = set(re.findall(r'^\s*type\s+(\S+)', rd(skel_p), re.M)) if skel_p else None
    staged = {r['type'] for r in rc['units']}
    for u in spec['units']:
        if u['type'] not in staged:
            continue
        span = next(((a, b) for t, a, b in recs if t == u['type']), None)
        ok(span is not None, '%s: in EDU' % u['type'])
        if not span:
            continue
        lines = edu[span[0]:span[1]].splitlines()
        model = edu_field(lines, 'soldier').split(',')[0].strip()
        ok(model.lower() in names, '%s: soldier model %s is in modeldb' % (u['type'], model))
        keys = [ln.split()[0] for ln in lines if ln.strip() and not ln.strip().startswith(';')]
        ok('voice_type' in keys and 'accent' in keys and keys.index('accent') == keys.index('voice_type') + 1,
           '%s: accent directly after voice_type' % u['type'])
        own = [f.strip() for f in edu_field(lines, 'ownership').split(',')]
        ok(not facs - {'slave', 'merc', 'mercs'} or all(f in facs for f in own), '%s: owners exist (%s)' % (u['type'], ', '.join(own)))
        for key in ('stat_pri', 'stat_sec'):
            v = edu_field(lines, key)
            if v:
                p = v.split(',')[2].strip()
                ok(p == 'no' or p in projs, '%s: %s projectile %s defined' % (u['type'], key, p))
        n = len(re.findall(r'recruit_pool\s+"%s"' % re.escape(u['type']), edb))
        ok(n > 0, '%s: %d recruit_pool lines' % (u['type'], n))
        d = u['dictionary']
        ok(all('{%s%s}' % (d, s) in txt for s in ('', '_descr', '_descr_short')), '%s: name and descriptions in export_units.txt' % u['type'])
        e = mdb_find(mdb, model)
        if e and skels is not None:
            used = [x for m in e['mounts'] for x in [m['skel'], m['skel2']] + m['prim'] + m['sec'] if x]
            miss = [x for x in used if x not in skels]
            ok(not miss, '%s: skeletons and weapon sets known to descr_skeleton%s' % (u['type'], (' (missing: %s)' % ', '.join(miss)) if miss else ''))
        if e:
            files = [m for m, d2 in e['lods']] + [x for r in e['tex'] + e['att'] for x in r[1:] if x]
            missing = [f for f in files if not os.path.exists(os.path.join(od, *f.split('/'))) and not ipath(mod, f)]
            ok(not missing, '%s: every mesh, texture and sprite file present (%d files)' % (u['type'], len(set(files))))
    for rel, h in rc['live_before'].items():
        p = ipath(mod, rel)
        ok(p is not None and sha(p) == h, 'live %s unchanged since staging' % rel)
    print('\n%d check(s) failed' % len(fails) if fails else '\nall checks passed')
    return 1 if fails else 0


# ---------------------------------------------------------------- install / rollback
def install(args):
    out = os.path.abspath(args.stage); mod = data_dir(args.mod)
    if check_stage(out, mod):
        sys.exit('stage check failed: nothing installed')
    rc = json.load(open(os.path.join(out, 'STAGE-RECEIPT.json')))
    bk = os.path.join(out, 'backup-' + time.strftime('%Y%m%d-%H%M%S'))
    log = {'backup': bk, 'replaced': [], 'added': []}
    for rel in list(rc['changed']) + list(rc['new_files']):
        live = ipath(mod, rel)
        dst = live or os.path.join(mod, *rel.split('/'))
        if live:
            b = os.path.join(bk, *rel.split('/'))
            os.makedirs(os.path.dirname(b), exist_ok=True)
            shutil.copy2(live, b)
            log['replaced'].append(rel)
        else:
            log['added'].append(rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(out, 'data', *rel.split('/')), dst)
    json.dump(log, open(os.path.join(out, 'INSTALL-RECEIPT.json'), 'w'), indent=1)
    print('Installed. Backup at %s. Undo: port_roq.py rollback --stage "%s" --mod "%s"' % (bk, out, args.mod))
    print('Start a new campaign to see the units; rebuild the AI army templates so the AI recruits them.')


def rollback(args):
    out = os.path.abspath(args.stage); mod = data_dir(args.mod)
    log = json.load(open(os.path.join(out, 'INSTALL-RECEIPT.json')))
    for rel in log['replaced']:
        shutil.copy2(os.path.join(log['backup'], *rel.split('/')), ipath(mod, rel) or os.path.join(mod, *rel.split('/')))
    for rel in log['added']:
        p = ipath(mod, rel)
        if p:
            os.remove(p)
            d = os.path.dirname(p)
            while os.path.abspath(d) != os.path.abspath(mod) and os.path.isdir(d) and not os.listdir(d):
                os.rmdir(d); d = os.path.dirname(d)
    print('Rolled back %d replaced and %d added files.' % (len(log['replaced']), len(log['added'])))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    for c in ('survey', 'stage'):
        p = sub.add_parser(c); p.add_argument('--roq', required=True); p.add_argument('--mod', required=True)
        if c == 'stage':
            p.add_argument('--out', required=True); p.add_argument('--merc-pool', action='append', default=[])
    p = sub.add_parser('check'); p.add_argument('--stage', required=True); p.add_argument('--mod')
    for c in ('install', 'rollback'):
        p = sub.add_parser(c); p.add_argument('--stage', required=True); p.add_argument('--mod', required=True)
    a = ap.parse_args()
    if a.cmd == 'survey':
        survey(a)
    elif a.cmd == 'stage':
        stage(a)
    elif a.cmd == 'check':
        sys.exit(check_stage(os.path.abspath(a.stage), data_dir(a.mod) if a.mod else None))
    elif a.cmd == 'install':
        install(a)
    else:
        rollback(a)


if __name__ == '__main__':
    main()
