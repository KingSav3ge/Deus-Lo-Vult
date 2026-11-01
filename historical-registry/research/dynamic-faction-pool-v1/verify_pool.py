"""Offline checks of research provenance, coverage and non-executable lifecycle data."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
YEARS = [1066, 1096, 1185, 1220, 1280, 1337, 1378, 1428, 1444]
EXPECTED_GIT_SOURCE_PATHS = frozenset({
    'repository-manifest.json',
    'config/campaign-bookmarks.json',
    'historical-registry/faction-registry.json',
    'historical-registry/tables/sources.csv',
})
GIT_SOURCE_ROW_FIELDS = frozenset({'path', 'git_blob_sha', 'sha256', 'bytes'})


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def downloaded_sources_match_receipt(root, receipt):
    """Check the fixed downloaded-source inventory before hashing any payload.

    The uploaded workbook has its own pin and is not a downloaded Git source.
    Expected paths come from the packet contract, never from the receipt itself.
    """
    rows = receipt.get('files') if isinstance(receipt, dict) else None
    if not isinstance(rows, list) or len(rows) != len(EXPECTED_GIT_SOURCE_PATHS):
        return False
    paths = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != GIT_SOURCE_ROW_FIELDS:
            return False
        path = row['path']
        if not isinstance(path, str) or path not in EXPECTED_GIT_SOURCE_PATHS:
            return False
        if type(row['bytes']) is not int or row['bytes'] < 0:
            return False
        if not isinstance(row['sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', row['sha256']):
            return False
        if not isinstance(row['git_blob_sha'], str) or not re.fullmatch(r'[0-9a-f]{40}', row['git_blob_sha']):
            return False
        paths.append(path)
    if len(set(paths)) != len(paths) or set(paths) != EXPECTED_GIT_SOURCE_PATHS:
        return False
    for row in rows:
        raw = (root / 'source_inputs' / row['path']).read_bytes()
        if (len(raw) != row['bytes'] or hashlib.sha256(raw).hexdigest() != row['sha256']
                or hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != row['git_blob_sha']):
            return False
    return True


def load_model(root=ROOT):
    names = ['summary', 'lifecycle_policy', 'starting_roster_evidence', 'faction_research_pool',
             'roster_actor_crosswalk', 'nine_start_presence', 'registry_outside_start_rosters',
             'italian_lifecycle_routes', 'italian_priority_pool', 'constituent_fragmentation_review',
             'new_claims', 'new_sources', 'source_catalogue']
    names.append('important_subordinate_polities')
    model = {name: read(root / (name + '.json')) for name in names}
    model['original_registry'] = read(root / 'source_inputs/historical-registry/faction-registry.json')['records']
    source = load_workbook(root / 'source_inputs/DLVA_Nine_Campaign_Faction_Rosters_v1.xlsx', read_only=True)
    original_rows = []
    for year in YEARS:
        iterator = iter(source[str(year)].values)
        headers = next(iterator)
        for number, raw in enumerate(iterator, 2):
            if not raw or not raw[0]:
                continue
            original_rows.append({'year': year, 'source_sheet': str(year), 'source_row': number,
                                  **{h: raw[i] if i < len(raw) else None for i, h in enumerate(headers)}})
    model['original_start_rows'] = original_rows
    return model


def check_model(model):
    checks = {}
    pool = model['faction_research_pool']
    original = {r['id']: r for r in model['original_registry']}
    index = {r['research_key']: r for r in pool}
    actors = model['roster_actor_crosswalk']
    actor_index = {a['roster_actor_id']: a for a in actors}
    starts = model['starting_roster_evidence']
    policy = model['lifecycle_policy']
    routes = model['italian_lifecycle_routes']
    claims = {c['claim_id']: c for c in model['new_claims']}
    sources = {s['source_id']: s for s in model['new_sources']}
    checks['pool_keys_unique'] = len(index) == len(pool)
    checks['all_366_registry_records_preserved'] = (
        {r['research_key'] for r in pool if r['source_kind'] == 'main_registry'} == set(original))
    checks['registry_names_dates_scopes_and_citations_preserved'] = all(
        ref in index and index[ref]['name_as_source'] == raw['canonical_name']
        and index[ref]['record_scope'] == raw['record_scope']
        and index[ref]['polity_type_as_source'] == raw['classification']
        and index[ref]['historical_start_year'] == raw['start_year']
        and index[ref]['historical_end_year'] == raw['end_year']
        and index[ref]['source_ids'] == raw['source_ids']
        for ref, raw in original.items())
    checks['all_1584_opening_rows_preserved'] = starts == model['original_start_rows']
    checks['all_361_roster_actor_ids_preserved'] = (
        len(actor_index) == len(actors) == 361 and set(actor_index) == {r['Actor ID'] for r in starts})
    checks['exactly_nine_supplied_start_years'] = (
        policy['selected_workbook_years'] == YEARS and {r['year'] for r in starts} == set(YEARS))
    checks['no_duplicate_actor_within_start'] = len({(r['year'], r['Actor ID']) for r in starts}) == len(starts)
    checks['all_actor_pool_links_resolve'] = all(
        a['pool_research_keys'] and set(a['pool_research_keys']) <= set(index) for a in actors)
    checks['no_unasserted_registry_join'] = all(
        a['registry_references'] == sorted({r['Registry reference'] for r in starts
                                         if r['Actor ID'] == a['roster_actor_id'] and r['Registry reference']})
        and a['pool_research_keys'] == (a['registry_references'] or ['roster:' + a['roster_actor_id']])
        for a in actors)
    unreferenced = set(original) - {r['Registry reference'] for r in starts if r['Registry reference']}
    checks['165_registry_entries_outside_starts_retained'] = (
        len(unreferenced) == 165 and {r['research_key'] for r in model['registry_outside_start_rosters']} == unreferenced
        and unreferenced <= set(index))
    checks['unallocated_pool_has_no_native_activation'] = all(
        r['native_slot'] is None and r['runtime_activation_implemented'] is False
        and r['dynamic_eligibility'] == 'REVIEW_REQUIRED' for r in pool)
    checks['history_not_a_birth_death_gate'] = all(policy[k] is False for k in (
        'historical_years_are_activation_gates', 'historical_end_means_permanent_extinction',
        'historical_outcomes_are_mandatory', 'all_pool_records_are_independent_playable_factions'))
    checks['early_formation_restoration_and_member_identity_supported_as_design'] = all(policy[k] is True for k in (
        'early_formation_is_a_design_option', 'restoration_is_a_design_option',
        'constituent_territory_is_not_duplicate_sovereign_ownership', 'league_members_keep_distinct_polity_identity'))
    checks['implementation_flags_all_false'] = all(v is False for v in policy['implementation'].values())
    checks['seven_routes_have_valid_targets_and_claims'] = (
        len(routes) == len({r['route_id'] for r in routes}) == 7
        and all(r['target_research_key'] in index and r['claim_id'] in claims for r in routes))
    checks['routes_have_conditions_not_hardcoded_activation_dates'] = all(
        r['activation_year'] is None and r['activation_date'] is None
        and r['early_or_late_timing_allowed_in_design'] is True
        and r['forced_historical_outcome'] is False and r['runtime_implemented'] is False
        and r['native_slot'] is None and len(r['proposed_conditions_for_review']) >= 2
        and r['blocking_questions'] and r['identity_continuity_review'] for r in routes)
    checks['claims_join_only_consulted_sources'] = (
        len(claims) == len(model['new_claims']) == 7
        and all(c['source_id'] in sources and sources[c['source_id']]['content_used'] for c in claims.values()))
    original_constituents = {(r['year'], r['Actor ID']): r for r in starts if r['Role'] == 'Constituent'}
    fragmentation = model['constituent_fragmentation_review']
    checks['all_constituent_rows_available_for_separation_review'] = (
        len(fragmentation) == len(original_constituents)
        and {(r['snapshot_year_not_activation_year'], r['roster_actor_id']) for r in fragmentation} == set(original_constituents))
    checks['constituent_grouping_and_qualifications_preserved'] = all(
        r['group_as_supplied'] == original_constituents[(r['snapshot_year_not_activation_year'], r['roster_actor_id'])]['Crown / group']
        and r['relationship_as_supplied'] == original_constituents[(r['snapshot_year_not_activation_year'], r['roster_actor_id'])]['Political relationship']
        and set(r['identity_research_keys']) <= set(index)
        and r['activation_year'] is None and r['native_slot'] is None
        and r['runtime_implemented'] is False and r['forced_historical_outcome'] is False
        for r in fragmentation if (r['snapshot_year_not_activation_year'], r['roster_actor_id']) in original_constituents)
    presence = model['nine_start_presence']
    checks['presence_covers_entire_pool_including_unlisted_records'] = (
        len(presence) == len(pool) and {r['research_key'] for r in presence} == set(index))
    checks['not_listed_does_not_mean_historically_absent'] = all(
        r[str(year)] == (' | '.join(sorted({s['Role'] for s in starts if s['year'] == year
                          and s['Actor ID'] in index[r['research_key']]['roster_actor_ids']}))
                         or 'NOT_LISTED_NO_ABSENCE_INFERENCE')
        for r in presence if r['research_key'] in index for year in YEARS)
    checks['italy_priority_preserves_all_known_italian_nodes'] = (
        {r['research_key'] for r in model['italian_priority_pool']} == {r['research_key'] for r in pool if r['region'] == 'Italy'})
    checks['no_invented_canonical_ids'] = all(
        r['research_key'] in original or r['research_key'].startswith(('roster:', 'proposal:')) for r in pool)
    checks['important_subordinate_polities_are_not_excluded_for_lack_of_sovereignty'] = (
        policy['sovereignty_required_for_design_faction'] is False
        and policy['important_subordinate_polities_are_distinct_design_factions'] is True
        and all(r['sovereignty_is_not_an_exclusion_test'] is True for r in pool))
    burgundies = {'DLVA-0044', 'DLVA-0057', 'DLVA-0045'}
    checks['duchy_county_and_composite_burgundy_remain_distinct_design_factions'] = (
        {r['research_key'] for r in model['important_subordinate_polities']} == burgundies
        and all(ref in index and index[ref]['design_inclusion_status'] == 'INCLUDED_DISTINCT_DESIGN_FACTION'
                for ref in burgundies))
    checks['geography_locations_then_territorial_assignment_gate_preserved'] = (
        policy['placement_dependency_order'] == ['qualified_geography', 'qualified_locations_and_ports', 'territorial_faction_assignments']
        and policy['territorial_assignments_finalized'] is False
        and all(r['territorial_assignment_status'] == 'PROVISIONAL_PENDING_QUALIFIED_GEOGRAPHY_AND_LOCATIONS' for r in pool))
    return checks


def verify(root=ROOT):
    model = load_model(root)
    checks = check_model(model)
    receipt = read(root / 'source_inputs/source-receipt.json')
    checks['baseline_is_pinned_main_e39441e'] = (
        isinstance(receipt, dict) and receipt.get('baseline_sha') == model['summary']['baseline_sha']
        == 'e39441e0552e20cfdfa2eb29151af509b75e2e60')
    checks['downloaded_source_matches_git_blob_and_sha256_receipts'] = downloaded_sources_match_receipt(root, receipt)
    checks['uploaded_workbook_sha256_preserved'] = hashlib.sha256(
        (root / 'source_inputs/DLVA_Nine_Campaign_Faction_Rosters_v1.xlsx').read_bytes()).hexdigest() == 'fafcae392c92b855a677dee13f9d6178537913ae6c19696c7706a905d3cfcbd2'
    checks['source_excerpt_consistency'] = all(
        c['excerpt'] in (root / 'evidence_excerpts' / (c['source_id'] + '.txt')).read_text(encoding='utf-8')
        for c in model['new_claims'])
    exports_ok = True
    for name in ['faction_research_pool', 'starting_roster_evidence', 'nine_start_presence', 'new_claims',
                 'italian_lifecycle_routes', 'italian_priority_pool', 'constituent_fragmentation_review']:
        with (root / (name + '.csv')).open(newline='', encoding='utf-8') as stream:
            exported = list(csv.DictReader(stream))
        expected = model[name]
        exports_ok &= len(exported) == len(expected)
        for raw, row in zip(expected, exported):
            exports_ok &= set(raw) == set(row)
            for key, value in raw.items():
                exports_ok &= ((json.loads(row[key]) == value) if isinstance(value, (list, dict))
                               else row[key] == ('' if value is None else str(value)))
    checks['all_seven_csv_exports_match_json'] = bool(exports_ok)
    book = load_workbook(root / 'DLVA_Dynamic_Faction_Pool_Research_v1.xlsx', read_only=True, data_only=False)
    sheets = {'Research pool': 'faction_research_pool', 'Nine start evidence': 'starting_roster_evidence',
              'Presence overview': 'nine_start_presence', 'Outside start rosters': 'registry_outside_start_rosters',
              'Italy priority': 'italian_priority_pool', 'Italian lifecycle routes': 'italian_lifecycle_routes',
              'Constituent separation review': 'constituent_fragmentation_review', 'New historical claims': 'new_claims',
              'Sources and limits': 'source_catalogue'}
    sheets['Important subordinate polities'] = 'important_subordinate_polities'
    cells_ok = True
    for title, name in sheets.items():
        iterator = iter(book[title].values)
        headers = next(iterator)
        values = list(iterator)
        expected = model[name]
        cells_ok &= len(values) == len(expected)
        for raw, row in zip(expected, values):
            for key, cell in zip(headers, row):
                value = raw[key]
                cells_ok &= cell == (json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value)
    checks['all_workbook_data_cells_match_json'] = bool(cells_ok)
    checks['generated_workbook_has_no_formulas'] = not any(c.data_type == 'f' for sheet in book for row in sheet for c in row)
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks_passed': sum(checks.values()),
            'checks_total': len(checks), 'checks': checks,
            'limits': 'Offline evidence and design checks only. Source excerpts were checked during research; this checker does not independently certify historical truth or engine support.',
            'native_tested': False}


if __name__ == '__main__':
    report = verify()
    (ROOT / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'checks'}, indent=2))
    if report['status'] != 'PASS':
        print('Failed checks:', [k for k, v in report['checks'].items() if not v])
    raise SystemExit(report['status'] != 'PASS')
