"""Early-recruitment fix for the 1180 start. Builds a new EDB from a given (live) EDB text; adds faction-gated recruit_pool lines only.
Every rcg_/rcs_ line and every existing line is kept unchanged. Each added line carries '; DLVA early-recruit 12-09 <reason>'.

  py -3.13 -B build.py            -> stage/export_descr_buildings.txt, ADDED.csv, NUMBERS.csv, numbers.json (from the live EDB)

Step 1 (no-land factions: ahlatshahs antioch bosnia norse_greenland tripoli zengids_aleppo):
  at each of the faction's starting building levels, every pool line that names the faction (or its culture) for one of its early-core
  template units but fails on region religion or hidden resources gets a copy gated only by `factions { f, }`.
  If the faction still has fewer than 3 land units at the start, its cheapest early-core foot units (owned, no general) are added at its
  starting barracks level, else its core_building level, at 1 0.3 2.
Step 2 (all factions with an early-core share under 70% by turn 6):
  for each missing early-core unit, a pool line elsewhere that names the faction and fails ONLY on the faction's OWN religion threshold
  gets a copy `factions { f, } and region_religion <own> 20`, at the same level if the faction reaches it by turn 6, otherwise at the
  lowest level of that chain the faction has at the start (early-tier units only: original level among the chain's first three).
  Never copied: lines gated by rcg_/rcs_ culture pools, by another religion than the faction's own (flavour), by other hidden resources.
"""
import re, csv, json, sys, collections
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import sim
TAG = '; DLVA early-recruit 12-09'
STEP1 = ['ahlatshahs', 'antioch', 'bosnia', 'jerusalem', 'norse_greenland', 'tripoli', 'zengids_aleppo']
TARGET = 0.70

def religions():
    out, cur = {}, None
    for line in sim.rd(sim.MOD / 'descr_sm_factions.txt').splitlines():
        w = line.split(';')[0].split()
        if len(w) >= 2 and w[0] == 'faction': cur = w[1].strip(',')
        elif len(w) >= 2 and w[0] == 'religion' and cur: out[cur] = w[1]
    return out

def owners(ut, cult):
    out = {}
    for u, d in ut.items():
        o = {x.strip() for x in d.get('ownership', '').split(',') if x.strip()}
        out[u] = o | {f for f, c in cult.items() if c in o}
    return out

def names_of(req):
    fm = re.search(r'factions\s*\{([^}]*)\}', req)
    return {x.strip() for x in fm.group(1).split(',') if x.strip()} if fm else None

def fmt(u, ini, rep, mx, req, reason):
    g = lambda x: ('%g' % x)
    reason = re.sub(r'(hidden_resource|region_religion)\s+\w+', lambda m: m.group(1).split('_')[0], reason)   # keep resource names out of comments
    return '                %s %s' % (TAG, reason) + chr(10) + '                recruit_pool "%s"  %s   %s   %s  0  requires %s' % (u, g(ini), g(rep), g(mx), req)

def insert(text, adds):
    """adds: list of (chain, level, line). Inserted after the last recruit_pool of that level (or after its 'capability {')."""
    lines = text.split('\n'); by = collections.defaultdict(list)
    CR, NL = chr(13), chr(10); crlf = text.count(CR + NL) * 2 > text.count(NL)
    for ch, lv, ln in adds: by[(ch, lv)].append(ln)
    chain, out, pend, inlv, last_pool = None, [], None, None, None
    # first pass: find insertion index per (chain, level)
    idx = {}; i = 0; cur = None; depth = 0; start = None
    while i < len(lines):
        s = lines[i].split(';')[0].strip()
        m = re.match(r'^building\s+(\S+)$', s)
        if m: chain = m.group(1)
        m = re.match(r'^(\S+)\s+(city|castle)\b', s)
        if chain and m and (chain, m.group(1)) in by and cur is None:
            cur = (chain, m.group(1)); depth = 0; start = i; lastp = None; capo = None
        elif cur:
            if s.startswith('recruit_pool'): lastp = i
            if s == 'capability': capo = i + 1
            depth += s.count('{') - s.count('}')
            if depth == 0 and '}' in s:
                idx[cur] = (lastp if lastp is not None else capo); cur = None
        i += 1
    miss = [k for k in by if k not in idx or idx[k] is None]
    if miss: raise SystemExit('no insertion point for %s' % miss)
    for k in sorted(idx, key=lambda k: -idx[k]):
        lines[idx[k] + 1:idx[k] + 1] = [x + (CR if crlf else '') for ln in by[k] for x in ln.split(NL)]
    return '\n'.join(lines)

def run(edb_text):
    w = sim.World(edb_text); ut = sim.edu_types(sim.rd(sim.MOD / 'export_descr_unit.txt'))
    rel = religions(); own = owners(ut, w.cult); adds, rows = [], []
    general = lambda u: 'general_unit' in ut.get(u, {}).get('attributes', '')
    seen = set()
    def add(f, ch, lv, u, ini, rep, mx, req, reason, step):
        k = (ch, lv, u, req)
        if k in seen: return
        seen.add(k); adds.append((ch, lv, fmt(u, ini, rep, mx, req, reason)))
        rows.append({'step': step, 'faction': f, 'chain': ch, 'level': lv, 'unit': u, 'pool': '%g %g %g' % (ini, rep, mx), 'requires': req, 'why': reason})
    before = {f: w.share(f) for f in w.core if f in w.st}
    land0 = {f: w.land_at_start(f, ut) for f in STEP1}
    # ---- step 1
    for f in STEP1:
        core = {u for u in w.core.get(f, ()) if not general(u) and f in own.get(u, ())}
        for st in w.st[f]['sets']:
            reg = w.regs.get(st['region'], (set(), {}))
            for ch, lv in st['b'].items():
                L = w.edb.get(ch, {}).get('lv', {}).get(lv)
                if not L: continue
                for u, ini, rep, mx, req in L['pools']:
                    n = names_of(req)
                    if u in core and n and (f in n or w.cult[f] in n) and not sim.holds(req, f, w.cult, reg):
                        add(f, ch, lv, u, ini, rep, mx, 'factions { %s, }' % f, 'no-land start: copy of a pool its region fails (%s)' % ' '.join(sorted(set(re.findall(r'(?:hidden_resource|region_religion)\s+\w+', req))))[:80], 1)
    w2 = sim.World(insert(edb_text, adds)) if adds else w
    for f in STEP1:
        have = w2.land_at_start(f, ut)
        if len(have) >= 3: continue
        core = sorted((u for u in w.core.get(f, ()) if not general(u) and f in own.get(u, ()) and ut.get(u, {}).get('category') == 'infantry'
                       and ut[u].get('class') in ('light', 'spearmen', 'missile', 'skirmish') and u not in have), key=lambda u: (ut[u].get('class') != 'spearmen', u))
        st = max(w.st[f]['sets'], key=lambda s: sim.SIZES.index(s['level']) if s['level'] in sim.SIZES else 0)
        ch = next((c for c in ('barracks', 'castle_barracks') if c in st['b']), 'core_castle_building' if st['castle'] else 'core_building')
        for u in core[:3 - len(have)]:
            add(f, ch, st['b'][ch], u, 1, 0.3, 2, 'factions { %s, }' % f, 'no-land start: basic foot at its starting %s level' % ch, 1)
    # ---- step 2
    w2 = sim.World(insert(edb_text, adds)) if adds else w
    for f in sorted(w2.core):
        if f not in w2.st: continue
        sh, have, miss, build = w2.share(f)
        if sh is None or sh >= TARGET: continue
        r = rel.get(f); startb = {}
        for st in w2.st[f]['sets']:
            for ch, lv in st['b'].items(): startb.setdefault(ch, set()).add(lv)
        reach = {(c, l) for c, ls in startb.items() for l in ls} | ({(build[1], build[2])} if build else set())
        for u in sorted(miss):
            if general(u) or f not in own.get(u, ()): continue
            done = False
            for ch, C in w2.edb.items():
                for lv, L in C['lv'].items():
                    for uu, ini, rep, mx, req in L['pools']:
                        if uu != u or done: continue
                        n = names_of(req)
                        if not n or (f not in n and w2.cult[f] not in n): continue
                        if re.search(r'hidden_resource', req) or re.search(r'event_counter', req): continue   # rcg_/rcs_ culture pools and other gates stay
                        rr = re.findall(r'region_religion\s+(\w+)\s+(\d+)', req)
                        if not rr or any(x != r for x, _ in rr): continue                                     # only the faction's own religion threshold
                        if (ch, lv) in reach: tl = lv
                        else:
                            if C['levels'].index(lv) > 2 or ch not in startb: continue
                            tl = min(startb[ch], key=C['levels'].index)
                            if C['levels'].index(tl) > C['levels'].index(lv): tl = lv
                            if (ch, tl) not in reach: continue
                        add(f, ch, tl, u, ini, rep, mx, 'factions { %s, } and region_religion %s 20' % (f, r),
                            'share %.0f%%: own-religion pool at %s threshold 20 (was %s)' % (100 * sh, r, rr[0][1]) + ('' if tl == lv else '; moved down from %s' % lv), 2)
                        done = True
    new = insert(edb_text, adds) if adds else edb_text
    w3 = sim.World(new)
    nums = []
    for f in sorted(before):
        a, b = before[f], w3.share(f)
        if a[0] is None: continue
        nums.append({'faction': f, 'core_units': len(w.core[f]), 'before': round(a[0], 2), 'after': round(b[0], 2),
                     'land_at_start_before': len(w.land_at_start(f, ut)), 'land_at_start_after': len(w3.land_at_start(f, ut)),
                     'missing_after': ' | '.join(sorted(b[2])), 'cheap_build': ' '.join(map(str, b[3])) if b[3] else ''})
    return new, rows, nums

if __name__ == '__main__':
    live = sim.rd(sim.MOD / 'export_descr_buildings.txt')
    new, rows, nums = run(live)
    (HERE / 'stage').mkdir(exist_ok=True)
    (HERE / 'stage' / 'export_descr_buildings.txt').write_bytes(new.encode('latin-1'))
    for name, data in (('ADDED.csv', rows), ('NUMBERS.csv', nums)):
        with open(HERE / name, 'w', newline='', encoding='utf-8-sig') as fh:
            wr = csv.DictWriter(fh, list(data[0])); wr.writeheader(); wr.writerows(data)
    b = [n['before'] for n in nums]; a = [n['after'] for n in nums]
    summ = {'factions': len(nums), 'added_lines': len(rows), 'step1_lines': sum(r['step'] == 1 for r in rows), 'step2_lines': sum(r['step'] == 2 for r in rows),
            'mean_before': round(sum(b) / len(b), 3), 'mean_after': round(sum(a) / len(a), 3),
            'under70_before': sum(x < TARGET for x in b), 'under70_after': sum(x < TARGET for x in a),
            'step1': {n['faction']: (n['land_at_start_before'], n['land_at_start_after'], n['before'], n['after']) for n in nums if n['faction'] in STEP1}}
    json.dump(summ, open(HERE / 'numbers.json', 'w'), indent=1); print(json.dumps(summ, indent=1))
