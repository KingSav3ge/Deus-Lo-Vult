"""Verify the selected Imperial AI identity and holdings inputs without a workbook."""

import argparse
import csv
import io
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import current_authoring as source
from faction_authoring_v2 import ALIAS_PIN, unique_json
from faction_ids_v2 import AFTER, validate_catalogue
from receiver_owner_context_public_v1 import CONTRACT_PATH, CONTRACT_PIN, CW, SCENE, snapshot
from verify_runtime_source import active_lines, one, parse_factions

ROOT = Path(__file__).resolve().parents[1]
ROSTER = 'FACTION-ROSTER.csv'
MAPPING = 'Ascendance_AI/canonical_mapping.json'
PROFILES = 'Ascendance_AI/personalities.json'
ALIASES = 'config/faction-id-aliases-v1.json'
CATALOGUE = 'config/faction-native-standard-v2.json'
DESCRIPTOR = 'data/descr_sm_factions.txt'
AI_XML = 'data/descr_campaign_ai_db_ex.xml'
ROSTER_PIN = {'bytes': 36857, 'sha256': '6ee1a836b0b01bdda201dc4222dfc21b133360ee227c66665eca5e526e6446ed'}
OWNER_INPUTS = (SCENE, DESCRIPTOR, AI_XML, CATALOGUE, MAPPING, PROFILES, CW)


def load_readset(root):
    root, metadata, manifest = source.load(root)
    dispatch = source.owner_dispatch(metadata)
    source.require(dispatch == source.OWNER60, 'Selected owner context is required')
    raw = source.resolve(root, CONTRACT_PATH, manifest['files'][CONTRACT_PATH])
    source.require(source.pin(raw) == CONTRACT_PIN, 'Owner-context contract pin differs')
    contract = unique_json(raw)
    source.require(contract['source_epoch'] == dispatch['source_epoch']
                   and contract['native_faction_epoch'] == AFTER, 'Matrix input epoch differs')
    expected = {name: contract['actual_source_inputs'][name] for name in OWNER_INPUTS}
    expected.update({ROSTER: ROSTER_PIN, ALIASES: ALIAS_PIN})
    for name in (SCENE, DESCRIPTOR, AI_XML):
        source.require(metadata['active_authoring_data'][name] == expected[name],
                       'Matrix native source authority differs: ' + name)
    inputs = {}
    for name, pin in expected.items():
        record = manifest['files'][name]
        source.require({key: record[key] for key in ('bytes', 'sha256')} == pin,
                       'Matrix readset authority differs: ' + name)
        inputs[name] = source.resolve(root, name, record)
    return contract, inputs


def reserved_actor(descriptor, legacy):
    actor = None
    special = []
    for _, line in active_lines(descriptor):
        fields = line.split(None, 1)
        keyword = fields[0]
        if keyword == 'faction':
            actor = fields[1].split(',', 1)[0].strip()
        elif fields == ['special_faction_type', 'slave_faction']:
            special.append(actor)
    reserved = legacy['slave']['native_id']
    source.require(special == [reserved], 'Reserved slave_faction descriptor differs')
    return reserved


def identity_rows(inputs, scene):
    legacy, selected, _, _ = validate_catalogue(unique_json(inputs[CATALOGUE]))
    aliases = unique_json(inputs[ALIASES])
    expected_aliases = [(old, row['native_id']) for old, row in legacy.items()]
    source.require(aliases['native_alias_context'] == 'declared_1180_catalogue_v1'
                   and [(row['native_slot_key'], row['project_id'])
                        for row in aliases['factions']] == expected_aliases,
                   'Declared legacy slot aliases differ')

    roster = list(csv.DictReader(io.StringIO(inputs[ROSTER].decode('utf-8-sig'), newline='')))
    descriptor = parse_factions(inputs[DESCRIPTOR])
    source.require([row['canonical_id'] for row in roster] == list(selected)
                   and list(descriptor) == list(selected)
                   and set(scene['factions']) == set(selected),
                   'Selected scene, descriptor, catalogue and roster IDs differ')
    reserved = reserved_actor(inputs[DESCRIPTOR], legacy)
    mapping, profiles = unique_json(inputs[MAPPING]), unique_json(inputs[PROFILES])
    source.require(set(mapping) == set(selected) - {reserved}, 'Canonical mapping coverage differs')
    xml = ET.fromstring(inputs[AI_XML])
    labels = [row.get('name') for row in xml.findall('faction_ai_label')]
    label_set = set(labels)
    source.require(None not in label_set and len(label_set) == len(labels), 'AI XML label missing or duplicated')
    for element in xml.iter():
        for field in ('target_faction', 'faction', 'Faction'):
            value = element.get(field)
            source.require(value is None or value in selected, 'AI XML native target differs: ' + str(value))

    actors = {}
    for row in roster:
        actor = row['canonical_id']
        slot = selected[actor]
        family = slot['legacy_native_id']
        source.require(row['display_name'] == slot['display_name']
                       and row['culture'] == descriptor[actor]['culture'],
                       'Roster identity differs: ' + actor)
        label = one(active_lines(scene['factions'][actor]), 'ai_label', actor)
        profile = mapping.get(actor)
        if actor != reserved:
            source.require(type(profile) is str and profiles.get(profile, {}).get('family') == family
                           and profiles.get(family, {}).get('family') == family,
                           'Profile family differs from declared legacy slot: ' + actor)
        expected_label = 'slave_faction' if actor == reserved else 'asc_' + profile
        source.require(label == expected_label == row['ai_label'] and label in label_set,
                       'Scene, roster and AI XML label differ: ' + actor)
        actors[actor] = {'legacy_slot': family, 'display_name': slot['display_name'],
                         'scene_ai_label': label, 'profile_key': profile,
                         'profile_family': family if profile is not None else None,
                         'settlement_regions': []}
    return actors, reserved


def verify_holdings(scene, crosswalk, actors, reserved, expected_settlements):
    source.require(len(crosswalk) == len({row['index'] for row in crosswalk})
                   == len({row['region'] for row in crosswalk}), 'Duplicate crosswalk region or index')
    settled = {}
    for row in crosswalk:
        region, owner = row['region'], row['owner']
        source.require(type(row['active']) is bool and type(row['wasteland']) is bool
                       and type(owner) is str and (not owner or owner in actors),
                       'Invalid crosswalk flags or owner: ' + region)
        if row['active'] and not row['wasteland']:
            source.require(row['city_game_xy'] is not None, 'Active region lacks settlement marker: ' + region)
            source.require(owner != reserved, 'Independent crosswalk owner must be blank: ' + region)
            settled[region] = owner
        else:
            source.require(row['city_game_xy'] is None, 'Excluded region has settlement marker: ' + region)
    source.require(len(settled) == expected_settlements and set(settled) == set(scene['sites']),
                   'Selected scene/crosswalk settlement coverage differs')
    for region, site in scene['sites'].items():
        owner = settled[region] or reserved
        source.require(site['owner'] == owner, 'Selected scene/crosswalk owner differs: ' + region)
        actors[owner]['settlement_regions'].append(region)
    return {'crosswalk_rows': len(crosswalk), 'settlements': len(settled),
            'named_owner_settlements': sum(bool(owner) for owner in settled.values()),
            'independent_settlements': sum(not owner for owner in settled.values())}


def inspect_readset(contract, inputs):
    scene = snapshot(inputs[SCENE])
    source.require(one(active_lines(scene['prelude']), 'campaign', 'selected scene') == 'imperial_campaign',
                   'The selected Imperial scene is required')
    actors, reserved = identity_rows(inputs, scene)
    counts = verify_holdings(scene, unique_json(inputs[CW]), actors, reserved,
                             contract['expected_counts']['settlements'])
    counts.update(native_actors=len(actors), profile_joins=len(actors) - 1)
    return {'status': 'PASS_SELECTED_MATRIX_INPUTS_ONLY', 'source_epoch': contract['source_epoch'],
            'native_faction_epoch': AFTER, 'counts': counts, 'reserved_actor': reserved,
            'actors': actors, 'inputs': {name: source.pin(raw) for name, raw in inputs.items()},
            'workbook_verified': False, 'native_qualified': False}


def verify(root):
    return inspect_readset(*load_readset(root))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    try:
        report = verify(parser.parse_args().root)
    except (OSError, ValueError, KeyError, IndexError, TypeError, ET.ParseError) as error:
        print(json.dumps({'status': 'FAIL_SELECTED_MATRIX_INPUTS', 'reason': str(error)}))
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
