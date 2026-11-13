#!/usr/bin/env python3
"""Review 1180 writing and selection eligibility; optionally stage exclusions.

No native loader, event hook, installation or source overwrite is provided.
Classifications are explicit owner inputs, never inferred from names or holdings.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import uuid

_calendar_spec = importlib.util.spec_from_file_location(
    'dlva_content_review_calendar', Path(__file__).resolve().with_name('campaign_calendar.py'))
calendar = importlib.util.module_from_spec(_calendar_spec)
_calendar_spec.loader.exec_module(calendar)

SCENARIO = 'profiles/1180-observed/payload/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
SECTIONS = ('playable', 'unlockable', 'nonplayable')
CLASSIFICATIONS = {'major', 'minor', None}
SHA_RE = re.compile(r'[0-9a-f]{40}\Z')
TOKEN_RE = re.compile(rb'[a-z][a-z0-9_]*\Z')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def unique_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, f'duplicate JSON key: {key}')
            result[key] = value
        return result
    return json.loads(raw.decode('utf-8-sig'), object_pairs_hook=pairs)


def selector(raw):
    """Parse the three native lists and retain each original line as bytes."""
    lines = raw.splitlines(keepends=True)
    lists = {key: [] for key in SECTIONS}
    entries, ends, seen_sections, current, body_offset = {}, {}, [], None, None
    offset = 0
    for index, line in enumerate(lines):
        token = line.split(b';', 1)[0].strip()
        if current is None and re.match(rb'faction\s+[a-z]', token):
            break
        if token in (s.encode('ascii') for s in SECTIONS):
            key = token.decode('ascii')
            require(current is None and key not in seen_sections, 'duplicate/nested selection list')
            current = key
            seen_sections.append(key)
        elif current is not None:
            if token == b'end':
                ends[current] = index
                if current == 'nonplayable':
                    body_offset = offset + len(line)
                current = None
            elif token:
                require(TOKEN_RE.fullmatch(token), 'invalid actor in selection list')
                actor = token.decode('ascii')
                require(actor not in entries, 'actor appears twice in selection lists: ' + actor)
                lists[current].append(actor)
                entries[actor] = index
        offset += len(line)
    require(seen_sections == list(SECTIONS) and current is None and body_offset is not None,
            'expected exactly playable/unlockable/nonplayable lists in order')
    body = raw[body_offset:]
    actors = re.findall(rb'(?m)^[ \t]*faction[ \t]+([a-z][a-z0-9_]*)[ \t]*,', body)
    actors = [a.decode('ascii') for a in actors]
    require(len(actors) == len(set(actors)), 'duplicate faction body')
    require(set(actors) <= set(entries), 'faction body absent from selection lists')
    require('slave' not in lists['playable'] + lists['unlockable'], 'technical rebel actor selectable')
    return {'lists': lists, 'entries': entries, 'ends': ends, 'lines': lines,
            'body': body, 'body_actors': actors}


def classes_from_owner(document, actors, baseline, faction_source_root=None):
    require(type(document) is dict and type(document.get('schema_version')) is int,
            'unsupported classification version')
    version = document['schema_version']
    fields = {'schema_version', 'campaign_id', 'source_commit', 'owner', 'classes'}
    if version in (2, 3):
        fields.add('faction_ids')
    require(set(document) == fields,
            'classification fields differ from the versioned contract')
    require(version in (1, 2, 3),
            'unsupported classification version')
    require(document['campaign_id'] == 'campaign_1180' and
            document['source_commit'] == baseline and document['owner'] == 'Factions & Personalities',
            'classification campaign, source commit or owner differs')
    values = document['classes']
    require(type(values) is dict, 'classifications must be an object')
    if version in (1, 2, 3):
        # Every authoring epoch is checked against the actual selected receiver.
        spec = importlib.util.spec_from_file_location(
            'dlva_classification_faction_binding', Path(__file__).resolve().with_name('import_registry.py'))
        binding = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(binding)
        root = faction_source_root or Path(__file__).resolve().parents[1]
        is_v2 = type(document.get('faction_ids')) is dict and document['faction_ids'].get('schema') == 'dlva-native-authoring-binding/1'
        require((version == 3) == is_v2, 'Classification version and native epoch binding differ')
        if version != 3:
            binding._require_legacy_receiver(root)
    if version in (2, 3):
        # Authoring IDs are resolved only at this explicitly versioned boundary.
        # Native output and existing v1 artifacts retain their original keys.
        spec = importlib.util.spec_from_file_location(
            'dlva_classification_faction_binding', Path(__file__).resolve().with_name('import_registry.py'))
        binding = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(binding)
        native = binding.native_authoring_ids(list(values), document['faction_ids'],
                                             faction_source_root or Path(__file__).resolve().parents[1])
        values = dict(zip(native, values.values()))
    require(type(values) is dict and set(values) == set(actors),
            'classifications must cover exactly the selected native actor IDs')
    require(all(value is None or type(value) is str and value in CLASSIFICATIONS for value in values.values()),
            'classification must be major, minor or null')
    return dict(values)


def selection_review(parsed, classes):
    selectable = parsed['lists']['playable'] + parsed['lists']['unlockable']
    unknown = sorted(a for a in selectable if classes.get(a) is None)
    minors = sorted(a for a in selectable if classes.get(a) == 'minor')
    return {'current_lists': parsed['lists'],
            'counts': {key: len(value) for key, value in parsed['lists'].items()},
            'faction_body_count': len(parsed['body_actors']),
            'unknown_selectable': unknown, 'minor_selectable': minors,
            'status': 'blocked_unknown_selectable_classes' if unknown else
                      'minor_exclusions_needed' if minors else 'selection_policy_satisfied',
            'can_render_exclusions': not unknown,
            'world_actors_removed': [], 'major_actors_promoted': [],
            'native_selection_observed': False}


def exclude_minors(raw, classes):
    parsed = selector(raw)
    require(type(classes) is dict and set(classes) == set(parsed['entries']),
            'classification actor coverage differs')
    require(all(value is None or type(value) is str and value in CLASSIFICATIONS for value in classes.values()),
            'classification must be major, minor or null')
    review = selection_review(parsed, classes)
    require(review['can_render_exclusions'], 'unclassified selectable actors block rendering')
    removed = set(review['minor_selectable'])
    moved_lines = [parsed['lines'][parsed['entries'][actor]] for actor in
                   parsed['lists']['playable'] + parsed['lists']['unlockable'] if actor in removed]
    removed_indices = {parsed['entries'][actor] for actor in removed}
    output = []
    for index, line in enumerate(parsed['lines']):
        if index == parsed['ends']['nonplayable']:
            output.extend(moved_lines)
        if index not in removed_indices:
            output.append(line)
    result = b''.join(output)
    after = selector(result)
    require(after['body'] == parsed['body'], 'scenario body changed')
    require(set(after['entries']) == set(parsed['entries']), 'world actor set changed')
    for key in ('playable', 'unlockable'):
        require(after['lists'][key] == [a for a in parsed['lists'][key] if a not in removed],
                'unrelated selectable actor changed')
    require(set(after['lists']['nonplayable']) == set(parsed['lists']['nonplayable']) | removed,
            'unexpected nonplayable actor change')
    return result


def inert(record, adapter):
    require(record.get(adapter) is None and record.get('effects') == [],
            'unsupported adapter/effects in writing package')


def writing_review(packet, scenario, catalogue, sources, native_text, review_start, known_actors):
    require(packet['bookmark_id'] == scenario['id'] == 'campaign_1180' and scenario['year'] == 1180,
            'wrong campaign writing package')
    require(packet['opening'] == scenario['opening_message'] and
            packet['event_proposals'] == scenario['campaign_event_proposals'],
            'packet and scenario text differ')
    require(packet['event_ids'] == scenario['event_ids'] and len(set(packet['event_ids'])) == len(packet['event_ids']),
            'chronicle joins differ or repeat')
    policy = packet['selection_policy']
    require(policy == scenario['campaign_selection_policy'] and
            policy['allowed_selectable_classifications'] == ['major'] and
            policy['minor_factions_playable'] is False and policy['minor_factions_unlockable'] is False and
            policy['minor_factions_remain_world_actors'] is True, 'minor selection policy differs')
    for row in [scenario['opening_message'], *scenario['campaign_event_proposals']]:
        inert(row, 'native_adapter')
    event_map = {row['id']: row for row in catalogue}
    source_ids = {row['id'] for row in sources}
    require(len(event_map) == len(catalogue) and len(source_ids) == len(sources), 'duplicate event/source identity')
    events = []
    for eid in packet['event_ids']:
        require(eid in event_map, 'missing chronicle: ' + eid)
        row = event_map[eid]
        require(row['kind'] == 'historical_context' and row['bookmark_ids'] == ['campaign_1180'],
                'wrong chronicle kind or bookmark')
        require(row['player_text']['presentation'] ==
                'optional_historical_chronicle_not_unconditional_world_state_news',
                'chronicle must remain distinct from world-state news')
        execution = row['execution']
        inert(execution, 'adapter')
        require(execution['pre_start'] == 'context_only' and execution['on_boundary'] == 'review_only' and
                execution['missing_actor'] == 'block_gameplay_allow_context' and
                execution['persistent_state'] == 'requires_verified_save_reload_adapter',
                'chronicle execution guards changed')
        require(set(row['source_ids']) <= source_ids and bool(row['source_ids']), 'missing chronicle source')
        require(set(row['actor_ids']) <= set(known_actors), 'chronicle actor absent from selected scenario')
        events.append({'id': eid, 'date': row['date'], 'ordering': row['ordering']})
    require(native_text.startswith(b'\xff\xfe'), 'expected UTF-16LE native description source')
    text = native_text[2:].decode('utf-16-le')
    descriptions, actor_ids, keys = [], set(), set()
    for row in packet['descriptions']:
        actor, key = row['actor_id'], row['localization_key']
        require(key.startswith('IMPERIAL_CAMPAIGN_') and key.endswith('_DESCR'),
                'description must bind an existing campaign description key')
        require(actor not in actor_ids and key not in keys, 'duplicate description actor/key')
        actor_ids.add(actor)
        keys.add(key)
        require(set(row['source_ids']) <= source_ids and bool(row['source_ids']), 'missing description source')
        matches = re.findall(r'(?m)^\{' + re.escape(key) + r'\}[ \t]*([^\r\n]*)', text)
        require(len(matches) == 1, 'missing/duplicate native description key: ' + key)
        descriptions.append({'actor_id': actor, 'localization_key': key,
                             'matches_authored_body': matches[0].replace(r'\n', '\n') == row['body']})
    events.sort(key=lambda row: (row['date']['earliest'], row['ordering'], row['id']))
    windows = [calendar.event_review(row, review_start) for row in events]
    return {'description_count': len(descriptions), 'descriptions': descriptions,
            'stale_native_description_count': sum(not r['matches_authored_body'] for r in descriptions),
            'opening_count': 1, 'choice_draft_count': len(scenario['campaign_event_proposals']),
            'chronicle_count': len(events), 'chronicle_windows': windows,
            'executable_events': 0, 'native_events_activated': False,
            'strings_bin_compiled': False, 'native_description_display_observed': False}


def require_legacy_source(root):
    spec = importlib.util.spec_from_file_location('dlva_selected_epoch_registry', Path(__file__).with_name('import_registry.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module._require_legacy_receiver(root)


def review(root, baseline, class_document=None, review_start=None, scenario_path=None):
    require(type(baseline) is str and SHA_RE.fullmatch(baseline), 'full lowercase source commit required')
    root = Path(root)
    if class_document is not None and class_document.get('schema_version') == 3:
        require(scenario_path is not None, 'Native v3 review requires an explicit migrated scenario source')
    else:
        require_legacy_source(root)
    paths = [SCENARIO, 'campaigns/writing/1180-first-batch.json', 'campaigns/scenarios/campaign_1180.json',
             'campaigns/events/catalogue.json', 'campaigns/events/sources.json',
             'data/text/campaign_descriptions.txt', 'config/campaign-bookmarks.json']
    if scenario_path is not None:
        paths[0] = str(scenario_path)
    raw = {path: (root / path).read_bytes() for path in paths}
    parsed = selector(raw[paths[0]])
    classes = {actor: None for actor in parsed['entries']}
    if class_document is not None:
        classes = classes_from_owner(class_document, parsed['entries'], baseline, faction_source_root=root)
    packet, scenario, catalogue, sources = [unique_json(raw[path]) for path in paths[1:5]]
    require({row['actor_id'] for row in packet['descriptions']} <= set(parsed['entries']),
            'description actor absent from selected scenario')
    years = [row['year'] for row in unique_json(raw[paths[6]])['selected_bookmarks']]
    require(years == [1060, 1100, 1180, 1225, 1280, 1330, 1380, 1428, 1444], 'selected schedule differs')
    if review_start is not None:
        calendar.date_label(review_start)
        require(review_start.startswith('1180-'), 'review date must be in 1180')
    writing = writing_review(packet, scenario, catalogue, sources, raw[paths[5]], review_start, parsed['entries'])
    native_scale = re.findall(rb'(?m)^timescale[ \t]+([^\r\n;]+)', raw[paths[0]])
    require(len(native_scale) == 1, 'missing/duplicate fixture timescale')
    native_scale = native_scale[0].decode('ascii').strip()
    try:
        matches = Decimal(native_scale) == Decimal('0.25')
    except InvalidOperation as exc:
        raise ValueError('invalid native fixture timescale') from exc
    selection = selection_review(parsed, classes)
    holds = []
    if selection['status'] != 'selection_policy_satisfied':
        holds.append(selection['status'])
    if writing['stale_native_description_count']:
        holds.append('native_description_bodies_differ_from_authored_packet')
    if not matches:
        holds.append('native_fixture_calendar_differs_from_quarterly_design')
    return {'schema': 'dlva-1180-campaign-content-review/1', 'baseline_commit': baseline,
            'scope': 'selected campaign text and selector inputs; not whole-build qualification',
            'inputs': {path: digest(value) for path, value in raw.items()},
            'implementation': {'review_tool': digest(Path(__file__).read_bytes()),
                               'calendar_module': digest(Path(calendar.__file__).read_bytes())},
            'selection': selection, 'writing': writing,
            'classification_input': 'caller_supplied_owner_artifact_not_independently_verified'
                                    if class_document is not None else 'not_supplied_no_classifications_inferred',
            'classification_request': {'schema_version': 1, 'campaign_id': 'campaign_1180',
                                       'source_commit': baseline, 'owner': 'Factions & Personalities',
                                       'classes': dict(sorted(classes.items()))},
            'calendar': {'requested_turns_per_year': 4, 'native_fixture_timescale': native_scale,
                         'matches_requested_design': matches, 'review_start': review_start,
                         'review_start_is_official_date': False, 'native_clock_changed': False,
                         'm2ex_mapping_observed': False},
            'holds': holds, 'content_bindings_satisfied': not holds,
            'native_runtime': 'UNRUN', 'native_activated': False}


def new_file(path, raw):
    path = Path(path)
    require(path.parent.is_dir() and not path.exists(), 'existing parent and new output file required')
    with path.open('xb') as stream:
        written = stream.write(raw)
        require(type(written) is int and written == len(raw), 'short output write: ' + str(path))
        stream.flush()
    emitted = path.read_bytes()
    require(emitted == raw, 'output readback differs: ' + str(path))
    return emitted


def commit_report_stage(pending, path):
    """No-replace publication: Windows rename; POSIX hard link, no retry fallback."""
    if os.name == 'nt':
        os.rename(pending, path)
    else:
        os.link(pending, path)


def publish_report(path, raw):
    """Publish verified bytes atomically without replacing an existing report.

    An adjacent .pending file is retained on failure. Windows no-replace rename
    or POSIX hard link publishes verified bytes without another byte write.
    There is no copy fallback; unsupported publication fails closed.
    """
    path = Path(path)
    require(path.parent.is_dir() and not path.exists(), 'existing parent and new output file required')
    pending = path.with_name('.' + path.name + '.' + uuid.uuid4().hex + '.pending')
    try:
        new_file(pending, raw)
        commit_report_stage(pending, path)
    except (ValueError, OSError) as exc:
        raise ValueError('report not published; inspect retained staging file ' + str(pending) + ': ' + str(exc)) from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--baseline-commit', required=True)
    parser.add_argument('--classifications', type=Path)
    parser.add_argument('--classifications-sha256')
    parser.add_argument('--review-start')
    parser.add_argument('--scenario-source', type=Path, help='Explicit migrated scenario for v3 native identity review')
    parser.add_argument('--report-new', type=Path, required=True)
    parser.add_argument('--selector-new', type=Path)
    args = parser.parse_args(argv)
    try:
        class_document, class_receipt = None, None
        require(bool(args.classifications) == bool(args.classifications_sha256),
                'classification path and expected SHA256 must be supplied together')
        if args.classifications:
            payload = args.classifications.read_bytes()
            class_receipt = digest(payload)
            require(class_receipt['sha256'] == args.classifications_sha256, 'classification SHA256 differs')
            class_document = unique_json(payload)
        result = review(args.root, args.baseline_commit, class_document, args.review_start, args.scenario_source)
        result['classification_receipt'] = class_receipt
        staged = None
        if args.selector_new:
            require(class_document is not None, 'owner classifications required for selector output')
            scenario_bytes = (args.root / SCENARIO).read_bytes()
            require(digest(scenario_bytes) == result['inputs'][SCENARIO], 'scenario changed during review')
            staged = exclude_minors(scenario_bytes, result['classification_request']['classes'])
        outputs = [args.report_new] + ([args.selector_new] if args.selector_new else [])
        resolved = [p.resolve() for p in outputs]
        require(len(resolved) == len(set(resolved)), 'output files must differ')
        for path in outputs:
            require(path.parent.is_dir() and not path.exists(), 'existing parent and new output file required')
        if staged is not None:
            emitted = new_file(args.selector_new, staged)
            require(selector(emitted)['body'] == selector(scenario_bytes)['body'],
                    'emitted scenario body differs')
            result['staged_selector'] = {**digest(emitted), 'bytes_verified': True,
                                         'scenario_body_preserved': True,
                                         'source_overwritten': False, 'native_activated': False}
        result['output_commit_protocol'] = 'selector_readback_then_verified_report_stage_then_atomic_no_replace_publish'
        publish_report(args.report_new, (json.dumps(result, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))
        print(json.dumps({'status': 'content_bindings_satisfied' if not result['holds'] else 'held',
                          'holds': result['holds'], 'native_runtime': 'UNRUN'}))
        return 0 if not result['holds'] else 2
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print('Campaign content review failed: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
