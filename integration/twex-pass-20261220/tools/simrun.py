"""Run TWEX campaign simulations for several mod folders (presets) and seeds, in parallel, and keep a
compact per-faction record of each run.

python3 -I simrun.py OUTDIR TURNS SEEDS(comma) NAME=MODDIR [NAME=MODDIR ...]
"""
import collections
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

TWEX = os.environ.get('TWEX_BIN', '/home/user/bin/twex')


def compact(r, preset, seed, turns, moddir):
    ev = r.get('events', [])
    per = collections.defaultdict(lambda: collections.Counter())
    first = collections.defaultdict(dict)
    for e in ev:
        t = e.get('type')
        f = e.get('faction')
        if not f:
            continue
        key = {'war': 'wars_declared', 'conquest': 'conquests', 'revolt': 'revolts_lost', 'peace': 'peace',
               'peace_offer': 'peace_offers', 'alliance': 'alliances', 'alliance_broken': 'alliances_broken',
               'excommunicated': 'excommunications', 'vassal': 'became_vassal', 'battle': 'battles',
               'disband': 'disbands', 'mercenaries': 'mercenaries_hired', 'built': 'buildings_built',
               'upgrade': 'settlement_upgrades', 'recruit': 'recruits', 'joins_war': 'joined_wars',
               'eliminated': 'eliminated', 'emerged': 'emerged', 'mission_done': 'missions_done',
               'mission_failed': 'missions_failed', 'new_leader': 'new_leaders', 'crusade': 'crusades',
               'sea_battle': 'sea_battles', 'assassination': 'assassinations'}.get(t)
        if key:
            per[f][key] += 1
            if key in ('wars_declared', 'conquests', 'revolts_lost', 'alliances', 'excommunications') \
                    and key not in first[f]:
                first[f][key] = e.get('turn')
        if t == 'war' and e.get('against'):
            per[e['against']]['wars_received'] += 1
        if t == 'conquest' and e.get('taken_from'):
            per[e['taken_from']]['regions_lost_to_conquest'] += 1
    rows = {}
    for x in r.get('ranking', []):
        f = x['faction']
        d = dict(x)
        d.update(per.get(f, {}))
        d['first_turn'] = first.get(f, {})
        rows[f] = d
    return {'preset': preset, 'seed': seed, 'turns_asked': turns, 'turns_run': r.get('turns_run'),
            'mod': moddir, 'tool': r.get('tool'), 'start_date': r.get('start_date'), 'end_date': r.get('end_date'),
            'leader': r.get('leader'), 'event_counts': r.get('event_counts'), 'parts': r.get('parts'),
            'assumptions': r.get('assumptions'), 'factions': rows}


def one(args):
    name, moddir, seed, turns, outdir = args
    raw = os.path.join(os.environ.get('SIMRAW', '/home/user/simraw'), f'{name}_s{seed}_t{turns}.json')
    os.makedirs(os.environ.get('SIMRAW', '/home/user/simraw'), exist_ok=True)
    t0 = time.time()
    if not os.path.isfile(raw):
        p = subprocess.run([TWEX, 'sim', 'run', moddir, '--turns', str(turns), '--seed', str(seed), '--out', raw],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if p.returncode != 0:
            return name, seed, 'FAILED: ' + p.stderr[-500:]
    r = json.load(open(raw))
    c = compact(r, name, seed, turns, moddir)
    os.makedirs(os.path.join(outdir, 'runs', name), exist_ok=True)
    json.dump(c, open(os.path.join(outdir, 'runs', name, f's{seed}_t{turns}.json'), 'w'))
    return name, seed, f'ok {time.time() - t0:.0f}s'


if __name__ == '__main__':
    outdir, turns, seeds = sys.argv[1], int(sys.argv[2]), [int(s) for s in sys.argv[3].split(',')]
    mods = [a.split('=', 1) for a in sys.argv[4:]]
    jobs = [(n, m, s, turns, outdir) for n, m in mods for s in seeds]
    with ThreadPoolExecutor(int(os.environ.get('JOBS', '4'))) as ex:
        for res in ex.map(one, jobs):
            print(*res, flush=True)
