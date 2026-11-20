"""Render the held France succession notice against pinned offline contracts."""
import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

BASE = '2cf38d1af78cb5a83d06d66503b9d136df51a71a'
TREE = 'dcbb23f308f1da0cdbd2286f4d548a2b0673a68c'
CALENDAR = 'preview/systems/fixed-quarter-calendar-v1/fixed_quarter_calendar.py'
CONTRACT = 'preview/systems/fixed-quarter-calendar-v1/CONTRACT.json'
CLASSIFIER = 'reports/dlva-cycle4/campaigns-byzantine-transition-v1/verify_fixture.py'
SCENE = 'authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
PROVIDERS = 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'
IDS = ('france.louis_vii_death', 'france.philip_ii_sole_kingship')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_pinned(repo, fixture):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])
    base = fixture['baseline']
    require((base['commit'], base['tree']) == (BASE, TREE)
            and git('rev-parse', BASE + '^{tree}').decode().strip() == TREE, 'Wrong Alpha 1.5 source')
    inputs = {}
    for name, expected in fixture['inputs'].items():
        body = git('show', f'{BASE}:{name}')
        require({'bytes': len(body), 'sha256': sha256(body).hexdigest()} == expected,
                f'Source pin mismatch: {name}')
        inputs[name] = body
    return inputs


def verify_scene(fixture, inputs):
    scene = inputs[SCENE]
    control = fixture['frozen_scene']
    require(b'\nstart_date 1180 summer\n' in scene and b'\ntimescale 0.50\n' in scene
            and (control['start_date'], control['timescale'], control['faction'])
            == ('1180 summer', '0.50', 'france'), 'Frozen scene epoch differs')
    faction = re.search(rb'^faction[ \t]+france,[^\r\n]+\n', scene, re.M)
    require(faction is not None, 'France faction missing')
    later = re.search(rb'^faction[ \t]+[a-z0-9_]+,', scene[faction.end():], re.M)
    require(later is not None, 'France section end missing')
    section = scene[faction.end():faction.end()+later.start()]
    leaders = list(re.finditer(rb'^character[ \t]+[^\r\n]*, leader,[^\r\n]*', section, re.M))
    require(len(leaders) == 1 and leaders[0][0].decode() == control['sole_leader_header']
            and leaders[0][0].startswith(b'character\tAlain,')
            and scene.count(b'\n', 0, faction.end()+leaders[0].start())+1 == control['line'],
            'Frozen France leader differs')
    require(control['louis_vii_actor_binding'] is None and control['philip_ii_actor_binding'] is None,
            'Native actor binding introduced')
    require(len(json.loads(inputs['CURRENT-SOURCE-BASELINE.json'])['active_authoring_data']) == 414
            and len(json.loads(inputs[PROVIDERS])['targets']) == 40, 'Frozen native scope differs')


def verify_design(fixture, calendar, contract):
    native = fixture['native']
    require(native['execute'] is False and native['writes'] == []
            and all(v is None for k, v in native.items() if k not in ('execute', 'writes')),
            'Native route unexpectedly active')
    opening = fixture['opening']
    require(opening['date'] == calendar['OPENING'] == contract['opening'] == '1180-04-14'
            and opening['calendar'] == 'Julian' and opening['design_label'] == 'Spring 1180'
            and opening['louis_vii']['alive'] is True
            and opening['philip_ii'] == {
                'title': 'Already crowned king alongside his father', 'coronation': '1179-11-01'},
            'Opening chronology differs')
    death, sole = rows = fixture['events']
    require(tuple(row['id'] for row in rows) == IDS
            and death['after_confirmed'] == [] and sole['after_confirmed'] == [IDS[0]],
            'Succession dependencies differ')
    candidates = death['historical']['candidates']
    require(candidates == ['1180-09-18', '1180-09-19']
            and death['historical']['preferred_candidate'] == candidates[0]
            and death['historical']['date'] is None and death['historical']['precision'] == 'disputed_day',
            'Disputed date collapsed')
    rounds = [calendar['index_containing_date'](day)+1 for day in candidates]
    require(rounds == [2, 2] and death['proposal'] == {
        'earliest_played_round': 2, 'review_boundary': '1180-10-01', 'effect': None}
        and calendar['date_for_index'](2) == contract['boundaries']['2'] == '1180-10-01',
        'Review boundary differs')
    require(sole['historical'] == {'date': None, 'precision': 'relative_to_death'}
            and sole['proposal'] == {'earliest_played_round': None, 'review_boundary': None, 'effect': None},
            'Invented second date or native effect')
    notice = fixture['notice']
    require(notice['event_id'] == IDS[1] and 'crowned during his father’s lifetime' in notice['body']
            and not re.search(r'\b\d{1,2} [A-Z][a-z]+ \d{4}\b', notice['title']+' '+notice['body']),
            'Notice assigns a day or misstates prior crowning')
    alternate = fixture['alternate_outcome']
    require(alternate['case'] == 'philip_predeceases_louis' and alternate['notice'] == 'SUPPRESS'
            and alternate['new_ruler'] is None and alternate['effects'] == [], 'Forced alternate outcome')


def render(fixture, classify):
    rows = fixture['events']
    notice = fixture['notice']
    output = ['# France in Spring 1180', '',
              '## 14 April opening', '',
              'Louis VII is alive. Philip II already holds the royal title, having been crowned on '
              '1 November 1179 during his father’s lifetime.', '',
              '## Historical transition', '',
              'Louis VII’s death is reported as 18 or 19 September 1180. Both dates fall in the '
              'second played interval. From 1 October the death can be reviewed with compatible '
              'confirmation. The transition to Philip’s sole kingship requires its own confirmation.', '',
              '## Scenario notice', '', f"### {notice['title']}", '', notice['body'], '',
              '## Synthetic outcomes', '',
              '| Scenario | Completed rounds | Death | Sole kingship | Notice |',
              '|---|---:|---|---|---|']
    scenarios = fixture['scenarios']
    require(len(scenarios) == 8
            and len({test['name'] for test in scenarios}) == 8, 'Unexpected scenario set')
    displayed = []
    for test in scenarios:
        states = classify(rows, test)
        show = states[1] == 'ELIGIBLE_FOR_REVIEW'
        require(states == test['expect'] and show is test['expect_notice'],
                f"Scenario differed: {test['name']}")
        if show:
            displayed.append(test['name'])
        output.append(f"| {test['name'].replace('_', ' ')} | {test['completed_rounds']} | "
                      f"{states[0]} | {states[1]} | {notice['title'] if show else 'None'} |")
    require(displayed == ['compatible_sole_kingship_round_two', 'late_compatible_sole_kingship'],
            'Notice escaped the two compatible cases')
    output += ['', 'If Philip predeceases Louis, the historical notice is suppressed. '
               'The review proposes no replacement ruler or campaign effect.', '']
    return '\n'.join(output)


def main(repo):
    fixture = json.loads(Path(__file__).with_name('FIXTURE.json').read_bytes())
    inputs = read_pinned(repo, fixture)
    calendar, review = {}, {}
    exec(compile(inputs[CALENDAR], CALENDAR, 'exec'), calendar)
    exec(compile(inputs[CLASSIFIER], CLASSIFIER, 'exec'), review)
    contract = json.loads(inputs[CONTRACT])
    require(not any(contract['native_effects'].values()), 'Calendar unexpectedly active')
    verify_scene(fixture, inputs)
    verify_design(fixture, calendar, contract)

    def refuses(mutate, expected):
        changed = copy.deepcopy(fixture)
        mutate(changed)
        try:
            verify_design(changed, calendar, contract)
        except ValueError as error:
            require(expected in str(error), f'Wrong refusal: {error}')
        else:
            raise ValueError(f'Failed to refuse: {expected}')

    refuses(lambda f: f['opening']['philip_ii'].update(coronation='1180-10-01'), 'Opening chronology')
    refuses(lambda f: f['events'][0]['historical'].update(date='1180-09-18'), 'Disputed date')
    refuses(lambda f: f['events'][0]['proposal'].update(earliest_played_round=1), 'Review boundary')
    refuses(lambda f: f['events'][1].update(after_confirmed=[]), 'Succession dependencies')
    refuses(lambda f: f['notice'].update(body=f['notice']['body']+' 18 September 1180.'),
            'Notice assigns a day')
    refuses(lambda f: f['alternate_outcome'].update(new_ruler='alain'), 'Forced alternate')
    refuses(lambda f: f['native'].update(actor_or_leader_binding='alain'), 'Native route')
    print(render(fixture, review['classify']), end='')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--repo', type=Path, required=True)
    main(cli.parse_args().repo)
