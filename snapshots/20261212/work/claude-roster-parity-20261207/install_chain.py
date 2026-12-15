"""One install for the three roster stages, in order: builds audit -> recruit additions -> parity2.
  py -3.13 install_chain.py            install (game must be closed)
  py -3.13 install_chain.py --check    rebuild + verify only, writes nothing to the mod (game may be open)
  py -3.13 install_chain.py --rollback restore the backup, delete the added files
  --phase3   also roster parity phase 3 (parity3/)
  --merged   the merged version (parity4/: phase 3 + no two records that play the same; implies --phase3). Also patches
             script/modules/dlva_local_names.nut so factions that share a record keep their own unit names.

Files replaced: data/export_descr_buildings.txt, export_descr_unit.txt, unit_models/battle_models.modeldb,
text/english/export_units.txt. Files added: unit cards / info pics (never overwrites a live file).

Re-appliable: if the four live files still match the reviewed bases (chain/base0, EDB d190dd07 EDU 041ac552 modeldb ac65f97d
text 9e394a70) the reviewed stage is installed as is. If any changed (another thread installed first, e.g. Cultures' EDB),
the edits are re-derived on the live files (builds-audit build_stage.py, then parity2/build_parity2.py, which applies the
recruit additions) into chain/rebuild-<time>, and verified before anything is written:
  EDB  every non-recruit line of live is kept in order; every recruit (unit, building, level, faction) we add is present;
       nothing live had is lost except the non-owner tokens the builds audit drops.
  EDU  every live type kept, non-ownership lines unchanged, ownership only grows; the 125 new types present.
  text live text kept as the prefix; every new key present.
  modeldb every live model and entry kept in order; every (model, faction) texture we add is present.
Any failure refuses (the hash refusal fallback): nothing is written. Backs up, verifies hashes, writes INSTALL-CHAIN-RECEIPT.json."""
import os, re, sys, json, shutil, hashlib, subprocess, datetime, collections
import collections as C
HERE = os.path.dirname(os.path.abspath(__file__))
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.environ.get('DLVA_SIM_DATA') or os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')   # SIM: test copy, --check only
BA_DIR = os.path.join(HERE, '..', 'claude-builds-audit-20261207')
P2_SRC = os.path.join(HERE, 'parity2')   # build_parity2.py lives here
MERGED = '--merged' in sys.argv          # merged version (parity4/): phase 3 + shared records, see parity4/consolidation_map.csv
PHASE3 = '--phase3' in sys.argv or MERGED   # also install roster parity phase 3 (parity3/: 69 signatures, Africa/Cumans grants)
P2_DIR = os.path.join(HERE, 'parity4' if MERGED else 'parity3' if PHASE3 else 'parity2')   # reviewed stage
NUT = 'script/modules/dlva_local_names.nut'   # game-level script folder (merged only)
sys.path.insert(0, HERE); import ln_patch
B0 = os.path.join(HERE, 'chain', 'base0')
REC = os.path.join(HERE, 'INSTALL-CHAIN-RECEIPT.json')
FILES = {'export_descr_buildings.txt': 'export_descr_buildings.txt', 'export_descr_unit.txt': 'export_descr_unit.txt',
         'unit_models/battle_models.modeldb': 'battle_models.modeldb', 'text/english/export_units.txt': 'export_units.txt'}
sha = lambda b: hashlib.sha256(b).hexdigest()
L = lambda rel: os.path.join(G, *rel.split('/')) if rel.startswith('script/') else os.path.join(D, *rel.split('/'))
rd = lambda p: open(p, 'rb').read()


def game_closed():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('REFUSED: the game is running')
    tail = rd(os.path.join(G, 'system.log.txt'))[-4000:].decode('latin-1')
    if 'sprites_close()' not in tail.strip().splitlines()[-1]: sys.exit('REFUSED: system.log does not end with a clean shutdown')


# ---------- parsers for verification
def factions():
    fac = {}; cur = None
    for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
        w = l.split(';')[0].split()
        if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = None
        elif len(w) > 1 and w[0] == 'culture' and cur and fac[cur] is None: fac[cur] = w[1]
    return fac
FAC = factions(); CULT = set(FAC.values())
def expand(ts):
    o = []
    for t in ts:
        t = t.strip().rstrip(',')
        if t in CULT: o += [f for f, c in FAC.items() if c == t]
        elif t: o.append(t)
    return o


def recruits(txt):
    out = set(); bld = None; levels = []; lvl = None
    for l in txt.split('\n'):
        s = l.split(';')[0]
        m = re.match(r'\s*building\s+(\S+)', s)
        if m: bld = m.group(1); levels = []; lvl = None; continue
        m = re.match(r'\s*levels\s+(.+)', s)
        if m: levels = m.group(1).split(); continue
        m = re.match(r'\s*(\S+)\s+(?:city|castle)?\s*requires', s)
        if m and m.group(1) in levels: lvl = m.group(1); continue
        m = re.search(r'recruit_pool\s+"([^"]+)"', s); fm = re.search(r'requires\s+factions\s*\{([^}]*)\}', s)
        if m and fm:
            for f in expand(fm.group(1).split(',')): out.add((m.group(1).lower(), bld, lvl, f))
    return out


def non_recruit(txt): return [l for l in txt.split('\n') if 'recruit_pool' not in l.split(';')[0]]


def edu_blocks(txt):
    return {m.group(1).strip(): m.group(0) for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', txt)}


def own_of(b):
    m = re.search(r'(?m)^ownership\s+([^;\r\n]*)', b); return set(expand(m.group(1).split(','))) if m else set()


def strip_own(b): return re.sub(r'(?m)^ownership\s+[^\r\n]*', '', b).rstrip()


sys.path.insert(0, os.path.join(BA_DIR, 'modeldb')); import modeldb_fix as M
def models(t):
    out = {}
    for mm in re.finditer(r'(?:^|(?<=\s))(\d+) (\S+)\s+1\s+(\d+)\s', t):
        if len(mm.group(2)) != int(mm.group(1)): continue
        try: d = M.parse_model(t, mm.group(2))
        except Exception: continue
        if d: out[d['name'].lower()] = d
    return out
def mtex(ms): return {(k, v[0].lower()) for k, d in ms.items() for v, a, b in d['tex']['ents']}


def verify(base, live, res):
    """base/live/res: rel -> bytes (reviewed base, live now, result). fin0: reviewed final. Returns list of errors."""
    errs, notes = [], []
    # EDB
    b, l, r, f0 = (x['export_descr_buildings.txt'].decode('latin-1') for x in (base, live, res, FIN0))
    if non_recruit(l) != non_recruit(r): errs.append('EDB: non-recruit lines of live were changed')
    Tb, Tl, Tr, Tf = recruits(b), recruits(l), recruits(r), recruits(f0)
    miss = (Tf - Tb) - Tr
    if miss: errs.append('EDB: %d planned recruit entries missing, e.g. %s' % (len(miss), sorted(miss)[:3]))
    lost = (Tl - Tr) - (Tb - Tf)
    if lost: errs.append('EDB: %d live recruit entries lost, e.g. %s' % (len(lost), sorted(lost)[:3]))
    notes.append('EDB recruit entries: live %d -> result %d (planned +%d / -%d)' % (len(Tl), len(Tr), len(Tf - Tb), len(Tb - Tf)))
    # EDU
    b, l, r, f0 = (edu_blocks(x['export_descr_unit.txt'].decode('latin-1')) for x in (base, live, res, FIN0))
    new = set(f0) - set(b)
    if set(r) != set(l) | new: errs.append('EDU: type set differs (missing %s, extra %s)' % (sorted(set(l) | new - set(r))[:3], sorted(set(r) - set(l) - new)[:3]))
    for t in l:
        if t not in r: continue
        if strip_own(l[t]) != strip_own(r[t]): errs.append('EDU: %s changed outside ownership' % t)
        if not own_of(l[t]) <= own_of(r[t]): errs.append('EDU: %s lost owners' % t)
        want = own_of(f0.get(t, '')) - own_of(b.get(t, ''))
        if not want <= own_of(r[t]): errs.append('EDU: %s missing planned owners %s' % (t, sorted(want - own_of(r[t]))))
    changed_new = [t for t in new if t in r and r[t] != f0[t]]
    if changed_new: notes.append('EDU: %d new records differ from the reviewed ones (their donor changed on live): %s' % (len(changed_new), changed_new[:5]))
    # text
    l, r = (x['text/english/export_units.txt'].decode('utf-16').lstrip('\ufeff').rstrip() for x in (live, res))
    if not r.startswith(l): errs.append('text: live export_units is not kept as the prefix')
    keys = set(re.findall(r'\{([^}]+)\}', FIN0['text/english/export_units.txt'].decode('utf-16'))) - \
           set(re.findall(r'\{([^}]+)\}', base['text/english/export_units.txt'].decode('utf-16')))
    rk = set(re.findall(r'\{([^}]+)\}', r))
    if keys - rk: errs.append('text: %d new keys missing' % len(keys - rk))
    # modeldb
    b, l, r, f0 = (models(x['unit_models/battle_models.modeldb'].decode('latin-1')) for x in (base, live, res, FIN0))
    if set(l) - set(r): errs.append('modeldb: models lost %s' % sorted(set(l) - set(r))[:3])
    for k in l:
        if k not in r: continue
        for sec in ('tex', 'att'):
            lv = [v for v, a, c in l[k][sec]['ents']]; rv = [v for v, a, c in r[k][sec]['ents']]
            if rv[:len(lv)] != lv: errs.append('modeldb: %s %s existing entries changed' % (k, sec)); break
            if r[k][sec]['count'] != len(rv): errs.append('modeldb: %s %s count mismatch' % (k, sec))
    mm = (mtex(f0) - mtex(b)) - mtex(r)
    if mm: errs.append('modeldb: %d planned textures missing, e.g. %s' % (len(mm), sorted(mm)[:3]))
    notes.append('modeldb models %d -> %d, textures +%d' % (len(l), len(r), len(mtex(r) - mtex(l))))
    # Cultures' regiment pools (hidden_resource rcg_): never altered except adding factions or dropping non-owners
    def pools(txt):
        d = C.defaultdict(list)
        for l in txt.split(chr(10)):
            s = l.split(';')[0]
            if 'rcg_' not in s or 'recruit_pool' not in s: continue
            fm = re.search(r'requires\s+factions\s*\{([^}]*)\}', s)
            key = re.sub(r'\s+', ' ', (s[:fm.start(1)] + s[fm.end(1):]) if fm else s).strip()
            d[key].append(set(x.strip() for x in fm.group(1).split(',') if x.strip()) if fm else set())
        return d
    lp, rp = pools(live['export_descr_buildings.txt'].decode('latin-1')), pools(res['export_descr_buildings.txt'].decode('latin-1'))
    n_live = sum(len(v) for v in lp.values()); dropped = []
    for k, sets in lp.items():
        got = rp.get(k, [])
        if len(got) < len(sets): errs.append('rcg pool line lost or altered: %s' % k[:120]); continue
        for a, b in zip(sets, got):
            if a - b: dropped.append((re.search(r'recruit_pool\s+"([^"]+)"', k).group(1), sorted(a - b)))
    notes.append('Cultures rcg_ pool lines: %d live, all kept; tokens dropped (faction does not own the unit in EDU): %d%s'
                 % (n_live, sum(len(x[1]) for x in dropped), (' e.g. ' + str(dropped[:5])) if dropped else ''))
    globals()['RCG_DROPPED'] = dropped
    return errs, notes


def reviewed():
    globals()['LNDIR'] = P2_DIR
    st = os.path.join(P2_DIR, 'stage', 'data')
    fin = {rel: rd(os.path.join(st, *rel.split('/'))) for rel in FILES}
    adds = [(a, os.path.join(BA_DIR, 'stage', 'data', *a.split('/'))) for a in json.load(open(os.path.join(BA_DIR, 'ADDS.json')))] + \
           [(a, os.path.join(st, *a.split('/'))) for a in json.load(open(os.path.join(P2_DIR, 'ADDS.json')))]
    return fin, adds


def rebuild():
    out = os.path.join(HERE, 'chain', 'rebuild-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    ba, p2 = os.path.join(out, 'builds-audit'), os.path.join(out, 'parity2')
    os.makedirs(ba); os.makedirs(p2)
    env = dict(os.environ, BA_OUT=ba, P2_OUT=p2, PYTHONHASHSEED='0', **({'PARITY_PHASE3': '1'} if PHASE3 else {}), **({'PARITY_MERGE': '1'} if MERGED else {}))   # modeldb donor order uses sets: fixed seed = repeatable
    for script, cwd in ((os.path.join(BA_DIR, 'build_stage.py'), BA_DIR), (os.path.join(P2_SRC, 'build_parity2.py'), P2_SRC)):
        r = subprocess.run([sys.executable, '-B', script], cwd=cwd, env=env, capture_output=True, text=True)
        open(os.path.join(out, os.path.basename(script) + '.log'), 'w', encoding='utf-8').write(r.stdout + r.stderr)
        if r.returncode: sys.exit('REFUSED: rebuild failed in %s (see %s)' % (os.path.basename(script), out))
    globals()['LNDIR'] = p2
    st = os.path.join(p2, 'stage', 'data')
    fin = {rel: rd(os.path.join(st, *rel.split('/'))) for rel in FILES}
    adds = [(a, os.path.join(ba, 'stage', 'data', *a.split('/'))) for a in json.load(open(os.path.join(ba, 'ADDS.json')))] + \
           [(a, os.path.join(st, *a.split('/'))) for a in json.load(open(os.path.join(p2, 'ADDS.json')))]
    return fin, adds, out


if __name__ == '__main__':
    check = '--check' in sys.argv
    if '--rollback' in sys.argv:
        game_closed(); r = json.load(open(REC))
        for rel in r['replaced']: shutil.copyfile(os.path.join(r['backup'], *rel.split('/')), L(rel))
        for rel in r['added']:
            if os.path.exists(L(rel)): os.remove(L(rel))
        bad = [rel for rel, h in r['before'].items() if sha(rd(L(rel))) != h]
        print('rolled back %d files, removed %d added; mismatches: %s' % (len(r['replaced']), len(r['added']), bad or 'none'))
        sys.exit(1 if bad else 0)
    if os.environ.get('DLVA_SIM_DATA') and not check: sys.exit('REFUSED: DLVA_SIM_DATA is a test copy; only --check is allowed')
    if not check: game_closed()
    base = {rel: rd(os.path.join(B0, n)) for rel, n in FILES.items()}
    live = {rel: rd(L(rel)) for rel in FILES}
    FIN0, ADDS0 = reviewed()
    same = [rel for rel in FILES if sha(live[rel]) == sha(base[rel])]
    if len(same) == len(FILES) and '--rebuild' not in sys.argv:
        res, adds, how = FIN0, ADDS0, 'reviewed stage (live matches the reviewed bases)'
    else:
        print('live changed since review: %s -> re-deriving on live' % [rel for rel in FILES if rel not in same])
        res, adds, out = rebuild(); how = 'rebuilt on live in ' + out
    errs, notes = verify(base, live, res)
    if MERGED:   # local names for factions now sharing a record, patched into the live nut
        lnadd = json.load(open(os.path.join(LNDIR, 'LNADD.json'), encoding='utf-8'))
        live[NUT] = rd(L(NUT)); old = live[NUT].decode('utf-8')
        new, added_ln = ln_patch.patch(old, lnadd)
        errs += ln_patch.check(old, new, lnadd); res = dict(res); res[NUT] = new.encode('utf-8')
        notes.append('local names: %d added to %s for %d factions sharing a record (map: %s)'
                     % (len(added_ln), NUT, len(lnadd), os.path.join(LNDIR, 'consolidation_map.csv')))
    for n in notes: print(' ', n)
    if errs:
        print('\n'.join(' ! ' + e for e in errs[:30]))
        sys.exit('REFUSED: verification failed (%d problems); nothing written' % len(errs))
    adds = [(a, src) for a, src in adds if not os.path.exists(L(a))]
    REPL = list(FILES) + ([NUT] if MERGED else [])
    print('verified: %s | %d files to replace, %d art files to add' % (how, len(REPL), len(adds)))
    if check: print('--check: nothing written'); sys.exit(0)
    bk = os.path.join(HERE, 'backup-chain-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    for rel in REPL:
        os.makedirs(os.path.dirname(os.path.join(bk, *rel.split('/'))), exist_ok=True)
        shutil.copyfile(L(rel), os.path.join(bk, *rel.split('/')))
    before = {rel: sha(live[rel]) for rel in REPL}
    for rel in REPL: open(L(rel), 'wb').write(res[rel])
    added = []
    for a, src in adds:
        os.makedirs(os.path.dirname(L(a)), exist_ok=True); shutil.copyfile(src, L(a)); added.append(a)
    after = {rel: sha(rd(L(rel))) for rel in REPL}
    bad = [rel for rel in REPL if after[rel] != sha(res[rel])] + [a for a, src in adds if sha(rd(L(a))) != sha(rd(src))]
    json.dump({'time': datetime.datetime.utcnow().isoformat() + 'Z', 'how': how, 'backup': bk, 'replaced': REPL,
               'added': added, 'before': before, 'after': after, 'notes': notes}, open(REC, 'w'), indent=1)
    print('installed: %d replaced + %d added; backup %s; hash mismatches: %s' % (len(REPL), len(added), bk, bad or 'none'))
    print('rollback: py -3.13 "%s" --rollback' % os.path.abspath(__file__))
