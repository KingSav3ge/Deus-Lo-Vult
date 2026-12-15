"""EDB `or` guard fix: repeat the left-hand checks (factions, governor, gunpowder, required buildings) after every `or`.
Same method as Cultures' tools/edb_region_tag_fix.py. Works from whatever EDB it is given; lines already guarded are left alone.
  py -3.13 -B patch_or.py                        report on the LIVE EDB, writes nothing
  py -3.13 -B patch_or.py --src EDB [--out NEW]  same on another EDB; --out writes the patched copy (never inside the game folder)
  py -3.13 -B patch_or.py --apply                patch the live EDB. Needs Ian's typed approval. Refuses unless Cultures' 14 metropolis
                                                 lines are already live and the game is closed. Backs up first.
  py -3.13 -B patch_or.py --rollback             restore that backup"""
import re, os, sys, json, csv, itertools, hashlib, shutil, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
LIVE = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data', 'export_descr_buildings.txt')
REC = os.path.join(HERE, 'RECEIPT.json')
CULTURES = {'blacksmith', 'armourer', 'heavy_armourer', 'plate_armourer', 'gothic_armourer', 'c_blacksmith', 'c_armourer', 'c_heavy_armourer',
            'c_plate_armourer', 'c_gothic_armourer', 'farms+3', 'camp', 'merc_quarter', 'merc_barracks'}
TRAILING = {'mint_coin'}   # `gold or silver and mines+1`: the last check belongs to both metals
sha = lambda b: hashlib.sha256(b).hexdigest()
norm = lambda s: re.sub(r'\s+', ' ', s).strip()

def ev(segs, env, mode):
    """segs: or-separated lists of and-ed conditions. ltr / rtl = strict order with no precedence; andfirst = `and` binds tighter"""
    if mode == 'andfirst': return any(all(env[x] for x in s) for s in segs)
    flat = [(x, 'and' if j else 'or') for s in segs for j, x in enumerate(s)]
    v = [env[x] for x, _ in flat]; op = [o for _, o in flat][1:]
    if mode == 'ltr':
        r = v[0]
        for o, x in zip(op, v[1:]): r = (r and x) if o == 'and' else (r or x)
        return r
    r = v[-1]
    for o, x in zip(reversed(op), reversed(v[:-1])): r = (x and r) if o == 'and' else (x or r)
    return r

def patch(text):
    T = text.splitlines(keepends=True); rows = []; chain = ''
    for i, l in enumerate(T):
        code = l.split(';')[0]
        m = re.match(r'\s*building\s+(\S+)\s*$', code)
        if m: chain = m[1]
        if not re.search(r'\brequires\b.*\bor\b', re.sub(r'\{[^}]*\}', '{}', code)): continue
        if ';' in l: raise SystemExit('line %d: trailing comment, handle by hand' % (i + 1))
        x = re.match(r'(\s*(\S+)(?: city| castle)?\s+requires )\s*(.*?)(\s*)$', l, re.S)
        if not x: raise SystemExit('line %d: `or` on something other than a building level, handle by hand: %s' % (i + 1, l[:90]))
        segs = [[norm(c) for c in re.split(r'\band\b', s)] for s in re.split(r'\bor\b', x[3])]
        name = x[2]; row = {'line': i + 1, 'chain': chain, 'level': name}
        fac = [c for c in segs[0] if c.startswith('factions')]
        if len(fac) != 1 or segs[0][0] != fac[0]: raise SystemExit('line %d: no leading factions check' % (i + 1))
        if all(fac[0] in s for s in segs): rows.append({**row, 'status': 'already guarded'}); continue
        guard, alts = segs[0][:-1], [segs[0][-1]] + [s[0] for s in segs[1:]]
        extra = [c for s in segs[1:] for c in s[1:]]
        if extra:
            if name not in TRAILING or any(len(s) > 1 for s in segs[1:-1]): raise SystemExit('line %d %s: unexpected `and` after `or`' % (i + 1, name))
            guard = guard + extra
        new = [guard + [alts[0]]] + [[a] + guard for a in alts[1:]]
        names = guard + alts; bad = {}
        for vals in itertools.product([False, True], repeat=len(names)):
            env = dict(zip(names, vals)); want = all(env[c] for c in guard) and any(env[a] for a in alts)
            for mode in ('ltr', 'andfirst', 'rtl'):
                got = ev(new, env, mode)
                if got != want and not (mode == 'rtl' and want): raise SystemExit('line %d %s: rewrite wrong under %s' % (i + 1, name, mode))
                if ev(segs, env, mode) and not want: bad[mode] = 1
        T[i] = x[1] + ' or '.join(' and '.join(s) for s in new) + x[4]
        rows.append({**row, 'status': 'patched', 'guard': guard, 'alts': alts, 'segs': segs, 'old_too_loose_under': sorted(bad), 'old': norm(l), 'new': norm(T[i])})
    return ''.join(T), rows

def game_closed():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('REFUSED: the game is running')
    tail = open(os.path.join(G, 'system.log.txt'), 'rb').read()[-4000:].decode('latin-1').strip().splitlines()[-1]
    if 'sprites_close()' not in tail: sys.exit('REFUSED: system.log does not end with a clean shutdown')

def main():
    arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    if '--rollback' in sys.argv:
        game_closed(); r = json.load(open(REC))
        if sha(open(LIVE, 'rb').read()) != r['after']: sys.exit('REFUSED: the live EDB changed since this install; undo the later install first')
        shutil.copyfile(r['backup'], LIVE); ok = sha(open(LIVE, 'rb').read()) == r['before']
        print('rolled back to %s: %s' % (r['before'][:8], 'hash ok' if ok else 'MISMATCH')); sys.exit(0 if ok else 1)
    if '--apply' in sys.argv and ('--src' in sys.argv or '--out' in sys.argv): sys.exit('--apply works on the live EDB only')
    src = arg('--src') or LIVE; raw = open(src, 'rb').read(); new, rows = patch(raw.decode('latin-1')); out = new.encode('latin-1')
    done = [r for r in rows if r['status'] == 'patched']
    again = [r for r in patch(new)[1] if r['status'] == 'patched']
    if again: sys.exit('REFUSED: a second pass still finds lines')
    print('%s %s -> %s: %d `or` lines, %d to patch, %d already guarded' % (os.path.basename(src), sha(raw)[:8], sha(out)[:8], len(rows), len(done), len(rows) - len(done)))
    for r in done: print('  line %d %s/%s: alternatives %s' % (r['line'], r['chain'], r['level'], '; '.join(r['alts'][1:])))
    if arg('--out'):
        o = os.path.abspath(arg('--out'))
        if o.lower().startswith(G.lower()): sys.exit('REFUSED: --out may not point into the game folder')
        open(o, 'wb').write(out); print('wrote', o)
    if '--apply' in sys.argv:
        left = sorted(r['level'] for r in done if r['level'] in CULTURES)
        if left: sys.exit("REFUSED: Cultures' EDB is not live yet (unguarded: %s)" % ', '.join(left))
        if not done: sys.exit('nothing to patch')
        game_closed(); bk = os.path.join(HERE, 'backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'), 'export_descr_buildings.txt')
        os.makedirs(os.path.dirname(bk)); shutil.copyfile(LIVE, bk)
        json.dump({'backup': bk, 'before': sha(raw), 'after': sha(out)}, open(REC, 'w'), indent=1)
        open(LIVE, 'wb').write(out); ok = sha(open(LIVE, 'rb').read()) == sha(out)
        print('installed: %s; backup %s' % ('hash ok' if ok else 'MISMATCH', bk))
    return rows

if __name__ == '__main__': main()
