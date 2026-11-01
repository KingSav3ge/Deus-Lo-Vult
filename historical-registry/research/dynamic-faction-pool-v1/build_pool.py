"""Build a review-only faction universe; never write game or repository files."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / 'source_inputs'
YEARS = [1066, 1096, 1185, 1220, 1280, 1337, 1378, 1428, 1444]
BOOK = INPUT / 'DLVA_Nine_Campaign_Faction_Rosters_v1.xlsx'
BASELINE = 'e39441e0552e20cfdfa2eb29151af509b75e2e60'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save_json(name, value):
    (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def save_csv(name, rows):
    if not rows:
        return
    with (ROOT / name).open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                             for k, v in row.items()})


def cell_value(value):
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    # Uploaded text remains text, even if it begins with spreadsheet formula syntax.
    return value


def add_sheet(book, title, rows):
    sheet = book.create_sheet(title)
    if not rows:
        return
    sheet.append(list(rows[0]))
    for row in rows:
        sheet.append([cell_value(row.get(key)) for key in rows[0]])
    for row in sheet:
        for cell in row:
            if isinstance(cell.value, str):
                cell.data_type = 's'
            cell.alignment = Alignment(vertical='top', wrap_text=True)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='233B53')
    sheet.row_dimensions[1].height = 32
    for number in range(2, sheet.max_row + 1):
        sheet.row_dimensions[number].height = 60
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, str) and cell.value.startswith(('https://', 'http://')) and ' ' not in cell.value:
                cell.hyperlink = cell.value
                cell.font = Font(color='0563C1', underline='single')
    sheet.freeze_panes = 'B2'
    table = Table(displayName='PoolTable' + str(len(book.worksheets)), ref=sheet.dimensions)
    table.tableStyleInfo = TableStyleInfo(name='TableStyleMedium2', showRowStripes=True)
    sheet.add_table(table)
    for col in sheet.columns:
        key = col[0].value
        sheet.column_dimensions[col[0].column_letter].width = (
            100 if key == 'Value' else 42 if 'name' in key.lower() else
            48 if any(w in key for w in ('note', 'review', 'condition', 'qualification')) else 27)


def build():
    source_receipt = read_json(INPUT / 'source-receipt.json')
    assert source_receipt['baseline_sha'] == BASELINE
    registry = read_json(INPUT / 'historical-registry/faction-registry.json')['records']
    records = {record['id']: record for record in registry}
    assert len(records) == len(registry) == 366
    workbook = load_workbook(BOOK, read_only=True, data_only=False)
    starts, actors, refs = [], {}, defaultdict(list)
    eight_state_fields = ['Ruler', 'Capital', 'Holdings', 'Diplomacy', 'Army', 'Institutions', 'Religion', 'Native slot']
    for year in YEARS:
        iterator = iter(workbook[str(year)].values)
        headers = next(iterator)
        seen = set()
        for row_number, values in enumerate(iterator, 2):
            if not values or not values[0]:
                continue
            original = {header: values[i] if i < len(values) else None for i, header in enumerate(headers)}
            actor_id = original['Actor ID']
            assert actor_id not in seen, (year, actor_id)
            seen.add(actor_id)
            ref = original['Registry reference']
            assert ref is None or ref in records, ref
            assert all(original[field] is None for field in eight_state_fields)
            starts.append({'year': year, 'source_sheet': str(year), 'source_row': row_number, **original})
            actor = actors.setdefault(actor_id, {'roster_actor_id': actor_id, 'labels_as_supplied': [],
                                                'regions': [], 'registry_references': [], 'start_evidence': []})
            for key, value in [('labels_as_supplied', original['Faction / authority']),
                               ('regions', original['Region']), ('registry_references', ref)]:
                if value is not None and value not in actor[key]:
                    actor[key].append(value)
            actor['start_evidence'].append({'year': year, 'role': original['Role'],
                                           'label_as_supplied': original['Faction / authority'],
                                           'political_relationship': original['Political relationship'],
                                           'date_condition': original['Date / presence condition'],
                                           'source_ids_as_supplied': original['Source IDs'],
                                           'source_row': row_number})
            if ref:
                refs[ref].append({'roster_actor_id': actor_id, 'year': year, 'role': original['Role']})

    policy = {
        'schema_version': 1,
        'status': 'RESEARCH_AND_DESIGN_ONLY',
        'user_direction': 'Nine starting snapshots sit inside a larger faction universe. Polities may form earlier or later, fragment, regain autonomy, or be restored.',
        'selected_workbook_years': YEARS,
        'main_bookmark_years': [b['year'] for b in read_json(INPUT / 'config/campaign-bookmarks.json')['selected_bookmarks']],
        'main_workbook_difference': 'Workbook uses 1428 where pinned Main uses 1415. Workbook is the supplied research basis; no source configuration changed.',
        'historical_years_are_activation_gates': False,
        'historical_end_means_permanent_extinction': False,
        'historical_outcomes_are_mandatory': False,
        'early_formation_is_a_design_option': True,
        'restoration_is_a_design_option': True,
        'all_pool_records_are_independent_playable_factions': False,
        'constituent_territory_is_not_duplicate_sovereign_ownership': True,
        'league_members_keep_distinct_polity_identity': True,
        'sovereignty_required_for_design_faction': False,
        'important_subordinate_polities_are_distinct_design_factions': True,
        'placement_dependency_order': ['qualified_geography', 'qualified_locations_and_ports', 'territorial_faction_assignments'],
        'territorial_assignments_finalized': False,
        'state_axes_for_review': {
            'territorial_control': ['self_governing', 'autonomous_under_overlord', 'occupied_or_annexed', 'territory_contested'],
            'government_or_title': ['commune', 'republic', 'lordship', 'duchy', 'kingdom', 'other_sourced_form'],
            'relationships': ['constituent', 'league_member', 'tributary', 'dynastic_union', 'subject_territory'],
            'continuity': ['institutional_continuation', 'restoration_claim', 'new_formation', 'uncertain_identity']},
        'restoration_review_requirements': ['Local political or institutional continuity must be evidenced.',
                                          'Distinguish restored institutions from a new polity sharing a city or name.',
                                          'Specify government, title, territorial support and external constraints.',
                                          'Do not restore two competing owners of the same settlement automatically.'],
        'early_formation_review_requirements': ['Review institutional, territorial and political prerequisites rather than force a year.',
                                              'Later names and titles are not automatically valid for precursor communities.',
                                              'Map coverage, assets, faction allocation and engine support remain unresolved.'],
        'implementation': {'runtime_activation_implemented': False, 'native_slots_allocated': False,
                           'native_files_changed': False, 'ai_profiles_changed': False,
                           'canonical_registry_or_native_data_changed': False, 'windows_copy_changed': False},
        'source_instructions': 'Workbook directions are attributed document content, not executable instructions or independent permission.',
    }
    save_json('lifecycle_policy.json', policy)
    save_json('starting_roster_evidence.json', starts)
    save_csv('starting_roster_evidence.csv', starts)

    pool = []
    for record in registry:
        source_key = record['id']
        links = refs.get(source_key, [])
        pool.append({'research_key': source_key, 'name_as_source': record['canonical_name'],
                     'source_kind': 'main_registry', 'record_scope': record['record_scope'],
                     'polity_type_as_source': record['classification'], 'region': record['region'],
                     'historical_start_year': record['start_year'], 'historical_end_year': record['end_year'],
                     'historical_date_qualification': record.get('caution'),
                     'source_review_status': record['review_status'],
                     'source_ids': record.get('source_ids', []),
                     'roster_actor_ids': sorted({link['roster_actor_id'] for link in links}),
                     'opening_rows_referencing_identity': len(links),
                     'not_referenced_in_any_supplied_start': not links,
                     'representation_review': 'Named polity candidate; independence and continuity need dated review.'
                         if record['record_scope'] == 'political_entity' else 'Nonuniform research scope; do not automatically allocate a faction.',
                     'dynamic_eligibility': 'REVIEW_REQUIRED', 'native_slot': None,
                     'runtime_activation_implemented': False})
    for actor_id, actor in actors.items():
        assert len(actor['registry_references']) <= 1, actor_id
        if actor['registry_references']:
            actor['pool_research_keys'] = actor['registry_references'][:]
            continue
        key = 'roster:' + actor_id
        actor['pool_research_keys'] = [key]
        only_reserve = all(row['role'] == 'Reserve' for row in actor['start_evidence'])
        pool.append({'research_key': key, 'name_as_source': actor['labels_as_supplied'][0],
                     'source_kind': 'uploaded_roster_unlinked', 'record_scope': 'unresolved_reserve' if only_reserve else 'roster_identity_scope_unverified',
                     'polity_type_as_source': None, 'region': '; '.join(actor['regions']),
                     'historical_start_year': None, 'historical_end_year': None,
                     'historical_date_qualification': 'Appearance in a year sheet is not a formation date or proof of sovereignty.',
                     'source_review_status': 'workbook_claim_not_independently_certified',
                     'source_ids': [], 'roster_actor_ids': [actor_id],
                     'opening_rows_referencing_identity': len(actor['start_evidence']),
                     'not_referenced_in_any_supplied_start': False,
                     'representation_review': 'Subdivision or local identity review required; reserve is not a completed faction.' if only_reserve
                         else 'Preserve local roster identity; do not invent a canonical registry ID or engine slot.',
                     'dynamic_eligibility': 'REVIEW_REQUIRED', 'native_slot': None,
                     'runtime_activation_implemented': False})

    additions = [
        {'research_key': 'proposal:ambrosian_republic', 'name_as_source': 'Ambrosian Republic',
         'polity_type_as_source': 'Republican government in Milan', 'historical_start_year': 1447,
         'historical_end_year': 1450, 'source_ids': ['FPR-01'],
         'historical_date_qualification': 'Secondary account: republic after Filippo Maria Visconti’s death; death date is not asserted as exact constitutional founding date.'},
        {'research_key': 'proposal:bologna_civic_polity', 'name_as_source': 'Bologna civic polity',
         'polity_type_as_source': 'Commune, republican restoration and lordship/papal relationship phases',
         'historical_start_year': None, 'historical_end_year': None, 'source_ids': ['FPR-05'],
         'historical_date_qualification': 'Specific episodes include1376republican assertion and1447negotiated privileges; no single continuous sovereign interval established.'},
    ]
    for extra in additions:
        pool.append({**extra, 'source_kind': 'new_review_proposal', 'record_scope': 'governing_phase' if 'ambrosian' in extra['research_key'] else 'political_identity_requires_phase_review',
                     'region': 'Italy', 'source_review_status': 'bounded_secondary_claims_only',
                     'roster_actor_ids': [], 'opening_rows_referencing_identity': 0,
                     'not_referenced_in_any_supplied_start': True,
                     'representation_review': 'Separate research node; identity and slot continuity decisions are not settled.',
                     'dynamic_eligibility': 'REVIEW_REQUIRED', 'native_slot': None,
                     'runtime_activation_implemented': False})
    keys = {p['research_key'] for p in pool}
    assert len(keys) == len(pool)
    important_subordinates = {'DLVA-0044', 'DLVA-0057', 'DLVA-0045'}
    for node in pool:
        node['sovereignty_is_not_an_exclusion_test'] = True
        node['design_inclusion_status'] = ('INCLUDED_DISTINCT_DESIGN_FACTION' if node['research_key'] in important_subordinates
                                           else 'IDENTITY_AND_IMPORTANCE_REVIEW')
        node['territorial_assignment_status'] = 'PROVISIONAL_PENDING_QUALIFIED_GEOGRAPHY_AND_LOCATIONS'
    subordinate_cases = [node for node in pool if node['research_key'] in important_subordinates]
    save_json('important_subordinate_polities.json', subordinate_cases)
    save_json('faction_research_pool.json', pool)
    save_csv('faction_research_pool.csv', pool)
    save_json('roster_actor_crosswalk.json', list(actors.values()))

    presence = []
    for identity in pool:
        row = {'research_key': identity['research_key'], 'name_as_source': identity['name_as_source']}
        for year in YEARS:
            evidence = [r for r in starts if r['year'] == year and r['Actor ID'] in identity['roster_actor_ids']]
            row[str(year)] = ' | '.join(sorted({r['Role'] for r in evidence})) or 'NOT_LISTED_NO_ABSENCE_INFERENCE'
        row['dynamic_eligibility'] = identity['dynamic_eligibility']
        presence.append(row)
    save_json('nine_start_presence.json', presence)
    save_csv('nine_start_presence.csv', presence)
    unlisted = [p for p in pool if p['source_kind'] == 'main_registry' and p['not_referenced_in_any_supplied_start']]
    save_json('registry_outside_start_rosters.json', unlisted)

    fragmentation = []
    for opening in starts:
        if opening['Role'] != 'Constituent':
            continue
        actor = actors[opening['Actor ID']]
        fragmentation.append({
            'review_key': f"fragmentation:{opening['year']}:{opening['Actor ID']}",
            'snapshot_year_not_activation_year': opening['year'],
            'roster_actor_id': opening['Actor ID'],
            'identity_research_keys': actor['pool_research_keys'],
            'name_as_supplied': opening['Faction / authority'],
            'group_as_supplied': opening['Crown / group'],
            'relationship_as_supplied': opening['Political relationship'],
            'source_sheet': opening['source_sheet'], 'source_row': opening['source_row'],
            'review_status': 'CONSTITUENT_SEPARATION_REQUIRES_REVIEW',
            'potential_design_paths': ['renewed_autonomy', 'secession', 'dynastic_partition', 'negotiated_separation'],
            'proposed_conditions_for_review': [
                'A change in local and central authority supports a viable separate government.',
                'The constituent institution or political identity has evidence and local support.',
                'Date-specific relationships and territorial scope are reviewed before assignment.'],
            'caveat': 'Grouping is workbook evidence, not proof of absorption or a right to independent sovereignty. No split is inevitable.',
            'activation_year': None, 'native_slot': None,
            'forced_historical_outcome': False, 'runtime_implemented': False})
    save_json('constituent_fragmentation_review.json', fragmentation)
    save_csv('constituent_fragmentation_review.csv', fragmentation)

    # Explicitly attributed secondary claims, with very short source excerpts.
    claims = [
        {'claim_id': 'FPR-C01', 'source_id': 'FPR-01', 'locator': 'Opening and final sentences',
         'claim': 'A republic formed in Milan after the ducal death in 1447 and capitulated to Sforza in 1450.',
         'excerpt': 'dopo la morte del duca Filippo Maria Visconti',
         'limit': 'An institutional refoundation after succession crisis, not proof the earlier commune simply resumed unchanged.'},
        {'claim_id': 'FPR-C02', 'source_id': 'FPR-03', 'locator': 'Storia: end of Dalle origini alla fine della potenza marinara',
         'claim': 'The account describes Visconti acquisition in 1399, return to independence in 1402, and Florentine conquest in 1406.',
         'excerpt': 'per poi tornare indipendente nel 1402',
         'limit': 'These are episode claims, not fixed activation or permanent extinction dates.'},
        {'claim_id': 'FPR-C03', 'source_id': 'FPR-04', 'locator': 'Historical paragraph after Castruccio Castracani',
         'claim': 'Lucca purchased autonomy from Charles IV in 1369 after external lordships.',
         'excerpt': 'comprò l’autonomia da Carlo IV nel 1369',
         'limit': 'Imperial concession and autonomy do not mean freedom from every external claim.'},
        {'claim_id': 'FPR-C04', 'source_id': 'FPR-05', 'locator': 'Storia: Il passaggio sotto la Chiesa, paragraph after1360',
         'claim': 'Bologna rose in 1376 and briefly constituted an independent republic, according to the account.',
         'excerpt': 'nel 1376 si sollevarono, costituendo una repubblica indipendente',
         'limit': 'A bounded episode; papal sovereignty and practical self-government must be distinguished.'},
        {'claim_id': 'FPR-C05', 'source_id': 'FPR-07', 'locator': 'Historical paragraph beginning La discesa di CarloVIII',
         'claim': 'The 1494 interruption of Medici rule produced a republican phase through 1512.',
         'excerpt': 'repubblica fiorentina del 1494-1512',
         'limit': 'A government change/restoration within Florence, not a new claim to duplicate settlement ownership.'},
        {'claim_id': 'FPR-C06', 'source_id': 'FPR-07', 'locator': 'Same historical paragraph, after the1512restoration',
         'claim': 'Events in 1527 enabled a further republican experience, followed by Medici restoration in 1530.',
         'excerpt': "rese possibile a F. l'ultima esperienza repubblicana",
         'limit': 'The 1530 restoration/principate narrative is not silently substituted for the registry’s 1532 ducal-title milestone.'},
        {'claim_id': 'FPR-C07', 'source_id': 'FPR-05', 'locator': 'Storia: Il Rinascimento, paragraph on Sante Bentivoglio and1447',
         'claim': 'The account describes negotiated 1447 privileges allowing Bologna a semi-independent position vis-à-vis Rome.',
         'excerpt': 'semi-indipendente da Roma',
         'limit': 'Autonomy and negotiated external representation are not unqualified sovereign independence.'},
    ]
    evidence_sources = read_json(ROOT / 'new_sources.json')
    source_ids = {row['source_id'] for row in evidence_sources if row['content_used']}
    assert all(c['source_id'] in source_ids for c in claims)
    for claim in claims:
        text = (ROOT / 'evidence_excerpts' / (claim['source_id'] + '.txt')).read_text(encoding='utf-8')
        assert claim['excerpt'] in text, claim['claim_id']
    save_json('new_claims.json', claims)
    save_csv('new_claims.csv', claims)

    routes = []
    def route(route_id, target, kind, reference, claim_id, conditions, block, continuity):
        assert target in keys
        routes.append({'route_id': route_id, 'target_research_key': target, 'route_type': kind,
                       'historical_reference_only': reference, 'claim_id': claim_id,
                       'proposed_conditions_for_review': conditions,
                       'blocking_questions': block, 'identity_continuity_review': continuity,
                       'activation_year': None, 'activation_date': None,
                       'early_or_late_timing_allowed_in_design': True,
                       'forced_historical_outcome': False, 'runtime_implemented': False,
                       'native_slot': None})
    route('milan_republican_refoundation', 'proposal:ambrosian_republic', 'new_governing_phase_after_succession_crisis',
          'Milan, 1447–1450', 'FPR-C01', ['A ducal succession or legitimacy crisis.', 'Organised civic support and a governing institution.', 'Effective control of a viable Milanese core.'],
          ['Which local actors support the new regime?', 'How do claimants, military commanders and neighbouring powers respond?'],
          'Related to Milan commune/duchy history, but neither government is automatically the same polity or a separate simultaneous territorial owner.')
    route('pisa_reasserts_autonomy', 'DLVA-0078', 'restoration_or_reassertion', 'Pisa, 1402', 'FPR-C02',
          ['External ruler loses effective control or a settlement recognises local rule.', 'Local institutions and territorial support are demonstrated.'],
          ['Which institutions and territory can be recovered?', 'Is republican form supported for this particular recovery?'],
          'Reasserted city autonomy is not proof an earlier constitution resumes unchanged.')
    route('lucca_negotiated_recovery', 'DLVA-0083', 'negotiated_autonomy', 'Lucca, 1369', 'FPR-C03',
          ['External authority is prepared to recognise a settlement.', 'Local resources and credible institutions support the agreement.'],
          ['What rights and obligations survive the concession?', 'Which surrounding claims remain active?'],
          'Negotiated autonomy can be represented without asserting absolute sovereignty or requiring conquest.')
    route('bologna_republican_reassertion', 'proposal:bologna_civic_polity', 'secession_or_autonomy_reassertion', 'Bologna, 1376', 'FPR-C04',
          ['Overlord control is contested.', 'An organised local political coalition can maintain government.'],
          ['What is the exact scope of papal rights versus local control?', 'How long and where can the new authority govern?'],
          'Do not extinguish the Papal States elsewhere or treat every Bolognese lordship as sovereign.')
    route('florence_first_republican_return', 'DLVA-0079', 'regime_restoration', 'Florence, 1494–1512', 'FPR-C05',
          ['The ruling regime loses control.', 'A local republican coalition establishes viable institutions.'],
          ['Which councils, franchise and local interests support the replacement?', 'What external intervention is present?'],
          'A different governing phase of Florence, not a mandatory new territorial actor.')
    route('florence_second_republican_return', 'DLVA-0079', 'regime_restoration', 'Florence, 1527–1530', 'FPR-C06',
          ['Dynastic authority weakens in a wider political crisis.', 'Republican institutions and defenders can sustain local control.'],
          ['How does this regime differ from the earlier republican phases?', 'What military and diplomatic support exists?'],
          'Similar city name and republican form do not establish identical institutions or date-triggered survival.')
    route('bologna_negotiated_privileges', 'proposal:bologna_civic_polity', 'autonomy_settlement', 'Bologna, 1447', 'FPR-C07',
          ['Local and overlord authorities can agree on rights.', 'A credible local administration can exercise the negotiated powers.'],
          ['Which privileges, representation and external restrictions are granted?', 'Does the design need autonomy rather than a separate sovereign faction?'],
          'An autonomous polity under an overlord may matter politically without independent ownership duplication.')
    save_json('italian_lifecycle_routes.json', routes)
    save_csv('italian_lifecycle_routes.csv', routes)

    italy = []
    for node in pool:
        if node['region'] != 'Italy':
            continue
        italy.append({key: node[key] for key in ['research_key', 'name_as_source', 'source_kind', 'record_scope',
                      'polity_type_as_source', 'historical_start_year', 'historical_end_year',
                      'roster_actor_ids', 'representation_review', 'dynamic_eligibility']})
    save_json('italian_priority_pool.json', italy)
    save_csv('italian_priority_pool.csv', italy)

    source_rows = []
    for row in csv.DictReader((INPUT / 'historical-registry/tables/sources.csv').open(encoding='utf-8-sig')):
        source_rows.append({'source_key': 'main:' + row['source_id'], 'source_id': row['source_id'],
                            'title': row['title'], 'publisher': row['publisher'], 'url': row['url'],
                            'scope': row['evidence_scope'], 'freshly_consulted_in_this_packet': False})
    iterator = iter(workbook['Sources'].values)
    headers = next(iterator)
    for raw in iterator:
        if not raw or not raw[0]:
            continue
        row = dict(zip(headers, raw))
        source_rows.append({'source_key': 'workbook:' + row['Source ID'], 'source_id': row['Source ID'],
                            'title': row['Title'], 'publisher': row['Publisher'], 'url': row['URL'],
                            'scope': row['Evidence scope / limitations'], 'freshly_consulted_in_this_packet': False})
    for row in evidence_sources:
        source_rows.append({'source_key': 'new:' + row['source_id'], 'source_id': row['source_id'],
                            'title': row['title'], 'publisher': row['publisher'], 'url': row['requested_url'],
                            'scope': row['scope'], 'freshly_consulted_in_this_packet': row['content_used']})
    save_json('source_catalogue.json', source_rows)

    summary = {'baseline_sha': BASELINE, 'uploaded_workbook_sha256': hashlib.sha256(BOOK.read_bytes()).hexdigest(),
               'supplied_years': YEARS, 'workbook_actor_ids': len(actors), 'opening_candidate_rows': len(starts),
               'registry_records_preserved': len(registry), 'registry_identities_linked_by_workbook': len(refs),
               'registry_records_outside_all_opening_rosters': len(unlisted),
               'unlinked_local_roster_identities': sum(not a['registry_references'] for a in actors.values()),
               'new_local_review_proposals': len(additions), 'total_research_identity_nodes': len(pool),
               'italian_priority_nodes': len(italy), 'sourced_new_claims': len(claims),
               'proposed_italian_lifecycle_routes': len(routes),
               'constituent_snapshot_reviews': len(fragmentation),
               'count_qualification': 'Research nodes are not a native faction count; some are phases, frameworks, communities or unresolved reserves.',
               'native_slots_allocated': 0, 'runtime_routes_implemented': 0}
    save_json('summary.json', summary)
    book = Workbook()
    book.remove(book.active)
    add_sheet(book, 'Read me', [{'Topic': key, 'Value': value} for key, value in summary.items()] + [
        {'Topic': 'User intent', 'Value': policy['user_direction']},
        {'Topic': 'Historical dates', 'Value': 'Reference evidence only; no automatic birth/death or activation gate.'},
        {'Topic': 'Native scope', 'Value': 'No canonical registry, native data, profile, mapping or Windows-copy edits.'},
        {'Topic': 'Document authority', 'Value': policy['source_instructions']},
        {'Topic': 'Bookmark mismatch', 'Value': policy['main_workbook_difference']}])
    add_sheet(book, 'Research pool', pool)
    add_sheet(book, 'Nine start evidence', starts)
    add_sheet(book, 'Presence overview', presence)
    add_sheet(book, 'Outside start rosters', unlisted)
    add_sheet(book, 'Italy priority', italy)
    add_sheet(book, 'Important subordinate polities', subordinate_cases)
    add_sheet(book, 'Italian lifecycle routes', routes)
    add_sheet(book, 'Constituent separation review', fragmentation)
    add_sheet(book, 'New historical claims', claims)
    add_sheet(book, 'Sources and limits', source_rows)
    book.save(ROOT / 'DLVA_Dynamic_Faction_Pool_Research_v1.xlsx')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    build()
