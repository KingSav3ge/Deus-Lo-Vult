"""Presentation-only naming regressions against actual reviewed source bytes."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import verify_faction_display_names as names


class FactionDisplayNames(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='dlva-naming-')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        inputs = set(names.BASELINE_FILE_RECORDS) | set(names.UNCHANGED_INPUT_RECORDS)
        inputs.update([names.CONTRACT, names.VIEW, names.PRIOR_BUILD, 'CURRENT-BUILD.json'])
        for name in inputs:
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, dest)
        # These isolated tests exercise the historical naming-only profile.
        # Current geometry has its own exact rollback and actual-source tests.
        if (ROOT / 'validation/region-map-amendment-b3/baseline/CURRENT-BUILD.json').exists():
            shutil.copyfile(ROOT / 'validation/region-map-amendment-b3/baseline/CURRENT-BUILD.json',
                            self.root / 'CURRENT-BUILD.json')

    def read(self, name):
        return json.loads((self.root / name).read_bytes())

    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')

    def assert_naming_failure(self, message):
        report = names.verify(self.root)
        self.assertEqual(report['status'], 'FAIL', report)
        self.assertIn(message, report['details']['error'])

    def rebuild_displays(self, contract):
        # Deliberately bypass label validation so a coherent malicious input
        # cannot pass merely by refreshing every derived hash and display.
        for a in contract['actors']:
            suffix = a['formal_name'] or a['descriptive_suffix']
            a['display_name'] = a['basic_name'] + (' - ' + suffix if suffix else '')
            a['native_value'] = suffix or a['basic_name']
        values = {k: a['native_value'] if k == a['canonical_id'].upper() else a['basic_name']
                  for a in contract['actors'] for k in (a['canonical_id'].upper(), 'ST_' + a['canonical_id'].upper())}
        for path, entry in contract['baseline_files'].items():
            p = self.root / path
            raw = p.read_bytes()
            if entry['kind'] == 'localization':
                raw = names.replace_localization(raw, values)
            else:
                raw = names.replace_csv(raw, entry['id_field'], entry['display_field'],
                    {a['canonical_id']: a['display_name'] for a in contract['actors']})
            p.write_bytes(raw)
        self.write(names.CONTRACT, contract)
        records = self.read('historical-registry/faction-registry.json')['records']
        self.write(names.VIEW, names.registry_view(contract, records))
        build = self.read('CURRENT-BUILD.json')
        for n in names.NATIVE_LABELS:
            build['native_data'][n] = names.fingerprint((self.root / 'data' / n).read_bytes())
        self.write('CURRENT-BUILD.json', build)

    def test_reviewed_source_passes_without_Git_or_editor_execution(self):
        report = names.verify(self.root)
        self.assertEqual(report['status'], 'PASS', report)
        self.assertEqual(report['details']['reviewed_formal_titles'], 28)
        self.assertEqual(report['details']['research_records_unchanged'], 366)
        self.assertFalse(report['historical_truth_certified'])

    def test_current_source_preserves_names_under_verified_geometry_profile(self):
        report = names.verify(ROOT)
        self.assertEqual(report['status'], 'PASS', report)
        self.assertFalse(report['native_runtime_tested'])

    def test_consumer_specific_England_Castile_Georgia_do_not_double_prefix(self):
        contract = self.read(names.CONTRACT)
        actors = {a['canonical_id']: a for a in contract['actors']}
        for key, basic, formal in [('england', 'England', 'Kingdom of England'),
                                  ('spain', 'Castile', 'Kingdom of Castile'),
                                  ('timurids', 'Georgia', 'Kingdom of Georgia')]:
            self.assertEqual(actors[key]['display_name'], basic + ' - ' + formal)
            self.assertEqual(actors[key]['native_value'], formal)
            values = names.localization_values((self.root / 'data/text/expanded.txt').read_bytes(),
                                                {key.upper(), 'ST_' + key.upper()})
            self.assertEqual(values[key.upper()], formal)
            self.assertEqual(values['ST_' + key.upper()], basic)
            self.assertEqual(key + ' - ' + values[key.upper()], key + ' - ' + formal)

    def test_exact_separately_admitted_campaign_schedule_passes(self):
        report = names.verify(self.root)
        self.assertEqual(report['status'], 'PASS', report)
        admitted = report['details']['separately_admitted_post_naming_inputs']
        self.assertEqual([x['path'] for x in admitted], ['config/campaign-bookmarks.json'])
        self.assertEqual(admitted[0]['commit'], '827078e6179b9f9de11e93ea5fb14155347b1ee1')

    def test_unreviewed_calendar_change_still_rejects(self):
        path = self.root / 'config/campaign-bookmarks.json'
        path.write_bytes(path.read_bytes() + b'\n')
        self.assert_naming_failure('chronology or scenario changed: config/campaign-bookmarks.json')

    def test_refreshing_naming_contract_cannot_bless_calendar_change(self):
        contract = self.read(names.CONTRACT)
        path = 'config/campaign-bookmarks.json'
        contract['unchanged_inputs'][path] = names.fingerprint((self.root / path).read_bytes())
        self.write(names.CONTRACT, contract)
        self.assert_naming_failure('Unchanged-input contract changed')

    def test_composed_native_value_is_rejected(self):
        contract = self.read(names.CONTRACT)
        contract['actors'][0]['native_value'] = 'England - Kingdom of England'
        self.write(names.CONTRACT, contract)
        self.assert_naming_failure('Native value duplicates')

    def test_changed_localization_key_is_rejected(self):
        p = self.root / 'data/text/expanded.txt'
        p.write_bytes(p.read_bytes().replace('{ENGLAND}'.encode('utf-16-le'),
                                             '{ENGLAND_NEW}'.encode('utf-16-le')))
        self.assert_naming_failure('Missing selected localization')

    def test_unrelated_localization_changes_cannot_be_blessed(self):
        p = self.root / 'data/text/expanded_geo.txt'
        p.write_bytes(p.read_bytes() + '\n{UNRELATED_ADDITION}Changed'.encode('utf-16-le'))
        self.assert_naming_failure('Non-display bytes')

    def test_lost_BOM_or_newline_normalization_is_rejected(self):
        p = self.root / 'data/text/expanded.txt'
        original = p.read_bytes()
        p.write_bytes(original[2:])
        self.assert_naming_failure('BOM')
        p.write_bytes(original.decode('utf-16-le').replace('\r\n', '\n').encode('utf-16-le'))
        self.assert_naming_failure('Non-display bytes')

    def test_source_alias_and_roster_slot_changes_reject(self):
        p = self.root / 'FACTION-ROSTER.csv'
        original = p.read_bytes()
        p.write_bytes(original.replace(b'DLV:england', b'DLV:changed'))
        self.assert_naming_failure('Non-display bytes')
        p.write_bytes(original.replace(b'england,England', b'new_slot,England'))
        self.assert_naming_failure('93 actor identities')

    def test_duplicate_actor_mapping_rejects(self):
        contract = self.read(names.CONTRACT)
        contract['actors'].append(contract['actors'][0])
        self.write(names.CONTRACT, contract)
        self.assert_naming_failure('93 actor identities')

    def test_formal_kingdom_cannot_be_invented_for_fragmented_Poland(self):
        contract = self.read(names.CONTRACT)
        actor = next(a for a in contract['actors'] if a['canonical_id'] == 'poland')
        actor.update(formal_name='Kingdom of Poland', descriptive_suffix=None,
                     registry_display_entity='DLVA-0112', label_kind='conventional_polity_title',
                     display_name='Poland - Kingdom of Poland', native_value='Kingdom of Poland')
        self.write(names.CONTRACT, contract)
        self.assert_naming_failure('bounded owner review')

    def test_universal_or_selected_bookmark_claim_is_rejected(self):
        contract = self.read(names.CONTRACT)
        contract['actors'][0]['valid_for_all_bookmarks'] = True
        self.write(names.CONTRACT, contract)
        self.assert_naming_failure('universal title')
        contract['actors'][0]['valid_for_all_bookmarks'] = False
        contract['context']['historical_bookmark_certified'] = True
        self.write(names.CONTRACT, contract)
        self.assert_naming_failure('not a selected historical start')

    def test_historical_research_and_ID_changes_are_rejected(self):
        d = self.read('historical-registry/faction-registry.json')
        d['records'][0]['id'] = 'DLVA-9999'
        self.write('historical-registry/faction-registry.json', d)
        self.assert_naming_failure('Research, IDs')

    def test_stale_registry_display_view_rejects(self):
        d = self.read(names.VIEW)
        d['records'][0]['display_name'] = 'Wrong old display'
        self.write(names.VIEW, d)
        self.assert_naming_failure('display view differs')

    def test_legacy_display_alias_loss_rejects(self):
        d = self.read(names.CONTRACT)
        d['actors'][0]['legacy_display_search_aliases'] = ['England']
        self.write(names.CONTRACT, d)
        self.assert_naming_failure('Legacy display/search alias removed')

    def test_additional_native_manifest_change_and_invalid_normalization_reject(self):
        build = self.read('CURRENT-BUILD.json')
        native = build['native_data']
        native['world/maps/base/map_regions.tga']['sha256'] = '0' * 64
        self.write('CURRENT-BUILD.json', build)
        self.assert_naming_failure('Unexpected native file or geometry change')
        with self.assertRaisesRegex(ValueError, 'Naming-only delta failed'):
            names.historical_native_manifest(self.root, native)

    def test_control_and_Unicode_line_separator_labels_reject_even_after_rebuild(self):
        for value in ['\x1b[31mEngland', 'England\u2028Injected', 'England\x85Injected']:
            with self.subTest(value=repr(value)):
                with self.assertRaisesRegex(ValueError, 'Invalid display label'):
                    names.clean_label(value)
                contract = self.read(names.CONTRACT)
                contract['actors'][0]['basic_name'] = value
                self.rebuild_displays(contract)
                self.assert_naming_failure('Basic English name differs')

    def test_alias_objects_and_duplicates_are_rejected(self):
        contract = self.read(names.CONTRACT)
        original = contract['actors'][0]['legacy_display_search_aliases']
        contract['actors'][0]['legacy_display_search_aliases'] = {s: 'object payload' for s in original}
        self.write(names.CONTRACT, contract)
        self.assert_naming_failure('unique list of strings')
        contract['actors'][0]['legacy_display_search_aliases'] = original + original[:1]
        self.write(names.CONTRACT, contract)
        self.assert_naming_failure('unique list of strings')

    def test_rebuilt_wrong_basic_realm_name_does_not_pass(self):
        contract = self.read(names.CONTRACT)
        contract['actors'][0]['basic_name'] = 'France'
        self.rebuild_displays(contract)
        self.assert_naming_failure('Basic English name differs')

    def test_old_value_contract_cannot_expand_to_unrelated_keys(self):
        contract = self.read(names.CONTRACT)
        contract['baseline_files']['data/text/expanded.txt']['old_values']['UNRELATED_KEY'] = 'old'
        self.write(names.CONTRACT, contract)
        self.assert_naming_failure('replacement key scope changed')

    def test_csv_contract_cannot_redirect_replacements_into_source_aliases(self):
        contract = self.read(names.CONTRACT)
        contract['baseline_files']['FACTION-ROSTER.csv']['display_field'] = 'source_aliases'
        self.write(names.CONTRACT, contract)
        self.assert_naming_failure('field scope changed')
