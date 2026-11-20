"""Render a deterministic offline review of three first-round France notices."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

BASE = 'de45ca94d7b2b15ad77f666c119bdca0afd01485'
TREE = '04100170c940475b0d85a3493ee30259d67ccbca'
CALENDAR = 'preview/systems/fixed-quarter-calendar-v1/fixed_quarter_calendar.py'
CONTRACT = 'preview/systems/fixed-quarter-calendar-v1/CONTRACT.json'
SEPTEMBER = 'reports/dlva-cycle6/campaigns-france-succession-v1/FIXTURE.json'
PROVIDERS = 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'
IDS = ('france.bapaume_wedding_celebrations',
       'france.saint_denis_consecration_second_crown',
       'france.trie_gisors_ivry_renewal')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_pinned(repo, fixture):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])

    base = fixture['baseline']
    require((base['commit'], base['tree']) == (BASE, TREE)
            and git('rev-parse', BASE + '^{tree}').decode().strip() == TREE, 'Wrong Alpha 1.6 source')
    bodies = {}
    for path, expected in fixture['source_pins'].items():
        body = git('show', f'{BASE}:{path}')
        require({'bytes': len(body), 'sha256': sha256(body).hexdigest()} == expected,
                f'Git input differs: {path}')
        bodies[path] = body
    return bodies


def verify_design(fixture, bodies):
    contract = json.loads(bodies[CONTRACT])
    september = json.loads(bodies[SEPTEMBER])
    calendar = {}
    exec(compile(bodies[CALENDAR], CALENDAR, 'exec'), calendar)
    opening = fixture['opening']
    prior_opening = september['opening']
    require(opening['date'] == calendar['OPENING'] == contract['opening']
            == prior_opening['date'] == '1180-04-14'
            and opening['calendar'] == prior_opening['calendar'] == 'Julian'
            and opening['louis_vii_alive'] is prior_opening['louis_vii']['alive'] is True
            and opening['philip_ii_already_crowned'] == prior_opening['philip_ii']['coronation'] == '1179-11-01',
            'Spring and September opening states differ')
    active = fixture['native']
    require(active['execute'] is False and active['writes'] == []
            and all(v is None for k, v in active.items() if k not in ('execute', 'writes'))
            and not any(contract['native_effects'].values())
            and not september['native']['execute'], 'Unexpected native route')
    events = fixture['events']
    days = ('1180-04-28', '1180-05-29', '1180-06-28')
    require(tuple(event['id'] for event in events) == IDS
            and tuple(event['historical_day'] for event in events) == days, 'Wrong chronology or order')
    review = fixture['review']
    require(all(calendar['index_containing_date'](day) == 0 for day in days)
            and review['played_round'] == 1
            and review['boundary'] == calendar['date_for_index'](1) == contract['boundaries']['1']
            == '1180-07-01' and review['requires_completed_round'] is True
            and review['requires_return_of_control'] is True
            and review['automatic_catch_up'] is False
            and review['deduplication_key'] == ['campaign_run_id', 'event_id'], 'Wrong first-round boundary')
    require(events[0]['places'] == ['Bapaume', 'Arrouaise (Tronc-Bérenger)']
            and events[1]['places'] == ['Saint-Denis'] and events[2]['places'] == ['Between Trie and Gisors']
            and events[2]['participants'] == ['philip_ii_of_france', 'henry_ii_of_england']
            and 'louis_vii_alive_on_1180_06_28_confirmed' in events[2]['confirmations'],
            'Wrong place or historical parties')
    for event, date_text in zip(events, ('28 April', '29 May', '28 June'), strict=True):
        require(date_text in event['notice']['body'] and '1 July' not in event['notice']['body'],
                'Rendered notice confuses event and review dates')
    death, kingship = september['events']
    linkage = fixture['september_compatibility']
    require(linkage['death_event'] == death['id'] and linkage['sole_kingship_event'] == kingship['id']
            and set(IDS).isdisjoint((death['id'], kingship['id']))
            and kingship['after_confirmed'] == [death['id']]
            and death['historical']['candidates'] == linkage['death_candidates']
            == ['1180-09-18', '1180-09-19']
            and all(calendar['index_containing_date'](day) == 1 for day in linkage['death_candidates'])
            and death['proposal']['review_boundary'] == linkage['earliest_review']
            == calendar['date_for_index'](2) == '1180-10-01'
            and linkage['requires_spring_notice_delivery'] is False, 'September dependency changed')
    require(len(json.loads(bodies['CURRENT-SOURCE-BASELINE.json'])['active_authoring_data']) == 414
            and len(json.loads(bodies[PROVIDERS])['targets']) == 40, 'Selected native scope differs')


def review_round(fixture, checkpoint, observation):
    """Evaluate one synthetic boundary, with no writes or game-side effects."""
    run = observation['campaign_run_id']
    require(type(run) is str and re.fullmatch(r'[a-zA-Z0-9_.-]+', run), 'Invalid synthetic run ID')
    controls = fixture['controls']
    if (observation['bookmark'] != controls['bookmark']
            or type(observation['round']) is not int or observation['round'] != fixture['review']['played_round']
            or observation['whole_round_complete'] is not True
            or observation['free_control_returned'] is not True):
        return checkpoint, []

    people = set(observation['participants'])
    facts = set(observation['confirmations'])
    require(people <= set(controls['valid_participants'])
            and facts <= set(controls['valid_confirmations']), 'Unknown historical participant or fact')
    drafts = [row for row in fixture['events']
              if set(row['participants']) <= people and set(row['confirmations']) <= facts]
    snapshot = {
        'participants': sorted(people), 'confirmations': sorted(facts),
        'delivered': [row['id'] for row in drafts],
    }
    if run in checkpoint:
        require(checkpoint[run] == snapshot, 'Changed replay conflicts with its accepted checkpoint')
        return checkpoint, []
    notices = [{'delivery_key': [run, row['id']], 'historical_day': row['historical_day'], **row['notice']}
               for row in drafts]
    return {**checkpoint, run: snapshot}, notices


def render_and_check(fixture):
    controls = fixture['controls']
    events = {row['id']: row for row in fixture['events']}
    default = {
        'campaign_run_id': controls['run_id'], 'bookmark': controls['bookmark'],
        'round': 1, 'whole_round_complete': True, 'free_control_returned': True,
    }
    outcome_lines = []
    confirmed = None
    for case in controls['cases']:
        observation = {**default, **{k:case[k] for k in default if k in case}}
        observation.update(
            participants=sorted(set(controls['valid_participants'])-set(case.get('omit_participants', []))),
            confirmations=sorted(set(controls['valid_confirmations'])-set(case.get('omit_confirmations', []))),
        )
        checkpoint, notices = review_round(fixture, {}, observation)
        require([row['delivery_key'][1] for row in notices] == case['expected'], case['name'])
        titles = ', '.join(row['title'] for row in notices) or 'None'
        outcome_lines.append(f"| {case['name'].replace('_', ' ')} | {titles} |")
        if case['name'] == 'all_confirmed':
            confirmed = notices
            second_run = {**observation, 'campaign_run_id': controls['run_id'] + '-independent'}
            both, second = review_round(fixture, checkpoint, second_run)
            require(len(both) == 2 and len(second) == len(IDS)
                    and [row['delivery_key'][1] for row in second] == list(IDS)
                    and not {tuple(row['delivery_key']) for row in notices}
                            & {tuple(row['delivery_key']) for row in second},
                    'Campaign runs shared a delivery key')
        restored = json.loads(json.dumps(checkpoint, sort_keys=True))
        require(review_round(fixture, restored, observation) == (restored, []), 'Repeated notice after restore')
        if checkpoint:
            changed = {**observation, 'participants': sorted(
                set(observation['participants']) ^ {'philip_ii_of_france'})}
            try:
                review_round(fixture, restored, changed)
            except ValueError as error:
                require('Changed replay' in str(error), str(error))
            else:
                raise ValueError('Changed replay was accepted')
        else:
            require(not notices, 'Ineligible callback created a notice')

    require(confirmed is not None
            and [row['delivery_key'][1] for row in confirmed] == list(IDS), 'Missing confirmed render')
    output = ['# France’s first played round', '',
              'Review boundary: 1 July 1180 Julian, after one completed round and return of control.', '',
              '## Confirmed notices', '']
    for notice in confirmed:
        event_id = notice['delivery_key'][1]
        require(notice['historical_day'] == events[event_id]['historical_day'], 'Render changed historical day')
        output += [f"### {notice['title']}", '', notice['body'], '', f"`{event_id}`", '']
    output += ['## Synthetic cases', '', '| Observation | Notices |', '|---|---|', *outcome_lines, '',
               'Repeating the same observation after restoring the offline checkpoint rendered no notices. '
               'Changing an accepted observation was refused. The September succession fixture keeps its own review boundary.']
    return '\n'.join(output) + '\n'


def main(repo):
    fixture = json.loads(Path(__file__).with_name('FIXTURE.json').read_bytes())
    verify_design(fixture, read_pinned(repo, fixture))
    print(render_and_check(fixture), end='')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--repo', type=Path, required=True)
    main(cli.parse_args().repo)
