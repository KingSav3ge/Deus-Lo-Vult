"""DLVA battle AI presets from the fixed base config_ai_battle.xml, written with TWEX's bai-set (which
refuses any path the engine doesn't read). python3 -I bai_presets.py BASEMOD OUTDIR"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

TWEX = '/home/user/bin/twex'
D = ["very_easy", "easy", "medium", "hard", "very_hard", "fair", "extreme", "hell"]
CATS = [(loc, cat) for loc in ("open", "settlement") for cat in ("infantry", "missile", "cavalry")]

PRESETS = {
    "own": {"name": "DLVA's own", "desc": "Deus Lo Vult 6.0's battle AI, with its unread values fixed."},
    "steady": {"name": "Steady lines",
               "desc": "Holds its formation, trades missiles longer and attacks only with a clear edge."},
    "bold": {"name": "Bold commanders",
             "desc": "Engages from further, closes faster, holds on longer before falling back, attacks on a smaller edge."},
    "stubborn_walls": {"name": "Stubborn garrisons",
                       "desc": "More men on the walls, sallies only with a large edge, fights for the streets."},
    "engine_defaults": {"name": "M2EX defaults", "desc": "Every setting taken out, so the engine's own values apply."},
}


def base_values(mod):
    r = json.loads(subprocess.run([TWEX, 'ai', 'bai', mod], capture_output=True, text=True, check=True).stdout)
    return {s['path']: s['value'] for s in r['settings']}


def values_for(pid, b):
    v = {}
    if pid == 'steady':
        for loc, cat in CATS:
            for d in D:
                p = f'melee-manager/{loc}/{cat}/max-engage-dist/{d}'
                v[p] = round(b[p] * 0.8, 1)
        for d in D:
            v[f'melee-manager/retreat-analyser/retreat-counter/{d}'] = 110
        v.update({'gta/attack-battlegroup/formed-percentage': 60.0,
                  'gta/attack-battlegroup/formed-percentage-finished': 50.0,
                  'gta/defend-line/formed-percentage': 60,
                  'gta/battle-analyser/friendly-to-enemy-strength-ratio': 1.3,
                  'gta/battle-analyser/friendly-ranged-strength-multiplier': round(b['gta/battle-analyser/friendly-ranged-strength-multiplier'] * 1.5, 2),
                  'melee-manager/attack-dist-multiplier': 2.0})
    elif pid == 'bold':
        for loc, cat in CATS:
            for d in D:
                p = f'melee-manager/{loc}/{cat}/max-engage-dist/{d}'
                v[p] = round(b[p] * 1.25, 1)
        for d in D:
            v[f'melee-manager/retreat-analyser/retreat-counter/{d}'] = 70
        v.update({'gta/attack-battlegroup/formed-percentage': 15.0,
                  'gta/attack-battlegroup/formed-percentage-finished': 10.0,
                  'gta/defend-line/formed-percentage': 10,
                  'gta/battle-analyser/friendly-to-enemy-strength-ratio': 0.9,
                  'melee-manager/attack-dist-multiplier': 4.0,
                  'gta/defend-settlement/threat-assessment/sally-out-ratio': 1.0})
    elif pid == 'stubborn_walls':
        v.update({'deployment/settlements/expected-attack/percent-on-walls': 0.4,
                  'deployment/settlements/expected-attack/defender-bias': 0.6,
                  'gta/defend-settlement/threat-assessment/sally-out-ratio': 2.0,
                  'gta/defend-settlement/stage-configuration/defend-streets/progression-criteria/loss-ratio': 0.95})
    return v


if __name__ == '__main__':
    basemod, outdir = sys.argv[1:3]
    os.makedirs(outdir, exist_ok=True)
    src = os.path.join(basemod, 'data', 'config_ai_battle.xml')
    b = base_values(basemod)
    report = {}
    for pid in PRESETS:
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, 'data'))
        for f in ('config_ai_battle.xml', 'descr_formations_ai.txt'):
            shutil.copy(os.path.join(basemod, 'data', f), os.path.join(tmp, 'data', f))
        if pid == 'engine_defaults':
            r = subprocess.run([TWEX, 'ai', 'bai-set', tmp, '--game', 'm2ex', '--preset', 'engine_defaults', '--save'], capture_output=True, text=True)
            # TWEX's engine_defaults takes out the two formations the engine requires (no default): put them back
            req = {k: b[k] for k in ('gta/attack-settlement/tactics/assault-gate/formation',
                                     'gta/attack-settlement/tactics/reform/formation')}
            if r.returncode == 0:
                r = subprocess.run([TWEX, 'ai', 'bai-set', tmp, '--game', 'm2ex', '--values', json.dumps(req), '--save'],
                                   capture_output=True, text=True)
        elif pid != 'own':
            vals = values_for(pid, b)
            missing = [p for p in vals if p not in b]
            assert not missing, missing
            r = subprocess.run([TWEX, 'ai', 'bai-set', tmp, '--game', 'm2ex', '--values', json.dumps(vals), '--save'], capture_output=True, text=True)
        else:
            r = None
        if r is not None and r.returncode != 0:
            raise SystemExit(pid + ': ' + r.stderr[-800:] + r.stdout[-800:])
        chk = subprocess.run([TWEX, '--text', 'ai', 'bai', tmp, '--game', 'm2ex'], capture_output=True, text=True)
        probs = json.loads(subprocess.run([TWEX, 'ai', 'bai', tmp, '--game', 'm2ex'], capture_output=True, text=True).stdout)
        shutil.copy(os.path.join(tmp, 'data', 'config_ai_battle.xml'), os.path.join(outdir, pid + '.xml'))
        report[pid] = dict(PRESETS[pid], problems=probs['problems'], missing_difficulties=probs['missing_difficulties'],
                           changed=sorted(values_for(pid, b)) if pid not in ('own', 'engine_defaults') else [])
        print(pid, 'problems', len(probs['problems']), 'missing', len(probs['missing_difficulties']))
    json.dump(report, open(os.path.join(outdir, 'build.json'), 'w'), indent=1)
