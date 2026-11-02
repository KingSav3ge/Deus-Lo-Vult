"""Check recorded runtime source bindings without launching the native engine.

The editor fixture and provisional runtime scenario are separate inputs. Empty
engine actors are reported as lifecycle investigation context, never as proof of
historical nonexistence or a native cause/fix. An optional external scenario must
retain the recorded source except for declarations on its empty actors.
"""
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from prepare_faction_status_experiment import (
    DECLARATION, SCENARIO, plain_path, unique_object, validated_overlay,
)


ROOT = Path(__file__).resolve().parents[1]
EDITOR = 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt'
ID = r'[A-Za-z0-9_]+'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def native_text(raw):
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return raw.decode('cp1252')


def active_lines(raw):
    return [(i + 1, code) for i, line in enumerate(native_text(raw).splitlines())
            if (code := line.split(';', 1)[0].strip())]


def one(records, key, where):
    values = [line.split(None, 1)[1] for _, line in records
              if line.split(None, 1)[0] == key and len(line.split(None, 1)) == 2]
    if len(values) != 1:
        raise ValueError(f'{where}: expected exactly one {key}')
    return values[0]


def parse_scenario(raw, expected_campaign):
    lines = active_lines(raw)
    starts = []
    for i, (number, line) in enumerate(lines):
        if line.split(None, 1)[0] == 'faction':
            match = re.fullmatch(r'faction\s+(' + ID + r'),\s+([a-z_]+)\s+([a-z_]+)', line)
            if not match:
                raise ValueError(f'Malformed faction header at line {number}')
            starts.append((i, match[1]))
    if not starts or len({actor for _, actor in starts}) != len(starts):
        raise ValueError('Missing or duplicate faction headers')
    preamble = lines[:starts[0][0]]
    campaign = one(preamble, 'campaign', 'scenario preamble')
    if campaign != expected_campaign:
        raise ValueError('Unexpected campaign: ' + campaign)
    selections = {}
    section = None
    for number, line in preamble:
        if line in ('playable', 'unlockable', 'nonplayable'):
            if section is not None or line in selections:
                raise ValueError(f'Duplicate or unterminated selection section at line {number}')
            section = line
            selections[section] = []
        elif line == 'end':
            if section is None:
                raise ValueError(f'Unmatched selection end at line {number}')
            section = None
        elif section is not None:
            if not re.fullmatch(ID, line):
                raise ValueError(f'Malformed selected faction at line {number}')
            selections[section].append(line)
        elif line.split(None, 1)[0] not in ('campaign', 'start_date', 'end_date', 'timescale'):
            raise ValueError(f'Unsupported scenario preamble at line {number}')
    if section is not None or set(selections) != {'playable', 'unlockable', 'nonplayable'}:
        raise ValueError('Incomplete campaign selection sections')
    for key in ('start_date', 'end_date', 'timescale'):
        one(preamble, key, 'scenario preamble')
    selected = [actor for actors in selections.values() for actor in actors]
    if len(selected) != len(set(selected)):
        raise ValueError('Duplicate faction in campaign selection lists')

    actors, owners = {}, {}
    for index, (start, actor) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        body = lines[start + 1:end]
        if len(body) < 2 or not re.fullmatch(r'ai_label\s+' + ID, body[0][1]):
            raise ValueError(f'{actor}: expected ai_label and denari faction options')
        # Stock declares dormant state between ai_label and denari. Preserve
        # parsing of held older after-denari evidence, without choosing it for generation.
        dormant_before_denari = body[1][1] == 'dead_until_resurrected'
        denari_pos = 2 if dormant_before_denari else 1
        if len(body) <= denari_pos or not re.fullmatch(r'denari\s+\d+', body[denari_pos][1]):
            raise ValueError(f'{actor}: expected ai_label, optional dormant state, and denari')
        row = {'ai_label': one(body, 'ai_label', actor), 'settlements': [],
               'characters': [], 'units': [], 'dormant_declared': dormant_before_denari}
        one(body, 'denari', actor)
        pos = denari_pos + 1
        current_character = None
        while pos < len(body):
            number, line = body[pos]
            if line == 'dead_until_resurrected':
                if row['dormant_declared'] or row['settlements'] or row['characters'] or row['units']:
                    raise ValueError(f'{actor}: duplicate or misplaced dormant declaration')
                row['dormant_declared'] = True
                pos += 1
                continue
            if line == 'settlement':
                if current_character is not None:
                    raise ValueError(f'{actor}: settlement after character records is unsupported')
                pos += 1
                if pos >= len(body) or body[pos][1] != '{':
                    raise ValueError(f'{actor}: settlement lacks opening brace')
                depth = 1
                direct = []
                pending_building = False
                building_type = None
                pos += 1
                while pos < len(body) and depth:
                    _, record = body[pos]
                    if record == '{':
                        if depth != 1 or not pending_building:
                            raise ValueError(f'{actor}: unexpected nested settlement brace')
                        depth = 2
                        pending_building = False
                        building_type = None
                    elif record == '}':
                        if pending_building or (depth == 2 and building_type is None):
                            raise ValueError(f'{actor}: incomplete settlement building')
                        depth -= 1
                    elif '{' in record or '}' in record:
                        raise ValueError(f'{actor}: ambiguous settlement brace syntax')
                    elif depth == 1:
                        if pending_building:
                            raise ValueError(f'{actor}: building lacks opening brace')
                        if record.split(None, 1)[0] not in ('level', 'region', 'year_founded', 'population', 'plan_set', 'faction_creator', 'building'):
                            raise ValueError(f'{actor}: unsupported settlement record: {record}')
                        if record == 'building':
                            pending_building = True
                        direct.append(body[pos])
                    elif depth == 2:
                        if building_type is not None or not re.fullmatch(r'type\s+' + ID + r'\s+' + ID, record):
                            raise ValueError(f'{actor}: malformed settlement building type')
                        building_type = record
                    pos += 1
                if depth:
                    raise ValueError(f'{actor}: unterminated settlement')
                region = one(direct, 'region', actor)
                creator = one(direct, 'faction_creator', actor)
                if not re.fullmatch(ID, one(direct, 'level', actor)):
                    raise ValueError(f'{actor}: malformed settlement level')
                if not re.fullmatch(r'-?\d+', one(direct, 'year_founded', actor)) or not re.fullmatch(r'\d+', one(direct, 'population', actor)):
                    raise ValueError(f'{actor}: malformed settlement year or population')
                if not re.fullmatch(ID, region) or not re.fullmatch(ID, creator):
                    raise ValueError(f'{actor}: malformed settlement identity')
                if region in owners:
                    raise ValueError('Duplicate settlement region: ' + region)
                owners[region] = actor
                row['settlements'].append({'region': region, 'creator': creator})
                continue
            if line.startswith('character'):
                if not re.match(r'character\t+', line):
                    raise ValueError(f'{actor}: starting character must retain native tab delimiter')
                fields = [field.strip() for field in re.sub(r'^character\t+', '', line).split(',')]
                if len(fields) < 3 or not fields[0] or fields[1] != 'named character':
                    raise ValueError(f'{actor}: unsupported or malformed character')
                xy = {}
                ages, genders = [], []
                for field in fields[2:]:
                    match = re.fullmatch(r'([xy])\s+(\d+)', field)
                    if match:
                        if match[1] in xy:
                            raise ValueError(f'{actor}: duplicate character coordinate')
                        xy[match[1]] = int(match[2])
                    elif re.fullmatch(r'age\s+\d+', field):
                        ages.append(field)
                    elif field in ('male', 'female'):
                        genders.append(field)
                    elif field not in ('leader', 'heir'):
                        raise ValueError(f'{actor}: malformed character field: {field}')
                if (set(xy) != {'x', 'y'} or len(ages) != 1 or len(genders) != 1
                        or fields[2:].count('leader') > 1 or fields[2:].count('heir') > 1):
                    raise ValueError(f'{actor}: character age, gender or coordinates missing/duplicated')
                current_character = {'name': fields[0], 'leader': 'leader' in fields[2:],
                                     'game_xy': [xy['x'], xy['y']], 'units': [], 'army_declared': False}
                row['characters'].append(current_character)
            elif line == 'army':
                if current_character is None or current_character['army_declared']:
                    raise ValueError(f'{actor}: army without a character or duplicate army delimiter')
                current_character['army_declared'] = True
            elif line.split(None, 1)[0] == 'unit':
                match = re.fullmatch(r'unit\t+([^\t]+)\t+exp\s+\d+\s+armour\s+\d+\s+weapon_lvl\s+\d+', line)
                if not match or current_character is None or not current_character['army_declared']:
                    raise ValueError(f'{actor}: malformed tab-delimited starting unit at line {number}')
                unit = match[1].strip()
                row['units'].append(unit)
                current_character['units'].append(unit)
            else:
                raise ValueError(f'{actor}: unsupported faction record at line {number}: {line}')
            pos += 1
        actors[actor] = row
    return {'campaign': campaign, 'selections': selections, 'actors': actors, 'owners': owners}


def parse_factions(raw):
    lines = active_lines(raw)
    starts = []
    for i, (_, line) in enumerate(lines):
        if line.split(None, 1)[0] == 'faction':
            match = re.fullmatch(r'faction\s+(' + ID + r')(?:,\s*(.+))?', line)
            if not match:
                raise ValueError('Malformed faction definition')
            starts.append((i, match[1], match[2]))
    if not starts or len({actor for _, actor, _ in starts}) != len(starts):
        raise ValueError('Missing or duplicate faction definitions')
    result = {}
    for i, (start, actor, flags) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(lines)
        body = lines[start + 1:end]
        lifecycle = [] if flags is None else [flag.strip() for flag in flags.split(',')]
        result[actor] = {'culture': one(body, 'culture', actor),
                         'religion': one(body, 'religion', actor),
                         'has_family_tree': one(body, 'has_family_tree', actor),
                         'lifecycle_flags': lifecycle,
                         'horde_units': [line.split(None, 1)[1] for _, line in body if line.startswith('horde_unit ') or line.startswith('horde_unit\t')]}
        if result[actor]['has_family_tree'] not in ('yes', 'no'):
            raise ValueError('Invalid family-tree setting: ' + actor)
    return result


def parse_units(raw):
    lines = active_lines(raw)
    if any(line == 'type' for _, line in lines):
        raise ValueError('EDU type declaration lacks a unit identity')
    starts = [(i, line.split(None, 1)[1]) for i, (_, line) in enumerate(lines)
              if line.split(None, 1)[0] == 'type' and len(line.split(None, 1)) == 2]
    if not starts or len({name for _, name in starts}) != len(starts):
        raise ValueError('Missing or duplicate EDU unit types')
    result = {}
    for i, (start, name) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(lines)
        own = one(lines[start + 1:end], 'ownership', name)
        owners = [value.strip() for value in own.split(',')]
        if not all(re.fullmatch(ID, owner) for owner in owners) or len(set(owners)) != len(owners):
            raise ValueError('Malformed EDU ownership: ' + name)
        result[name] = owners
    return result


def verify(root=ROOT, scenario_override=None):
    checks, details, inputs = {}, {}, {}

    def check(name, good, detail=None):
        checks[name] = bool(good)
        if detail is not None:
            details[name] = detail

    def read(name):
        path = plain_path(root / name)
        raw = path.read_bytes()
        inputs[name] = {'bytes': len(raw), 'sha256': sha(raw)}
        return raw

    def js(name):
        return json.loads(read(name), object_pairs_hook=unique_object)

    def table(name):
        reader = csv.DictReader(io.StringIO(read(name).decode('utf-8-sig')))
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError('Missing or duplicate CSV headers: ' + name)
        rows = list(reader)
        if any(None in row or any(value is None for value in row.values()) for row in rows):
            raise ValueError('Malformed CSV rows: ' + name)
        return rows

    try:
        root = plain_path(root)
        raw_manifest, original_scenario = validated_overlay(root)
        manifest = json.loads(raw_manifest, object_pairs_hook=unique_object)
        inputs['runtime-overlay/OVERLAY.json'] = {'bytes': len(raw_manifest), 'sha256': sha(raw_manifest)}
        for relative, item in manifest['files'].items():
            inputs['runtime-overlay/files/' + relative] = {'bytes': item['bytes'], 'sha256': item['sha256']}
        check('recorded_overlay_hashes_match', True, {'files': len(manifest['files'])})
    except (OSError, ValueError, TypeError, AttributeError) as error:
        check('recorded_overlay_hashes_match', False, str(error))
        return {'status': 'FAIL', 'checks': checks, 'details': details, 'inputs': inputs,
                'native_tested': False, 'runtime_verified': False}

    def effective(name):
        return read('runtime-overlay/files/' + name) if name in manifest['files'] else read(name)

    try:
        build = js('CURRENT-BUILD.json')
        canonical = parse_scenario(read(EDITOR), build['campaign'])
        control = parse_scenario(original_scenario, 'imperial_campaign')
        candidate = original_scenario
        if scenario_override is not None:
            path = plain_path(scenario_override)
            candidate = path.read_bytes()
            inputs['scenario_override'] = {'bytes': len(candidate), 'sha256': sha(candidate)}
        runtime = parse_scenario(candidate, 'imperial_campaign')
        check('scenario_structure_unambiguous', True)
        if scenario_override is not None:
            restored = b''.join(line for line in candidate.splitlines(keepends=True)
                                if line.split(b';', 1)[0].strip() != DECLARATION)
            original_without_declarations = b''.join(line for line in original_scenario.splitlines(keepends=True)
                                                    if line.split(b';', 1)[0].strip() != DECLARATION)
            additions = [actor for actor, item in runtime['actors'].items()
                         if item['dormant_declared'] and not control['actors'].get(actor, {}).get('dormant_declared')]
            eligible = {actor for actor, item in control['actors'].items()
                        if actor != 'slave' and not item['settlements'] and not item['characters'] and not item['units']}
            preserved = all(not item['dormant_declared'] or runtime['actors'].get(actor, {}).get('dormant_declared')
                            for actor, item in control['actors'].items())
            check('candidate_changes_only_empty_actor_lifecycle', restored == original_without_declarations
                  and set(additions) <= eligible and preserved, {'added_to': additions})
        roster = table('FACTION-ROSTER.csv')
        ai_roster = table('Ascendance_AI/canonical-faction-roster.csv')
        ids = [row['canonical_id'] for row in roster]
        known = set(ids)
        check('roster_identities_unique_and_expected_count', len(ids) == len(known) == build['factions'])
        check('canonical_roster_copy_agrees', roster == ai_roster)
        canonical_factions = parse_factions(read('data/descr_sm_factions.txt'))
        factions = parse_factions(effective('data/descr_sm_factions.txt'))
        identity_sets = {'canonical_factions': set(canonical_factions), 'runtime_factions': set(factions),
                         'editor_scenario': set(canonical['actors']), 'runtime_scenario': set(runtime['actors'])}
        check('all_source_faction_identities_agree', all(value == known for value in identity_sets.values()),
              {name: {'missing': sorted(known - value), 'unknown': sorted(value - known)} for name, value in identity_sets.items()})
        for name, scenario in [('editor', canonical), ('runtime', runtime)]:
            selected = {actor for values in scenario['selections'].values() for actor in values}
            check(name + '_selection_identities_agree', selected == known,
                  {'missing': sorted(known - selected), 'unknown': sorted(selected - known)})

        cultures = {line.split(None, 1)[1] for _, line in active_lines(effective('data/descr_cultures.txt'))
                    if line.split(None, 1)[0] == 'culture' and len(line.split(None, 1)) == 2}
        religions = {line for _, line in active_lines(effective('data/descr_religions_lookup.txt'))}
        check('effective_faction_culture_and_religion_refs_exist', all(
            item['culture'] in cultures and item['religion'] in religions for item in factions.values()))
        lifecycle_bad = []
        for actor, item in factions.items():
            for flag in item['lifecycle_flags']:
                if flag == 'spawned_on_event':
                    continue
                match = re.fullmatch(r'(shadowing|spawned_by|spawns_on_revolt)\s+(' + ID + ')', flag)
                if not match or match[2] not in known:
                    lifecycle_bad.append({'actor': actor, 'flag': flag})
        check('lifecycle_reference_targets_exist', not lifecycle_bad, lifecycle_bad)
        check('roster_culture_bindings_agree', all(row['canonical_id'] in factions
              and row['culture'] == factions[row['canonical_id']]['culture'] == canonical_factions[row['canonical_id']]['culture']
              for row in roster))

        profiles = js('Ascendance_AI/personalities.json')
        mapping = js('Ascendance_AI/canonical_mapping.json')
        xml_raw = read('data/descr_campaign_ai_db_ex.xml')
        ai_copy = read('Ascendance_AI/data/descr_campaign_ai_db_ex.xml')
        xml = ET.fromstring(effective('data/descr_campaign_ai_db_ex.xml'))
        labels = [item.get('name') for item in xml.findall('faction_ai_label')]
        check('ai_xml_labels_unique_and_explicit', None not in labels and len(labels) == len(set(labels)) and 'default' in labels)
        check('canonical_ai_copy_matches', xml_raw == ai_copy)
        check('profile_count_and_canonical_families_agree', len(profiles) == build['AI_profiles']
              and {profile['family'] for profile in profiles.values()} == known - {'slave'}
              and all(set(profile.get('rivals', [])) | set(profile.get('partners', [])) <= known - {'slave'} for profile in profiles.values()))
        check('all_generated_profile_labels_exist', {'asc_' + key for key in profiles} <= set(labels))
        check('canonical_mapping_binds_matching_families', set(mapping) == known - {'slave'} and all(
            key in profiles and profiles[key]['family'] == actor for actor, key in mapping.items()))
        target_ids = {item.attrib['target_faction'] for item in xml.iter() if 'target_faction' in item.attrib}
        check('ai_target_factions_exist', target_ids <= known, {'unknown': sorted(target_ids - known)})
        bad_labels = []
        for row in roster:
            actor = row['canonical_id']
            expected = 'slave_faction' if actor == 'slave' else 'asc_' + str(mapping.get(actor, ''))
            actual = {'roster': row['ai_label'],
                      'editor': canonical['actors'].get(actor, {}).get('ai_label'),
                      'runtime': runtime['actors'].get(actor, {}).get('ai_label')}
            if expected not in labels or any(label != expected for label in actual.values()):
                bad_labels.append({'actor': actor, 'expected': expected, 'actual': actual})
        check('scenario_ai_labels_match_canonical_binding', not bad_labels, bad_labels)

        crosswalk = js('CURRENT-REGION-CROSSWALK.json')
        region_ids = [row['region'] for row in crosswalk]
        check('crosswalk_region_identities_unique', len(region_ids) == len(set(region_ids)))
        towns = {row['region']: row for row in crosswalk if row['city_game_xy'] is not None}
        source_owners = {row['region']: row['owner'] for row in crosswalk if row['owner']}
        creator_refs = [{'actor': actor, 'region': settlement['region'], 'creator': settlement['creator']}
                        for source in (canonical, runtime) for actor, item in source['actors'].items()
                        for settlement in item['settlements'] if settlement['creator'] not in known]
        check('settlement_creator_identities_exist', not creator_refs, creator_refs)
        check('canonical_editor_ownership_matches_crosswalk', canonical['owners'] == source_owners
              and len(source_owners) == build['counts']['owned_towns'],
              {'editor_towns': len(canonical['owners']), 'crosswalk_owned_towns': len(source_owners)})
        changed_owners = [{'region': region, 'expected': owner, 'actual': runtime['owners'].get(region)}
                          for region, owner in canonical['owners'].items() if runtime['owners'].get(region) != owner]
        check('all_original_ownership_preserved', not changed_owners
              and len(canonical['owners']) == manifest['source_owner_towns_preserved'], changed_owners)
        extra = {region: owner for region, owner in runtime['owners'].items() if region not in canonical['owners']}
        check('all_runtime_towns_accounted_for', set(runtime['owners']) == set(towns)
              and len(towns) == build['counts']['city_markers'],
              {'runtime_towns': len(runtime['owners']), 'crosswalk_towns': len(towns),
               'missing': sorted(set(towns) - set(runtime['owners'])), 'unknown': sorted(set(runtime['owners']) - set(towns))})
        check('additional_towns_are_declared_provisional_rebels', len(extra) == manifest['sandbox_rebel_towns']
              and all(owner == 'slave' for owner in extra.values()), {'additional_towns': len(extra)})
        counts = collections.Counter(canonical['owners'].values())
        check('roster_holdings_match_editor_fixture', all(int(row['owned_regions']) == counts[row['canonical_id']] for row in roster))
        check('canonical_fixture_remains_without_runtime_armies', all(not item['characters'] and not item['units'] for item in canonical['actors'].values()))

        units = parse_units(effective('data/export_descr_unit.txt'))
        check('edu_ownership_identities_exist', all(set(owners) <= known | cultures for owners in units.values()))
        bad_units = []
        for actor, item in runtime['actors'].items():
            culture = factions.get(actor, {}).get('culture')
            for unit in item['units']:
                if unit not in units or (actor not in units[unit] and culture not in units[unit]):
                    bad_units.append({'actor': actor, 'unit': unit})
        check('starting_unit_types_and_ownership_resolve', not bad_units, bad_units)
        bad_horde = [{'actor': actor, 'unit': unit} for actor, item in factions.items()
                     for unit in item['horde_units'] if unit not in units]
        check('horde_unit_type_references_resolve', not bad_horde, bad_horde)
        live = {actor: item for actor, item in runtime['actors'].items() if item['characters']}
        leader_issues = []
        for actor, item in runtime['actors'].items():
            if actor == 'slave' or not (item['settlements'] or item['characters'] or item['units']):
                continue
            leaders = [character for character in item['characters'] if character['leader']]
            owned_xy = {tuple(towns[row['region']]['city_game_xy']) for row in item['settlements'] if row['region'] in towns}
            if len(leaders) != 1 or not leaders[0]['units'] or tuple(leaders[0]['game_xy']) not in owned_xy:
                leader_issues.append(actor)
        check('observed_live_factions_retain_one_located_leader', not leader_issues, leader_issues)
        check('recorded_runtime_counts_agree', len(live) == manifest['active_factions']
              and sum(len(item['units']) for item in runtime['actors'].values()) == manifest['starting_units'],
              {'factions_with_characters': len(live), 'starting_units': sum(len(item['units']) for item in runtime['actors'].values())})

        native_bad = []
        for name, fingerprint in inputs.items():
            if name.startswith('data/'):
                declared = build['native_data'].get(name.removeprefix('data/'))
                if declared != fingerprint:
                    native_bad.append(name)
        check('read_canonical_native_inputs_match_build_manifest', not native_bad, native_bad)
        details['actors'] = []
        empty = []
        for actor in sorted(known):
            item = runtime['actors'].get(actor)
            if item is None:
                continue
            row = {'id': actor, 'editor_holdings': [settlement['region'] for settlement in canonical['actors'].get(actor, {}).get('settlements', [])],
                   'runtime_holdings': [settlement['region'] for settlement in item['settlements']],
                   'characters': len(item['characters']), 'units': len(item['units']),
                   'leaders': sum(character['leader'] for character in item['characters']),
                   'ai_label': item['ai_label'], 'dormant_declared': item['dormant_declared'],
                   'lifecycle_flags': factions.get(actor, {}).get('lifecycle_flags', []),
                   'culture': factions.get(actor, {}).get('culture'),
                   'has_family_tree': factions.get(actor, {}).get('has_family_tree')}
            row['editor_towns'] = len(row['editor_holdings'])
            row['runtime_towns'] = len(row['runtime_holdings'])
            if actor != 'slave' and not item['settlements'] and not item['characters'] and not item['units']:
                empty.append(actor)
            details['actors'].append(row)
        details['observed_counts'] = {'factions': len(runtime['actors']), 'recorded_overlay_files': len(manifest['files']),
                                     'editor_owned_towns': len(canonical['owners']), 'runtime_towns': len(runtime['owners']),
                                     'provisional_rebel_towns': len(extra), 'ai_profiles': len(profiles),
                                     'ai_xml_labels': len(labels), 'edu_types': len(units), 'empty_non_rebel_actors': len(empty),
                                     'factions_with_characters': len(live),
                                     'characters': sum(len(item['characters']) for item in runtime['actors'].values()),
                                     'starting_units': sum(len(item['units']) for item in runtime['actors'].values()),
                                     'editor_selection_counts': {key: len(value) for key, value in canonical['selections'].items()},
                                     'runtime_selection_counts': {key: len(value) for key, value in runtime['selections'].items()}}
        details['lifecycle_advisory'] = {'empty_non_rebel_actors': empty,
            'notice': 'Empty engine state is not historical nonexistence. Dormant/spawn/shadow settings are investigation context, not a proved cause or required fix for faction-status recursion. No native test was performed.'}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, ET.ParseError, csv.Error) as error:
        check('source_binding_inputs_parse_and_resolve', False, str(error))
    return {'status': 'PASS' if checks and all(checks.values()) else 'FAIL',
            'checks': checks, 'details': details, 'inputs': inputs,
            'native_tested': False, 'runtime_verified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--scenario-override', type=Path)
    args = parser.parse_args()
    result = verify(args.root, args.scenario_override)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
