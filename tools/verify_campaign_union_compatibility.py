"""Read-only compatibility QA for separate campaign and union-design snapshots.

PASS means the source packets join coherently; all proposed campaign/union
implementations remain pending. No historical presence, quote, engine support
or native playability is inferred. No Git, network or owner edits are required.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re

from verify_research_packets import (
    calendar_date, csv_agrees, csv_data, https_url, json_data, object_rows,
    object_value, same_json,
)


ROOT = Path(__file__).resolve().parents[1]
BASELINE = '61422607177de62a4ea4b076778196146d21be43'
YEARS = (1060, 1100, 1180, 1225, 1280, 1330, 1380, 1428, 1444)
ERAS = ('early_medieval',) * 3 + ('middle_medieval',) * 3 + ('late_medieval',) * 3
UNION = 'historical-registry/research/union-faction-design/'
ENTITY_IDS = {'DLVA-0052', 'DLVA-0365', 'DLVA-0105', 'DLVA-0130', 'DLVA-0271', 'DLVA-0277', 'DLVA-0278'}
CANONICAL_FILES = (
    'CURRENT-BUILD.json', 'config/campaign-bookmarks.json',
    'CAMPAIGN-SUPPORT-POLICY.json', 'FACTION-ROSTER.csv',
    'historical-registry/faction-registry.json', 'historical-registry/registry-datasets.json',
    'historical-registry/formation-event-designs.json',
    'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt',
)
CAMPAIGN_FILES = ('config/campaign-bookmarks.json', 'campaigns/workstream-state.json')
RESEARCH_FILES = tuple(UNION + name for name in (
    'candidates.json', 'candidates.csv', 'swiss-source.json',
    'hanseatic-league/faction-proposal.json', 'hanseatic-league/claims.json',
    'hanseatic-league/claims.csv', 'hanseatic-league/sources.json',
))


def string_ids(value):
    return isinstance(value, list) and all(isinstance(item, str) and item for item in value) and len(value) == len(set(value))


def verify(root=ROOT, campaign_root=None, research_root=None):
    roots = {'canonical': Path(root).absolute(),
             'campaign': Path(campaign_root if campaign_root is not None else root).absolute(),
             'research': Path(research_root if research_root is not None else root).absolute()}
    checks, findings, inputs, rows = {}, [], {}, []

    def check(name, good):
        checks[name] = bool(good)

    def read(scope, name):
        path = roots[scope] / name
        if any(part.is_symlink() for part in (path, *path.parents)):
            raise ValueError('Symlink input refused: ' + scope + ':' + name)
        try:
            raw = path.read_bytes()
        except OSError as error:
            raise ValueError('Required snapshot file missing/unreadable: ' + scope + ':' + name) from error
        if raw.startswith(b'version https://git-lfs.github.com/spec/v1'):
            raise ValueError('Unhydrated pointer: ' + scope + ':' + name)
        inputs[scope + ':' + name] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        return raw

    def finish():
        return {'status': 'PASS' if checks and all(checks.values()) else 'FAIL',
                'implementation_status': 'IMPLEMENTATION_PENDING', 'native_readiness': 'BLOCKED',
                'checks': checks, 'findings': findings, 'inputs': inputs,
                'proposal_year_context': rows,
                'year_relation_counts': dict(collections.Counter(row['recorded_year_relation'] for row in rows)),
                'native_tested': False, 'historical_presence_inferred': False,
                'historical_claims_verified': False, 'external_quotes_revalidated': False,
                'reviewed_baseline_label': BASELINE, 'git_or_remote_provenance_verified': False,
                'network_access_performed': False, 'source_modified': False,
                'scope': 'Structural source QA only. A PASS does not allocate actors, implement scenarios, certify historical dates or qualify native gameplay.'}

    try:
        data = {}
        for scope, names in (('canonical', CANONICAL_FILES), ('campaign', CAMPAIGN_FILES), ('research', RESEARCH_FILES)):
            data[scope] = {name: read(scope, name) for name in names}

        def obj(scope, name):
            return object_value(json_data(data[scope][name]), scope + ':' + name)

        build = obj('canonical', 'CURRENT-BUILD.json')
        registry = obj('canonical', 'historical-registry/faction-registry.json')
        tables = object_value(obj('canonical', 'historical-registry/registry-datasets.json')['tables'], 'Registry tables')
        records = object_rows(registry['records'], 'Registry records')
        master = {record['id']: record for record in records}
        sources = object_rows(tables['Sources'], 'Canonical sources')
        source_ids = {source['source_id'] for source in sources}
        roster = csv_data(data['canonical']['FACTION-ROSTER.csv'])
        actor_ids = {actor['canonical_id'] for actor in roster}
        check('canonical_registry_actor_source_counts_are_consistent', len(master) == len(records) == 366
              and type(build['registry_records']) is int and build['registry_records'] == 366
              and len(actor_ids) == len(roster) == 93 and type(build['factions']) is int and build['factions'] == 93
              and len(source_ids) == len(sources) == 110)
        check('canonical_links_remain_research_without_automatic_ownership', all(
            string_ids(record['editor_integration']['editor_faction_ids'])
            and string_ids(record['source_ids']) and string_ids(record['editor_integration']['source_ids'])
            and set(record['editor_integration']['editor_faction_ids']) <= actor_ids
            and set(record['source_ids'] + record['editor_integration']['source_ids']) <= source_ids
            and record['editor_integration']['automatic_ownership_assignment'] is False
            and record['editor_integration']['summer_1180_identity_certified'] is False for record in records))

        selected = obj('campaign', 'config/campaign-bookmarks.json')
        ledger = obj('campaign', 'campaigns/workstream-state.json')
        check('ledger_names_reviewed_baseline_branch_and_pending_stage',
              isinstance(ledger.get('source_baseline'), str) and re.fullmatch(r'[0-9a-f]{40}', ledger['source_baseline']) is not None
              and ledger['source_baseline'] == BASELINE
              and ledger.get('branch') == 'dlva/campaigns/nine-bookmark-events'
              and ledger.get('stage') == 'selection_recorded_implementation_pending')
        bookmarks = object_rows(selected['selected_bookmarks'], 'Selected bookmarks')
        progress = object_rows(ledger['bookmarks'], 'Campaign progress')
        groups = object_rows(selected['selected_campaign_groups'], 'Campaign groups')
        expected = [(f'campaign_{year}', year, era) for year, era in zip(YEARS, ERAS)]
        check('nine_selected_ids_years_eras_are_exact_and_typed', len(bookmarks) == 9
              and all(type(row['year']) is int for row in bookmarks)
              and [(row['id'], row['year'], row['era']) for row in bookmarks] == expected)
        check('three_groups_preserve_selected_years_not_alternatives', len(groups) == 3
              and [group['id'] for group in groups] == ['early_medieval', 'middle_medieval', 'late_medieval']
              and all(same_json(group['years'], list(YEARS[n * 3:n * 3 + 3])) for n, group in enumerate(groups)))
        check('exact_bookmark_dates_remain_unselected_and_native_unverified', all(
            row['exact_start_date'] is None and row['runtime_verified_playable'] is False for row in bookmarks))
        check('selected_campaign_statuses_do_not_claim_completed_research_or_native_delivery',
              selected.get('selection_status') == 'nine_campaign_years_selected_exact_dates_and_native_scenarios_pending'
              and all(row.get('status') == 'year_selected_research_and_native_scenario_pending'
                      and row.get('historical_anchor_status') == 'research_candidate_not_locked' for row in bookmarks))
        check('campaign_ledger_matches_selected_ids_years_eras_and_unknown_dates', len(progress) == 9
              and all(type(row['year']) is int for row in progress)
              and [(row['id'], row['year'], row['era']) for row in progress] == expected
              and all(row['exact_start_date'] is None for row in progress))
        check('campaign_implementation_is_pending_not_scenario_delivery', ledger['canonical_native_changed'] is False
              and ledger['runtime_tested'] is False and same_json(ledger['batches'], [])
              and all(row['research'] == row['candidate_files'] == row['event_catalogue'] == 'pending'
                      and row['native_runtime'] == 'not_run' for row in progress))
        aliases = object_rows(selected['candidates'], 'Legacy candidate aliases')
        alias_good = len({row['id'] for row in aliases}) == len(aliases)
        for alias in aliases:
            options = alias['historical_year_options']
            alias_good = alias_good and isinstance(options, list) and all(type(year) is int for year in options) and alias['exact_start_date'] is None
            if 'selected_year' in alias:
                alias_good = alias_good and type(alias['selected_year']) is int and alias['selected_year'] in YEARS and alias['selected_year'] in options and alias['status'] == 'year_selected_exact_date_pending'
            else:
                alias_good = alias_good and alias['status'] == 'not_selected_reference_only'
        suggestions = object_rows(selected['unselected_assistant_suggestions'], 'Unselected suggestions')
        check('legacy_aliases_are_context_not_extra_selected_campaigns', alias_good
              and selected.get('candidate_years_are_context_not_approved_start_dates') is True
              and len(suggestions) == 2 and all(type(row['year']) is int for row in suggestions)
              and {(row['year'], row['status']) for row in suggestions} == {(1282, 'not_selected'), (1368, 'withdrawn')}
              and any(row['id'] == 'fall_constantinople' and row['historical_year_options'] == [1453]
                      and 'selected_year' not in row for row in aliases))
        canonical_policy = obj('canonical', 'config/campaign-bookmarks.json')
        support = obj('canonical', 'CAMPAIGN-SUPPORT-POLICY.json')
        fixture = data['canonical'][CANONICAL_FILES[-1]].decode('utf-8-sig')
        directives = {key: [] for key in ('campaign', 'start_date', 'end_date', 'timescale')}
        for line in fixture.splitlines():
            parts = line.split(';', 1)[0].split()
            if parts and parts[0] in directives:
                directives[parts[0]].append(' '.join(parts[1:]))
        check('canonical_1180_fixture_and_research_dates_are_preserved', same_json(selected['installed_editor_baseline'], canonical_policy['installed_editor_baseline'])
              and selected['installed_editor_baseline']['approved_as_final_playable_bookmark'] is False
              and same_json(selected['registry_research_snapshots'], canonical_policy['registry_research_snapshots'])
              and selected['research_snapshot_dates_are_locked_campaign_starts'] is False
              and selected['installed_editor_baseline']['start_date'] == support['campaign_start'] == '1180 summer'
              and directives['campaign'] == ['Ascendance_Editing'] and directives['start_date'] == ['1180 summer'])
        check('support_cutoffs_do_not_become_automatic_stops', type(support.get('major_content_cutoff_year')) is int
              and support['major_content_cutoff_year'] == 1780
              and support.get('minimal_event_support_through') == '1800-01-01'
              and support.get('hard_stop_at_content_cutoffs') is False
              and support.get('intended_play') == 'open-ended continuation'
              and support.get('registry_snapshot_dates_are_fixed_campaign_starts') is False
              and selected.get('support_policy_reference') == 'CAMPAIGN-SUPPORT-POLICY.json')
        check('native_fixture_retains_declared_end_date_and_literal_timescale',
              support.get('technical_engine_end_date') == '9999 winter'
              and directives['end_date'] == ['9999 winter'] and directives['timescale'] == ['0.50'])

        candidates = object_rows(json_data(data['research'][UNION + 'candidates.json']), 'Union candidates')
        fields = {'entity_id', 'proposed_faction_name', 'union_type', 'single_faction', 'constituents_remain_research_records', 'decision', 'existing_engine_links', 'runtime_implemented'}
        check('seven_union_candidates_have_stable_unique_existing_ids', len(candidates) == 7
              and {row['entity_id'] for row in candidates} == ENTITY_IDS and ENTITY_IDS <= set(master))
        check('union_candidate_csv_json_cells_preserve_types', csv_agrees(candidates, csv_data(data['research'][UNION + 'candidates.csv'])))
        candidate_good = True
        for proposal in candidates:
            record = master.get(proposal['entity_id'])
            candidate_good = candidate_good and set(proposal) == fields and record is not None
            if record is None:
                continue
            candidate_good = candidate_good and proposal['single_faction'] is True and proposal['constituents_remain_research_records'] is True
            candidate_good = candidate_good and proposal['runtime_implemented'] is False and all(isinstance(proposal[key], str) and proposal[key].strip() for key in ('proposed_faction_name', 'union_type', 'decision'))
            candidate_good = candidate_good and string_ids(proposal['existing_engine_links']) and same_json(proposal['existing_engine_links'], record['editor_integration']['editor_faction_ids'])
            candidate_good = candidate_good and all(isinstance(record[key], str) and record[key].strip() for key in ('start_precision', 'end_precision'))
            for key in ('start_year', 'end_year'):
                candidate_good = candidate_good and (record[key] is None or type(record[key]) is int)
        check('union_design_preserves_research_links_and_no_native_allocation', candidate_good)

        def source_metadata(row):
            return (isinstance(row.get('source_id'), str) and type(row.get('status')) is int and row['status'] == 200
                    and isinstance(row.get('sha256'), str) and re.fullmatch(r'[0-9a-f]{64}', row['sha256']) is not None
                    and isinstance(row.get('title'), str) and bool(row['title'].strip())
                    and calendar_date(row.get('accessed_on')) and https_url(row.get('url')) and https_url(row.get('final_url')))

        swiss = obj('research', UNION + 'swiss-source.json')
        check('swiss_source_is_scoped_packet_metadata_not_live_certification', swiss['source_id'] == 'UNION-S01'
              and source_metadata(swiss) and isinstance(swiss.get('scope'), str) and bool(swiss['scope'].strip())
              and isinstance(swiss.get('short_excerpt'), str) and bool(swiss['short_excerpt'].strip()))
        hanse = obj('research', UNION + 'hanseatic-league/faction-proposal.json')
        check('hanseatic_identity_and_formation_dates_remain_unallocated_unknown', hanse['proposal_key'] == 'union-hanseatic-league'
              and hanse['historical_registry_id'] is None and hanse['formation_year'] is None
              and hanse['formation_precision'] == 'gradual_formation_not_single_year'
              and hanse['formal_dissolution_date'] is None and hanse['last_historic_convention'] == '1669-07')
        check('hanseatic_design_claims_no_runtime_ownership_or_numeric_changes', hanse['single_faction'] is True
              and all(hanse[key] is False for key in ('runtime_implemented', 'automatic_ownership_assignment', 'numeric_profile_change')))
        phases = object_rows(hanse['dated_phases'], 'Hanseatic design phases')
        check('hanseatic_phase_rationale_is_text_without_numeric_engine_parameters', len(phases) == 3 and all(
            set(phase) <= {'phase', 'aims', 'qualification', 'constraints'} and isinstance(phase['phase'], str) and phase['phase'].strip()
            and isinstance(phase['aims'], list) and phase['aims'] and all(isinstance(value, str) and value.strip() for value in phase['aims'])
            and ('constraints' not in phase or isinstance(phase['constraints'], list) and all(isinstance(value, str) and value.strip() for value in phase['constraints']))
            and ('qualification' not in phase or isinstance(phase['qualification'], str) and phase['qualification'].strip()) for phase in phases))
        claims = object_rows(json_data(data['research'][UNION + 'hanseatic-league/claims.json']), 'Hanseatic claims')
        local_sources = object_rows(json_data(data['research'][UNION + 'hanseatic-league/sources.json']), 'Hanseatic sources')
        local_ids = {row['source_id'] for row in local_sources}
        check('six_hanseatic_claims_join_three_unique_packet_sources', len(claims) == len({row['claim_id'] for row in claims}) == 6
              and {row['claim_id'] for row in claims} == {f'HANSE-C{number:02}' for number in range(1, 7)}
              and len(local_sources) == len(local_ids) == 3 and local_ids == {'HANSE-01', 'HANSE-02', 'HANSE-03'}
              and all(isinstance(row['source_id'], str) and row['source_id'] in local_ids for row in claims))
        check('hanseatic_claim_csv_json_cells_preserve_types', csv_agrees(claims, csv_data(data['research'][UNION + 'hanseatic-league/claims.csv'])))
        check('hanseatic_claims_have_scoped_locators_and_design_interpretations', all(
            set(row) == {'claim_id', 'source_id', 'locator', 'claim', 'short_excerpt', 'design_implication'}
            and all(isinstance(row[key], str) and row[key].strip() for key in ('locator', 'claim', 'short_excerpt', 'design_implication')) for row in claims))
        check('hanseatic_source_metadata_is_typed_without_external_readback', all(source_metadata(row) for row in local_sources))
        check('packet_sources_are_separate_from_canonical_catalogue', not (local_ids | {swiss['source_id']}) & source_ids
              and len(source_ids) == 110 and len(local_ids | {swiss['source_id']}) == 4)

        designs = obj('canonical', 'historical-registry/formation-event-designs.json')
        events = object_rows(designs['events'], 'Formation designs')
        check('33_formation_designs_remain_research_not_automatic_runtime', len(events) == 33
              and string_ids([event['event_id'] for event in events])
              and designs.get('status') == 'validated_design_catalogue_not_installed_game_scripts'
              and all(designs[key] is False for key in ('automatic_activation', 'automatic_annexation', 'automatic_historical_dissolution'))
              and all(event['forms_entity_id'] in master and string_ids(event['editor_identity_candidates'])
                      and set(event['editor_identity_candidates']) <= actor_ids and string_ids(event['source_ids'])
                      and set(event['source_ids']) <= source_ids and event['runtime_adapter'] is None
                      and ('constituent_ids' not in event or string_ids(event['constituent_ids']) and set(event['constituent_ids']) <= set(master))
                      and event.get('runtime_status') == 'not_executable_requires_validated_province_dynastic_and_runtime_bindings'
                      and event['date_alone_is_sufficient'] is False and event['force_historical_dissolution'] is False for event in events))

        lombard = master.get('DLVA-0365', {})
        later_notes = []
        for date in ('1320-01-01', '1548-01-01'):
            matches = [row for row in object_rows(tables.get(date), date + ' research snapshot') if row['entity_id'] == 'DLVA-0365']
            later_notes.append(len(matches) == 1 and matches[0]['presence'] == 'ended_or_transformed')
        check('lombard_unknown_end_and_later_ended_context_are_preserved', lombard.get('end_year') is None
              and lombard.get('end_precision') == 'after_1250_not_day_resolved' and all(later_notes))

        proposal_rows = [(proposal['entity_id'], proposal['proposed_faction_name'], master.get(proposal['entity_id'])) for proposal in candidates]
        proposal_rows.append((hanse['proposal_key'], hanse['faction_display_name'], None))
        for key, name, record in proposal_rows:
            for bookmark in bookmarks:
                year = bookmark['year']
                start = None if record is None else record['start_year']
                if type(year) is not int or start is not None and type(start) is not int:
                    continue
                relation = ('unknown_start' if start is None else 'before_recorded_start' if year < start
                            else 'same_year_as_recorded_start' if year == start else 'after_recorded_start_not_presence_certification')
                snapshot_notes = []
                if record is not None:
                    for table_name, values in tables.items():
                        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', table_name):
                            snapshot_notes.extend({'snapshot_date': table_name, 'presence': value['presence'],
                                                   'political_conditions': value.get('political_conditions')}
                                                  for value in values if value['entity_id'] == record['id'])
                rows.append({'proposal_key': key, 'proposal_name': name, 'bookmark_id': bookmark['id'], 'year': year,
                             'recorded_year_relation': relation,
                             'canonical_entity_id': None if record is None else record['id'],
                             'recorded_start_year': start, 'recorded_end_year': None if record is None else record['end_year'],
                             'start_precision': hanse['formation_precision'] if record is None else record['start_precision'],
                             'end_precision': 'no_formal_dissolution_date' if record is None else record['end_precision'],
                             'engine_research_links': [] if record is None else record['editor_integration']['editor_faction_ids'],
                             'identity_relation': 'no_canonical_identity_allocated' if record is None else record['editor_integration']['identity_relation'],
                             'canonical_snapshot_context_not_bookmark_proof': snapshot_notes,
                             'unknown_end_does_not_mean_open_validity': True,
                             'historical_presence_inferred': False, 'approved_runtime_slot': None,
                             'implementation_status': 'IMPLEMENTATION_PENDING', 'native_readiness': 'BLOCKED',
                             'blockers': ['Exact bookmark date not selected', 'No dated membership and researched starting-state contract',
                                          'No approved union-slot allocation', 'No candidate native scenario delivered', 'No native qualification']})
        check('72_context_cells_remain_descriptive_and_implementation_blocked', len(rows) == 72 and all(
            row['historical_presence_inferred'] is False and row['approved_runtime_slot'] is None and row['native_readiness'] == 'BLOCKED' for row in rows))
        check('descriptive_year_relations_match_reviewed_72_cell_context', same_json(dict(collections.Counter(row['recorded_year_relation'] for row in rows)), {
            'before_recorded_start': 35, 'after_recorded_start_not_presence_certification': 18,
            'same_year_as_recorded_start': 1, 'unknown_start': 18}))
        findings.extend([
            'Five proposals have no engine allocation: Swiss, Livonian, Lezhe, Wendat and Hansa. Existing research links do not approve a union slot.',
            'The first five selected years precede the Swiss1291 milestone. Pre-union umbrellas are explicit gameplay abstractions, not historical-presence evidence.',
            'Lombard null end_year is not perpetual validity: end precision is after1250 unresolved and1320/1548 source snapshots say ended_or_transformed.',
            'Haudenosaunee chronology is disputed. Hansa formation remains gradual/unknown;1669 is a last convention, not automatic dissolution.',
            'Legacy1453 remains reference context;1282 and1368 are not selected. January research views and the summer1180 editor fixture remain distinct.',
            'Source metadata and short excerpts are recorded evidence, not independently re-fetched quotations or certified history. All72 native integrations remain blocked.',
        ])
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
        check('inputs_are_complete_unambiguous_and_well_typed', False)
        findings.append(type(error).__name__ + ': ' + str(error))
    return finish()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--campaign-root', type=Path)
    parser.add_argument('--research-root', type=Path)
    args = parser.parse_args()
    result = verify(args.root, args.campaign_root, args.research_root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(result['status'] != 'PASS')
