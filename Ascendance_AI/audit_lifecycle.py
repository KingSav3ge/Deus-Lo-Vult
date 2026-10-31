"""Audit source actor/leader bindings without changing or running native data.

Only the two declared scenario files are searched for starting-character and
relationship records. Their contents cannot establish the engine's succession
capabilities or explain a native crash. The published inventory is compared,
never rewritten. Only the overlay inputs actually read are hash-checked.
"""
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from verify_runtime_source import active_lines, parse_factions, parse_scenario
from prepare_faction_status_experiment import plain_path, unique_object

EDITOR = 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt'
RUNTIME = 'runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
CANONICAL_FACTIONS = 'data/descr_sm_factions.txt'
EFFECTIVE_FACTIONS = 'runtime-overlay/files/data/descr_sm_factions.txt'
PUBLISHED = 'reports/coordinator/runtime-source-preflight.json'
INPUTS = (
    'CURRENT-BUILD.json', 'FACTION-ROSTER.csv',
    'runtime-overlay/OVERLAY.json', EDITOR, RUNTIME,
    CANONICAL_FACTIONS, EFFECTIVE_FACTIONS,
    'Ascendance_AI/personalities.json', 'Ascendance_AI/canonical_mapping.json',
    'data/descr_campaign_ai_db_ex.xml',
    'Ascendance_AI/data/descr_campaign_ai_db_ex.xml', PUBLISHED,
)
DEPENDENCIES = (
    'Ascendance_AI/audit_lifecycle.py', 'tools/verify_runtime_source.py',
    'tools/prepare_faction_status_experiment.py', 'tools/prepare_runtime_overlay.py',
)
RELATIONSHIP_RECORDS = {'relative', 'relatives', 'relationship', 'relationships',
                        'faction_relationships', 'family_tree'}


def same_json_value(left, right):
    """Compare source facts without treating booleans/floats as integer counts."""
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(
            same_json_value(left[key], right[key]) for key in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(
            same_json_value(a, b) for a, b in zip(left, right))
    return left == right


def fingerprint(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob_sha1': hashlib.sha1(
                b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()}


def scenario_details(raw):
    """Supplement the existing strict parser, retaining heir, age and gender."""
    characters, relationships = collections.defaultdict(list), []
    actor = None
    for number, line in active_lines(raw):
        token = line.split(None, 1)[0]
        if token == 'faction':
            actor = line.split(None, 1)[1].split(',', 1)[0]
        elif token == 'character':
            fields = [field.strip() for field in line.split('\t', 1)[1].split(',')]
            values = dict(field.split(None, 1) for field in fields[2:]
                          if field.startswith(('age ', 'x ', 'y ')))
            characters[actor].append({
                'line': number, 'name': fields[0], 'leader': 'leader' in fields[2:],
                'heir': 'heir' in fields[2:], 'age': int(values['age']),
                'gender': next(field for field in fields[2:] if field in ('male', 'female')),
                'game_xy': [int(values['x']), int(values['y'])],
            })
        elif token in RELATIONSHIP_RECORDS:
            relationships.append({'line': number, 'actor': actor, 'record': line})
    return dict(characters), relationships


def audit(root, baseline_sha):
    """Return scoped checks, source observations and exact input fingerprints."""
    checks, details, receipts, observations, actors = {}, {}, {}, {}, []

    def check(name, good, detail=None):
        checks[name] = bool(good)
        if detail is not None:
            details[name] = detail

    try:
        if not isinstance(baseline_sha, str) or not re.fullmatch(r'[0-9a-f]{40}', baseline_sha):
            raise ValueError('baseline_sha must be a full lowercase 40-character commit SHA')
        root = plain_path(root)
        raw = {}
        for name in (*INPUTS, *DEPENDENCIES):
            value = plain_path(root / name).read_bytes()
            if value.startswith(b'version https://git-lfs.github.com/spec/v1'):
                raise ValueError('Unhydrated Git LFS input: ' + name)
            raw[name] = value
            receipts[name] = fingerprint(value)

        def read_json(name):
            return json.loads(raw[name], object_pairs_hook=unique_object)

        build = read_json('CURRENT-BUILD.json')
        overlay = read_json('runtime-overlay/OVERLAY.json')
        published = read_json(PUBLISHED)
        profiles = read_json('Ascendance_AI/personalities.json')
        mapping = read_json('Ascendance_AI/canonical_mapping.json')
        roster = list(csv.DictReader(io.StringIO(raw['FACTION-ROSTER.csv'].decode('utf-8-sig'))))
        ids = [row['canonical_id'] for row in roster]
        known = set(ids)
        check('roster_has_93_unique_actors', len(ids) == len(known) == 93)

        def matches(name, expected):
            return isinstance(expected, dict) and all(
                same_json_value(expected.get(key), receipts[name][key])
                for key in ('bytes', 'sha256'))

        native_inputs = (EDITOR, CANONICAL_FACTIONS, 'data/descr_campaign_ai_db_ex.xml')
        bad_native = [name for name in native_inputs
                      if not matches(name, build['native_data'].get(name.removeprefix('data/')))]
        check('read_native_inputs_match_current_build', not bad_native, bad_native)
        overlay_inputs = (RUNTIME, EFFECTIVE_FACTIONS)
        bad_overlay = [name for name in overlay_inputs if not matches(
            name, overlay['files'].get(name.removeprefix('runtime-overlay/files/')))]
        check('read_overlay_inputs_match_recorded_manifest', not bad_overlay, bad_overlay)
        compared = [name for name in INPUTS if name != PUBLISHED]
        bad_published = [name for name in compared
                         if not matches(name, published['inputs'].get(name))]
        check('read_inputs_match_published_inventory_fingerprints', not bad_published, bad_published)

        scans = {}
        for name in (EDITOR, RUNTIME):
            chars, relationships = scenario_details(raw[name])
            scans[name] = chars
            observations[name] = {
                'relationship_scan_scope': 'Only active records in this scenario file; comments excluded.',
                'relationship_declarations': relationships,
                'relationship_declarations_present': bool(relationships),
                'capability_limit': 'Absence here does not establish absence of engine succession or scripts elsewhere.',
            }
        editor = parse_scenario(raw[EDITOR], 'Ascendance_Editing')
        runtime = parse_scenario(raw[RUNTIME], 'imperial_campaign')
        canonical = parse_factions(raw[CANONICAL_FACTIONS])
        effective = parse_factions(raw[EFFECTIVE_FACTIONS])
        check('all_four_actor_inventories_match_roster', all(
            set(rows) == known for rows in (editor['actors'], runtime['actors'], canonical, effective)))
        lifecycle_errors = []
        for name, configuration in ((CANONICAL_FACTIONS, canonical), (EFFECTIVE_FACTIONS, effective)):
            for actor, settings in configuration.items():
                for flag in settings['lifecycle_flags']:
                    if flag == 'spawned_on_event':
                        continue
                    reference = re.fullmatch(r'(shadowing|spawned_by|spawns_on_revolt)\s+([A-Za-z0-9_]+)', flag)
                    if not reference or reference[2] not in known:
                        lifecycle_errors.append({'path': name, 'actor': actor, 'flag': flag})
        check('canonical_and_effective_lifecycle_references_resolve', not lifecycle_errors, lifecycle_errors)

        xml = ET.fromstring(raw['data/descr_campaign_ai_db_ex.xml'])
        labels = [label.get('name') for label in xml.findall('faction_ai_label')]
        binding_errors = []
        for actor in ids:
            key = mapping.get(actor)
            expected = 'slave_faction' if actor == 'slave' else 'asc_' + str(key)
            if actor != 'slave' and (key not in profiles or profiles[key].get('family') != actor):
                binding_errors.append(actor + ': profile family')
            for scenario in (editor, runtime):
                if scenario['actors'].get(actor, {}).get('ai_label') != expected:
                    binding_errors.append(actor + ': scenario assignment')
        check('all_profile_bindings_resolve', not binding_errors
              and set(mapping) == known - {'slave'} and len(labels) == len(set(labels))
              and all('asc_' + key in labels for key in profiles)
              and 'slave_faction' in labels, binding_errors)
        check('preserved_profile_count_is_109', len(profiles) == build['AI_profiles'] == 109)
        check('canonical_and_pack_ai_xml_identical',
              raw['data/descr_campaign_ai_db_ex.xml'] == raw['Ascendance_AI/data/descr_campaign_ai_db_ex.xml'])

        old_rows = published['details']['actors']
        old = {row['id']: row for row in old_rows}
        inventory_errors, leader_errors, heir_errors = [], [], []
        for actor in ids:
            source = editor['actors'].get(actor, {})
            current = runtime['actors'].get(actor, {})
            config = effective.get(actor, {})
            character_rows = scans[RUNTIME].get(actor, [])
            leaders = [row for row in character_rows if row['leader']]
            heirs = [row for row in character_rows if row['heir']]
            live = bool(current.get('settlements') or character_rows or current.get('units'))
            if actor != 'slave' and live and len(leaders) != 1:
                leader_errors.append({'actor': actor, 'leaders': len(leaders)})
            if len(heirs) > 1 or any(row['leader'] and row['heir'] for row in character_rows):
                heir_errors.append(actor)
            observed = {
                'id': actor,
                'editor_holdings': [s['region'] for s in source.get('settlements', [])],
                'runtime_holdings': [s['region'] for s in current.get('settlements', [])],
                'characters': len(character_rows), 'units': len(current.get('units', [])),
                'leaders': len(leaders), 'ai_label': current.get('ai_label'),
                'dormant_declared': current.get('dormant_declared'),
                'lifecycle_flags': config.get('lifecycle_flags'),
                'culture': config.get('culture'), 'has_family_tree': config.get('has_family_tree'),
                'editor_towns': len(source.get('settlements', [])),
                'runtime_towns': len(current.get('settlements', [])),
            }
            different = [key for key, value in observed.items()
                         if not same_json_value(old.get(actor, {}).get(key), value)]
            if different:
                inventory_errors.append({'actor': actor, 'fields': different})
            actors.append(dict(observed,
                editor_characters=scans[EDITOR].get(actor, []),
                runtime_characters=character_rows, heirs=len(heirs),
                canonical_faction_settings=canonical.get(actor, {}),
                effective_faction_settings=config,
                lifecycle_flags_removed_by_recorded_overlay=[flag for flag in canonical.get(actor, {}).get('lifecycle_flags', [])
                                                            if flag not in config.get('lifecycle_flags', [])],
                lifecycle_flags_added_by_recorded_overlay=[flag for flag in config.get('lifecycle_flags', [])
                                                          if flag not in canonical.get(actor, {}).get('lifecycle_flags', [])]))
        check('published_actor_inventory_agrees', len(old_rows) == len(old) == 93
              and set(old) == known and not inventory_errors, inventory_errors)
        check('live_non_rebel_actors_have_one_leader', not leader_errors, leader_errors)
        check('heir_markers_are_unique_and_distinct_from_leader', not heir_errors, heir_errors)
        check('editor_fixture_has_no_starting_characters', not scans[EDITOR])
        check('supplement_retains_parser_character_identity', all(
            [(c['name'], c['leader'], c['game_xy']) for c in scans[RUNTIME].get(actor, [])]
            == [(c['name'], c['leader'], c['game_xy']) for c in row['characters']]
            for actor, row in runtime['actors'].items()))
        aggregate = {
            'factions': len(actors),
            'editor_owned_towns': sum(a['editor_towns'] for a in actors),
            'runtime_towns': sum(a['runtime_towns'] for a in actors),
            'ai_profiles': len(profiles), 'ai_xml_labels': len(labels),
            'empty_non_rebel_actors': sum(a['id'] != 'slave' and not (
                a['runtime_towns'] or a['characters'] or a['units']) for a in actors),
            'factions_with_characters': sum(bool(a['characters']) for a in actors),
            'characters': sum(a['characters'] for a in actors),
            'starting_units': sum(a['units'] for a in actors),
            'editor_selection_counts': {key: len(value) for key, value in editor['selections'].items()},
            'runtime_selection_counts': {key: len(value) for key, value in runtime['selections'].items()},
        }
        aggregate_errors = [key for key, value in aggregate.items()
                            if not same_json_value(published['details']['observed_counts'].get(key), value)]
        check('published_aggregate_inventory_agrees', not aggregate_errors, aggregate_errors)
        observations['counts'] = {
            'actors': len(actors), 'runtime_characters': sum(a['characters'] for a in actors),
            'runtime_leaders': sum(a['leaders'] for a in actors),
            'runtime_heirs': sum(a['heirs'] for a in actors),
            'canonical_family_tree': dict(collections.Counter(a['canonical_faction_settings']['has_family_tree'] for a in actors)),
            'effective_family_tree': dict(collections.Counter(a['has_family_tree'] for a in actors)),
            'canonical_family_tree_no_actors': [a['id'] for a in actors if a['canonical_faction_settings']['has_family_tree'] == 'no'],
            'effective_family_tree_no_actors': [a['id'] for a in actors if a['has_family_tree'] == 'no'],
            'canonical_actors_with_lifecycle_flags': sum(bool(a['canonical_faction_settings']['lifecycle_flags']) for a in actors),
            'effective_actors_with_lifecycle_flags': sum(bool(a['lifecycle_flags']) for a in actors),
            'actors_with_removed_lifecycle_flags': sum(bool(a['lifecycle_flags_removed_by_recorded_overlay']) for a in actors),
            'actors_with_added_lifecycle_flags': sum(bool(a['lifecycle_flags_added_by_recorded_overlay']) for a in actors),
            'empty_non_rebel_actors': [a['id'] for a in actors if a['id'] != 'slave'
                                      and not (a['runtime_towns'] or a['characters'] or a['units'])],
        }
        observations['supported_source_fields'] = {
            'character_markers': ['leader', 'heir'],
            'faction_configuration': ['has_family_tree', 'spawned_on_event', 'shadowing',
                                      'spawned_by', 'spawns_on_revolt'],
            'meaning': 'Recognized by existing source parsers; native execution and succession semantics unverified.',
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration,
            IndexError, ET.ParseError) as error:
        check('required_source_is_readable_and_unambiguous', False, str(error))
    return {
        'schema_version': 1, 'status': 'PASS' if checks and all(checks.values()) else 'FAIL',
        'baseline_commit': baseline_sha,
        'baseline_scope': 'Caller-selected commit; input Git blob IDs are computed from bytes, not a remote HEAD assertion.',
        'checks': checks, 'details': details, 'inputs': receipts,
        'overlay_validation_scope': [RUNTIME, EFFECTIVE_FACTIONS],
        'observations': observations, 'actors': actors,
        'hypotheses': [], 'native_cause_inferred': False,
        'native_tested': False, 'runtime_verified': False,
    }


def write_evidence(root, output, report):
    output = plain_path(output)
    allowed = plain_path(Path(root) / 'Ascendance_AI/audits')
    if output == allowed or not output.is_relative_to(allowed):
        raise ValueError('Evidence output must be a subdirectory of Ascendance_AI/audits')
    output.mkdir(parents=True, exist_ok=True)
    (output / 'audit.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    with (output / 'actors.csv').open('w', encoding='utf-8', newline='') as stream:
        fields = list(report['actors'][0]) if report['actors'] else ['id']
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for actor in report['actors']:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list))
                             else value for key, value in actor.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--baseline-sha', required=True)
    parser.add_argument('--output', type=Path, help='Optional reusable evidence directory under Ascendance_AI/audits')
    args = parser.parse_args()
    report = audit(args.root, args.baseline_sha)
    if args.output:
        try:
            write_evidence(args.root, args.output, report)
        except (OSError, ValueError) as error:
            parser.error(str(error))
    print(json.dumps({key: value for key, value in report.items() if key not in ('actors', 'inputs')}, indent=2))
    raise SystemExit(report['status'] != 'PASS')
