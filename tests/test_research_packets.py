"""Regressions for corrupted/stale packet joins and overclaimed evidence."""
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from verify_research_packets import (
    BASELINE_INPUTS, CURRENT_INPUTS, DATED, HISTORY, PACKET_FILES, TRIAGE, csv_agrees, verify,
)


class ResearchPacketTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dlva-research-packets-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        names = set(PACKET_FILES + BASELINE_INPUTS + CURRENT_INPUTS)
        names.update(HISTORY + '/' + Path(name).name for name in BASELINE_INPUTS)
        for name in names:
            source = ROOT / name
            if source.is_file():
                target = self.root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)

    def report(self):
        return verify(self.root)

    def read_json(self, name):
        return json.loads((self.root / name).read_bytes())

    def write_json(self, name, value):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')

    def rewrite_pair(self, prefix, name, change):
        """Corrupt both exports consistently to exercise semantic checks."""
        records = self.read_json(prefix + name + '.json')
        change(records)
        self.write_json(prefix + name + '.json', records)
        fields = list(records[0])
        output = io.StringIO(newline='')
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for record in records:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict))
                             else '' if value is None else value for key, value in record.items()})
        (self.root / (prefix + name + '.csv')).write_bytes(output.getvalue().encode('utf-8'))

    def archive_context_and_change_current(self):
        current = BASELINE_INPUTS[0]
        expected = self.read_json(TRIAGE + 'receipt.json')['inputs'][current]
        history = HISTORY + '/' + Path(current).name
        candidates = [self.root / current, self.root / history]
        original = next(path.read_bytes() for path in candidates
                        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected)
        target = self.root / history
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(original)
        self.write_json(current, {'edition': '2026.10.31.1', 'notice': 'New edition provenance must not rewrite old receipt.'})
        return current, history

    def assert_failed(self, result, check):
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks'][check], result['details'])

    def test_complete_extracted_packet_passes_without_git_or_writes(self):
        before = {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob('*') if path.is_file()}
        self.assertFalse((self.root / '.git').exists())
        result = self.report()
        self.assertEqual(result['status'], 'PASS', result['details'])
        self.assertEqual(result['details']['counts'], {
            'triage_rows': 15, 'triage_actors': 13, 'claims': 5,
            'packet_local_sources': 5, 'canonical_registry_records': 366, 'canonical_sources': 110,
        })
        for key in ('native_tested', 'historical_claims_verified', 'external_quotes_or_http_bodies_revalidated',
                    'network_access_performed', 'source_or_owner_packet_modified'):
            self.assertIs(result[key], False)
        self.assertEqual(before, {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob('*') if path.is_file()})

    def test_exact_pinned_history_allows_new_current_context_without_rewriting_receipt(self):
        current, history = self.archive_context_and_change_current()
        receipt_before = (self.root / (TRIAGE + 'receipt.json')).read_bytes()
        result = self.report()
        self.assertEqual(result['status'], 'PASS', result['details'])
        self.assertEqual(result['details']['resolved_baseline_inputs'][current], history)
        self.assertEqual((self.root / (TRIAGE + 'receipt.json')).read_bytes(), receipt_before)

    def test_stale_context_without_exact_history_cannot_pass(self):
        current, history = self.archive_context_and_change_current()
        (self.root / history).unlink()
        self.assert_failed(self.report(), 'baseline_input_' + Path(current).name)

    def test_wrong_history_hash_is_rejected_even_with_plausible_edition(self):
        current, history = self.archive_context_and_change_current()
        data = self.read_json(history)
        data['observed_base_combined_edition'] = '2026.10.30.2'
        data['scope'] = 'Plausible but different archived source bytes'
        self.write_json(history, data)
        self.assert_failed(self.report(), 'baseline_input_' + Path(current).name)

    def test_context_and_receipt_rehash_cannot_replace_the_fixed_reviewed_baseline(self):
        current, history = self.archive_context_and_change_current()
        forged = self.read_json(history)
        forged['scope'] = 'Forged alternate baseline context'
        self.write_json(current, forged)
        receipt = self.read_json(TRIAGE + 'receipt.json')
        receipt['inputs'][current] = hashlib.sha256((self.root / current).read_bytes()).hexdigest()
        self.write_json(TRIAGE + 'receipt.json', receipt)
        self.assert_failed(self.report(), 'receipt_input_set_is_bounded')

    def test_other_history_directory_is_not_an_allowed_fallback(self):
        current, history = self.archive_context_and_change_current()
        wrong = self.root / 'reports/coordinator/history/2026.10.30.1/runtime-registry-context.json'
        wrong.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(self.root / history, wrong)
        self.assert_failed(self.report(), 'baseline_input_' + Path(current).name)

    def test_current_master_and_crosswalk_cannot_be_replaced_by_older_history(self):
        name = 'historical-registry/registry-editor-crosswalk.csv'
        history = self.root / HISTORY / Path(name).name
        history.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.root / name, history)
        with (self.root / name).open('ab') as stream:
            stream.write(b'\n')
        self.assert_failed(self.report(), 'baseline_input_' + Path(name).name)

    def test_receipt_cannot_select_an_arbitrary_input_path(self):
        receipt = self.read_json(TRIAGE + 'receipt.json')
        receipt['inputs']['README.md'] = 'a' * 64
        self.write_json(TRIAGE + 'receipt.json', receipt)
        self.assert_failed(self.report(), 'receipt_input_set_is_bounded')

    def test_duplicate_correspondence_cannot_hide_an_omitted_actor(self):
        self.rewrite_pair(TRIAGE, 'evidence', lambda rows: rows.__setitem__(-1, dict(rows[0])))
        self.assert_failed(self.report(), 'triage_15_pairs_cover_the_exact_13_actor_queue')

    def test_dangling_registry_id_fails_even_when_both_exports_agree(self):
        def corrupt(rows):
            next(row for row in rows if row['entity_id'])['entity_id'] = 'DLVA-9999'
        self.rewrite_pair(TRIAGE, 'evidence', corrupt)
        result = self.report()
        self.assertTrue(result['checks']['triage_csv_json_cells_agree'])
        self.assert_failed(result, 'triage_record_correspondences_and_unknowns_are_preserved')

    def test_invented_runtime_character_cannot_pass_an_empty_actor_table(self):
        self.rewrite_pair(TRIAGE, 'evidence', lambda rows: rows[0].__setitem__('runtime_characters', 1))
        self.assert_failed(self.report(), 'triage_engine_observations_match_empty_source_actors')

    def test_unknown_research_date_cannot_be_replaced_with_an_invented_year(self):
        self.rewrite_pair(TRIAGE, 'evidence', lambda rows: rows[0].__setitem__('start_year', 1180))
        self.assert_failed(self.report(), 'triage_record_correspondences_and_unknowns_are_preserved')

    def test_research_link_must_not_gain_summer_fixture_certification(self):
        self.rewrite_pair(TRIAGE, 'evidence', lambda rows: rows[0].__setitem__('summer_1180_identity_certified', True))
        self.assert_failed(self.report(), 'triage_does_not_certify_summer_identity_or_owner_decisions')

    def test_receipt_native_success_flag_is_rejected(self):
        receipt = self.read_json(TRIAGE + 'receipt.json')
        receipt['native_tested'] = True
        self.write_json(TRIAGE + 'receipt.json', receipt)
        self.assert_failed(self.report(), 'triage_receipt_keeps_native_gate_open')

    def test_non_object_receipt_returns_structured_failure(self):
        self.write_json(TRIAGE + 'receipt.json', [])
        result = self.report()
        self.assert_failed(result, 'packet_inputs_are_complete_and_unambiguous')
        self.assertIn('must be a JSON object', result['details']['packet_inputs_are_complete_and_unambiguous'])

    def test_receipt_counts_do_not_coerce_floats_to_integers(self):
        receipt = self.read_json(TRIAGE + 'receipt.json')
        receipt['rows'] = 15.0
        self.write_json(TRIAGE + 'receipt.json', receipt)
        self.assert_failed(self.report(), 'triage_receipt_counts_match_packet')

    def test_linked_chronology_does_not_coerce_float_years_to_integers(self):
        def corrupt(rows):
            row = next(item for item in rows if item['entity_id'] == 'DLVA-0169')
            row['start_year'] = 1080.0
        self.rewrite_pair(TRIAGE, 'evidence', corrupt)
        result = self.report()
        self.assertTrue(result['checks']['triage_csv_json_cells_agree'])
        self.assert_failed(result, 'triage_record_correspondences_and_unknowns_are_preserved')

    def test_csv_array_types_cannot_silently_differ_from_json(self):
        path = self.root / (TRIAGE + 'evidence.csv')
        rows = list(csv.DictReader(io.StringIO(path.read_text(encoding='utf-8'))))
        rows[0]['record_source_ids'] = '"[]"'
        output = io.StringIO(newline='')
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        path.write_bytes(output.getvalue().encode('utf-8'))
        self.assert_failed(self.report(), 'triage_csv_json_cells_agree')

    def test_csv_json_nested_values_keep_numeric_and_boolean_types_distinct(self):
        self.assertFalse(csv_agrees([{'review_data': [1080]}], [{'review_data': '[1080.0]'}]))
        self.assertFalse(csv_agrees([{'review_data': {'enabled': True}}], [{'review_data': '{"enabled": 1}'}]))

    def test_dangling_packet_source_fails_when_claim_exports_match(self):
        self.rewrite_pair(DATED, 'claims', lambda rows: rows[0].__setitem__('source_ids', ['DIR-99']))
        result = self.report()
        self.assertTrue(result['checks']['dated_claim_csv_json_cells_agree'])
        self.assert_failed(result, 'dated_claim_sources_entities_and_engine_correspondences_resolve')

    def test_conflicting_chronology_cannot_be_promoted_to_a_supported_ruler(self):
        self.rewrite_pair(DATED, 'claims', lambda rows: rows[1].__setitem__('status', 'supported_source_scope'))
        self.assert_failed(self.report(), 'dated_kyiv_chronology_conflict_remains_explicit')

    def test_claim_must_keep_its_explicit_not_established_limits(self):
        self.rewrite_pair(DATED, 'claims', lambda rows: rows[0].__setitem__('not_established', ''))
        self.assert_failed(self.report(), 'dated_claims_retain_field_scope_interpretation_and_limits')

    def test_source_access_metadata_requires_a_real_date_and_full_hash(self):
        sources = self.read_json(DATED + 'sources.json')
        sources[0]['sha256'] = 'reported hash only'
        sources[0]['accessed_on'] = '2026-02-30'
        self.write_json(DATED + 'sources.json', sources)
        self.assert_failed(self.report(), 'dated_source_access_metadata_is_well_formed_not_live_verified')

    def test_integer_source_hash_is_not_coerced_to_a_hexadecimal_string(self):
        sources = self.read_json(DATED + 'sources.json')
        sources[0]['sha256'] = int('1' * 64)
        self.write_json(DATED + 'sources.json', sources)
        self.assert_failed(self.report(), 'dated_source_access_metadata_is_well_formed_not_live_verified')

    def test_http_status_requires_an_integer_not_an_equal_float(self):
        sources = self.read_json(DATED + 'sources.json')
        sources[0]['status'] = 200.0
        self.write_json(DATED + 'sources.json', sources)
        self.assert_failed(self.report(), 'dated_source_access_metadata_is_well_formed_not_live_verified')

    def test_nonfinite_json_constants_and_numeric_overflow_are_rejected(self):
        path = self.root / (DATED + 'sources.json')
        original = path.read_text()
        for token in ('NaN', 'Infinity', '-Infinity', '1e9999'):
            with self.subTest(token=token):
                path.write_text(original.replace('"DIR-01"', '"DIR-01", "unscoped_number": ' + token, 1))
                self.assert_failed(self.report(), 'packet_inputs_are_complete_and_unambiguous')

    def test_forbidden_source_body_cannot_be_marked_consulted(self):
        limits = self.read_json(DATED + 'access-limits.json')
        limits['failed_access'][0]['content_consulted'] = True
        self.write_json(DATED + 'access-limits.json', limits)
        self.assert_failed(self.report(), 'failed_sources_are_explicitly_unconsulted')

    def test_excluded_namesake_cannot_be_substituted_as_successful_source(self):
        limits = self.read_json(DATED + 'access-limits.json')
        sources = self.read_json(DATED + 'sources.json')
        sources[0]['url'] = sources[0]['final_url'] = limits['excluded_namesake']['url']
        self.write_json(DATED + 'sources.json', sources)
        self.assert_failed(self.report(), 'excluded_namesake_is_not_a_consulted_source')

    def test_duplicate_json_key_cannot_override_a_failed_access_record(self):
        path = self.root / (TRIAGE + 'receipt.json')
        path.write_text(path.read_text().replace('"native_tested": false', '"native_tested": true, "native_tested": false'))
        self.assert_failed(self.report(), 'packet_inputs_are_complete_and_unambiguous')


if __name__ == '__main__':
    unittest.main()
