"""Render one synthetic Novgorod sequence using the exact Alpha 1.2 ledger."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from types import ModuleType


BASE = '3db56112a1b73793b1227be3d54a77dff6c9a70d'
TREE = '2c992f72a8ad748f32cfd91737cb082cb290bd42'
SYSTEMS = 'preview/systems/novgorod-round-ledger-v1/ledger.py'
CALENDAR = 'preview/systems/fixed-quarter-calendar-v1/fixed_quarter_calendar.py'
CAMPAIGNS = 'reports/dlva-cycle2/campaigns-novgorod/'
FACTIONS = 'reports/dlva-cycle2/factions-novgorod-actor-binding-v1/PREVIEW.json'
SCENE = 'authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
PROVIDERS = 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(body):
    return {'bytes': len(body), 'sha256': sha256(body).hexdigest()}


def pinned_sources(repo, scenario):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])
    baseline = scenario['baseline']
    require((baseline['commit'], baseline['tree']) == (BASE, TREE), 'Scenario baseline drift')
    require(git('rev-parse', BASE + '^{tree}').decode().strip() == TREE, 'Wrong source tree')
    result = {}
    for path, expected in scenario['source_pins'].items():
        body = git('show', f'{BASE}:{path}')
        require(pin(body) == expected, f'Source pin differs: {path}')
        result[path] = body
    return result


def load_reviewed_module(name, path, source):
    module = ModuleType(name)
    sys.modules[name] = module
    try:
        exec(compile(source[path], path, 'exec'), module.__dict__)
    finally:
        del sys.modules[name]
    return module


def verify_source_controls(scenario, source, systems, calendar, manifest, text):
    draft = manifest['bookmark_design']
    design = scenario['design']
    require(design == {'opening': '1180-04-14', 'calendar': 'Julian', 'season': 'Spring'}
            and design['opening'] == draft['opening'] == calendar.OPENING
            and draft['calendar'] == design['calendar']
            and systems.CALENDAR == 'april-14-1180-julian-preview',
            'April design differs')
    scene = source[SCENE]
    control = scenario['live_scene_control']
    for field in ('start_date', 'timescale'):
        values = re.findall(rb'^' + field.encode() + rb'[ \t]+([^\r\n]+)', scene, re.M)
        require(values == [control[field].encode()], f'Unexpected live {field}')
    faction = json.loads(source[FACTIONS])
    carrier = faction['frozen_carrier']
    offset = carrier['byte_offset']
    actor = scene[offset:offset + carrier['actor_span']['bytes']]
    require(carrier['name'] == control['novgorod_placeholder'] == 'Aleksandr'
            and actor.startswith(b'character\tAleksandr, named character, male, leader,')
            and pin(actor) == carrier['actor_span'] and carrier['historical_identity'] is None
            and all(person['native_actor_handle'] is None for person in faction['people']),
            'Live carrier or actor binding differs')
    require(manifest['native']['active'] is False
            and manifest['native']['actor_bindings'] is None
            and manifest['logical_ids']['native_localization_keys'] is None,
            'Notice binding unexpectedly active')
    policy = manifest['prospective_notice_policy']
    audience = scenario['synthetic_notice_audience']
    require(set(policy['common_required_true']) ==
            set(audience) | {'notice_not_previously_delivered_in_this_run'}
            and all(value is True for value in audience.values())
            and policy['deduplication_identity'] == ['campaign_run_id', 'event_id']
            and policy['effects'] == [], 'Synthetic render assumptions differ')

    rules = (*systems.RULES, systems.CIVIC)
    rows = manifest['events']
    events = {row['id']: row for row in rows}
    require(tuple(events) == tuple(rule.event_id for rule in rules)
            and len(events) == len(rows) == 4
            and text['locale'] == 'en' and set(text['notices']) == set(events),
            'Manifest, text and Systems IDs differ')
    for rule in rules:
        row = events[rule.event_id]
        anchor = row['anchor']
        require(row['historical']['date'] == rule.historical_day
                and anchor['played_interval'] == rule.earliest_round,
                f'Date or earliest round differs: {rule.event_id}')
        if rule.earliest_round is not None:
            require(calendar.date_for_index(rule.earliest_round) == anchor['review_boundary']
                    and calendar.index_containing_date(rule.historical_day) + 1 == rule.earliest_round,
                    f'Date is outside its review interval: {rule.event_id}')
        else:
            require(anchor['review_boundary'] is None, 'Undated event acquired a boundary')
    return events


def run(scenario, source):
    systems = load_reviewed_module('alpha12_novgorod_ledger', SYSTEMS, source)
    calendar = load_reviewed_module('alpha12_quarter_calendar', CALENDAR, source)
    manifest = json.loads(source[CAMPAIGNS + 'events.json'])
    text = json.loads(source[CAMPAIGNS + manifest['text_file']])
    manifest_events = verify_source_controls(scenario, source, systems, calendar, manifest, text)

    campaign = scenario['campaign_run_id']
    starting_state = systems.start(campaign)
    require(not starting_state.events and starting_state.completed_round == 0, 'Opening delivered a notice')
    state = starting_state
    trace = []
    rendered = []
    controls = scenario['replay_controls']
    callbacks = {}

    def observation(spec):
        gates = systems.Gates(*spec['gates'])
        require(list(gates.__dataclass_fields__) == scenario['gate_order'], 'Gate field order differs')
        return systems.CompletedRound(campaign, spec['number'], spec['whole_round_complete'],
                                      spec['free_control_returned'], gates)

    def refused(label, spec, expected_error):
        before = systems.save(state)
        try:
            systems.observe(state, observation(spec))
        except ValueError as err:
            require(str(err) == expected_error, f'Unexpected refusal: {err}')
        else:
            raise ValueError(f'Expected refusal: {label}')
        require(systems.save(state) == before, 'Refusal changed checkpoint bytes')
        trace.append({'action': label, 'reason': expected_error, 'new_notices': []})

    refused('incomplete_callback_refused', controls['refuse_round_1_without_free_control'],
            'Whole-round completion and return of control are required')
    for spec in scenario['rounds']:
        number = spec['number']
        callback = observation(spec)
        callbacks[number] = callback
        confirmed = {event.event_id for event in state.events}
        state, events = systems.observe(state, callback)
        require([event.event_id for event in events] == spec['expect_new_notice_ids'],
                f'Unexpected ledger delta in round {number}')
        outputs = []
        for event in events:
            event_id = event.event_id
            row = manifest_events[event_id]
            require(event_id not in confirmed
                    and set(row['requires_confirmed_events']) <= confirmed
                    and event.delivery_key == (campaign, event_id)
                    and event.historical_day == row['historical']['date'],
                    f'Cannot render incompatible event: {event_id}')
            confirmed.add(event_id)
            outputs.append({
                'event_id': event_id, 'delivery_key': list(event.delivery_key),
                'historical_day_julian': event.historical_day,
                'observed_round': event.observed_round,
                'rendered_notice': text['notices'][event_id],
            })
        rendered.extend(outputs)
        trace.append({
            'action': 'observe_completed_round', 'number': number,
            'preview_round_boundary': calendar.date_for_index(number),
            'gates': list(callback.gates.values()), 'new_notices': outputs,
        })
        if number not in controls['checkpoint_restore_after_rounds']:
            continue
        checkpoint = systems.save(state)
        restored = systems.restore(checkpoint, expected_campaign_id=campaign)
        require(restored == state and systems.save(restored) == checkpoint,
                'Restore changed history or checkpoint bytes')
        state = restored
        duplicates = (controls['replay_historical_rounds_after_round_4_restore']
                      if number == 4 else [number])
        for duplicate in duplicates:
            replayed, emitted = systems.observe(state, callbacks[duplicate])
            require(replayed is state and not emitted, f'Reload replayed round {duplicate}')
        trace.append({
            'action': 'restore_and_replay_callbacks', 'restored_round': number,
            'checkpoint': pin(checkpoint),
            'checkpoint_utf8': checkpoint.decode('utf-8'),
            'identical_callbacks_replayed': duplicates, 'new_notices': [],
        })
        if number == 4:
            refused('changed_replay_refused', controls['refuse_changed_round_4_after_restore'],
                    'Replay conflicts with the recorded round gates')

    require(len(rendered) == len(state.events) == len(manifest_events) == 4
            and len({tuple(row['delivery_key']) for row in rendered}) == 4
            and state.completed_round == 5, 'Missing or repeated notice')
    return {
        'status': 'PASS_OFFLINE_RENDERED_REPLAY_NATIVE_HELD',
        'baseline': scenario['baseline'], 'source_pins': scenario['source_pins'],
        'campaign_run_id': campaign, 'design': scenario['design'],
        'live_scene_control': scenario['live_scene_control'],
        'synthetic_notice_audience': scenario['synthetic_notice_audience'],
        'native_inputs': len(json.loads(source['CURRENT-SOURCE-BASELINE.json'])['active_authoring_data']),
        'provider_routes': len(json.loads(source[PROVIDERS])['targets']),
        'trace': trace, 'total_rendered_notices': len(rendered),
        'native_delivery_tested': False,
    }


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--repo', type=Path, required=True)
    args = cli.parse_args()
    scenario = json.loads(Path(__file__).with_name('SCENARIO.json').read_bytes())
    print(json.dumps(run(scenario, pinned_sources(args.repo, scenario)), indent=2, ensure_ascii=False))
