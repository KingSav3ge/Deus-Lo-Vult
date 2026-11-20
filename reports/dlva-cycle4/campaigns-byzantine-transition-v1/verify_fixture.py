"""Check the inactive Byzantine transition fixture and its exact inputs."""
import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

BASE = '15c717beca42acafc4f2a7b1f1126d73d89587dd'
TREE = '7b040f183e1e13959ffb4ef2cbceb5252ef4d768'
CALENDAR = 'preview/systems/fixed-quarter-calendar-v1/fixed_quarter_calendar.py'
HOUSEHOLD = 'reports/dlva-cycle1/DLVA-Byzantine-Household-Dependency-20261120.json'
SCENE = 'authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
CROSSWALK = 'RUNTIME-REGION-CROSSWALK.json'
CALENDAR_CONTRACT = 'preview/systems/fixed-quarter-calendar-v1/CONTRACT.json'
PROVIDERS = 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'
IDS = ('byzantium.manuel_i_death', 'byzantium.alexios_ii_succession',
       'byzantium.maria_of_antioch_regency')


def require(test, reason):
    if not test:
        raise ValueError(reason)


def pin(body):
    return {'bytes': len(body), 'sha256': sha256(body).hexdigest()}


def unique_object(items):
    result = {}
    for key, value in items:
        require(key not in result, f'Duplicate JSON key: {key}')
        result[key] = value
    return result


def read_git(repo, fixture):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])

    base = fixture['baseline']
    require((base['commit'], base['tree']) == (BASE, TREE)
            and git('rev-parse', BASE + '^{tree}').decode().strip() == TREE,
            'Wrong baseline')
    bodies = {}
    for path, expected in fixture['git_input_pins'].items():
        body = git('show', f'{BASE}:{path}')
        require(pin(body) == expected, f'Source pin differs: {path}')
        bodies[path] = body
    return bodies


def verify_live_scene(fixture, bodies, household):
    scene = bodies[SCENE]
    control = fixture['frozen_scene']
    for field, expected in (('start_date', '1180 summer'), ('timescale', '0.50')):
        values = re.findall(rb'^' + field.encode() + rb'[ \t]+([^\r\n]+)', scene, re.M)
        require(values == [expected.encode()] and control[field] == expected,
                f'Frozen scene {field} differs')
    require(pin(scene) == household['scene']['before'], 'Household parent scene differs')
    headers = list(re.finditer(rb'^faction[ \t]+([a-z0-9_]+),[^\r\n]+', scene, re.M))
    i, = (i for i, header in enumerate(headers) if header[1] == b'byzantine_empire')
    section = scene[headers[i].start():headers[i+1].start()]
    actors = re.findall(rb'^character[ \t]+([^\r\n]+)', section, re.M)
    leaders = [a for a in actors if b', leader,' in a]
    require(len(actors) == household['scene']['actor_headers']
            and leaders == [b'Adrianos, named character, male, leader, age 35, x 2662, y 951']
            and control['leader_placeholder'] == 'Adrianos' and control['faction'] == 'byzantine_empire',
            'Frozen Byzantine leader differs')
    offset = household['scene']['byte_offset']
    old_actor = household['scene']['before_actor']
    require(pin(scene[offset:offset+old_actor['bytes']]) == old_actor
            and scene.count(b'\n', 0, offset) + 1 == control['placeholder_line']
            and actors.count(b'Aleksios, general, male, age 20, x 2689, y 944') == 1
            and control['separate_adult_general'] == 'Aleksios'
            and control['separate_adult_general_xy'] == [2689, 944],
            'Actor spans or separate adult Aleksios differ')
    require(all(control[k] == household['scene'][k] == 0
                for k in ('family_records', 'relative_records', 'explicit_heirs'))
            and not re.search(rb'^(?:family|relative)\b|,\s*heir\b', section, re.M),
            'Unexpected native heir or family record')
    hosts = [r for r in json.loads(bodies[CROSSWALK]) if r.get('city_game_xy') == [2662, 951]]
    require(len(hosts) == 1 and control['placeholder_xy'] == [2662, 951]
            and (hosts[0]['source_region'], hosts[0]['owner'])
            == (control['placeholder_host'], 'byzantine_empire')
            and control['placeholder_host'] == household['scene']['host']['region'] == 'Durres_Province',
            'Durrës carrier crosswalk differs')


def anchor_for_range(calendar, dates):
    if dates is None:
        return None
    first, last = dates
    require(first <= last, 'Reversed historical window')
    left = calendar['index_containing_date'](first)
    right = calendar['index_containing_date'](last)
    return calendar['date_for_index'](left + 1) if left == right else None


def classify(rows, scenario):
    """Classify synthetic review evidence. Execute no event or campaign effect."""
    require(type(scenario['completed_rounds']) is int and scenario['completed_rounds'] >= 0,
            'Unqualified round count')
    compatible = scenario['compatible']
    require(compatible is None or type(compatible) is bool, 'Unqualified branch evidence')
    states = {}
    for row, observation in zip(rows, scenario['facts'], strict=True):
        require(observation is None or type(observation) is bool, 'Unqualified confirmation evidence')
        predecessors = [states[parent] for parent in row['after_confirmed']]
        earliest = row['proposal']['earliest_played_round']
        if compatible is False or observation is False or 'SUPPRESS' in predecessors:
            outcome = 'SUPPRESS'
        elif (compatible is None or observation is None or 'HOLD' in predecessors
              or earliest is not None and scenario['completed_rounds'] < earliest):
            outcome = 'HOLD'
        else:
            outcome = 'ELIGIBLE_FOR_REVIEW'
        states[row['id']] = outcome
    return list(states.values())


def verify_design(fixture, calendar, household):
    opening = fixture['april_design']
    require(opening['opening'] == calendar['OPENING'] == '1180-04-14'
            and household['chronology']['research_design_opening'] == '1180-04-14 Julian'
            and opening['date_convention'] == 'Julian' and opening['display_design'] == 'Spring 1180'
            and opening['historical_senior_emperor'] == 'manuel_i_komnenos'
            and opening['manuel_alive'] is True and opening['post_manuel_regency_at_opening'] is False
            and opening['alexios_april_age'] is None and opening['alexios_april_junior_title'] is None,
            'April opening state differs')
    people = fixture['people']
    require(set(people) == {'manuel_i_komnenos', 'alexios_ii_komnenos',
                            'maria_of_antioch', 'alexios_komnenos_protosebastos'}
            and all(p['native_handle'] is None for p in people.values()),
            'Historical identities are merged or natively bound')
    require(fixture['native']['execute'] is False and fixture['native']['writes'] == []
            and all(v is None for k, v in fixture['native'].items() if k not in ('execute', 'writes')),
            'Native capability unexpectedly enabled')
    rows = fixture['transitions']
    require(tuple(row['id'] for row in rows) == IDS
            and [row['after_confirmed'] for row in rows] == [[], [IDS[0]], [IDS[1]]]
            and list(dict.fromkeys(row['predicate'] for row in rows)) == fixture['scenario_gate_order'],
            'Regime dependency chain differs')
    require([row['historical_participants'] for row in rows] == [
        {'deceased': 'manuel_i_komnenos'},
        {'predecessor': 'manuel_i_komnenos', 'minor_successor': 'alexios_ii_komnenos'},
        {'minor_emperor': 'alexios_ii_komnenos', 'regent': 'maria_of_antioch',
         'distinct_adviser': 'alexios_komnenos_protosebastos'},
    ], 'Historical participants differ')
    day = rows[0]['historical']['date']
    require(day == household['chronology']['historical_death'] == '1180-09-24'
            and rows[0]['historical']['precision'] == 'day_as_printed'
            and rows[0]['proposal'] == {
                'mode':'completed_quarter_review', 'earliest_played_round':2,
                'candidate_review_boundary':anchor_for_range(calendar, [day, day])}
            and rows[0]['proposal']['candidate_review_boundary'] == calendar['date_for_index'](2),
            'Dated death projection differs')
    for row in rows[1:]:
        require(row['historical']['date'] is None and row['proposal'] == {
            'mode':'confirmation_only', 'earliest_played_round':None, 'candidate_review_boundary':None},
            'Undated transition acquired a date or clock trigger')


def main(repo):
    fixture = json.loads(Path(__file__).with_name('FIXTURE.json').read_bytes(),
                         object_pairs_hook=unique_object)
    bodies = read_git(repo, fixture)
    household = json.loads(json.loads(bodies[HOUSEHOLD])['files']['RECEIPT.json'])
    calendar = {}
    exec(compile(bodies[CALENDAR], CALENDAR, 'exec'), calendar)
    contract = json.loads(bodies[CALENDAR_CONTRACT])
    require(contract['opening'] == '1180-04-14'
            and contract['boundaries']['2'] == '1180-10-01'
            and not any(contract['native_effects'].values()), 'Unexpected calendar authority')
    require(len(json.loads(bodies['CURRENT-SOURCE-BASELINE.json'])['active_authoring_data']) == 414
            and len(json.loads(bodies[PROVIDERS])['targets']) == 40, 'Native scope differs')
    verify_live_scene(fixture, bodies, household)
    verify_design(fixture, calendar, household)

    def refuses(label, mutate, expected):
        altered = copy.deepcopy(fixture)
        mutate(altered)
        try:
            verify_design(altered, calendar, household)
        except ValueError as error:
            require(expected in str(error), f'{label}: {error}')
        else:
            raise ValueError(f'Accepted {label}')

    for case in fixture['date_sensitivity']:
        require(anchor_for_range(calendar, case['range_inclusive']) == case['expect_review_boundary'],
                f"Unexpected calendar sensitivity: {case['kind']}")
    for case in fixture['scenarios']:
        require(classify(fixture['transitions'], case) == case['expect'], f"Unexpected case: {case['name']}")
    refuses('early regency', lambda f: f['april_design'].update(post_manuel_regency_at_opening=True),
            'April opening')
    refuses('invented opening age', lambda f: f['april_design'].update(alexios_april_age=11),
            'April opening')
    refuses('collapsed Alexios identities', lambda f: f['people'].pop('alexios_komnenos_protosebastos'),
            'Historical identities')
    refuses('regency assigns adviser as emperor',
            lambda f: f['transitions'][2]['historical_participants'].update(
                minor_emperor='alexios_komnenos_protosebastos'), 'Historical participants')
    refuses('invented accession day', lambda f: f['transitions'][1]['historical'].update(date='1180-09-24'),
            'Undated transition')
    refuses('forced regency transition', lambda f: f['transitions'][2].update(after_confirmed=[]),
            'Regime dependency')
    refuses('native death command', lambda f: f['native'].update(death_command='kill_character'),
            'Native capability')
    print('PASS: 1 pinned baseline and scene check, 4 date cases, 9 dependency cases, 7 refusal cases')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--repo', type=Path, required=True)
    main(cli.parse_args().repo)
