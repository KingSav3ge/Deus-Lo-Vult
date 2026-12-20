"""Medians per faction and preset from compact sim runs, a summary, and a sheet for in-game numbers.
python3 -I simagg.py BASEDIR [PRESET ...]"""
import csv
import json
import os
import statistics
import sys

FIELDS = ['regions', 'regions_change', 'alive', 'eliminated_turn', 'money', 'income', 'upkeep', 'units', 'soldiers',
          'strength', 'family', 'agents', 'ships', 'own_religion', 'order', 'wars_declared', 'wars_received',
          'joined_wars', 'battles', 'conquests', 'regions_lost_to_conquest', 'revolts_lost', 'peace', 'peace_offers',
          'alliances', 'alliances_broken', 'became_vassal', 'excommunications', 'disbands', 'mercenaries_hired',
          'buildings_built', 'settlement_upgrades', 'first_conquest_turn', 'first_war_turn']


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 3) if xs else None


def load(base, preset):
    d = os.path.join(base, 'runs', preset)
    runs = [json.load(open(os.path.join(d, f))) for f in sorted(os.listdir(d)) if f.endswith('.json')]
    return runs


def faction_rows(runs):
    names = sorted({f for r in runs for f in r['factions']})
    out = {}
    for f in names:
        vals = {k: [] for k in FIELDS}
        for r in runs:
            x = r['factions'].get(f)
            if not x:
                continue
            x = dict(x)
            x['regions_change'] = x.get('regions', 0) - x.get('start_regions', 0)
            x['alive'] = 1 if x.get('alive') else 0
            x['first_conquest_turn'] = (x.get('first_turn') or {}).get('conquests')
            x['first_war_turn'] = (x.get('first_turn') or {}).get('wars_declared')
            for k in FIELDS:
                v = x.get(k, 0 if k not in ('eliminated_turn', 'first_conquest_turn', 'first_war_turn') else None)
                vals[k].append(v)
        row = {k: med(v) for k, v in vals.items()}
        row['runs'] = len([1 for r in runs if f in r['factions']])
        row['alive_share'] = round(sum(vals['alive']) / max(1, len(vals['alive'])), 3)
        row['start_regions'] = next((r['factions'][f].get('start_regions') for r in runs if f in r['factions']), None)
        out[f] = row
    return out


def world_row(runs):
    tot = {}
    for k in ('war', 'peace', 'alliance', 'conquest', 'battle', 'revolt', 'eliminated', 'excommunicated', 'vassal',
              'emerged', 'disband', 'crusade'):
        tot[k] = med([r['event_counts'].get(k, 0) for r in runs])
    tot['factions_alive'] = med([sum(1 for x in r['factions'].values() if x.get('alive')) for r in runs])
    tot['leader'] = statistics.mode([r['leader'] for r in runs])
    return tot


if __name__ == '__main__':
    base = sys.argv[1]
    presets = sys.argv[2:] or sorted(os.listdir(os.path.join(base, 'runs')))
    allp, world, meta = {}, {}, {}
    for p in presets:
        runs = load(base, p)
        if not runs:
            continue
        allp[p] = faction_rows(runs)
        world[p] = world_row(runs)
        meta[p] = {'seeds': sorted(r['seed'] for r in runs), 'turns': runs[0]['turns_asked'],
                   'tool': runs[0]['tool'], 'start_date': runs[0]['start_date'], 'end_date': runs[0]['end_date'],
                   'parts': runs[0]['parts'], 'assumptions': runs[0]['assumptions']}
        with open(os.path.join(base, f'medians_{p}.csv'), 'w', newline='') as fh:
            w = csv.writer(fh)
            cols = ['faction', 'runs', 'start_regions', 'alive_share'] + FIELDS
            w.writerow(cols)
            for f, row in sorted(allp[p].items()):
                w.writerow([f] + [row.get(c) for c in cols[1:]])
    json.dump({'meta': meta, 'world': world, 'factions': allp}, open(os.path.join(base, 'medians.json'), 'w'))
    for p in presets:
        if p in world:
            print(p, world[p])
