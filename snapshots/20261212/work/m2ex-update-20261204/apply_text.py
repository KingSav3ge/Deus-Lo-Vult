"""One text folder + M2EX's missing string keys + M2EX's new fire effects, on the live DLVA mod.

  python apply_text.py stage | install | rollback DIR

Text (mods/.../data/text): M2EX loads each string table in layers, base data/text/english, then the
mod's data/text, then the mod's data/text/english (system.log: english x2, root, english), so a key
in text/english wins and a key only in text/ still shows. This makes text/english the one copy:
  - every table in both folders: text/english keeps its values and gains the keys only text/ had;
    the text/ copy is removed
  - tables only in text/ that the game reads (building_battle, cursor_action_tooltips,
    rebel_faction_descr, historic_events) move to text/english
  - M2EX's string keys DLVA lacks (structure audit for-owners/m2ex-text-keys) are appended to
    text/english battle, event_strings, event_titles, export_buildings, shared, strat, tooltips
  Untouched: unused leftovers in text/ (Kopie von..., *_corrct, export_units_german, other campaigns'
  region-name files, strings_bin_converter.py).
Effects: data/descr_burning_men_effect.txt gains M2EX's 11 grass/tree fire effects (dynamic fires);
  DLV's own edit is kept (effects/fxmerge.py). The other five "stale" files are DLV customizations of
  files M2EX never changed (descr_arrow_trail_effects, descr_engine_torch_effects,
  descr_flaming_projectiles, descr_torch_fire, descr_climates): left as they are.
Refuses while M2EX.exe runs. Builds on the live files every time.
"""
import os, sys, shutil, hashlib, json, time, subprocess, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, 'text'), os.path.join(HERE, 'effects')]
import strtab, fxmerge
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
T = os.path.join(MOD, 'text'); TE = os.path.join(T, 'english')
KEYS = os.path.join(HERE, '..', 'structure-audit-20261205', 'for-owners', 'm2ex-text-keys')
OLD_M2EX = os.path.join(HERE, '..', '..', 'Sources', 'M2EX', 'data')
STAGE = os.path.join(HERE, 'stage-text')
MOVE = ['building_battle.txt', 'cursor_action_tooltips.txt', 'rebel_faction_descr.txt', 'historic_events.txt']
FX = 'descr_burning_men_effect.txt'
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
def running(): return 'M2EX.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout

def build():
    if os.path.isdir(STAGE): shutil.rmtree(STAGE)
    os.makedirs(os.path.join(STAGE, 'text', 'english')); log = []
    write, remove = {}, []          # mod-relative path -> staged file ; mod-relative paths to delete
    both = sorted(f for f in os.listdir(T) if os.path.isfile(os.path.join(T, f)) and os.path.isfile(os.path.join(TE, f)))
    tabs = {}
    for f in both:
        e = strtab.load(os.path.join(TE, f)); r = strtab.load(os.path.join(T, f)); n = 0
        for k in r['order']:
            if k.split('\x00')[0] not in e['ent'] and '\x00' not in k:
                e['ent'][k] = r['ent'][k]; e['order'].append(k); n += 1
        tabs[f] = e; remove.append(os.path.join('text', f))
        log.append('%s: removed text/ copy%s' % (f, ', %d keys only it had moved to english/' % n if n else ' (nothing only it had)'))
    for kf in sorted(glob.glob(os.path.join(KEYS, '*.missing-keys.txt'))):
        f = os.path.basename(kf).replace('.missing-keys.txt', '')
        e = tabs.get(f) or strtab.load(os.path.join(TE, f)); add = strtab.load(kf); n = 0
        for k in add['order']:
            if k not in e['ent']:
                ent = [l.rstrip(chr(13) + chr(10)) for l in add['ent'][k]]
                while ent and ent[-1] == '': ent.pop()
                e['ent'][k] = [l + e['nl'] for l in ent]; e['order'].append(k); n += 1
        tabs[f] = e; log.append('%s: %d M2EX keys appended' % (f, n))
    for f, e in tabs.items():
        rel = os.path.join('text', 'english', f); strtab.save(e, os.path.join(STAGE, rel)); write[rel] = os.path.join(STAGE, rel)
    for f in MOVE:
        if os.path.isfile(os.path.join(T, f)) and not os.path.isfile(os.path.join(TE, f)):
            rel = os.path.join('text', 'english', f); shutil.copyfile(os.path.join(T, f), os.path.join(STAGE, rel))
            write[rel] = os.path.join(STAGE, rel); remove.append(os.path.join('text', f)); log.append(f + ': moved to english/')
    fxlog = fxmerge.main(os.path.join(MOD, FX), os.path.join(OLD_M2EX, FX), os.path.join(GAME, 'data', FX),
                         os.path.join(STAGE, FX), os.path.join(STAGE, FX + '.report.txt'))
    write[FX] = os.path.join(STAGE, FX); log.append('%s: %d effects added from M2EX' % (FX, sum(1 for l in fxlog if l.startswith('added'))))
    plan = {'write': {rel: h(p) for rel, p in write.items()}, 'remove': remove,
            'live_before': {rel: h(os.path.join(MOD, rel)) for rel in set(write) | set(remove) if os.path.isfile(os.path.join(MOD, rel))},
            'log': log}
    json.dump(plan, open(os.path.join(STAGE, 'plan.json'), 'w'), indent=1)
    return plan

def install():
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = build(); b = os.path.join(HERE, 'backup-text-' + time.strftime('%Y%m%d-%H%M%S'))
    for rel in plan['live_before']:
        d = os.path.join(b, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(MOD, rel), d)
    json.dump(plan, open(os.path.join(b, 'plan.json'), 'w'), indent=1)
    for rel in plan['write']: shutil.copyfile(os.path.join(STAGE, rel), os.path.join(MOD, rel))
    for rel in plan['remove']: os.remove(os.path.join(MOD, rel))
    bad = [r for r, v in plan['write'].items() if h(os.path.join(MOD, r)) != v] + [r for r in plan['remove'] if os.path.exists(os.path.join(MOD, r))]
    print('backup:', b); print('wrote %d, removed %d; verify %s' % (len(plan['write']), len(plan['remove']), 'FAILED %s' % bad if bad else 'OK'))
    print('rollback: python "%s" rollback "%s"' % (os.path.abspath(__file__), b))

def rollback(b):
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = json.load(open(os.path.join(b, 'plan.json')))
    for rel in plan['write']:
        if rel not in plan['live_before'] and os.path.exists(os.path.join(MOD, rel)): os.remove(os.path.join(MOD, rel))
    for rel in plan['live_before']: shutil.copy2(os.path.join(b, rel), os.path.join(MOD, rel))
    bad = [r for r, v in plan['live_before'].items() if h(os.path.join(MOD, r)) != v]
    print('restored %d; verify %s' % (len(plan['live_before']), 'FAILED %s' % bad if bad else 'OK'))

if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'stage'
    if c == 'stage': p = build(); print('\n'.join(p['log'])); print(len(p['write']), 'write,', len(p['remove']), 'remove')
    elif c == 'install': install()
    elif c == 'rollback': rollback(sys.argv[2])
