"""Read the exact Alpha 1.14 structural seat census without writing source files."""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
from types import ModuleType

BASE = 'a75606ad37b6bacf5382d691c06d0d5a9691d5fb'
TREE = '2b2ea2e9473003699ca5ab83058390ebf110feec'
AUTHORING = 'authoring/current-source36/'
SCENES = {
    'imperial_campaign': 'data/world/maps/campaign/imperial_campaign/descr_strat.txt',
    'Ascendance_Editing': 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt',
}
CROSSWALK = 'RUNTIME-REGION-CROSSWALK.json'
PARSER = 'tools/validate_settlement_cores.py'
SCOPE = 'CURRENT-SOURCE-BASELINE.json'
ROUTES = 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'
PINS = {
    CROSSWALK: '2ff14bfaf732423d78d0412df0fca894049aa1274f654e8a6745570bf5db5283',
    PARSER: '8bc56101712bb1e774e495e8348bce4e922c72c59b73126b4e08125e3e4da587',
    SCOPE: 'cfb5b44438688b9e648977725af41a1926e70f820aa070824d2101d6b21dcaf9',
    ROUTES: '7e4933e052833719f7b592e96914d3ced32e4acdfdd3f553f4abc81932baacc7',
    AUTHORING + SCENES['imperial_campaign']: 'afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22',
    AUTHORING + SCENES['Ascendance_Editing']: '0de1582081d44153ef80f0810cfb8c85d402b32ec18a52b7cd0d7cbaea539fa8',
}
TOKEN = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
OWNER = re.compile(r'[a-z][a-z0-9_]*')
FIELDS = (
    'stable_id', 'region_key', 'seat_key', 'wasteland',
    'crosswalk_state', 'crosswalk_owner', 'imperial_state', 'imperial_owner',
    'editing_state', 'editing_owner', 'owner_conflicts', 'mechanical_priority',
)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(body):
    return {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


def git(root, *args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1', GIT_OPTIONAL_LOCKS='0')
    return subprocess.check_output(['git', '-C', str(root), *args], env=env, stderr=subprocess.PIPE)


def readset(root):
    require(git(root, 'rev-parse', BASE+'^{tree}').decode().strip() == TREE, 'Baseline tree differs')
    bodies = {}
    for path, digest in PINS.items():
        body = git(root, 'cat-file', 'blob', f'{BASE}:{path}')
        require(pin(body)['sha256'] == digest and (root/path).read_bytes() == body,
                f'Input pin mismatch: {path}')
        bodies[path] = body
    scope = json.loads(bodies[SCOPE])
    route_rows = json.loads(bodies[ROUTES])['targets']
    require(scope['active_native_authoring_root'] + '/' == AUTHORING, 'Selected root differs')
    routes = [(CROSSWALK, CROSSWALK), *((path, AUTHORING+path) for path in SCENES.values())]
    for target, path in routes:
        found = [row for row in route_rows if row['runtime_target_path'] == target]
        require(len(found) == 1, f'Missing or ambiguous provider route: {target}')
        route, = found
        body_pin = pin(bodies[path])
        require(route['operation'] == 'replace' and route['canonical_authoring_path'] == path
                and route['after'] == body_pin, f'Selected provider differs: {target}')
        if target != CROSSWALK:
            require(scope['active_authoring_data'][target] == body_pin, f'Selected scene differs: {target}')
    return bodies


def crosswalk_index(rows):
    require(isinstance(rows, list), 'Crosswalk is not a row list')
    ids, regions, active_seats, active = set(), set(), set(), {}
    for row in rows:
        stable, region, seat = row['index'], row['region'], row['settlement']
        require(type(stable) is int and stable > 0 and stable not in ids, f'Invalid or duplicate stable ID: {stable}')
        require(isinstance(region, str) and TOKEN.fullmatch(region) and region.casefold() not in regions,
                f'Invalid or ambiguous region key: {region}')
        require(type(row['active']) is bool and type(row['wasteland']) is bool, f'Malformed flags: {stable}')
        ids.add(stable)
        regions.add(region.casefold())
        if not row['active']:
            continue
        require(isinstance(seat, str) and TOKEN.fullmatch(seat), f'Invalid seat key: {stable}')
        owner = row['owner']
        require(isinstance(owner, str) and (owner == '' or OWNER.fullmatch(owner)),
                f'Invalid crosswalk owner: {stable}')
        if row['wasteland']:
            require(seat == 'wasteland' and owner == '', f'Invalid wasteland placeholder: {stable}')
        else:
            require(seat.casefold() != 'wasteland' and seat.casefold() not in active_seats,
                    f'Ambiguous active seat key: {seat}')
            active_seats.add(seat.casefold())
        active[region] = row
    return active


def scene_index(parser, raw, name):
    code = parser.syntax_view(raw)
    header = re.findall(rb'(?m)^campaign[ \t]+([^\r\n]+)', code)
    require([value.strip() for value in header] == [name.encode()], f'Scene identity differs: {name}')
    faction_lines = re.findall(rb'(?m)^[ \t]*faction\b[^\r\n]*', code)
    factions = set()
    for line in faction_lines:
        match = re.match(rb'^faction[ \t]+([a-z][a-z0-9_]*)[ \t]*,', line)
        require(match is not None, f'Unsupported faction header in {name}')
        token = match[1].decode('ascii')
        require(token not in factions, f'Duplicate faction header in {name}: {token}')
        factions.add(token)
    records, folded_regions = {}, set()
    for row in parser.parse_settlements(raw):
        region = row['region']
        require(region.casefold() not in folded_regions, f'Duplicate settlement region in {name}: {region}')
        require(row['owner'] in factions, f'Undeclared settlement carrier in {name}: {region}')
        folded_regions.add(region.casefold())
        records[region] = row['owner']
    return records, factions


def carrier(owner):
    if owner is None:
        return 'ABSENT'
    if owner == '':
        return 'UNSET'
    return 'EXPLICIT_SLAVE' if owner == 'slave' else 'NAMED_OWNER'


def census_rows(active, imperial, editing):
    for label, scene in (('Imperial', imperial), ('Editing', editing)):
        unjoined = scene.keys() - active.keys()
        require(not unjoined, f'{label} settlement lacks an exact active crosswalk key: {sorted(unjoined)}')
    result = []
    for region, item in sorted(active.items(), key=lambda pair: pair[1]['index']):
        cw, imp, edit = item['owner'], imperial.get(region), editing.get(region)
        conflicts = []
        for label, first, second in (
            ('CROSSWALK_IMPERIAL', cw or None, imp),
            ('CROSSWALK_EDITING', cw or None, edit),
            ('IMPERIAL_EDITING', imp, edit),
        ):
            if first is not None and second is not None and first != second:
                conflicts.append(label)
        if conflicts:
            priority = 'REVIEW_OWNER_CONFLICT'
        elif item['wasteland']:
            priority = 'REVIEW_WASTELAND_SEAT' if imp is not None or edit is not None else 'WASTELAND'
        elif imp is None:
            priority = 'REVIEW_IMPERIAL_ABSENCE'
        elif cw == '' and imp == 'slave' and edit is None:
            priority = 'IMPERIAL_SLAVE_EDITING_ABSENT'
        elif cw == '':
            priority = 'REVIEW_UNSET_CARRIER'
        elif edit is None:
            priority = 'REVIEW_EDITING_ABSENCE'
        else:
            priority = 'PRESENT_BOTH_CARRIERS_AGREE'
        result.append(dict(zip(FIELDS, (
            item['index'], region, item['settlement'], item['wasteland'],
            carrier(cw), cw or None, carrier(imp), imp, carrier(edit), edit,
            '|'.join(conflicts) or 'NONE', priority,
        ))))
    return result


def build(root):
    bodies = readset(root)
    crosswalk = json.loads(bodies[CROSSWALK])
    active = crosswalk_index(crosswalk)
    require(len(crosswalk) == 1879 and len(active) == 1618, 'Stable region census size differs')
    parser = ModuleType('validate_settlement_cores')
    exec(compile(bodies[PARSER], PARSER, 'exec'), vars(parser))
    scenes = {name: scene_index(parser, bodies[AUTHORING+path], name) for name, path in SCENES.items()}
    imperial, im_factions = scenes['imperial_campaign']
    editing, ed_factions = scenes['Ascendance_Editing']
    require(im_factions == ed_factions, 'Scene faction header sets differ')
    require({row['owner'] for row in active.values() if row['owner']} <= im_factions,
            'Crosswalk names a carrier absent from selected scene headers')
    rows = census_rows(active, imperial, editing)
    require(len(rows) == len({row['stable_id'] for row in rows}) == len(active), 'Stable row coverage differs')
    return rows, {
        'schema': 'dlva-structural-seat-census/1',
        'base': {'commit': BASE, 'tree': TREE},
        'inputs': {key: pin(value) for key, value in bodies.items()},
        'crosswalk_total': len(crosswalk),
        'inactive_crosswalk_rows_excluded': len(crosswalk)-len(active),
        'active_rows': len(rows),
        'selected_scene_faction_headers': {name: len(factions) for name, (_, factions) in scenes.items()},
        'scene_settlements': {name: len(index) for name, (index, _) in scenes.items()},
        'crosswalk_states': dict(Counter(row['crosswalk_state'] for row in rows)),
        'imperial_states': dict(Counter(row['imperial_state'] for row in rows)),
        'editing_states': dict(Counter(row['editing_state'] for row in rows)),
        'owner_conflicts': dict(Counter(row['owner_conflicts'] for row in rows)),
        'classes': dict(Counter(row['mechanical_priority'] for row in rows)),
        'source_review_ids': {
            priority: [row['stable_id'] for row in rows if row['mechanical_priority'] == priority]
            for priority in sorted({row['mechanical_priority'] for row in rows if row['mechanical_priority'].startswith('REVIEW_')})
        },
        'native': 'NOT_RUN',
    }


def csv_text(rows):
    buffer = io.StringIO(newline='')
    writer = csv.DictWriter(buffer, fieldnames=FIELDS, lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({**row, 'wasteland': str(row['wasteland']).lower()})
    return buffer.getvalue()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--repo', type=Path, required=True)
    cli.add_argument('--format', choices=('csv', 'summary'), default='summary')
    cli.add_argument('--check', action='store_true', help='Compare both outputs with the checked-in artifacts')
    args = cli.parse_args()
    try:
        rows, summary = build(args.repo)
        report = {'CENSUS.csv': csv_text(rows), 'SUMMARY.json': json.dumps(summary, sort_keys=True, indent=2)+'\n'}
        if args.check:
            for name, content in report.items():
                require(Path(__file__).with_name(name).read_bytes() == content.encode('utf-8'),
                        f'Census artifact differs: {name}')
            print(f"PASS_STRUCTURAL_SEAT_CENSUS {len(rows)} active rows")
        else:
            print(report['CENSUS.csv' if args.format == 'csv' else 'SUMMARY.json'], end='')
    except (KeyError, OSError, TypeError, ValueError, subprocess.SubprocessError) as error:
        cli.exit(2, f'HOLD: {error}\n')


if __name__ == '__main__':
    main()
