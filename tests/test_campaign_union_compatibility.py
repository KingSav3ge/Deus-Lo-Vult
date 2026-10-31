"""Self-contained mutation tests for campaign/union source compatibility QA."""
import copy
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from verify_campaign_union_compatibility import BASELINE, ERAS, UNION, YEARS, verify


class CampaignUnionCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dlva-campaign-union-qa-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root, self.campaign, self.research = (self.base / name for name in ('canonical', 'campaign', 'research'))
        self.build_fixture()

    def write(self, root, name, value):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def read(self, root, name):
        return json.loads((root / name).read_bytes())

    def pair(self, name, rows):
        self.write(self.research, UNION + name + '.json', rows)
        output = io.StringIO(newline='')
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value for key, value in row.items()})
        self.write(self.research, UNION + name + '.csv', output.getvalue())

    def report(self):
        return verify(self.root, self.campaign, self.research)

    def assert_failure(self, report, check):
        self.assertEqual(report['status'], 'FAIL', report['findings'])
        self.assertFalse(report['checks'][check])

    def build_fixture(self):
        special = {
            'DLVA-0052': ('Swiss Confederation', 1291, 1798, []),
            'DLVA-0365': ('Lombard League', 1167, None, ['milan']),
            'DLVA-0105': ('Livonian Confederation', 1435, 1561, []),
            'DLVA-0130': ('League of Lezhe', 1444, 1479, []),
            'DLVA-0271': ('Tlaxcalan Confederation', 1300, 1521, ['tlaxcalans']),
            'DLVA-0277': ('Haudenosaunee Confederacy', None, None, ['dlva_haudenosaunee']),
            'DLVA-0278': ('Wendat Confederacy', 1400, 1649, []),
        }
        records = []
        for number in range(1, 367):
            entity = f'DLVA-{number:04}'
            name, start, end, links = special.get(entity, (entity, None, None, []))
            records.append({'id': entity, 'canonical_name': name, 'start_year': start, 'end_year': end,
                            'start_precision': 'disputed' if entity == 'DLVA-0277' else 'year_inherited',
                            'end_precision': 'after_1250_not_day_resolved' if entity == 'DLVA-0365' else 'year_inherited',
                            'source_ids': [], 'editor_integration': {'editor_faction_ids': links,
                            'source_ids': [], 'identity_relation': 'league_reference' if entity == 'DLVA-0365' else 'research_reference',
                            'automatic_ownership_assignment': False, 'summer_1180_identity_certified': False}})
        self.write(self.root, 'CURRENT-BUILD.json', {'registry_records': 366, 'factions': 93})
        self.write(self.root, 'historical-registry/faction-registry.json', {'records': records})
        source_rows = [{'source_id': f'S{number:03}'} for number in range(1, 111)]
        self.write(self.root, 'historical-registry/registry-datasets.json', {'tables': {
            'Sources': source_rows,
            '1320-01-01': [{'entity_id': 'DLVA-0365', 'presence': 'ended_or_transformed', 'political_conditions': 'Later institutional phase, not perpetual league membership.'}],
            '1548-01-01': [{'entity_id': 'DLVA-0365', 'presence': 'ended_or_transformed', 'political_conditions': 'No automatic transfer to the duchy.'}],
        }})
        self.write(self.root, 'FACTION-ROSTER.csv', 'canonical_id\nmilan\ntlaxcalans\ndlva_haudenosaunee\n' + ''.join(f'actor_{n}\n' for n in range(90)))
        self.write(self.root, 'historical-registry/formation-event-designs.json', {
            'status': 'validated_design_catalogue_not_installed_game_scripts',
            'automatic_activation': False, 'automatic_annexation': False, 'automatic_historical_dissolution': False,
            'events': [{'event_id': f'UN-{n:03}', 'forms_entity_id': f'DLVA-{n + 1:04}',
                        'editor_identity_candidates': [], 'constituent_ids': [], 'source_ids': [], 'runtime_adapter': None,
                        'runtime_status': 'not_executable_requires_validated_province_dynastic_and_runtime_bindings',
                        'date_alone_is_sufficient': False, 'force_historical_dissolution': False} for n in range(33)],
        })
        editor = {'campaign': 'Ascendance_Editing', 'start_date': '1180 summer', 'approved_as_final_playable_bookmark': False}
        policy = {'installed_editor_baseline': editor,
                  'registry_research_snapshots': ['1000-01-01', '1180-01-01', '1320-01-01', '1548-01-01']}
        self.write(self.root, 'config/campaign-bookmarks.json', policy)
        self.write(self.root, 'CAMPAIGN-SUPPORT-POLICY.json', {'campaign_start': '1180 summer',
            'major_content_cutoff_year': 1780, 'minimal_event_support_through': '1800-01-01',
            'hard_stop_at_content_cutoffs': False, 'intended_play': 'open-ended continuation',
            'registry_snapshot_dates_are_fixed_campaign_starts': False, 'technical_engine_end_date': '9999 winter'})
        self.write(self.root, 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt', 'campaign Ascendance_Editing\nstart_date 1180 summer\nend_date 9999 winter\ntimescale 0.50\n')
        selected = copy.deepcopy(policy)
        selected.update({'research_snapshot_dates_are_locked_campaign_starts': False,
            'support_policy_reference': 'CAMPAIGN-SUPPORT-POLICY.json',
            'candidate_years_are_context_not_approved_start_dates': True,
            'unselected_assistant_suggestions': [{'year': 1282, 'status': 'not_selected'}, {'year': 1368, 'status': 'withdrawn'}],
            'selection_status': 'nine_campaign_years_selected_exact_dates_and_native_scenarios_pending',
            'selected_campaign_groups': [{'id': era, 'years': list(YEARS[n * 3:n * 3 + 3])} for n, era in enumerate(('early_medieval', 'middle_medieval', 'late_medieval'))],
            'selected_bookmarks': [{'id': f'campaign_{year}', 'year': year, 'era': era, 'exact_start_date': None,
                                    'runtime_verified_playable': False, 'status': 'year_selected_research_and_native_scenario_pending',
                                    'historical_anchor_status': 'research_candidate_not_locked'} for year, era in zip(YEARS, ERAS)],
            'candidates': [{'id': 'norman_invasion_england', 'historical_year_options': [1066], 'selected_year': 1066,
                            'exact_start_date': None, 'status': 'year_selected_exact_date_pending'},
                           {'id': 'fall_constantinople', 'historical_year_options': [1453],
                            'exact_start_date': None, 'status': 'not_selected_reference_only'}]})
        self.write(self.campaign, 'config/campaign-bookmarks.json', selected)
        self.write(self.campaign, 'campaigns/workstream-state.json', {'source_baseline': BASELINE,
            'branch': 'dlva/campaigns/nine-bookmark-events', 'stage': 'selection_recorded_implementation_pending',
            'canonical_native_changed': False, 'runtime_tested': False,
            'batches': [], 'bookmarks': [{'id': f'campaign_{year}', 'year': year, 'era': era, 'exact_start_date': None,
                'research': 'pending', 'candidate_files': 'pending', 'event_catalogue': 'pending', 'native_runtime': 'not_run'} for year, era in zip(YEARS, ERAS)]})
        candidates = [{'entity_id': entity, 'proposed_faction_name': name, 'union_type': 'league',
                       'single_faction': True, 'constituents_remain_research_records': True, 'decision': 'Research design only.',
                       'existing_engine_links': links, 'runtime_implemented': False} for entity, (name, _, _, links) in special.items()]
        self.pair('candidates', candidates)
        metadata = {'title': 'A scoped source title', 'status': 200, 'sha256': 'a' * 64, 'accessed_on': '2026-10-30',
                    'url': 'https://history.example.test/source', 'final_url': 'https://history.example.test/source'}
        self.write(self.research, UNION + 'swiss-source.json', dict(metadata, source_id='UNION-S01', scope='Bounded institutional account.', short_excerpt='Recorded excerpt.'))
        self.write(self.research, UNION + 'hanseatic-league/faction-proposal.json', {
            'proposal_key': 'union-hanseatic-league', 'faction_display_name': 'Hanseatic League', 'single_faction': True,
            'historical_registry_id': None, 'formation_year': None, 'formation_precision': 'gradual_formation_not_single_year',
            'formal_dissolution_date': None, 'last_historic_convention': '1669-07',
            'runtime_implemented': False, 'automatic_ownership_assignment': False, 'numeric_profile_change': False,
            'dated_phases': [{'phase': name, 'aims': ['A qualified institutional objective.']} for name in ['Networks', 'City alliance', 'Later weakening']],
        })
        self.write(self.research, UNION + 'hanseatic-league/sources.json', [dict(metadata, source_id=f'HANSE-{n:02}') for n in range(1, 4)])
        self.pair('hanseatic-league/claims', [{'claim_id': f'HANSE-C{n:02}', 'source_id': f'HANSE-{1 + n % 3:02}',
            'locator': 'Named passage', 'claim': 'A scoped historical claim.', 'short_excerpt': 'Recorded words.',
            'design_implication': 'Design context, not implemented behavior.'} for n in range(1, 7)])

    def test_pending_packets_pass_without_git_or_writes_and_keep_all_72_native_cells_blocked(self):
        before = {path: path.read_bytes() for path in self.base.rglob('*') if path.is_file()}
        result = self.report()
        self.assertEqual(result['status'], 'PASS', result['checks'])
        self.assertEqual(result['implementation_status'], 'IMPLEMENTATION_PENDING')
        self.assertEqual(len(result['proposal_year_context']), 72)
        self.assertEqual(result['year_relation_counts'], {'before_recorded_start': 35,
            'after_recorded_start_not_presence_certification': 18, 'same_year_as_recorded_start': 1, 'unknown_start': 18})
        self.assertTrue(all(row['native_readiness'] == 'BLOCKED' and row['historical_presence_inferred'] is False for row in result['proposal_year_context']))
        self.assertFalse(result['native_tested'])
        self.assertEqual(before, {path: path.read_bytes() for path in self.base.rglob('*') if path.is_file()})

    def test_lombard_null_end_does_not_erase_later_ended_snapshot_evidence(self):
        result = self.report()
        row = next(row for row in result['proposal_year_context'] if row['proposal_key'] == 'DLVA-0365' and row['year'] == 1444)
        self.assertIsNone(row['recorded_end_year'])
        self.assertTrue(row['unknown_end_does_not_mean_open_validity'])
        self.assertTrue(all(item['presence'] == 'ended_or_transformed' for item in row['canonical_snapshot_context_not_bookmark_proof']))
        self.assertFalse(row['historical_presence_inferred'])

    def test_bad_candidate_id_fails_despite_matching_csv_json(self):
        rows = self.read(self.research, UNION + 'candidates.json')
        rows[0]['entity_id'] = 'DLVA-9999'
        self.pair('candidates', rows)
        self.assert_failure(self.report(), 'seven_union_candidates_have_stable_unique_existing_ids')

    def test_known_but_unapproved_actor_cannot_be_allocated_to_swiss(self):
        rows = self.read(self.research, UNION + 'candidates.json')
        rows[0]['existing_engine_links'] = ['milan']
        self.pair('candidates', rows)
        self.assert_failure(self.report(), 'union_design_preserves_research_links_and_no_native_allocation')

    def test_matching_empty_strings_do_not_replace_engine_id_arrays(self):
        registry = self.read(self.root, 'historical-registry/faction-registry.json')
        next(row for row in registry['records'] if row['id'] == 'DLVA-0052')['editor_integration']['editor_faction_ids'] = ''
        self.write(self.root, 'historical-registry/faction-registry.json', registry)
        rows = self.read(self.research, UNION + 'candidates.json')
        rows[0]['existing_engine_links'] = ''
        self.pair('candidates', rows)
        result = self.report()
        self.assert_failure(result, 'union_design_preserves_research_links_and_no_native_allocation')
        self.assertFalse(result['checks']['canonical_links_remain_research_without_automatic_ownership'])

    def test_float_chronology_is_not_coerced_to_an_inherited_integer(self):
        data = self.read(self.root, 'historical-registry/faction-registry.json')
        next(row for row in data['records'] if row['id'] == 'DLVA-0052')['start_year'] = 1291.0
        self.write(self.root, 'historical-registry/faction-registry.json', data)
        self.assert_failure(self.report(), 'union_design_preserves_research_links_and_no_native_allocation')

    def test_csv_disagreement_is_not_hidden_by_valid_json(self):
        path = self.research / UNION / 'candidates.csv'
        path.write_text(path.read_text().replace('True', 'False', 1))
        self.assert_failure(self.report(), 'union_candidate_csv_json_cells_preserve_types')

    def test_unselected_years_cannot_be_promoted_even_if_ledger_matches(self):
        for year in (1282, 1368, 1453):
            with self.subTest(year=year):
                selected = self.read(self.campaign, 'config/campaign-bookmarks.json')
                ledger = self.read(self.campaign, 'campaigns/workstream-state.json')
                selected['selected_bookmarks'][4].update(id=f'campaign_{year}', year=year)
                ledger['bookmarks'][4].update(id=f'campaign_{year}', year=year)
                self.write(self.campaign, 'config/campaign-bookmarks.json', selected)
                self.write(self.campaign, 'campaigns/workstream-state.json', ledger)
                self.assert_failure(self.report(), 'nine_selected_ids_years_eras_are_exact_and_typed')

    def test_ledger_drift_fails_even_when_config_is_valid(self):
        ledger = self.read(self.campaign, 'campaigns/workstream-state.json')
        ledger['bookmarks'][0]['era'] = 'late_medieval'
        self.write(self.campaign, 'campaigns/workstream-state.json', ledger)
        self.assert_failure(self.report(), 'campaign_ledger_matches_selected_ids_years_eras_and_unknown_dates')

    def test_campaign_baseline_label_rejects_boolean_or_different_commit(self):
        ledger = self.read(self.campaign, 'campaigns/workstream-state.json')
        for value in (True, 'a' * 40, '6142260'):
            with self.subTest(value=value):
                ledger['source_baseline'] = value
                self.write(self.campaign, 'campaigns/workstream-state.json', ledger)
                self.assert_failure(self.report(), 'ledger_names_reviewed_baseline_branch_and_pending_stage')

    def test_completion_metadata_cannot_contradict_pending_content(self):
        ledger = self.read(self.campaign, 'campaigns/workstream-state.json')
        ledger['stage'] = 'native_scenarios_completed'
        self.write(self.campaign, 'campaigns/workstream-state.json', ledger)
        self.assert_failure(self.report(), 'ledger_names_reviewed_baseline_branch_and_pending_stage')
        selected = self.read(self.campaign, 'config/campaign-bookmarks.json')
        selected['selected_bookmarks'][0]['status'] = 'historically_verified_playable'
        self.write(self.campaign, 'config/campaign-bookmarks.json', selected)
        self.assert_failure(self.report(), 'selected_campaign_statuses_do_not_claim_completed_research_or_native_delivery')

    def test_support_cutoff_drift_and_false_automatic_stops_are_rejected(self):
        original = self.read(self.root, 'CAMPAIGN-SUPPORT-POLICY.json')
        for key, value in (('major_content_cutoff_year', 1780.0), ('minimal_event_support_through', '1780-01-01'),
                           ('hard_stop_at_content_cutoffs', True), ('registry_snapshot_dates_are_fixed_campaign_starts', True)):
            with self.subTest(key=key):
                changed = dict(original, **{key: value})
                self.write(self.root, 'CAMPAIGN-SUPPORT-POLICY.json', changed)
                self.assert_failure(self.report(), 'support_cutoffs_do_not_become_automatic_stops')

    def test_campaign_support_reference_cannot_silently_point_to_another_policy(self):
        selected = self.read(self.campaign, 'config/campaign-bookmarks.json')
        selected['support_policy_reference'] = 'different-unreviewed-policy.json'
        self.write(self.campaign, 'config/campaign-bookmarks.json', selected)
        self.assert_failure(self.report(), 'support_cutoffs_do_not_become_automatic_stops')

    def test_unselected_context_metadata_must_not_claim_other_years_accepted(self):
        original = self.read(self.campaign, 'config/campaign-bookmarks.json')
        changed = copy.deepcopy(original)
        changed['candidate_years_are_context_not_approved_start_dates'] = False
        self.write(self.campaign, 'config/campaign-bookmarks.json', changed)
        self.assert_failure(self.report(), 'legacy_aliases_are_context_not_extra_selected_campaigns')
        changed = copy.deepcopy(original)
        changed['unselected_assistant_suggestions'][0]['status'] = 'accepted'
        self.write(self.campaign, 'config/campaign-bookmarks.json', changed)
        self.assert_failure(self.report(), 'legacy_aliases_are_context_not_extra_selected_campaigns')

    def test_native_calendar_end_and_literal_timescale_drift_are_rejected(self):
        name = 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt'
        original = (self.root / name).read_text()
        for value in (original.replace('9999 winter', '1800 winter'), original.replace('0.50', '1.00'), original.replace('0.50', '0.5')):
            with self.subTest(value=value):
                self.write(self.root, name, value)
                self.assert_failure(self.report(), 'native_fixture_retains_declared_end_date_and_literal_timescale')

    def test_duplicate_conflicting_native_calendar_directives_are_rejected(self):
        name = 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt'
        original = (self.root / name).read_text()
        for line, check in [('start_date 1200 winter', 'canonical_1180_fixture_and_research_dates_are_preserved'),
                            ('end_date 1780 winter', 'native_fixture_retains_declared_end_date_and_literal_timescale'),
                            ('timescale 0.25', 'native_fixture_retains_declared_end_date_and_literal_timescale')]:
            with self.subTest(line=line):
                self.write(self.root, name, original + line + '\n')
                self.assert_failure(self.report(), check)

    def test_year_only_selection_cannot_silently_gain_january_first_precision(self):
        selected = self.read(self.campaign, 'config/campaign-bookmarks.json')
        selected['selected_bookmarks'][0]['exact_start_date'] = '1066-01-01'
        self.write(self.campaign, 'config/campaign-bookmarks.json', selected)
        self.assert_failure(self.report(), 'exact_bookmark_dates_remain_unselected_and_native_unverified')

    def test_dangling_hanseatic_source_fails_when_exports_agree(self):
        claims = self.read(self.research, UNION + 'hanseatic-league/claims.json')
        claims[0]['source_id'] = 'HANSE-99'
        self.pair('hanseatic-league/claims', claims)
        self.assert_failure(self.report(), 'six_hanseatic_claims_join_three_unique_packet_sources')

    def test_hanseatic_unknown_identity_cannot_be_replaced_with_a_swiss_id(self):
        proposal = self.read(self.research, UNION + 'hanseatic-league/faction-proposal.json')
        proposal['historical_registry_id'] = 'DLVA-0052'
        self.write(self.research, UNION + 'hanseatic-league/faction-proposal.json', proposal)
        self.assert_failure(self.report(), 'hanseatic_identity_and_formation_dates_remain_unallocated_unknown')

    def test_last_hanseatic_convention_is_not_an_automatic_dissolution(self):
        proposal = self.read(self.research, UNION + 'hanseatic-league/faction-proposal.json')
        proposal['formal_dissolution_date'] = '1669-07'
        self.write(self.research, UNION + 'hanseatic-league/faction-proposal.json', proposal)
        self.assert_failure(self.report(), 'hanseatic_identity_and_formation_dates_remain_unallocated_unknown')

    def test_hanseatic_phase_qualification_cannot_hide_numeric_profile_parameters(self):
        proposal = self.read(self.research, UNION + 'hanseatic-league/faction-proposal.json')
        proposal['dated_phases'][0]['qualification'] = {'invasion_priority': 999}
        self.write(self.research, UNION + 'hanseatic-league/faction-proposal.json', proposal)
        self.assert_failure(self.report(), 'hanseatic_phase_rationale_is_text_without_numeric_engine_parameters')

    def test_false_implementation_flags_are_strict_booleans(self):
        rows = self.read(self.research, UNION + 'candidates.json')
        rows[0]['runtime_implemented'] = 0
        self.pair('candidates', rows)
        self.assert_failure(self.report(), 'union_design_preserves_research_links_and_no_native_allocation')
        rows[0]['runtime_implemented'] = True
        self.pair('candidates', rows)
        self.assert_failure(self.report(), 'union_design_preserves_research_links_and_no_native_allocation')

    def test_false_native_campaign_claim_is_rejected(self):
        ledger = self.read(self.campaign, 'campaigns/workstream-state.json')
        ledger['runtime_tested'] = True
        self.write(self.campaign, 'campaigns/workstream-state.json', ledger)
        self.assert_failure(self.report(), 'campaign_implementation_is_pending_not_scenario_delivery')

    def test_integer_hash_is_not_accepted_as_recorded_source_hash(self):
        sources = self.read(self.research, UNION + 'hanseatic-league/sources.json')
        sources[0]['sha256'] = int('1' * 64)
        self.write(self.research, UNION + 'hanseatic-league/sources.json', sources)
        self.assert_failure(self.report(), 'hanseatic_source_metadata_is_typed_without_external_readback')

    def test_formation_design_cannot_gain_an_automatic_runtime_adapter(self):
        designs = self.read(self.root, 'historical-registry/formation-event-designs.json')
        designs['events'][0]['runtime_adapter'] = 'unverified_adapter'
        self.write(self.root, 'historical-registry/formation-event-designs.json', designs)
        self.assert_failure(self.report(), '33_formation_designs_remain_research_not_automatic_runtime')

    def test_formation_implementation_claim_cannot_hide_behind_a_null_adapter(self):
        original = self.read(self.root, 'historical-registry/formation-event-designs.json')
        for scope in ('catalogue', 'event'):
            with self.subTest(scope=scope):
                changed = copy.deepcopy(original)
                if scope == 'catalogue':
                    changed['status'] = 'installed_runtime_scripts'
                else:
                    changed['events'][0]['runtime_status'] = 'implemented'
                self.write(self.root, 'historical-registry/formation-event-designs.json', changed)
                self.assert_failure(self.report(), '33_formation_designs_remain_research_not_automatic_runtime')

    def test_formation_ids_and_constituent_references_must_resolve(self):
        original = self.read(self.root, 'historical-registry/formation-event-designs.json')
        changed = copy.deepcopy(original)
        for n, event in enumerate(changed['events']):
            event['event_id'] = n
        self.write(self.root, 'historical-registry/formation-event-designs.json', changed)
        self.assert_failure(self.report(), '33_formation_designs_remain_research_not_automatic_runtime')
        changed = copy.deepcopy(original)
        changed['events'][0]['constituent_ids'] = ['DLVA-9999']
        self.write(self.root, 'historical-registry/formation-event-designs.json', changed)
        self.assert_failure(self.report(), '33_formation_designs_remain_research_not_automatic_runtime')

    def test_lombard_ended_context_cannot_be_deleted_or_changed_to_permanent_presence(self):
        original = self.read(self.root, 'historical-registry/registry-datasets.json')
        for change in ('delete', 'present'):
            with self.subTest(change=change):
                altered = copy.deepcopy(original)
                if change == 'delete':
                    altered['tables']['1320-01-01'] = []
                else:
                    altered['tables']['1320-01-01'][0]['presence'] = 'present'
                self.write(self.root, 'historical-registry/registry-datasets.json', altered)
                self.assert_failure(self.report(), 'lombard_unknown_end_and_later_ended_context_are_preserved')
        self.write(self.root, 'historical-registry/registry-datasets.json', original)
        registry = self.read(self.root, 'historical-registry/faction-registry.json')
        next(row for row in registry['records'] if row['id'] == 'DLVA-0365')['end_precision'] = 'exact_year'
        self.write(self.root, 'historical-registry/faction-registry.json', registry)
        self.assert_failure(self.report(), 'lombard_unknown_end_and_later_ended_context_are_preserved')

    def test_nonfinite_and_duplicate_json_are_structured_failures(self):
        path = self.research / UNION / 'swiss-source.json'
        original = path.read_text()
        for malformed in (original.replace('"status": 200', '"status": 200, "status": 200'),
                          original.replace('"status": 200', '"status": NaN'), '[]'):
            with self.subTest(malformed=malformed[:50]):
                path.write_text(malformed)
                self.assert_failure(self.report(), 'inputs_are_complete_unambiguous_and_well_typed')


if __name__ == '__main__':
    unittest.main()
