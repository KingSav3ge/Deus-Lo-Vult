"""Feature gaps 17 + 18 from the Codex validation (FEATURE-GAPS.md, 12-07). Stage only until Ian approves.

Effects (DLV 2009 copies in the mod shadow M2EX's base files):
  descr_engine_torch_effects.txt, descr_torch_fire.txt  same effect names as base, only DLV's old tuning
                                                         -> removed from the mod; M2EX's base files load.
  descr_arrow_trail_effects.txt, descr_flaming_projectiles.txt  DLV defines effects the base lacks and the
                                                         mod uses (banana, greek_fire: descr_projectile,
                                                         export_descr_unit) -> rebuilt as M2EX base + DLV-only
                                                         effect blocks, so nothing it references disappears.
  descr_climates.txt  KEPT: same climates and colours as base; DLV's version only adds strat-map palms and
                      birches, which is deliberate map dressing, not staleness.
Text junk in data/text (the game reads data/text/english; these names are never loaded) -> removed:
  Kopie von historic_events.txt, export_buildings_corrct.txt, export_units_german.txt,
  export_descr_buildings.txt, and the 3 old *_regions_and_settlement_names.txt lists.
Removed files go to the backup folder; rollback restores every file byte for byte.
  py -3.13 apply_cleanup.py stage | install | rollback DIR
"""
import os, re, sys, shutil, hashlib, json, time, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
BASE = os.path.join(GAME, 'data')
MERGE = ['descr_arrow_trail_effects.txt', 'descr_flaming_projectiles.txt']
REMOVE = ['descr_engine_torch_effects.txt', 'descr_torch_fire.txt'] + [r'text\%s' % n for n in (
    'Kopie von historic_events.txt', 'export_buildings_corrct.txt', 'export_units_german.txt',
    'export_descr_buildings.txt', 'historical_campaign_regions_and_settlement_names.txt',
    'nogarrison_dlv_campaign_regions_and_settlement_names.txt',
    'vanillastyle_dlv_campaign_regions_and_settlement_names.txt')]
STAGE = os.path.join(HERE, 'stage')
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8] if os.path.exists(p) else None
DLV_HASH = {'descr_arrow_trail_effects.txt': '1eeaea17', 'descr_flaming_projectiles.txt': '146c2be9'}


def running():
    return 'M2EX.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout


def blocks(text):
    """effect NAME { ... } blocks (brace matched, comments respected) -> {name: text}."""
    out = {}
    for m in re.finditer(r'(?m)^[ \t]*effect[ \t]+(\S+)', text):
        i = text.index('{', m.end()); depth = 0; j = i
        while True:
            c = text[j]
            if c == ';':
                j = text.index('\n', j) if '\n' in text[j:] else len(text) - 1
            elif c == '{': depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0: break
            j += 1
        out[m.group(1)] = text[m.start():j + 1]
    return out


def merged(name):
    live = open(os.path.join(MOD, name), 'rb').read().decode('latin1')
    base = open(os.path.join(BASE, name), 'rb').read().decode('latin1')
    if h(os.path.join(MOD, name)) != DLV_HASH[name]:
        sys.exit('%s on live is no longer the DLV 2009 copy; rebuild this stage on the live file' % name)
    nl = '\r\n' if '\r\n' in base else '\n'
    lb, bb = blocks(live), blocks(base)
    extra = [n for n in lb if n not in bb]
    add = nl.join(lb[n].replace('\r\n', '\n').replace('\n', nl) for n in extra)
    return base.rstrip() + nl + nl + ';; DLV effects M2EX lacks (kept for descr_projectile / units)' + nl + add + nl, extra


def build():
    plan = {'write': {}, 'remove': {}, 'added_effects': {}}
    for n in MERGE:
        txt, extra = merged(n)
        d = os.path.join(STAGE, n); os.makedirs(os.path.dirname(d), exist_ok=True)
        open(d, 'wb').write(txt.encode('latin1'))
        plan['write'][n] = h(d); plan['added_effects'][n] = extra
    for r in REMOVE:
        if os.path.exists(os.path.join(MOD, r)): plan['remove'][r] = h(os.path.join(MOD, r))
    plan['live_before'] = {r: h(os.path.join(MOD, r)) for r in MERGE + REMOVE}
    json.dump(plan, open(os.path.join(STAGE, 'plan.json'), 'w'), indent=1)
    return plan


def install():
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = build(); b = os.path.join(HERE, 'backup-gaps-' + time.strftime('%Y%m%d-%H%M%S'))
    for r, v in plan['live_before'].items():
        if v:
            d = os.path.join(b, r); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(MOD, r), d)
    json.dump(plan, open(os.path.join(b, 'plan.json'), 'w'), indent=1)
    for r in plan['write']: shutil.copyfile(os.path.join(STAGE, r), os.path.join(MOD, r))
    for r in plan['remove']: os.remove(os.path.join(MOD, r))
    bad = [r for r, v in plan['write'].items() if h(os.path.join(MOD, r)) != v] + \
          [r for r in plan['remove'] if os.path.exists(os.path.join(MOD, r))]
    print('backup:', b); print('verify', 'FAILED %s' % bad if bad else 'OK')
    print('rollback: py -3.13 "%s" rollback "%s"' % (os.path.abspath(__file__), b))


def rollback(b):
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = json.load(open(os.path.join(b, 'plan.json')))
    for r, v in plan['live_before'].items():
        if v: shutil.copy2(os.path.join(b, r), os.path.join(MOD, r))
    bad = [r for r, v in plan['live_before'].items() if h(os.path.join(MOD, r)) != v]
    print('restored; verify', 'FAILED %s' % bad if bad else 'OK')


if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'stage'
    if c == 'stage': print(json.dumps(build(), indent=1))
    elif c == 'install': install()
    elif c == 'rollback': rollback(sys.argv[2])
