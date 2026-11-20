"""Render April Byzantine review copy with the accepted Cycle 4 classifier."""
import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess


BASE = '49ab5592fd28680e5391c82275154d2b5c074fe4'
TREE = '441414e451b66f2dcba57894aff4399f6db7893c'
CYCLE4 = 'reports/dlva-cycle4/campaigns-byzantine-transition-v1/'
HOUSEHOLD = 'reports/dlva-cycle4/factions-byzantine-household-v1/FEASIBILITY.json'
SCENE = 'authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
PROVIDERS = 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'
IDS = ('byzantium.manuel_i_death', 'byzantium.alexios_ii_succession',
       'byzantium.maria_of_antioch_regency')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_pinned(repo, draft):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])

    base = draft['baseline']
    require((base['commit'], base['tree']) == (BASE, TREE)
            and git('rev-parse', BASE + '^{tree}').decode().strip() == TREE,
            'Wrong Alpha 1.4 parent')
    result = {}
    for path, expected in draft['git_input_pins'].items():
        body = git('show', f'{BASE}:{path}')
        require({'bytes': len(body), 'sha256': sha256(body).hexdigest()} == expected,
                f'Git input pin mismatch: {path}')
        result[path] = body
    return result


def check_copy(draft, fixture):
    native = draft['native']
    require(native['execute'] is False and native['effects'] == []
            and all(value is None for key, value in native.items() if key not in ('execute', 'effects'))
            and fixture['native']['execute'] is False and fixture['native']['writes'] == [],
            'Native route unexpectedly active')
    rows = fixture['transitions']
    require(tuple(row['id'] for row in rows) == IDS == tuple(draft['notices']),
            'Notice IDs differ from the Cycle 4 dependency chain')
    opening = fixture['april_design']
    selector = draft['selector']
    evidence = draft['opening_evidence']
    require(opening['opening'] == '1180-04-14' and opening['date_convention'] == 'Julian'
            and opening['manuel_alive'] is True and opening['post_manuel_regency_at_opening'] is False
            and evidence['senior_emperor'] == opening['historical_senior_emperor'] == 'manuel_i_komnenos'
            and selector['subtitle'] == 'Spring 1180 · 14 April 1180 (Julian)'
            and evidence['maria_opening_regent'] is False
            and all(phrase in selector['body'] for phrase in (
                'Manuel I Komnenos governs', 'junior co-emperor', 'designated heir', 'about ten'))
            and all(phrase not in selector['body'].casefold() for phrase in ('regent', 'regency', 'crowned')),
            'Opening status or narrative differs')
    require(evidence['junior_co_emperor_and_designated_heir'] == 'alexios_ii_komnenos'
            and evidence['separate_adult_protosebastos'] == 'alexios_komnenos_protosebastos'
            and evidence['separate_frozen_scene_actor'] == 'Aleksios, general, age 20',
            'Historical and source identities are merged')
    require(evidence['preferred_birth_window'] == 'September 1169'
            and evidence['preferred_opening_age'] == 10
            and evidence['alternative_birth_year'] == 1168
            and evidence['alternative_opening_age'] == 11
            and evidence['exact_birth_date'] is None,
            'Age uncertainty was removed')
    require(evidence['blachernai_oath_day_in_choniates_edition'] == '1171-03-24'
            and evidence['oath_is_coronation'] is False
            and evidence['crowned_person_in_later_hungarian_passage'] == 'Béla III of Hungary'
            and evidence['exact_junior_coronation_day'] is None,
            'Oath or coronation evidence overstated')

    require(rows[0]['historical']['date'] == '1180-09-24'
            and rows[0]['proposal']['candidate_review_boundary'] == '1180-10-01'
            and rows[0]['proposal']['earliest_played_round'] == 2,
            'Inherited death timing differs')
    for row, known_day in zip(rows, ('24 September 1180', None, None), strict=True):
        notice = draft['notices'][row['id']]
        require(notice['title'] and notice['body'], 'Empty notice')
        visible_dates = re.findall(r'\b\d{1,2} [A-Z][a-z]+ \d{4}\b', notice['title'] + ' ' + notice['body'])
        require(visible_dates == ([known_day] if known_day else []), 'Unsupported notice day')
        if known_day is None:
            require(row['historical']['date'] is None and row['proposal']['mode'] == 'confirmation_only'
                    and row['proposal']['candidate_review_boundary'] is None
                    and row['proposal']['earliest_played_round'] is None,
                    'Inherited undated transition acquired a schedule')
    regency = draft['notices'][IDS[2]]['body']
    require(all(phrase in regency for phrase in ('Maria of Antioch', 'her son, Emperor Alexios II',
                                                  'protosebastos Alexios Komnenos', 'nephew')),
            'Regency copy lost distinct roles')


def render(draft, fixture, classify):
    cases = []
    rows = fixture['transitions']
    for case in fixture['scenarios']:
        decisions = classify(rows, case)
        require(decisions == case['expect'], f"Cycle 4 disposition differs: {case['name']}")
        shown = [row['id'] for row, state in zip(rows, decisions, strict=True) if state == 'ELIGIBLE_FOR_REVIEW']
        cases.append((case['name'], case['completed_rounds'], decisions, shown))

    confirmed, = (shown for name, _, _, shown in cases
                  if name == 'distinct_confirmations_can_be_reviewed_in_one_round')
    require(len(cases) == 9 and confirmed == list(IDS), 'Missing fully confirmed render')
    selector = draft['selector']
    out = ['# April 1180 Byzantine opening and notice preview', '', '## Campaign selection',
           '', f"### {selector['title']}", '', selector['subtitle'], '', selector['body'], '',
           '## Notices in the compatible, fully confirmed case', '']
    for event_id in confirmed:
        notice = draft['notices'][event_id]
        out += [f"### {notice['title']}", '', notice['body'], '', f'`{event_id}`', '']
    out += ['## Offline timing and refusal checks', '',
            'Manuel’s death is dated 24 September 1180 in the historical evidence. '
            'The 1 October boundary marks the earliest review point after two completed rounds. '
            'The succession and regency have separate confirmation requirements and no assigned day or round.', '',
            '| Cycle 4 case | Completed rounds | Death | Succession | Regency | Notices rendered |',
            '|---|---:|---|---|---|---|']
    for name, count, states, shown in cases:
        outcomes = ' | '.join(states)
        titles = ', '.join(draft['notices'][event_id]['title'] for event_id in shown) or 'None'
        out.append(f'| {name.replace("_", " ")} | {count} | {outcomes} | {titles} |')
    out += ['', 'Offline preview. The live Summer 1180 selector, dates, actors, localization, and effects remain unchanged.']
    return '\n'.join(out) + '\n'


def main(repo):
    draft = json.loads(Path(__file__).with_name('COPY.json').read_bytes())
    sources = read_pinned(repo, draft)
    fixture = json.loads(sources[CYCLE4 + 'FIXTURE.json'])
    scene = sources[SCENE]
    household = json.loads(sources[HOUSEHOLD])
    require(household['design_opening'] == '1180-04-14 Julian'
            and household['source_opening'] == 'Summer 1180 / timescale 0.50'
            and household['native_succession'] is None and household['event_component'] is None
            and household['active_edits'] == 0, 'Household source became active')
    require(b'\nstart_date 1180 summer\n' in scene and b'\ntimescale 0.50\n' in scene
            and fixture['frozen_scene']['separate_adult_general'] == 'Aleksios'
            and len(json.loads(sources['CURRENT-SOURCE-BASELINE.json'])['active_authoring_data']) == 414
            and len(json.loads(sources[PROVIDERS])['targets']) == 40,
            'Frozen active source scope differs')
    review = {}
    path = CYCLE4 + 'verify_fixture.py'
    exec(compile(sources[path], path, 'exec'), review)
    check_copy(draft, fixture)

    def refuses(label, mutate, expected):
        changed = copy.deepcopy(draft)
        mutate(changed)
        try:
            check_copy(changed, fixture)
        except ValueError as error:
            require(expected in str(error), f'{label}: {error}')
        else:
            raise ValueError(f'Accepted {label}')

    refuses('native promotion', lambda d: d['native'].update(execute=True), 'Native route')
    refuses('unknown ID', lambda d: d['notices'].update(unreviewed_event={}), 'Notice IDs')
    refuses('opening regency', lambda d: d['opening_evidence'].update(maria_opening_regent=True),
            'Opening status')
    refuses('unqualified birth date', lambda d: d['opening_evidence'].update(exact_birth_date='1169-09-14'),
            'Age uncertainty')
    refuses('oath promoted to coronation', lambda d: d['opening_evidence'].update(oath_is_coronation=True),
            'Oath or coronation')
    refuses('adviser merged with successor', lambda d: d['opening_evidence'].update(
        separate_adult_protosebastos='alexios_ii_komnenos'), 'identities are merged')
    refuses('invented regency day', lambda d: d['notices'][IDS[2]].update(body='Regency begins 1 October 1180.'),
            'Unsupported notice day')
    print(render(draft, fixture, review['classify']), end='')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--repo', type=Path, required=True)
    main(cli.parse_args().repo)
