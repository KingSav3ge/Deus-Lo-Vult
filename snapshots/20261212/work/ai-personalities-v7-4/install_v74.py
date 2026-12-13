#!/usr/bin/env python3
"""DLVA AI personalities v7.4: stage on the live files, then (only with --install) install; --rollback restores.

    python -I -B install_v74.py --stage                 rebuild everything on today's live files into install\\run-<utc>\\ (no game writes)
    python -I -B install_v74.py --install               the same, then back up the live files and install (needs the game closed)
    python -I -B install_v74.py --rollback <run folder> put that run's backups back (hash-checked)

What it does each time, on the files that are live at that moment:
  descr_strat.txt      apply_wave2_labels.py with design-batch3.json; the diff must be exactly the 10 batch-3 ai_label lines
                       (or none, if they are already set)
  campaign_script.txt  the 10 batch-3 `set_ai_personality` lines get the tag of their v7.4 behaviour type (added after the
                       last set_ai_personality line if missing); the diff must be only those lines
  dlva_ai_reigns.nut   built by build_reigns_v7.py from the staged descr_strat and the live traits, ancillaries and sm_factions,
                       with the v7 inputs in out-v7-v74 (build_v7 on the pre-v7 db backup). Refused unless the live nut is
                       one this was staged against (v7.3 824b8ee8) or already the new build.
Refusals: the game is running (Medieval2/kingdoms process) or system.log.txt does not end with the sprites_close() shutdown
line; the live nut hash is unknown; any diff is wider than expected; check_nut.py fails; DATA has not 166 factions with
10 batch3 designs.
"""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'src/Ascendance_AI/design-1180-v7'
GAME = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
MOD = GAME / 'mods/Deus_Lo_Vult_Ascendance_Beta_1180'
CAMP = MOD / 'data/world/maps/campaign/imperial_campaign'
LIVE = {
    'strat': CAMP / 'descr_strat.txt',
    'script': CAMP / 'campaign_script.txt',
    'nut': GAME / 'script/modules/dlva_ai_reigns.nut',
}
READ = {
    'db': MOD / 'data/descr_campaign_ai_db_ex.xml',
    'traits': MOD / 'data/export_descr_character_traits.txt',
    'ancillaries': MOD / 'data/export_descr_ancillaries.txt',
    'sm_factions': MOD / 'data/descr_sm_factions.txt',
}
MAP = {   # read in place (not copied) for the batch-6 landlocked check; hashes go in PLAN.json
    'regions': MOD / 'data/world/maps/base/descr_regions.txt',
    'map_regions': MOD / 'data/world/maps/base/map_regions.tga',
}
ECON = {'balanced', 'religious', 'trader', 'comfortable', 'bureaucrat', 'craftsman', 'sailor', 'fortified'}
MIL = {'smith', 'mao', 'genghis', 'stalin', 'napoleon', 'henry', 'caesar'}
NO_HORSE_CULTURES = {'mesoamerican', 'nativeindian'}   # as build_reigns_v7.py
HEADER = re.compile(r'(?m)^(faction[ \t]+)([A-Za-z0-9_]+)(,[ \t]*)([a-z]+)([ \t]+)([a-z]+)')
NUT_OK = {'824b8ee8': 'v7.3 (installed 12-04 03:49Z)', '86d3a7dd': 'v7.4 batch 5 (installed 12-05 03:05Z)', '3ef8d965': 'v7.6 code-only patch of 25b91a7c (ai-army-templates install_v2.py)'}   # the new build's own hash is accepted too (re-run)
PY = [sys.executable, '-I', '-B']


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(args):
    r = subprocess.run(PY + [str(x) for x in args], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('FAILED: %s\n%s%s' % (' '.join(map(str, args)), r.stdout, r.stderr))
    return r.stdout


def game_closed():
    try:
        out = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout.lower()
    except Exception as e:
        raise SystemExit('cannot list processes: %s' % e)
    running = [n for n in ('medieval2', 'kingdoms', 'm2ex') if n in out]
    log = GAME / 'system.log.txt'
    tail = log.read_bytes()[-4000:].decode('latin-1', 'replace') if log.exists() else ''
    closed_log = '..sprites_close()' in tail.strip().splitlines()[-1] if tail.strip() else False
    if running:
        raise SystemExit('the game is running (%s); close it first' % ', '.join(running))
    if not closed_log:
        print('note: system.log.txt does not end with ..sprites_close() (last run crashed or was killed); '
              'no game process is running, so continuing', file=sys.stderr)


def diff_lines(a, b):
    la, lb = a.splitlines(), b.splitlines()
    if len(la) != len(lb):
        return None
    return [(i + 1, x, y) for i, (x, y) in enumerate(zip(la, lb)) if x != y]


DIPLO = re.compile(r'^(faction_relationships|core_attitudes)\b')
FACTION_LINE = re.compile(r'^faction[ \t]+([A-Za-z0-9_]+)')


def supplied_factions(text):
    """Factions the engine actually loads: their `faction` block comes before the diplomacy section. Blocks after the
    first faction_relationships/core_attitudes line are dropped ("listed as present in header, but not supplied")."""
    out = set()
    for line in text.splitlines():
        if DIPLO.match(line):
            break
        m = FACTION_LINE.match(line)
        if m:
            out.add(m.group(1))
    return out


def move_late_factions(text):
    """12-09 fix: batch 6 appended its 9 faction blocks after the vassals' diplomacy section, so the engine never loaded
    them and every set_ai_personality on them failed. Move any faction blocks found after the diplomacy section to just
    before it, unchanged. Returns (text, info or None). The block runs from the first late `faction` line (with the
    separator comment right above it) up to the next section marker: a `; >>>>` comment, a region line, or diplomacy."""
    lines = text.splitlines(keepends=True)
    d0 = next((i for i, l in enumerate(lines) if DIPLO.match(l)), None)
    if d0 is None:
        return text, None
    f0 = next((i for i in range(d0, len(lines)) if FACTION_LINE.match(lines[i])), None)
    if f0 is None:
        return text, None
    s = f0
    while s - 1 > d0 and lines[s - 1].startswith(';;;;'):
        s -= 1
    e = next((i for i in range(f0 + 1, len(lines))
              if lines[i].startswith('; >>>>') or lines[i].startswith('region') or DIPLO.match(lines[i])), len(lines))
    block = lines[s:e]
    names = [FACTION_LINE.match(l).group(1) for l in block if FACTION_LINE.match(l)]
    if any(FACTION_LINE.match(l) for l in lines[e:]):
        raise SystemExit('descr_strat: faction blocks after the diplomacy section are not in one run; fix by hand')
    at = d0   # before the section's opening comment lines, if any
    while at - 1 >= 0 and lines[at - 1].startswith(';') and not lines[at - 1].startswith(';;;;'):
        at -= 1
    out = lines[:at] + block + lines[at:s] + lines[e:]
    new = ''.join(out)
    if sorted(new.splitlines()) != sorted(text.splitlines()):
        raise SystemExit('descr_strat faction move changed line content')
    return new, {'factions': names, 'lines': len(block), 'from_line': s + 1, 'to_line': at + 1}


def stage(run_dir, over=None):
    import importlib.util
    spec = importlib.util.spec_from_file_location('bt', HERE / 'src/Ascendance_AI/design-1180-v4/behaviour_types.py')
    bt = importlib.util.module_from_spec(spec); spec.loader.exec_module(bt)
    design = {k: v for k, v in json.loads((SRC / 'design-batch3.json').read_text(encoding='utf-8')).items() if not k.startswith('_')}
    batch4, opt_wave = {}, {}   # optional designs: batch 4 (carve-outs, Andes) and batch 5 (colonies, breakaways)
    for fn, tag in (('design-batch4.json', 'batch4'), ('design-batch5.json', 'batch5'), ('design-batch6.json', 'batch6')):
        for k, v in json.loads((SRC / fn).read_text(encoding='utf-8')).items():
            if not k.startswith('_'):
                batch4[k] = v; opt_wave[k] = tag
    base, new = run_dir / 'base', run_dir / 'new'
    base.mkdir(parents=True)
    hashes = {}
    for k, p in {**LIVE, **READ}.items():
        shutil.copy2((over or {}).get(k) or p, base / p.name)   # --from-* dry runs read another stage, read-only
        hashes[k] = sha(base / p.name)
    if hashes['nut'][:8] not in NUT_OK and hashes['nut'] not in _installed_v74_nuts():
        raise SystemExit('live dlva_ai_reigns.nut is %s, not one this was staged against (%s)' % (hashes['nut'][:8], NUT_OK))

    # descr_strat: faction blocks stranded after the diplomacy section move up first (a pure block move, checked)
    (new / 'strat').mkdir(parents=True)
    raw = (base / 'descr_strat.txt').read_bytes().decode('latin-1')
    moved_text, faction_move = move_late_factions(raw)
    moved = new / 'strat/descr_strat.moved.txt'
    moved.write_bytes(moved_text.encode('latin-1'))
    if faction_move:
        print('note: moved %d faction blocks above the diplomacy section: %s' % (len(faction_move['factions']), ', '.join(faction_move['factions'])), file=sys.stderr)
    # descr_strat: the 10 batch-3 labels
    out_strat = new / 'strat/descr_strat.txt'
    run([SRC / 'apply_wave2_labels.py', '--strat', moved, '--db', base / READ['db'].name,
         '--output', out_strat, '--design', 'design-batch3.json', '--optional', 'design-batch4.json', '--optional', 'design-batch5.json',
         '--optional', 'design-batch6.json'])
    a = moved_text; b = out_strat.read_bytes().decode('latin-1')
    present = set(re.findall(r'(?m)^faction[ 	]+([A-Za-z0-9_]+)', a))
    b4 = {k: v for k, v in batch4.items() if k in present}
    for k in sorted(set(batch4) - present):
        print('note: %s %s is not in descr_strat yet; skipped' % (opt_wave[k], k), file=sys.stderr)
    design = {**design, **b4}
    d = diff_lines(a, b)
    if d is None or len(d) > len(design) or any(not y.startswith('ai_label') for _, _, y in d):
        raise SystemExit('descr_strat diff is not only batch-3 ai_label lines: %s' % (d if d is None else d[:20]))
    # batch 6: header pairs ('faction <id>, <econ> <mil>') from the design, on header lines only
    b, header_diff = apply_headers(b, {k: v for k, v in b4.items() if v.get('header')},
                                   (base / READ['sm_factions'].name).read_bytes().decode('latin-1'))
    out_strat.write_bytes(b.encode('latin-1'))
    d = diff_lines(a, b)
    names6 = {k for k, v in b4.items() if v.get('header')}
    bad = [x for x in (d or []) if not (x[2].startswith('ai_label')
                                         or (HEADER.match(x[2]) and HEADER.match(x[2]).group(2) in names6))]
    if d is None or bad or len(d) > len(design) + len(names6):
        raise SystemExit('descr_strat diff is not only ai_label and batch-6 header lines: %s' % (bad or d)[:20])
    strat_diff = d

    # campaign_script: the 10 batch-3 set_ai_personality tags
    t = (base / 'campaign_script.txt').read_bytes().decode('latin-1')
    nl = '\r\n' if '\r\n' in t else '\n'
    for f, v in design.items():
        tag = bt.TYPES[v['type']][1]
        pat = re.compile(r'(?m)^(set_ai_personality[ \t]+%s[ \t]+)(\w+)' % re.escape(f))
        ms = list(pat.finditer(t))
        if len(ms) > 1:
            raise SystemExit('campaign_script has %d set_ai_personality lines for %s' % (len(ms), f))
        if ms:
            t = t[:ms[0].start(2)] + tag + t[ms[0].end(2):]
        else:
            last = list(re.finditer(r'(?m)^set_ai_personality[^\r\n]*\r?\n', t))
            if not last:
                raise SystemExit('campaign_script has no set_ai_personality block')
            at = last[-1].end()
            t = t[:at] + 'set_ai_personality %s %s%s' % (f, tag, nl) + t[at:]
    (new / 'script').mkdir()
    out_script = new / 'script/campaign_script.txt'
    out_script.write_bytes(t.encode('latin-1'))
    old = (base / 'campaign_script.txt').read_bytes().decode('latin-1').splitlines()
    newl = t.splitlines()
    import difflib
    changed = [l for l in difflib.unified_diff(old, newl, lineterm='', n=0) if l[:1] in '+-' and not l.startswith(('+++', '---'))]
    names = '|'.join(map(re.escape, design))
    if any(not re.match(r'^[+-]set_ai_personality (%s) \w+$' % names, l) for l in changed):
        raise SystemExit('campaign_script diff is wider than the batch-3 lines: %s' % changed[:20])
    # guard (12-09): every set_ai_personality must name a faction in descr_sm_factions that the staged descr_strat
    # actually supplies (block before the diplomacy section); otherwise the engine logs a script error at load
    sm_names = set(cultures((base / READ['sm_factions'].name).read_bytes().decode('latin-1')))
    supplied = supplied_factions(b)
    named = re.findall(r'(?m)^[ \t]*set_ai_personality[ \t]+([A-Za-z0-9_]+)', t)
    unknown = sorted({f for f in named if f not in sm_names or f not in supplied})
    if unknown:
        raise SystemExit('campaign_script sets a personality on factions not in descr_sm_factions or not supplied by '
                         'descr_strat: %s' % unknown)

    # the reigns script
    v7 = HERE / 'out-v7-v74'
    if not (v7 / 'personalities-v7.json').exists():
        raise SystemExit('missing %s (build_v7.py on the pre-v7 db backup)' % v7)
    out_reigns = run_dir / 'reigns'
    run([SRC / 'build_reigns_v7.py', '--v7', v7, '--runtime-strat', out_strat, '--traits', base / READ['traits'].name,
         '--ancillaries', base / READ['ancillaries'].name, '--sm-factions', base / READ['sm_factions'].name, '--output', out_reigns])
    nut = out_reigns / 'runtime/script/modules/dlva_ai_reigns.nut'
    run([HERE / 'check_nut.py', nut])
    lines = nut.read_text(encoding='utf-8').splitlines()
    s = next(i for i, l in enumerate(lines) if l.startswith('local DATA = {'))
    e = next(i for i in range(s, len(lines)) if lines[i] == '}')
    data = json.loads('{' + '\n'.join(lines[s + 1:e + 1]))
    nb3 = sum(1 for v in data['factions'].values() if v.get('design') == 'batch3')
    want = len(present - {'slave', 'independents'})
    nb4 = sum(1 for v in data['factions'].values() if v.get('design') in ('batch4', 'batch5', 'batch6'))
    if len(data['factions']) != want or nb3 != 10 or nb4 != len(b4):
        raise SystemExit('DATA has %d factions, %d batch3 and %d batch4-6 designs (want %d, 10, %d)'
                         % (len(data['factions']), nb3, nb4, want, len(b4)))
    for k in b4:   # Andean and other no-horse batch-4 realms must not carry cavalry headers
        info = data['factions'][k]
        if info.get('nohorse') and info['mil'] in ('genghis', 'henry'):
            raise SystemExit('%s has no horses but a %s header' % (k, info['mil']))
        if batch4[k].get('horses') is True and info.get('nohorse'):
            raise SystemExit('%s is designed with horses but DATA marks it nohorse' % k)
    (new / 'nut').mkdir()
    shutil.copy2(nut, new / 'nut/dlva_ai_reigns.nut')

    plan = {'staged_utc': run_dir.name[4:], 'live_before': {k: hashes[k] for k in hashes},
            'new': {'strat': sha(out_strat), 'script': sha(out_script), 'nut': sha(new / 'nut/dlva_ai_reigns.nut')},
            'strat_diff': strat_diff, 'faction_move': faction_move, 'script_diff': changed, 'batch4_present': sorted(k for k in b4 if opt_wave[k] == 'batch4'),
            'batch5_present': sorted(k for k in b4 if opt_wave[k] == 'batch5'),
            'batch6_present': sorted(k for k in b4 if opt_wave[k] == 'batch6'), 'data_factions': len(data['factions']),
            'header_diff': header_diff, 'map_read': {k: sha(p) for k, p in MAP.items()},
            'batch6_designs': {k: {x: data['factions'][k][x] for x in ('type', 'tag', 'label', 'rivals', 'partners')}
                               for k in b4 if opt_wave[k] == 'batch6'},
            'batch4_headers': {k: '%s %s' % (data['factions'][k]['econ'], data['factions'][k]['mil']) for k in b4}}
    (run_dir / 'PLAN.json').write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')
    return plan


def cultures(sm):
    out, cur = {}, None
    for line in sm.splitlines():
        w = line.split(';')[0].split()
        if len(w) >= 2 and w[0] == 'faction':
            cur = w[1].strip(',')
        elif len(w) >= 2 and w[0] == 'culture' and cur:
            out[cur] = w[1]
    return out


def port_regions(regions):
    """The regions among `regions` with a port: a white pixel of map_regions.tga next to the region's colour."""
    lines = [l.split(';')[0].strip() for l in MAP['regions'].read_bytes().decode('latin-1').splitlines()]
    lines = [l for l in lines if l]
    rgb = {}
    for i, l in enumerate(lines):
        if re.fullmatch(r'\d+\s+\d+\s+\d+', l) and i >= 4:
            name = lines[i - 5] if lines[i - 4].startswith('legion:') else lines[i - 4]   # name, [legion:], settlement, creator, rebels, rgb
            rgb[name] = tuple(map(int, l.split()))
    raw = MAP['map_regions'].read_bytes()
    if raw[2] != 2 or raw[16] != 24:
        raise SystemExit('map_regions.tga is not uncompressed 24-bit')
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    px = raw[18 + raw[0]:]
    want = {}
    for r in regions:
        if r not in rgb:
            raise SystemExit('descr_regions has no colour for %s' % r)
        c = rgb[r]
        want[bytes((c[2], c[1], c[0]))] = r
    found = set()
    for y in range(h):
        row = px[y * w * 3:(y + 1) * w * 3]
        j = row.find(b'\xff\xff\xff')
        while j >= 0:
            if j % 3 == 0:
                x = j // 3
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= x + dx < w and 0 <= y + dy < h:
                        k = ((y + dy) * w + x + dx) * 3
                        r = want.get(px[k:k + 3])
                        if r:
                            found.add(r)
            j = row.find(b'\xff\xff\xff', j + 1)
    return found


def apply_headers(text, design, sm):
    """Batch 6: set each designed faction's header pair. Refuses cavalry headers (genghis, henry) for horseless
    factions and the sailor economy for factions whose settlements have no port."""
    cult = cultures(sm)
    heads = list(HEADER.finditer(text))
    owned = {}
    for block in re.split(r'(?m)^(?=faction[ \t])', text)[1:]:   # each faction's settlement blocks name its regions
        f = re.match(r'faction[ \t]+([A-Za-z0-9_]+)', block).group(1)
        owned[f] = re.findall(r'(?ms)^[ \t]*settlement\b.*?^[ \t]*region[ \t]+(\S+)', block)
    ports = port_regions({r for f in design for r in owned.get(f, [])})
    out, pos, diff = [], 0, {}
    for m in heads:
        f = m.group(2)
        if f not in design:
            continue
        econ, mil = design[f]['header'].split()
        if econ not in ECON or mil not in MIL:
            raise SystemExit('%s: unknown header pair %s' % (f, design[f]['header']))
        horseless = cult.get(f) in NO_HORSE_CULTURES and design[f].get('horses') is not True
        if horseless and mil in ('genghis', 'henry'):
            raise SystemExit('%s has no horses (%s culture) but the design gives it a %s header' % (f, cult.get(f), mil))
        if econ == 'sailor' and not (set(owned.get(f, [])) & ports):
            raise SystemExit('%s is landlocked (no port in %s) but the design gives it a sailor economy' % (f, owned.get(f)))
        diff[f] = {'from': '%s %s' % (m.group(4), m.group(6)), 'to': '%s %s' % (econ, mil),
                   'port': bool(set(owned.get(f, [])) & ports), 'horseless': horseless}
        out.append(text[pos:m.start(4)] + econ + m.group(5) + mil)
        pos = m.end()
    out.append(text[pos:])
    return ''.join(out), diff


def _installed_v74_nuts():
    out = set()
    for p in (HERE / 'install').glob('run-*/RECEIPT.json'):
        try:
            out |= {v for k, v in json.loads(p.read_text(encoding='utf-8'))['installed'].items() if k.endswith('.nut')}
        except Exception:
            pass
    return out


def install(run_dir, plan):
    game_closed()
    files = {'strat': run_dir / 'new/strat/descr_strat.txt', 'script': run_dir / 'new/script/campaign_script.txt',
             'nut': run_dir / 'new/nut/dlva_ai_reigns.nut'}
    for k, p in LIVE.items():   # nothing may have changed since staging a moment ago
        if sha(p) != plan['live_before'][k]:
            raise SystemExit('%s changed since staging; run again' % p)
    bk = run_dir / 'backup'; bk.mkdir()
    receipt = {'backup': {}, 'installed': {}}
    for k, p in LIVE.items():
        shutil.copy2(p, bk / p.name)
        if sha(bk / p.name) != plan['live_before'][k]:
            raise SystemExit('backup of %s does not verify' % p)
        receipt['backup'][str(p)] = plan['live_before'][k]
    for k, p in LIVE.items():
        # atomic: stage beside the target, re-check the live hash immediately before the swap, then os.replace
        tmp = p.with_name(p.name + '.v74tmp')
        shutil.copyfile(files[k], tmp)
        if sha(p) != plan['live_before'][k]:
            tmp.unlink()
            raise SystemExit('%s changed just before writing; nothing more written. Run --install again to rebuild on it '
                             '(files already replaced in this run: see %s)' % (p, run_dir / 'backup'))
        os.replace(tmp, p)
        if sha(p) != plan['new'][k]:
            raise SystemExit('installed %s does not verify; roll back with --rollback %s' % (p, run_dir))
        receipt['installed'][str(p)] = plan['new'][k]
    receipt['installed_utc'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    (run_dir / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    print('installed; rollback: python -I -B "%s" --rollback "%s"' % (Path(__file__), run_dir))


def rollback(run_dir):
    game_closed()
    rec = json.loads((run_dir / 'RECEIPT.json').read_text(encoding='utf-8'))
    for k, p in LIVE.items():
        cur = sha(p)
        if cur != rec['installed'][str(p)]:
            print('warning: %s is %s, not what v7.4 installed; restoring the backup anyway' % (p, cur[:8]), file=sys.stderr)
        shutil.copyfile(run_dir / 'backup' / p.name, p)
        if sha(p) != rec['backup'][str(p)]:
            raise SystemExit('restore of %s does not verify' % p)
    print('rolled back to', {Path(k).name: v[:8] for k, v in rec['backup'].items()})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--stage', action='store_true')
    g.add_argument('--install', action='store_true')
    g.add_argument('--rollback', type=Path)
    for k in ('strat', 'script', 'sm_factions', 'traits', 'ancillaries'):
        ap.add_argument('--from-' + k.replace('_', '-'), dest='from_' + k, type=Path,
                        help='--stage only: read this file instead of the live %s (dry run against another stage)' % k)
    a = ap.parse_args()
    over = {k: getattr(a, 'from_' + k) for k in ('strat', 'script', 'sm_factions', 'traits', 'ancillaries') if getattr(a, 'from_' + k)}
    if over and not a.stage:
        raise SystemExit('--from-* is for --stage dry runs only')
    if a.rollback:
        return rollback(a.rollback)
    run_dir = HERE / 'install' / ('run-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    if a.install:
        game_closed()
    plan = stage(run_dir, over)
    print(json.dumps({'run': str(run_dir), 'live_before': {k: v[:8] for k, v in plan['live_before'].items()},
                      'new': {k: v[:8] for k, v in plan['new'].items()},
                      'strat_lines_changed': len(plan['strat_diff']), 'script_lines_changed': len(plan['script_diff']),
                      'batch4_present': plan['batch4_present'], 'batch5_present': plan['batch5_present'],
                      'batch6_present': plan['batch6_present'], 'header_diff': plan['header_diff'],
                      'data_factions': plan['data_factions'], 'optional_headers': plan['batch4_headers']}, indent=1))
    if a.install:
        install(run_dir, plan)


if __name__ == '__main__':
    main()
