"""Check a bounded gap review against current source and immutable prior evidence."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess

import openpyxl

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
YEARS = (1066, 1096, 1185, 1220, 1280, 1337, 1378, 1428, 1444)
ACTORS = {'DLVA-0044': 'burgundy-duchy', 'DLVA-0057': 'burgundy-county', 'DLVA-0045': 'burgundian-state'}
POOL = 'historical-registry/research/dynamic-faction-pool-v1/'
PROTECTED = frozenset({
    'historical-registry/faction-registry.json', 'historical-registry/registry-datasets.json',
    'historical-registry/faction-display-view.json', 'config/campaign-bookmarks.json',
    'Ascendance_AI/personalities.json', 'Ascendance_AI/canonical_mapping.json',
    POOL + 'starting_roster_evidence.json', POOL + 'roster_actor_crosswalk.json',
    POOL + 'nine_start_presence.json', POOL + 'source_inputs/DLVA_Nine_Campaign_Faction_Rosters_v1.xlsx',
})
PRIOR = {
    'ea51362ceab224f0817c75e0dd50f7f9aec75adf': {
        'historical-registry/research/burgundy-identity-review-v1/claims.json',
        'historical-registry/research/burgundy-identity-review-v1/sources.json'},
    'e29fe0e0d796201679362569722ff285cd8b070c': {
        'historical-registry/research/burgundy-arras-primary-edition-v1/review.json',
        'historical-registry/research/burgundy-arras-primary-edition-v1/sources.json'},
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def csv_matches(path, rows):
    with path.open(encoding='utf-8', newline='') as f:
        actual = list(csv.DictReader(f))
    expected = [{k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict, bool))
                 else '' if v is None else str(v) for k, v in r.items()} for r in rows]
    return actual == expected


def protected_match(receipt, repo):
    rows = receipt['files']
    if len(rows) != len(PROTECTED) or len({r['path'] for r in rows}) != len(PROTECTED):
        return False
    if {r['path'] for r in rows} != PROTECTED:
        return False
    for r in rows:
        if set(r) != {'path', 'bytes', 'sha256'} or type(r['bytes']) is not int or r['bytes'] < 0:
            return False
        raw = (repo / r['path']).read_bytes()
        if len(raw) != r['bytes'] or hashlib.sha256(raw).hexdigest() != r['sha256']:
            return False
    return True


def prior_evidence_matches(evidence, repo):
    expected = {(commit, path) for commit, paths in PRIOR.items() for path in paths}
    rows = evidence['prior_git_file_receipts']
    if len(rows) != len(expected) or {(r['commit'], r['path']) for r in rows} != expected:
        return False
    claims, source_records = {}, {}
    for r in rows:
        raw = subprocess.check_output(['git', 'show', r['commit'] + ':' + r['path']], cwd=repo)
        if len(raw) != r['bytes'] or hashlib.sha256(raw).hexdigest() != r['sha256']:
            return False
        model = json.loads(raw)
        if r['path'].endswith('sources.json'):
            source_records.update({s['source_id']: s for s in model})
        else:
            model = model['claims'] if isinstance(model, dict) else model
            claims.update({c['claim_id']: (r['commit'], c) for c in model})
    return all(claims[a['anchor_id']] == (a['prior_commit'], a['claim_snapshot']) for a in evidence['anchors']) \
        and all(source_records[s['source_id']] == s for s in evidence['sources'])


def workbook_rows_match(gaps, members, repo):
    workbook = openpyxl.load_workbook(repo / (POOL + 'source_inputs/DLVA_Nine_Campaign_Faction_Rosters_v1.xlsx'),
                                     read_only=True, data_only=False)
    try:
        sheets = {year: list(workbook[str(year)].iter_rows(values_only=True)) for year in YEARS}
        for row in gaps:
            if row['source_row'] is None:
                continue
            values = dict(zip(sheets[row['year']][0], sheets[row['year']][row['source_row'] - 1]))
            if values['Actor ID'] != row['roster_actor_id'] or values['Registry reference'] != row['entity_id']:
                return False
            if values['Role'] != row['roster_role'] or values['Crown / group'] != row['roster_group_as_supplied']:
                return False
        for row in members:
            values = dict(zip(sheets[row['year']][0], sheets[row['year']][row['source_row'] - 1]))
            if any(row[key] != value for key, value in values.items() if key in row):
                return False
        return True
    finally:
        workbook.close()


def verify(root=ROOT, repo=REPO):
    review = read(root / 'review.json')
    gaps = read(root / 'nine-start-gaps.json')
    members = read(root / 'constituent-comparison.json')
    evidence = read(root / 'evidence-anchors.json')
    receipt = read(root / 'input-receipts.json')
    records = {r['id']: r for r in read(repo / 'historical-registry/faction-registry.json')['records']}
    tables = read(repo / 'historical-registry/registry-datasets.json')['tables']
    roster = {(r['year'], r['Actor ID']): r for r in read(repo / (POOL + 'starting_roster_evidence.json'))}
    presence = {r['research_key']: r for r in read(repo / (POOL + 'nine_start_presence.json'))}
    crosswalk = {r['roster_actor_id']: r for r in read(repo / (POOL + 'roster_actor_crosswalk.json'))}
    indexed = {(r['year'], r['entity_id']): r for r in gaps}
    member_index = {(r['year'], r['Actor ID']): r for r in members}
    anchors = {r['anchor_id']: r for r in evidence['anchors']}
    source_ids = {s['source_id'] for s in evidence['sources']}
    branch_1378 = indexed[(1378, 'DLVA-0057')]
    formation = next(r for r in tables['Formations'] if r['event_id'] == 'UN-BURGUNDY')

    roster_matches = True
    for r in gaps:
        original = roster.get((r['year'], r['roster_actor_id']))
        roster_matches &= r['presence_as_pool'] == presence[r['entity_id']][str(r['year'])]
        for field, source_field in [('roster_role', 'Role'), ('source_sheet', 'source_sheet'),
                                    ('source_row', 'source_row'), ('roster_group_as_supplied', 'Crown / group'),
                                    ('roster_relationship_as_supplied', 'Political relationship')]:
            roster_matches &= r[field] == (original[source_field] if original else None)
        if original:
            roster_matches &= original['Registry reference'] == r['entity_id']
    member_matches = all(all(r[k] == roster[(r['year'], r['Actor ID'])][k]
                             for k in roster[(r['year'], r['Actor ID'])] if k in r) for r in members)
    checks = {
        'complete_27_unique_year_identity_cells': len(gaps) == len(indexed) == 27
        and set(indexed) == {(year, identity) for year in YEARS for identity in ACTORS}
        and review['accepted_years'] == list(YEARS),
        'three_record_snapshots_and_aliases_exact': review['record_snapshots'] == [records[k] for k in ACTORS]
        and review['actor_bindings'] == ACTORS
        and all(crosswalk[actor]['registry_references'] == [identity] for identity, actor in ACTORS.items()),
        'opening_roles_and_20_source_row_joins_exact': roster_matches
        and sum(r['source_row'] is not None for r in gaps) == 20,
        'seven_unlisted_cells_do_not_assert_historical_absence':
        sum(r['roster_role'] is None for r in gaps) == 7
        and all(r['presence_as_pool'] == 'NOT_LISTED_NO_ABSENCE_INFERENCE' for r in gaps if r['roster_role'] is None)
        and review['not_listed_means_historically_absent'] is False,
        '14_constituent_rows_preserve_two_distinct_workbook_starts':
        len(members) == len(member_index) == 14 and member_matches
        and set(member_index) == {(y, a) for y in (1428, 1444) for a in (
            'burgundian-state', 'burgundy-duchy', 'burgundy-county', 'flanders', 'hainaut', 'holland', 'brabant')},
        '1428_conditionals_and_imperial_brabant_not_promoted_to_burgundian_members':
        all(member_index[(1428, a)]['Role'] == 'Conditional'
            and member_index[(1428, a)]['Crown / group'] == 'Holy Roman Empire / imperial crown'
            for a in ('hainaut', 'holland'))
        and member_index[(1428, 'brabant')]['Crown / group'] == 'Holy Roman Empire / imperial crown'
        and 'not Burgundian in 1428' in member_index[(1428, 'brabant')]['Political relationship'],
        '1378_county_duchy_union_interruption_retained':
        branch_1378['relationship_context'] == 'COUNTY_IN_REPORTED_1361_1384_UNION_INTERRUPTION'
        and 'BUR-C03' in branch_1378['evidence_anchor_ids'],
        'formation_and_empty_relationship_phase_coverage_reported_exactly':
        review['formation_reference_snapshot'] == formation and formation['forms_entity_id'] == 'DLVA-0045'
        and review['canonical_relationship_rows_found'] == sum(
            r['subject_id'] in ACTORS or r['object_id'] in ACTORS for r in tables['Relationships'])
        and review['canonical_behavior_rows_found'] == sum(r['entity_id'] in ACTORS for r in tables['Behaviour'])
        and review['canonical_editor_links'] == {k: records[k]['editor_integration']['editor_faction_ids'] for k in ACTORS},
        'field_scoped_evidence_joins_resolve': len(anchors) == len(evidence['anchors']) == 9
        and all(r['evidence_anchor_ids'] and set(r['evidence_anchor_ids']) <= set(anchors) and r['gap'] for r in gaps)
        and all(set(a['claim_snapshot'].get('source_ids', [a['claim_snapshot'].get('source_id')])) <= source_ids
                for a in anchors.values()),
        'prior_evidence_receipts_and_payloads_match_immutable_pins': prior_evidence_matches(evidence, repo),
        'gap_review_does_not_certify_inherited_dates_or_titles': review['inherited_dates_newly_verified'] is False
        and review['formal_titles_certified_for_all_years'] is False
        and all(r['context_is_exact_start_certification'] is False and r['exact_campaign_start_date'] is None for r in gaps),
        'no_blanket_overlord_native_assignment_or_automatic_activation':
        review['framework_single_legal_overlord_id'] is None
        and all(r['single_legal_overlord_id'] is None and r['native_slot'] is None
                and r['territorial_assignment'] is None and r['ruler_person_id'] is None
                and r['historical_year_is_activation_gate'] is False for r in gaps)
        and all(r['engine_overlord_id'] is None and r['same_dynasty_means_absorption'] is False
                and r['territory_assigned'] is False and r['historical_membership_certified'] is False for r in members)
        and review['native_slots_changed'] == review['territorial_assignments'] == []
        and review['runtime_implemented'] is False
        and review['later_personal_homage_text_applied_as_1444_runtime_state'] is False,
        'known_1415_1428_boundary_preserved_without_held_import':
        review['source_selected_bookmark_years'] == [r['year'] for r in read(repo / 'config/campaign-bookmarks.json')['selected_bookmarks']]
        and 1415 in review['source_selected_bookmark_years'] and 1428 not in review['source_selected_bookmark_years']
        and review['unpublished_campaign_candidate_read_or_imported'] is False,
        'gap_result_and_personality_limits_not_presented_as_repair':
        review['finding'] == 'NO_REPRODUCIBLE_IDENTITY_OR_REFERENCE_DEFECT_FOUND_IN_THESE_THREE_RECORDS'
        and review['canonical_corrections'] == review['canonical_alias_changes'] == review['registry_id_changes'] == []
        and review['personality_scope']['new_numeric_values'] == {}
        and review['personality_scope']['new_native_profile_assignments'] == []
        and review['important_subordinate_polities_remain_design_factions'] is True
        and review['prior_tested_pins_amended'] is False,
        'placement_sequence_preserved': review['placement_dependency_order']
        == ['qualified_geography', 'qualified_locations_and_ports', 'territorial_faction_assignments'],
        'csv_json_cell_values_agree': csv_matches(root / 'nine-start-gaps.csv', gaps)
        and csv_matches(root / 'constituent-comparison.csv', members),
        'bounded_rows_also_match_original_uploaded_workbook': workbook_rows_match(gaps, members, repo),
        'fixed_ten_source_inputs_keep_exact_bytes': protected_match(receipt, repo),
    }
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks_passed': sum(checks.values()),
            'checks_total': len(checks), 'checks': checks, 'native_tested': False,
            'scope': 'Source/data joins and gap scope only; not complete historical certification or native AI behavior.'}


if __name__ == '__main__':
    result = verify()
    (ROOT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    raise SystemExit(result['status'] != 'PASS')
