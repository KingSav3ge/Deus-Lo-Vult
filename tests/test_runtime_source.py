"""Portable corruption regressions for the editor/runtime source boundary."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
from prepare_faction_status_experiment import SCENARIO, prepare
from verify_runtime_source import EDITOR, verify, parse_scenario


def fingerprint(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def settlement(region, creator):
    return f'''settlement
{{
 level village
 region {region}
 year_founded 0
 population 400
 plan_set default_set
 faction_creator {creator}
 building
 {{
  type core_building wooden_pallisade
 }}
}}
'''


def scenario(runtime=False, owner='england', omit_owned=False):
    preamble = f'''campaign {'imperial_campaign' if runtime else 'Ascendance_Editing'}
playable
 england
end
unlockable
end
nonplayable
 dormant
 slave
end
start_date 1180 summer
end_date 9999 winter
timescale 0.50
'''
    blocks = []
    for actor in ['england', 'dormant', 'slave']:
        label = 'slave_faction' if actor == 'slave' else 'asc_' + actor
        block = f'faction {actor}, balanced smith\nai_label\t\t{label}\ndenari 10000\n'
        if actor == owner and not omit_owned:
            block += settlement('Original_Region', 'england')
        if runtime and actor == 'slave':
            block += settlement('Provisional_Region', 'slave')
        if runtime and actor == 'england':
            block += 'character\tAlain, named character, male, leader, age 35, x 10, y 20\narmy\n'
            block += 'unit\t\tNE Bodyguard\t\t\t\texp 1 armour 0 weapon_lvl 0\n'
        blocks.append(block)
    return (preamble + '\n'.join(blocks)).encode('utf-8')


def smf(runtime=False):
    blocks = []
    for actor in ['england', 'dormant', 'slave']:
        flags = ', shadowing england' if actor == 'dormant' else ''
        if not runtime and actor == 'england':
            flags = ', spawned_on_event'
        blocks.append(f'''faction {actor}{flags}
culture northern_european
religion catholic
has_family_tree {'no' if actor == 'slave' else 'yes'}
horde_unit NE Bodyguard
''')
    return '\n'.join(blocks).encode()


class RuntimeSourceBindings(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'source'
        self.root.mkdir()
        self.native = {
            EDITOR: scenario(),
            'data/descr_sm_factions.txt': smf(),
            'data/descr_cultures.txt': b'culture northern_european\n',
            'data/descr_religions_lookup.txt': b'catholic\n',
            'data/descr_campaign_ai_db_ex.xml': b'''<root>
<faction_ai_label name="default"/>
<faction_ai_label name="slave_faction"/>
<faction_ai_label name="asc_england"><min_entry target_faction="slave"/></faction_ai_label>
<faction_ai_label name="asc_dormant"/>
<faction_ai_label name="asc_england_1450"/>
</root>''',
        }
        for name, raw in self.native.items():
            self.write(name, raw)
        self.write('Ascendance_AI/data/descr_campaign_ai_db_ex.xml', self.native['data/descr_campaign_ai_db_ex.xml'])
        self.build = {'campaign': 'Ascendance_Editing', 'factions': 3, 'AI_profiles': 3,
                      'counts': {'owned_towns': 1, 'city_markers': 2},
                      'native_data': {name.removeprefix('data/'): fingerprint(raw) for name, raw in self.native.items()}}
        self.write_json('CURRENT-BUILD.json', self.build)
        self.write_json('Ascendance_AI/canonical_mapping.json', {'england': 'england', 'dormant': 'dormant'})
        self.write_json('Ascendance_AI/personalities.json', {
            'england': {'family': 'england', 'rivals': ['dormant'], 'partners': []},
            'dormant': {'family': 'dormant', 'rivals': [], 'partners': []},
            'england_1450': {'family': 'england', 'rivals': [], 'partners': []},
        })
        self.roster = [{'canonical_id': actor, 'culture': 'northern_european',
                        'owned_regions': '1' if actor == 'england' else '0',
                        'ai_label': 'slave_faction' if actor == 'slave' else 'asc_' + actor}
                       for actor in ['england', 'dormant', 'slave']]
        self.write_roster()
        self.write_json('CURRENT-REGION-CROSSWALK.json', [
            {'region': 'Original_Region', 'owner': 'england', 'city_game_xy': [10, 20]},
            {'region': 'Provisional_Region', 'owner': None, 'city_game_xy': [11, 21]},
        ])
        self.overlay = {
            SCENARIO: scenario(runtime=True),
            'data/descr_sm_factions.txt': smf(runtime=True),
            'data/export_descr_unit.txt': b'; cp1252 annotation: \xfc; type Commented Out\r\ntype NE Bodyguard\r\ndictionary Native_Guard_Key\r\nownership england, dormant\r\n',
            'data/dependency.txt': b'original preserved input\n',
        }
        self.write_overlay()

    def write(self, name, raw):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def write_json(self, name, value):
        self.write(name, (json.dumps(value) + '\n').encode())

    def write_roster(self):
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(self.roster[0]))
        writer.writeheader()
        writer.writerows(self.roster)
        raw = stream.getvalue().encode('utf-8-sig')
        self.write('FACTION-ROSTER.csv', raw)
        self.write('Ascendance_AI/canonical-faction-roster.csv', raw)

    def write_overlay(self):
        for name, raw in self.overlay.items():
            self.write('runtime-overlay/files/' + name, raw)
        self.write_json('runtime-overlay/OVERLAY.json', {
            'files': {name: fingerprint(raw) for name, raw in self.overlay.items()},
            'source_owner_towns_preserved': 1, 'sandbox_rebel_towns': 1,
            'active_factions': 1, 'starting_units': 1,
        })

    def snapshot(self):
        return {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def assert_failure(self, key):
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL', result)
        self.assertFalse(result['checks'][key], result)
        return result

    def test_verified_source_keeps_editor_runtime_roles_and_native_limits_explicit(self):
        before = self.snapshot()
        result = verify(self.root)
        self.assertEqual(result['status'], 'PASS', result)
        self.assertTrue(all(result['checks'].values()))
        self.assertFalse(result['native_tested'])
        self.assertFalse(result['runtime_verified'])
        self.assertEqual(result['details']['observed_counts']['empty_non_rebel_actors'], 1)
        actors = {row['id']: row for row in result['details']['actors']}
        self.assertEqual(actors['england']['editor_holdings'], ['Original_Region'])
        self.assertEqual(actors['england']['leaders'], 1)
        self.assertEqual(actors['slave']['editor_towns'], 0)
        self.assertEqual(actors['slave']['runtime_holdings'], ['Provisional_Region'])
        self.assertEqual(actors['dormant']['lifecycle_flags'], ['shadowing england'])
        self.assertEqual(actors['england']['lifecycle_flags'], [])
        self.assertIn('not historical nonexistence', result['details']['lifecycle_advisory']['notice'])
        self.assertEqual(result['inputs'][EDITOR], fingerprint(self.native[EDITOR]))
        self.assertEqual(before, self.snapshot())

    def test_external_dormant_candidate_passes_without_changing_source(self):
        before = self.snapshot()
        target = self.base / 'candidate'
        prepare(self.root, target)
        result = verify(self.root, target / SCENARIO)
        self.assertEqual(result['status'], 'PASS', result)
        self.assertEqual(result['details']['candidate_changes_only_empty_actor_lifecycle']['added_to'], ['dormant'])
        self.assertEqual([row['id'] for row in result['details']['actors'] if row['dormant_declared']], ['dormant'])
        self.assertEqual(before, self.snapshot())

    def test_original_overlay_integrity_precedes_override_trust(self):
        target = self.base / 'candidate.txt'
        target.write_bytes(self.overlay[SCENARIO])
        self.write('runtime-overlay/files/data/dependency.txt', b'tampered')
        result = verify(self.root, target)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['recorded_overlay_hashes_match'])
        self.assertNotIn('scenario_override', result['inputs'])

    def test_known_default_label_cannot_mask_wrong_canonical_assignment(self):
        self.overlay[SCENARIO] = self.overlay[SCENARIO].replace(b'asc_england', b'default')
        self.write_overlay()
        self.assert_failure('scenario_ai_labels_match_canonical_binding')

    def test_unknown_actor_or_duplicate_header_is_not_hidden_by_dict_conversion(self):
        original = self.overlay[SCENARIO]
        self.overlay[SCENARIO] = original.replace(b'dormant', b'unknown_actor')
        self.write_overlay()
        self.assert_failure('all_source_faction_identities_agree')
        self.overlay[SCENARIO] = original + b'\nfaction dormant, balanced smith\nai_label asc_dormant\ndenari 10000\n'
        self.write_overlay()
        result = self.assert_failure('source_binding_inputs_parse_and_resolve')
        self.assertIn('duplicate faction', result['details']['source_binding_inputs_parse_and_resolve'])

    def test_changed_owner_and_missing_original_settlement_fail(self):
        for raw in [scenario(True, owner='slave'), scenario(True, omit_owned=True)]:
            with self.subTest(raw=raw):
                self.overlay[SCENARIO] = raw
                self.write_overlay()
                self.assert_failure('all_original_ownership_preserved')

    def test_unknown_multiword_unit_or_malformed_stat_suffix_fails(self):
        original = self.overlay[SCENARIO]
        self.overlay[SCENARIO] = original.replace(b'NE Bodyguard', b'Native_Guard_Key')
        self.write_overlay()
        self.assert_failure('starting_unit_types_and_ownership_resolve')
        self.overlay[SCENARIO] = original.replace(b'weapon_lvl 0', b'weapon_lvl missing')
        self.write_overlay()
        result = self.assert_failure('source_binding_inputs_parse_and_resolve')
        self.assertIn('starting unit', result['details']['source_binding_inputs_parse_and_resolve'])

    def test_unit_ownership_checks_faction_or_valid_culture(self):
        original = self.overlay['data/export_descr_unit.txt']
        self.overlay['data/export_descr_unit.txt'] = original.replace(b'ownership england, dormant', b'ownership dormant')
        self.write_overlay()
        self.assert_failure('starting_unit_types_and_ownership_resolve')
        self.overlay['data/export_descr_unit.txt'] = original.replace(b'ownership england, dormant', b'ownership northern_european')
        self.write_overlay()
        self.assertEqual(verify(self.root)['status'], 'PASS')

    def test_duplicate_edu_type_is_rejected_and_horde_references_checked(self):
        original = self.overlay['data/export_descr_unit.txt']
        self.overlay['data/export_descr_unit.txt'] = original + b'type NE Bodyguard\nownership england\n'
        self.write_overlay()
        result = self.assert_failure('source_binding_inputs_parse_and_resolve')
        self.assertIn('duplicate EDU', result['details']['source_binding_inputs_parse_and_resolve'])
        self.overlay['data/export_descr_unit.txt'] = original.replace(b'type NE Bodyguard', b'type Replacement Guard')
        self.write_overlay()
        self.assert_failure('horde_unit_type_references_resolve')

    def test_duplicate_xml_labels_unknown_targets_and_mapping_families_fail(self):
        original = self.native['data/descr_campaign_ai_db_ex.xml']
        self.write('data/descr_campaign_ai_db_ex.xml', original.replace(b'</root>', b'<faction_ai_label name="default"/></root>'))
        self.assert_failure('ai_xml_labels_unique_and_explicit')
        self.write('data/descr_campaign_ai_db_ex.xml', original.replace(b'target_faction="slave"', b'target_faction="missing"'))
        self.assert_failure('ai_target_factions_exist')
        self.write('data/descr_campaign_ai_db_ex.xml', original)
        self.write_json('Ascendance_AI/canonical_mapping.json', {'england': 'dormant', 'dormant': 'dormant'})
        self.assert_failure('canonical_mapping_binds_matching_families')

    def test_unknown_ai_label_and_missing_profile_are_rejected(self):
        self.overlay[SCENARIO] = self.overlay[SCENARIO].replace(b'asc_england', b'asc_missing')
        self.write_overlay()
        self.assert_failure('scenario_ai_labels_match_canonical_binding')
        self.overlay[SCENARIO] = scenario(True)
        self.write_overlay()
        self.write_json('Ascendance_AI/canonical_mapping.json', {'england': 'missing', 'dormant': 'dormant'})
        self.assert_failure('canonical_mapping_binds_matching_families')

    def test_roster_holdings_are_editor_counts_and_canonical_bytes_are_pinned(self):
        self.roster[-1]['owned_regions'] = '1'
        self.write_roster()
        self.assert_failure('roster_holdings_match_editor_fixture')
        self.roster[-1]['owned_regions'] = '0'
        self.write_roster()
        self.write(EDITOR, self.native[EDITOR] + b'\n; harmless comment still changes declared source identity\n')
        self.assert_failure('read_canonical_native_inputs_match_build_manifest')

    def test_leader_loss_does_not_disappear_from_live_count(self):
        self.overlay[SCENARIO] = self.overlay[SCENARIO].replace(b', leader,', b', heir,')
        self.write_overlay()
        self.assert_failure('observed_live_factions_retain_one_located_leader')

    def test_unresolved_creator_and_malformed_native_records_are_not_ignored(self):
        original = self.overlay[SCENARIO]
        self.overlay[SCENARIO] = original.replace(b'faction_creator england', b'faction_creator missing_actor')
        self.write_overlay()
        self.assert_failure('settlement_creator_identities_exist')
        for raw in [original.replace(b'\narmy\n', b'\n'),
                    original.replace(b'age 35', b'age impossible'),
                    original.replace(b'  type core_building wooden_pallisade\n', b''),
                    original.replace(b'population 400', b'population invalid')]:
            with self.subTest(raw=raw):
                self.overlay[SCENARIO] = raw
                self.write_overlay()
                self.assert_failure('source_binding_inputs_parse_and_resolve')

    def test_stock_order_dormant_option_parses_and_duplicate_is_rejected(self):
        anchor = b'ai_label\t\tasc_dormant\ndenari 10000\n'
        stock = scenario(True).replace(anchor, b'ai_label\t\tasc_dormant\ndead_until_resurrected\ndenari 10000\n')
        self.assertTrue(parse_scenario(stock, 'imperial_campaign')['actors']['dormant']['dormant_declared'])
        duplicate = stock.replace(b'dead_until_resurrected\ndenari 10000\n', b'dead_until_resurrected\ndenari 10000\ndead_until_resurrected\n')
        with self.assertRaises(ValueError):
            parse_scenario(duplicate, 'imperial_campaign')

    def test_stock_order_cannot_mark_populated_actor_dormant(self):
        override = self.base / 'stock-order-live-override.txt'
        override.write_bytes(self.overlay[SCENARIO].replace(b'ai_label\t\tasc_england\ndenari 10000\n',
                             b'ai_label\t\tasc_england\ndead_until_resurrected\ndenari 10000\n'))
        result = verify(self.root, override)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['candidate_changes_only_empty_actor_lifecycle'])

    def test_candidate_cannot_mark_live_actor_or_change_other_source(self):
        override = self.base / 'override.txt'
        override.write_bytes(self.overlay[SCENARIO].replace(b'ai_label\t\tasc_england\ndenari 10000\n',
                            b'ai_label\t\tasc_england\ndenari 10000\ndead_until_resurrected\n'))
        result = verify(self.root, override)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['candidate_changes_only_empty_actor_lifecycle'])
        override.write_bytes(self.overlay[SCENARIO] + b'\n; extra change is outside the bounded hypothesis\n')
        self.assertFalse(verify(self.root, override)['checks']['candidate_changes_only_empty_actor_lifecycle'])

    def test_duplicate_selection_and_unbalanced_settlement_fail_closed(self):
        original = self.overlay[SCENARIO]
        for raw in [original.replace(b'playable\n england\n', b'playable\n england\n england\n'),
                    original.replace(b'\n }\n}\n', b'\n }\n', 1)]:
            with self.subTest(raw=raw):
                self.overlay[SCENARIO] = raw
                self.write_overlay()
                self.assert_failure('source_binding_inputs_parse_and_resolve')

    def test_duplicate_mapping_keys_and_unknown_lifecycle_targets_fail(self):
        self.write('Ascendance_AI/canonical_mapping.json', b'{"england":"england","england":"dormant","dormant":"dormant"}')
        self.assert_failure('source_binding_inputs_parse_and_resolve')
        self.write_json('Ascendance_AI/canonical_mapping.json', {'england': 'england', 'dormant': 'dormant'})
        self.overlay['data/descr_sm_factions.txt'] = self.overlay['data/descr_sm_factions.txt'].replace(b'shadowing england', b'shadowing missing')
        self.write_overlay()
        self.assert_failure('lifecycle_reference_targets_exist')

    def test_wrong_json_document_shapes_return_failed_reports(self):
        self.write_json('Ascendance_AI/personalities.json', [{}, {}, {}])
        self.assert_failure('source_binding_inputs_parse_and_resolve')
        self.write_json('runtime-overlay/OVERLAY.json', [])
        self.assert_failure('recorded_overlay_hashes_match')


if __name__ == '__main__':
    unittest.main()
