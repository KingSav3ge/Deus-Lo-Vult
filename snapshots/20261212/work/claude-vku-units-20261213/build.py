"""Stage the VKU units on the live files; writes only in this folder.  py -3.13 -B build.py
owners.csv decides ownership: EDU ownership, modeldb texture rows, EDB gates and card folders all follow it."""
import shutil
from vku import *
ST = os.path.join(HERE, 'stage', 'data')
FILES = {'edu': 'export_descr_unit.txt', 'edb': 'export_descr_buildings.txt', 'mdb': 'unit_models/battle_models.modeldb', 'text': 'text/english/export_units.txt'}
_dc = {}
def dir_index(root):
    if root not in _dc:
        _dc[root] = {os.path.relpath(os.path.join(a, f), root).replace(os.sep, '/').lower(): os.path.join(a, f) for s in ('unit_models', 'unit_sprites', 'ui/units', 'ui/unit_info') for a, _, fs in os.walk(os.path.join(root, s)) for f in fs}
    return _dc[root]
def pack_get(p, lst, pre):
    for P in lst:
        for q in (p, p + '.dds', p[:-8] + '.dds' if p.endswith('.texture') else None):
            if q and pre + q in P.entries: return P.read(pre + q)
def live_get(p, own):
    i = dir_index(D)
    if p in i and p not in own: return open(i[p], 'rb').read()
    return pack_get(p, base(), 'data/')
def donor_get(p):
    i = dir_index(V)
    if p in i: return open(i[p], 'rb').read()
    b = pack_get(p, base(), 'data/')
    if b: return b
    for k in KING:
        b = pack_get(p, packs(k), 'mods/%s/data/' % k)
        if b: return b

def art_build():
    """ownership-free part: every VKU model, its files and the master cards -> art/ + art.json (run once; installs read it)"""
    shutil.rmtree(ART, ignore_errors=True); os.makedirs(ART)
    VM = {m['name'].lower(): m for m in parse_all(rd(VMDB))}; KM = kmodels(); K = BL(rd(V + r'\export_descr_unit.txt'))
    dec = [r['unit'] for r in csv.DictReader(open(os.path.join(HERE, 'decisions.csv'), encoding='utf-8-sig')) if r['decision'] == 'build']
    files, missing, dropped, MD = {}, [], [], {}
    def put(p):
        """-> path the DLVA modeldb should use, or None when the file exists nowhere"""
        q = p.replace('\\', '/').lower().lstrip('/')
        if q in files: return files[q]
        d, l = donor_get(q), live_get(q, set())
        if d is None: files[q] = p if l else None; return files[q]
        if l == d: files[q] = p; return p
        t = p.replace('\\', '/') if l is None else 'unit_models/_VKU/%s_%s' % (sha(d)[:8], q.split('/')[-1])
        o = os.path.join(ART, 'data', t); os.makedirs(os.path.dirname(o), exist_ok=True); open(o, 'wb').write(d); files[q] = t; return t
    def spr(p):
        q = p.replace('\\', '/').lower()
        if not q: return ''
        if q in files: return files[q] or ''
        if live_get(q, set()): files[q] = p; return p
        d = donor_get(q); s = q[:-4]; tx = []
        if d:
            for i in range(8):
                n = '%s_%03d.texture' % (s, i); b = donor_get(n)
                if b: tx.append((n, b))
        if not d or not tx: files[q] = ''; return ''
        for n, b in [(q, d)] + tx: o = os.path.join(ART, 'data', n); os.makedirs(os.path.dirname(o), exist_ok=True); open(o, 'wb').write(b)
        files[q] = p; return p
    UM = {}
    for u in dec:
        if u == 'canoe': UM[u] = []; continue
        b = K[u]; L = []
        for x in [F(b, 'soldier').split(',')[0]] + F(b, 'armour_ug_models').split(','):
            n = MFIX.get(x.strip().lower(), x.strip().lower()); m = VM.get(n) or (KM[n][0] if n in KM else None)
            if m is None: dropped.append((u, n)); continue
            if n in L: continue
            L.append(n)
            if n not in MD:
                r = copy.deepcopy(m); r['name'] = 'vku_' + n; bad = []
                for k, (f, dist) in enumerate(r['lods']): t = put(f); bad += [] if t else [f]; r['lods'][k] = (t or f, dist)
                for key in ('tex', 'att'):
                    ok = []
                    for row in r[key]:
                        a, c = put(row[1]), put(row[2]) if row[2] else ''
                        if a and c is not None: ok.append([row[0], a, c, spr(row[3]) if key == 'tex' else ''])
                    r[key] = ok
                    if not ok and (key == 'tex'): bad.append('no usable texture')
                if bad: missing.append((u, n, bad))
                MD[n] = r
        UM[u] = L
    cards, cm = {}, []
    for u in dec:
        d = F(K[u], 'dictionary').split()[0].lower(); cards[u] = {}
        ow = [x.strip() for x in F(K[u], 'ownership').split(',')]
        for kind, pat in (('units', 'ui/units/%s/#%s.tga'), ('unit_info', 'ui/unit_info/%s/%s_info.tga')):
            b = None
            for f in ow + ['merc', 'mercs', 'slave']:
                b = donor_get(pat % (f, d))
                if b: break
            if not b:
                h = [p for p in dir_index(V) if p.startswith('ui/%s/' % kind) and p.split('/')[-1] == (pat.split('/')[-1] % d)]
                if h: b = open(dir_index(V)[h[0]], 'rb').read()
                else:
                    for lst in [packs(k) for k in KING] + [base()]:
                        for P in lst:
                            for e in P.entries:
                                if '/ui/%s/' % kind in e and e.endswith('/' + pat.split('/')[-1] % d): b = P.read(e); break
                            if b: break
                        if b: break
            if b: n = 'cards/%s_%s.tga' % (dname(u), kind); os.makedirs(os.path.join(ART, 'cards'), exist_ok=True); open(os.path.join(ART, n), 'wb').write(b); cards[u][kind] = n
            else: cm.append((u, kind))
    vt = open(V + r'\text\export_units.txt', 'rb').read(); vt = vt.decode('utf-16') if vt[:2] == b'\xff\xfe' else vt.decode('latin-1')
    VT = {k.lower(): v for k, v in re.findall(r'(?m)^\s*\{([^}]+)\}[ \t]*([^\r\n]*)', vt)}; text = {}
    for u in dec:
        d = F(K[u], 'dictionary').split()[0].lower(); text[u] = [VT.get(d, '').strip(), VT.get(d + '_descr', '').strip(), VT.get(d + '_descr_short', '').strip()]
    json.dump({'models': MD, 'unit_models': UM, 'cards': cards, 'text': text}, open(os.path.join(HERE, 'art.json'), 'w'), indent=0)
    n = sum(len(f) for _, _, f in os.walk(ART)); mb = sum(os.path.getsize(os.path.join(a, x)) for a, _, f in os.walk(ART) for x in f) / 1e6
    print('models', len(MD), 'files', n, '%.0f MB' % mb, '\nmissing', missing, '\ndropped', dropped, '\nno card', cm, '\nno text', [u for u in text if not all(text[u])])

CH = {'cav': [('equestrian', ['stables', 'knights_stables', 'barons_stables', 'earls_stables', 'kings_stables'], (0, 1, 2))],
      'mis': [('missiles', ['bowyer', 'practice_range', 'archery_range', 'marksmans_range'], (0, 1, 2)),
              ('barracks', ['town_watch', 'town_guard', 'city_watch', 'militia_drill_square', 'militia_barracks', 'army_barracks', 'royal_armoury'], (0, 2, 4))],
      'foot': [('barracks', ['town_watch', 'town_guard', 'city_watch', 'militia_drill_square', 'militia_barracks', 'army_barracks', 'royal_armoury'], (0, 2, 4)),
               ('castle_barracks', ['mustering_hall', 'garrison_quarters', 'drill_square', 'barracks', 'armoury'], (0, 1, 3))],
      'am_mis': [('meso_palace', ['palace', 'palace_complex', 'acropolis'], (0, 1, 2))],
      'am_foot': [('temple_pagan', ['pyramid', 'great_pyramid', 'high_temple'], (0, 1, 2)), ('temple_spirit', ['pyramid_sp', 'great_pyramid_sp', 'high_temple_sp'], (0, 1, 2))],
      'ship': [('port', ['port', 'shipwright', 'dockyard', 'naval_drydock'], (0, 0, 0)), ('castle_port', ['c_port', 'c_shipwright', 'c_dockyard', 'c_naval_drydock'], (0, 0, 0))]}
RARE = {'Sibyan al Khass', 'Constable of Jerusalem', 'Marshall of the Templars', 'Marshall of the Hospitallers', 'TO Bodyguard'}
AMC = ('mesoamerican', 'nativeindian')
def pools(todo, newst, rank, fac):
    out = collections.defaultdict(list)
    for s in todo:
        if s['gate'] == 'rebels': continue
        u = s['unit']; st = newst[u]; ow = [o for o in s['owners'] if o != 'slave']
        if not ow: continue
        am = all(fac.get(o, o) in AMC for o in ow); kind = 'ship' if u == 'canoe' else 'cav' if st['cat'] == 'cavalry' else 'mis' if st['missile'] else 'foot'
        if am and kind in ('mis', 'foot'): kind = 'am_' + kind
        pr = rank[u]; tier = 0 if pr < .4 else 1 if pr < .75 else 2
        for ch, lv, idx in CH[kind]:
            who = ow
            if kind == 'am_foot':   # each temple chain is open to a fixed list of factions
                who = [o for o in ow if o in TEMPLE[ch]]
                if not who: continue
            for i in range(idx[tier], len(lv)):
                p = ('0   0.1   1  0' if u in RARE else '1   0.2   1  0' if kind == 'ship' else '1   0.5   4  0' if i == idx[tier] else '1   0.7   6  0')
                out[(ch, lv[i])].append('recruit_pool "%s"  %s  requires factions { %s, }%s' % (u, p, ', '.join(who), '  and event_counter dlva_works_reims 1' if s['gate'] == 'mid' else ''))
    return out
TEMPLE = {}
def apply_edb(t, P):
    L = t.split('\n'); cr = '\r' if t.count('\r\n') * 2 > t.count('\n') else ''; chain = cur = None; depth = 0; at = {}
    for i, l in enumerate(L):
        s = l.split(';')[0].strip(); m = re.match(r'^building\s+(\S+)$', s)
        if m: chain = m[1]; continue
        m = re.match(r'^(\S+)\s+(?:(?:city|castle)\s+)?requires\b', s)
        if m and cur is None and (chain, m[1]) in P: cur = (chain, m[1]); depth = 0; last = cap = None; continue
        if cur:
            if s.startswith('recruit_pool'): last = i
            if s == 'capability': cap = i + 1
            depth += s.count('{') - s.count('}')
            if depth == 0 and '}' in s: at[cur] = last if last is not None else cap; cur = None
    miss = [k for k in P if at.get(k) is None]
    if miss: raise SystemExit('REFUSED: no insertion point for %s' % miss)
    for k in sorted(P, key=lambda k: -at[k]): L[at[k] + 1:at[k] + 1] = [' ' * 16 + x + cr for x in ['; ' + TAG] + P[k]]
    return '\n'.join(L)

def build(live, todo=None):
    """live {key: bytes} -> ({key: bytes}, card files [(src, rel)], info)"""
    todo = todo or units(); A = json.load(open(os.path.join(HERE, 'art.json'))); fac = factions(); K = BL(rd(V + r'\export_descr_unit.txt'))
    t = live['edu'].decode('latin-1'); B = BL(t); low = {k.lower() for k in B}
    for s in todo:
        bad = [o for o in s['owners'] if o not in fac and o not in fac.values()]
        if bad: raise SystemExit('REFUSED: unknown owner %s for %s' % (bad, s['unit']))
        if s['unit'] not in A['unit_models']: raise SystemExit('REFUSED: %s has no art (decisions.csv)' % s['unit'])
        if s['unit'].lower() in low: raise SystemExit('REFUSED: %s already in the EDU' % s['unit'])
    don = donors(t, todo, K)
    used = {sig(re.sub(r'(?m)^(soldier[ \t]+)[^,]+', r'\1', b)) for b in B.values()}; blocks = {}
    for s in todo:
        blocks[s['unit']] = make(B, K, s, don[s['unit']], ['vku_' + x for x in A['unit_models'][s['unit']]] or ['Peasants'], used)
    edu = t.rstrip() + '\r\n\r\n' + '\r\n'.join(blocks[s['unit']] for s in todo)
    # modeldb: one texture row per owner of any unit on that model
    need = collections.defaultdict(list); pref = collections.defaultdict(list)
    for s in todo:
        for n in A['unit_models'][s['unit']]:
            need[n] += expand(s['owners'], fac); pref[n] += [x.strip() for x in F(K[s['unit']], 'ownership').split(',')]
    mt = live['mdb'].decode('latin-1'); h = re.match(r'(22 serialization::archive 3 0 0 0 0 )(\d+)( 0 0)', mt); have = {m['name'].lower() for m in parse(mt)[1]}; new = []
    for n in sorted(need):
        m = copy.deepcopy(A['models'][n]); assert m['name'].lower() not in have, m['name']
        fl = list(dict.fromkeys(need[n] + ['slave', 'merc']))
        for key in ('tex', 'att'):
            rows = m[key]
            if not rows: continue
            ix = {FAC2.get(r[0].lower(), r[0].lower()): r for r in reversed(rows)}; dft = next((ix[FAC2.get(p, p)] for p in pref[n] if FAC2.get(p, p) in ix and p != 'slave'), rows[0])
            m[key] = [[f] + (ix.get(f) or dft)[1:] for f in fl]
        new.append(write_model(m).replace('\n', '\r\n'))
    mdb = (mt[:h.start(2)] + str(int(h[2]) + len(new)) + mt[h.end(2):]).rstrip() + ' \r\n' + ' \r\n'.join(new) + ' \r\n'
    # EDB
    TEMPLE.clear(); et = live['edb'].decode('latin-1')
    for ch, l in (('temple_pagan', 'pyramid'), ('temple_spirit', 'pyramid_sp')):
        TEMPLE[ch] = set(expand([x.strip() for x in re.search(r'(?m)^\s*%s\s+city\s+requires\s+factions\s*\{([^}]*)\}' % l, et)[1].split(',') if x.strip()], fac))
    nst = stats(edu); P = pools(todo, nst, {u: v[1] for u, v in don.items()}, fac); edb = apply_edb(et, P)
    # text
    tx = live['text'].decode('utf-16'); add = ''
    over = json.load(open(os.path.join(HERE, 'text_over.json'), encoding='utf-8')) if os.path.exists(os.path.join(HERE, 'text_over.json')) else {}
    cln = lambda x: re.sub(r'\s{2,}', ' ', re.sub(r'\s*-?\s*(UNIQUE UNIT|REQUIRES [A-Z ]+|-FOR KOJ)\s*', '. ', x).replace('..', '.')).replace('Al-Haqa', 'Al-Halqa').strip().rstrip(' .') + '.'
    for s in todo:
        u = s['unit']; d = dname(u); a = [A['text'][u][0], cln(A['text'][u][1]), cln(A['text'][u][2])]; o = over.get(u, {})
        if '{%s}' % d in tx: raise SystemExit('REFUSED: text key %s exists' % d)
        nm = NAME.get(u) or a[0] or u; add += '{%s}%s\r\n{%s_descr}%s\r\n{%s_descr_short}%s\r\n' % (d, nm, d, o.get('descr') or a[1], d, o.get('short') or a[2])
    out = {'edu': edu.encode('latin-1'), 'edb': edb.encode('latin-1'), 'mdb': mdb.encode('latin-1'), 'text': b'\xff\xfe' + (tx.lstrip('﻿').rstrip('\r\n') + '\r\n' + add).encode('utf-16-le')}
    cards = []
    for s in todo:
        for f in expand(s['owners'], fac) + ['mercs', 'slave']:
            c = A['cards'][s['unit']]
            if 'units' in c: cards.append((os.path.join(ART, c['units']), 'ui/units/%s/#%s.tga' % (f, dname(s['unit']))))
            if 'unit_info' in c: cards.append((os.path.join(ART, c['unit_info']), 'ui/unit_info/%s/%s_info.tga' % (f, dname(s['unit']))))
    art = list(dict.fromkeys(cards)) + [(os.path.join(a, f), os.path.relpath(os.path.join(a, f), os.path.join(ART, 'data')).replace(os.sep, '/')) for a, _, fs in os.walk(os.path.join(ART, 'data')) for f in fs]
    return out, art, {'donors': don, 'models': len(new), 'pools': sum(map(len, P.values())), 'pool_levels': len(P), 'stats': nst, 'units': len(todo)}

def live_now(): return {k: open(os.path.join(D, v), 'rb').read() for k, v in FILES.items()}
if __name__ == '__main__':
    if '--art' in sys.argv or not os.path.exists(os.path.join(HERE, 'art.json')): art_build()
    live = live_now(); out, art, inf = build(live); shutil.rmtree(os.path.join(HERE, 'stage'), ignore_errors=True)
    for k, rel in FILES.items(): p = os.path.join(ST, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(out[k])
    old = stats(live['edu'].decode('latin-1')); med = collections.defaultdict(list)
    for u in old.values():
        if u['cat'] in ('infantry', 'cavalry') and 'general_unit' not in u['attrs']: med[role(u)].append(power(u))
    rows = []
    for s in units():
        u = inf['stats'][s['unit']]
        if u['cat'] == 'ship': continue
        m = S.median(med[role(u)]); rows.append({'unit': s['unit'], 'stat_donor': inf['donors'][s['unit']][0], 'vku_rank': inf['donors'][s['unit']][1], 'owners': ' '.join(s['owners']), 'gate': s['gate'], 'role': role(u), 'power': power(u), 'role_median': m, 'pct': round(100 * power(u) / m), 'men': u['men'], 'armour': u['armour'], 'cost': u['cost'], 'upkeep': u['upkeep']})
    with open(os.path.join(HERE, 'stage', 'PARITY.csv'), 'w', newline='', encoding='utf-8-sig') as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    man = {'base': {k: sha(v)[:8] for k, v in live.items()}, 'stage': {k: sha(v)[:8] for k, v in out.items()}, 'records': [len(old), len(inf['stats'])], 'new_models': inf['models'], 'pools': inf['pools'],
           'art_files': len(art), 'art_mb': round(sum(os.path.getsize(a) for a, _ in art) / 1e6), 'out_of_band': [r['unit'] for r in rows if not 80 <= r['pct'] <= 120]}
    json.dump(man, open(os.path.join(HERE, 'stage', 'MANIFEST.json'), 'w'), indent=1); print(json.dumps(man, indent=1))
