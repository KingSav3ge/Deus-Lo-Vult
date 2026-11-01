"""Validate this research packet's joins and legal scope, without changing game state."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
PROTECTED_INPUTS = frozenset({
    'historical-registry/faction-registry.json',
    'Ascendance_AI/build.py',
    'Ascendance_AI/personalities.json',
    'Ascendance_AI/canonical_mapping.json',
    'historical-registry/research/burgundy-identity-review-v1/review.json',
    'historical-registry/research/burgundy-identity-review-v1/sources.json',
    'historical-registry/research/burgundy-arras-1435-terms-v1/terms.json',
    'historical-registry/research/burgundy-arras-1435-terms-v1/sources.json',
    'historical-registry/research/burgundy-arras-1435-terms-v1/ARR-01-excerpts.txt',
})
PAGE_MAP = {129: 118, 150: 139, 154: 143, 155: 144, 162: 151}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def resolve(value, path):
    for key in path.split('.'):
        value = value[key]
    return value


def protected_inputs_match(receipt, repo):
    rows = receipt.get('files')
    if not isinstance(rows, list) or len(rows) != len(PROTECTED_INPUTS):
        return False
    names = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'path', 'bytes', 'sha256'}:
            return False
        name, size, digest = row['path'], row['bytes'], row['sha256']
        if not isinstance(name, str) or name not in PROTECTED_INPUTS:
            return False
        if type(size) is not int or size < 0 or not isinstance(digest, str):
            return False
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            return False
        names.append(name)
    if len(set(names)) != len(rows) or set(names) != PROTECTED_INPUTS:
        return False
    for row in rows:
        raw = (repo / row['path']).read_bytes()
        if len(raw) != row['bytes'] or hashlib.sha256(raw).hexdigest() != row['sha256']:
            return False
    return True


def verify(root=ROOT, repo=REPO):
    review = read(root / 'review.json')
    sources = read(root / 'sources.json')
    access = read(root / 'source-access.json')
    receipt = read(root / 'input-receipts.json')
    source_ids = {s['source_id'] for s in sources}
    claims = {c['claim_id']: c for c in review['claims']}
    canonical = {r['id'] for r in read(repo / 'historical-registry/faction-registry.json')['records']}
    older_terms = read(repo / 'historical-registry/research/burgundy-arras-1435-terms-v1/terms.json')
    older_reading = next(t['exception_word_as_source'] for t in older_terms if t['term_id'] == 'ARR-T04')
    branches = review['homage']['succession_branches']
    branch_tuples = {(b['first_death'], b['obligor'], b['recipient'], b['result']) for b in branches}
    expected_branches = {
        ('FRENCH_KING', 'PHILIP', 'KINGS_SON_AND_CROWN_SUCCESSOR', 'DUE_OBLIGATIONS_RESUME'),
        ('PHILIP', 'DUKES_HEIRS_AND_SUCCESSORS', 'FRENCH_KING', 'DUE_OBLIGATIONS_RESUME'),
    }
    ratification = review['ratification']
    witness = review['witness_review']
    boundary = review['integration_boundary']
    rationale = review['personality_rationale']
    checks = {
        'distinct_context_ids_resolve_without_registry_edits':
        set(review['registry_context_ids']) == {'DLVA-0044', 'DLVA-0045', 'DLVA-0057'}
        and set(review['registry_context_ids']) <= canonical and review['new_canonical_ids'] == [],
        'four_unique_claims_resolve_source_and_field_joins':
        len(claims) == len(review['claims']) == 4 and len(source_ids) == len(sources) == 2
        and all(c['source_id'] in source_ids and c['supports']
                and all(resolve(review, path) is not None for path in c['supports'])
                for c in claims.values()),
        'citations_keep_printed_and_pdf_page_numbering': all(
            len(c['printed_pages']) == len(c['pdf_pages_one_based'])
            and all(PAGE_MAP.get(pdf) == printed for pdf, printed in zip(
                c['pdf_pages_one_based'], c['printed_pages'])) for c in claims.values()),
        'sommes_reservation_does_not_erase_older_variant':
        review['somme']['reading_in_printed_edition'] == 'fors'
        and review['somme']['comparison_reading_preserved'] == older_reading == 'sors'
        and review['somme']['interpretation'] == 'ROYAL_RIGHTS_RESERVED_WITHIN_THIS_GRANT'
        and review['somme']['manuscript_lettering_verified'] is False
        and review['somme']['whole_burgundian_framework_status_inferred'] is False,
        'homage_has_both_personal_succession_endpoints':
        len(branches) == 2 and branch_tuples == expected_branches
        and review['homage']['personal_only'] is True
        and review['homage']['hereditary_exemption'] is False,
        'french_land_scope_not_extended_to_imperial_county':
        review['homage']['land_scope'] == 'SPECIFIED_LANDS_WITHIN_KINGDOM_OF_FRANCE'
        and review['homage']['automatic_homage_for_imperial_county'] is False
        and review['recognition']['land_scope'] == 'LANDS_HELD_IN_KINGDOM_OF_FRANCE'
        and review['recognition']['compatible_with_personal_exemption'] is True
        and review['recognition']['all_composite_possessions_given_one_overlord'] is False
        and review['recognition']['imperial_county_relationship_established_by_this_clause'] is False,
        'editorial_ratification_report_not_promoted_to_inspected_instrument':
        claims['COS-C04']['source_layer'] == ratification['evidence_layer'] == 'EDITORIAL_COMMENTARY'
        and ratification['reported_date'] == '1435-12-10'
        and ratification['status'] == 'REPORTED_REFERRAL_NOT_INSPECTED_ROYAL_INSTRUMENT'
        and ratification['royal_instrument_inspected'] is False
        and ratification['exact_ratification_clauses_established'] is False
        and ratification['final_royal_ratification_hold_closed'] is False,
        'printed_pages_not_claimed_as_independent_manuscript_inspection':
        set(witness['printed_book_page_images_inspected']) == set(PAGE_MAP)
        and witness['original_medieval_manuscript_images_inspected'] is False
        and witness['old_and_modern_shelfmark_equivalence_verified'] is False
        and witness['independent_manuscript_corroboration_claimed'] is False
        and witness['ratification_referral_consulted'] is False,
        'dated_personality_inference_adds_no_native_values':
        rationale['reference_date'] == review['reference_date'] == '1435-09-21'
        and rationale['claim_ids'] and set(rationale['claim_ids']) <= set(claims)
        and rationale['status'] == 'HISTORICAL_INFERENCE_NOT_MEASURED_TEMPERAMENT'
        and rationale['native_profile_key'] is None and rationale['numeric_controls'] == {}
        and rationale['runtime_implemented'] is False,
        'later_reference_does_not_change_start_or_runtime':
        boundary['historical_dates_are_activation_gates'] is False
        and boundary['historical_1428_start_state_added'] is False
        and boundary['native_slots_changed'] == boundary['native_ownership_assignments']
        == boundary['native_profile_changes'] == []
        and boundary['runtime_implemented'] is False
        and review['homage']['native_event_implemented'] is False
        and boundary['unpublished_campaign_candidate_imported'] is False,
        'placement_order_retained': boundary['placement_dependency_order']
        == ['qualified_geography', 'qualified_locations_and_ports', 'territorial_faction_assignments'],
        'source_page_receipts_cover_consulted_pdf':
        len(access['rendered_pages']) == len(PAGE_MAP)
        and {p['pdf_page_one_based'] for p in access['rendered_pages']} == set(PAGE_MAP)
        and all(p['visually_inspected'] is True
                and PAGE_MAP[p['pdf_page_one_based']] == p['printed_page'] for p in access['rendered_pages'])
        and sources[0]['access'] == access['successful_pdf_route']
        and access['successful_pdf_route']['sha256']
        == '26cff147b6c49b8216a6df88bdf346b79ed46759b331156daea618705f8e9d80',
        'source_excerpts_preserved_with_explicit_utf8':
        (root / 'COS-01-excerpts.txt').read_text(encoding='utf-8')
        == '\n'.join(c['excerpt'] for c in review['claims']) + '\n'
        == '\n'.join(sources[0]['excerpts']) + '\n',
        'fixed_protected_inventory_and_exact_bytes': protected_inputs_match(receipt, repo),
    }
    return {'status': 'PASS' if all(checks.values()) else 'FAIL',
            'checks_passed': sum(checks.values()), 'checks_total': len(checks), 'checks': checks,
            'native_tested': False,
            'limit': 'Citation, scope and byte-preservation checks; not historical truth or engine certification.'}


if __name__ == '__main__':
    result = verify()
    (ROOT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    raise SystemExit(result['status'] != 'PASS')
