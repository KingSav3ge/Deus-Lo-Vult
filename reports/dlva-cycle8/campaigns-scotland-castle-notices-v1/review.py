"""Render held Scotland notices against exact Alpha 1.7 offline inputs."""
import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

BASE = '4845aff358e05e7d456397c6a21cee333c931885'
TREE = 'd49938667b24734c3162c7c99826a349f1d3ea23'
CALENDAR = 'preview/systems/fixed-quarter-calendar-v1/fixed_quarter_calendar.py'
CONTRACT = 'preview/systems/fixed-quarter-calendar-v1/CONTRACT.json'
PROVIDERS = 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'
IDS = ('scotland.edinburgh_castle_return', 'scotland.ermengarde_edinburgh_dower',
       'scotland.canterbury_quitclaim')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_pinned(repo, fixture):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])

    base = fixture['base']
    require((base['commit'], base['tree']) == (BASE, TREE)
            and git('rev-parse', BASE+'^{tree}').decode().strip() == TREE, 'Wrong Alpha 1.7 source')
    bodies = {}
    for path, expected in fixture['git_input_pins'].items():
        body = git('show', f'{BASE}:{path}')
        require({'bytes': len(body), 'sha256': sha256(body).hexdigest()} == expected,
                f'Git input differs: {path}')
        bodies[path] = body
    return bodies


def verify_fixture(fixture, calendar):
    native = fixture['native']
    require(native['execute'] is False and native['writes'] == []
            and all(value is None for name, value in native.items() if name not in ('execute', 'writes')),
            'Native effects or bindings introduced')
    returned, dower, quitclaim = events = fixture['events']
    require(tuple(e['id'] for e in events) == IDS, 'Event split or identities changed')
    require(all(e['requires_notice'] == [] for e in events), 'Proof of occurrence replaced by notice dependency')
    require(returned['parties'] == ['henry_ii', 'william_i']
            and dower['parties'] == ['william_i', 'ermengarde_de_beaumont']
            and quitclaim['parties'] == ['richard_i', 'william_i'], 'Historical parties differ')

    for row in (returned, dower):
        history = row['historical']
        require(history['year'] == 1186 and history['context_day'] == '1186-09-05'
                and history['day'] is None and row['review_boundary'] is None,
                'Unresolved 1186 day or schedule promoted')
        require(row['focus'] == ['Edinburgh Castle']
                and not re.search(r'\b\d{1,2} September\b', row['notice']['body']),
                'Edinburgh notice exceeds castle or date evidence')
    require(returned['requires'] == ['edinburgh_castle_return_to_william_confirmed']
            and dower['requires'] == ['edinburgh_castle_return_to_william_confirmed',
                                     'william_grant_of_edinburgh_castle_as_ermengarde_dower_confirmed',
                                     'woodstock_marriage_context_confirmed'],
            'Dower grant lacks independent confirmation')
    require(quitclaim['historical'] == {
        'year': 1189, 'day': '1189-12-05', 'precision': 'dated_instrument', 'context_day': None
    } and quitclaim['review_boundary']
        == calendar['date_for_index'](calendar['index_containing_date']('1189-12-05')+1)
        == '1190-01-01', 'Canterbury instrument or offline projection changed')
    require(quitclaim['focus'] == ['Roxburgh Castle', 'Berwick Castle']
            and quitclaim['requires'] == ['dated_canterbury_settlement_confirmed',
                'roxburgh_and_berwick_castle_restoration_terms_confirmed',
                'coerced_falaise_charters_released_confirmed', 'older_retained_fealty_terms_confirmed']
            and all(phrase in quitclaim['notice']['body'] for phrase in (
                 '5 December 1189', 'Roxburgh and Berwick castles', 'obligations forced on him',
                 'older services', 'fealty')),
            'Quitclaim conflates the castles or retained legal terms')


def classify(event, case, policy, controls):
    absent = set(case.get('absent_parties', ()))
    false = set(case.get('false_facts', ()))
    known = set(controls['base_fact_evidence']) - set(case.get('unknown_facts', ()))
    people = set(controls['base_party_evidence'])
    if (case.get('bookmark', policy['bookmark']) != policy['bookmark']
            or case.get('compatible', True) is False
            or event['id'] in case.get('already_shown', ())
            or absent.intersection(event['parties']) or false.intersection(event['requires'])):
        return 'SUPPRESS'
    boundary = case['boundary']
    if (case.get('compatible', True) is not True
            or int(boundary[:4]) < event['historical']['year']
            or event['review_boundary'] is not None and boundary < event['review_boundary']
            or not set(event['parties']) <= people or not set(event['requires']) <= known):
        return 'HOLD'
    return 'REVIEW'


def render(fixture, calendar):
    controls = fixture['controls']
    events = fixture['events']
    lines = ['# Scotland’s conditional castle and settlement notices', '',
             'Edinburgh’s 1186 notices have no assigned day or review boundary. '
             '5 September is the Woodstock marriage date. The 1189 instrument is dated 5 December.', '',
             '## Confirmed alternative-state notices', '']
    for row in events:
        lines += [f"### {row['notice']['title']}", '', row['notice']['body'], '', f"`{row['id']}`", '']
    lines += ['## Offline review cases', '', '| Observation | Return | Dower | Settlement |',
              '|---|---|---|---|']
    for case in controls['cases']:
        calendar['index_at_boundary'](case['boundary'])
        states = [classify(row, case, fixture['policy'], controls) for row in events]
        require(states == case['expected'], f"Outcome differs: {case['name']}")
        lines.append('| ' + ' | '.join([case['name'].replace('_', ' '), *states]) + ' |')
    lines += ['', 'The 1 January 1190 boundary is an offline projection for reviewing the dated '
              'Canterbury instrument. Every notice needs compatible confirmation. No game action is encoded.']
    return '\n'.join(lines) + '\n'


def main(repo):
    fixture = json.loads(Path(__file__).with_name('FIXTURE.json').read_bytes())
    bodies = read_pinned(repo, fixture)
    calendar = {}
    exec(compile(bodies[CALENDAR], CALENDAR, 'exec'), calendar)
    contract = json.loads(bodies[CONTRACT])
    require(contract['opening'] == calendar['OPENING'] == '1180-04-14'
            and not any(contract['native_effects'].values()), 'Wrong calendar policy')
    require(len(json.loads(bodies['CURRENT-SOURCE-BASELINE.json'])['active_authoring_data']) == 414
            and len(json.loads(bodies[PROVIDERS])['targets']) == 40, 'Selected source scope differs')
    verify_fixture(fixture, calendar)

    def refuses(mutate, expected):
        changed = copy.deepcopy(fixture)
        mutate(changed)
        try:
            verify_fixture(changed, calendar)
        except ValueError as error:
            require(expected in str(error), f'Wrong refusal: {error}')
        else:
            raise ValueError(f'Expected refusal: {expected}')

    refuses(lambda f: f['events'][0]['historical'].update(day='1186-09-05'), 'Unresolved 1186')
    refuses(lambda f: f['events'][1].update(review_boundary='1186-10-01'), 'Unresolved 1186')
    refuses(lambda f: f['events'][1]['requires'].pop(1), 'Dower grant')
    refuses(lambda f: f['events'][1]['requires_notice'].append(IDS[0]), 'notice dependency')
    refuses(lambda f: f['events'][2]['requires'].remove('older_retained_fealty_terms_confirmed'),
            'retained legal terms')
    refuses(lambda f: f['events'][2]['focus'].append('Edinburgh Castle'), 'Quitclaim conflates')
    refuses(lambda f: f['events'][2]['historical'].update(day='1190-01-01'), 'Canterbury instrument')
    refuses(lambda f: f['native'].update(ownership_effect='flip_scotland'), 'Native effects')
    print(render(fixture, calendar), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    main(parser.parse_args().repo)
