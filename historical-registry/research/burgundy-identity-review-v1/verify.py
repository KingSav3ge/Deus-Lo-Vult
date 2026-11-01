"""Verify bounded Burgundy evidence joins and preserve canonical/native boundaries."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
REQUIRED_INPUT_PATHS = frozenset({
    'historical-registry/faction-registry.json',
    'historical-registry/research/dynamic-faction-pool-v1/starting_roster_evidence.json',
    'historical-registry/research/dynamic-faction-pool-v1/source_inputs/DLVA_Nine_Campaign_Faction_Rosters_v1.xlsx',
})


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def load_model(root=ROOT):
    return {name: read(root / (name + '.json')) for name in (
        'review', 'claims', 'relationships', 'sources', 'campaign-1428-evidence',
        'personality-rationale', 'source-receipt')}


def input_fingerprints_match(rows, repo):
    """Validate the independent inventory and every row before reading payloads."""
    if not isinstance(rows, list) or len(rows) != len(REQUIRED_INPUT_PATHS):
        return False
    paths = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'path', 'bytes', 'sha256'}:
            return False
        path, size, digest = row['path'], row['bytes'], row['sha256']
        if not isinstance(path, str) or path not in REQUIRED_INPUT_PATHS or path in paths:
            return False
        if type(size) is not int or size < 0:
            return False
        if not isinstance(digest, str) or len(digest) != 64 \
                or any(c not in '0123456789abcdef' for c in digest):
            return False
        paths.add(path)
    if paths != REQUIRED_INPUT_PATHS:
        return False
    for row in rows:
        try:
            raw = (repo / row['path']).read_bytes()
        except OSError:
            return False
        if len(raw) != row['bytes'] or hashlib.sha256(raw).hexdigest() != row['sha256']:
            return False
    return True


def check_model(model, canonical, original_starts):
    review = model['review']
    identities = review['identities']
    expected = {'DLVA-0044', 'DLVA-0057', 'DLVA-0045'}
    sources = {s['source_id']: s for s in model['sources']}
    claims = {c['claim_id']: c for c in model['claims']}
    relations = model['relationships']
    actors = {'burgundian-state', 'hainaut', 'holland', 'flanders', 'burgundy-duchy', 'brabant', 'burgundy-county'}
    roster = [r for r in original_starts if r['year'] == 1428 and r['Actor ID'] in actors]
    return {
        'three_distinct_stable_ids': set(review['record_ids']) == expected
        and len(identities) == 3 and {r['registry_id'] for r in identities} == expected,
        'canonical_names_aliases_dates_and_classifications_preserved': all(
            r['registry_id'] in canonical and r['canonical_snapshot'] == canonical[r['registry_id']]
            for r in identities),
        'important_subordinate_identities_included': all(
            r['included_as_distinct_design_faction'] is True
            and r['sovereignty_required_for_inclusion'] is False for r in identities),
        'claim_and_source_joins_resolve': len(claims) == len(model['claims']) == 8
        and len(sources) == len(model['sources']) == 8
        and all(c['entity_ids'] and set(c['entity_ids']) <= set(canonical)
                and c['source_ids'] and all(s in sources and sources[s]['content_used'] for s in c['source_ids'])
                for c in claims.values())
        and all(set(r['claim_ids']) <= set(claims) for r in relations),
        'duchy_and_county_keep_different_overlord_contexts': sorted(
            (r['subject_id'], r['target_id']) for r in relations if r['relation'] == 'legal_overlord_context')
        == [('DLVA-0044', 'DLVA-0039'), ('DLVA-0057', 'DLVA-0058')],
        'composite_has_no_invented_single_overlord': review['framework_single_legal_overlord_id'] is None
        and review['framework_obligations_follow_constituent'] is True,
        'seven_original_1428_rows_preserved': len(roster) == 7 and model['campaign-1428-evidence'] == roster,
        'held_campaign_candidate_not_imported': review['unpublished_campaign_candidate_imported'] is False
        and model['source-receipt']['campaign_candidate_hold_respected'] is True,
        'exact_campaign_day_and_activation_not_invented': review['campaign_year_reference'] == 1428
        and review['campaign_exact_start_date'] is None
        and review['settlement_1428_event_date'] == '1428-07-03'
        and review['settlement_event_is_campaign_start_or_activation'] is False,
        'contradictory_1428_summaries_retained': any(
            c['source_ids'] == ['BUR-03', 'BUR-05']
            and c['resolution'] == 'UNRESOLVED_PRIMARY_TREATY_REVIEW_REQUIRED'
            for c in review['conflicts']),
        'personal_homage_exception_not_blanket_sovereignty': review['homage_exception_scope']
        == 'PHILIP_PERSONAL_MANDATE_NOT_PERMANENT_BLANKET_INDEPENDENCE',
        'no_native_allocation_or_automatic_relationship': review['native_implementation'] is False
        and all(r['native_slot'] is None and r['native_profile_key'] is None
                and r['territory_assignment'] is None and r['runtime_implemented'] is False for r in identities)
        and all(r['automatic_native_allegiance'] is False for r in relations),
        'geography_then_locations_then_holdings': review['territory_assignments_finalized'] is False
        and review['placement_dependency_order']
        == ['qualified_geography', 'qualified_locations_and_ports', 'territorial_faction_assignments'],
        'personality_rationale_is_attributed_inference': all(
            r['status'] == 'HISTORICAL_INFERENCE_NOT_MEASURED_TEMPERAMENT'
            and set(r['identity_ids']) <= expected and set(r['claim_ids']) <= set(claims)
            and r['native_profile_key'] is None and r['numeric_controls'] == {}
            and r['runtime_implemented'] is False for r in model['personality-rationale']),
        'uninspected_manuscripts_not_claimed_as_inspected': all(
            r['manuscript_image_inspected'] is False for r in sources.values()),
        'inherited_date_uncertainties_retained': len(review['date_review_holds']) == 4
        and all(r['date_status'] == 'Inherited dates preserved and still under review' for r in identities),
    }


def verify(root=ROOT, repo=REPO):
    model = load_model(root)
    canonical = {r['id']: r for r in read(repo / 'historical-registry/faction-registry.json')['records']}
    starts = read(repo / 'historical-registry/research/dynamic-faction-pool-v1/starting_roster_evidence.json')
    checks = check_model(model, canonical, starts)
    checks['input_fingerprints_current'] = input_fingerprints_match(
        model['source-receipt'].get('inputs'), repo)
    checks['preserved_short_excerpts_match_declared_captures'] = all(
        (root / (s['source_id'] + '-excerpts.txt')).read_text(encoding='utf-8')
        == '\n'.join(s['excerpt_strings']) + '\n'
        for s in model['sources'] if s['excerpt_strings'])
    with (root / 'claims.csv').open(encoding='utf-8', newline='') as stream:
        exported = list(csv.DictReader(stream))
    expected = [{k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v for k, v in r.items()}
                for r in model['claims']]
    checks['claim_csv_matches_json'] = exported == expected
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks_passed': sum(checks.values()),
            'checks_total': len(checks), 'checks': checks, 'native_tested': False,
            'limit': 'Evidence structure and preserved attribution only; no certification of historical truth or engine behavior.'}


if __name__ == '__main__':
    result = verify()
    (ROOT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    raise SystemExit(result['status'] != 'PASS')
