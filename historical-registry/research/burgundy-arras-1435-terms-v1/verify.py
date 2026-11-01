"""Check dated citation scope; do not turn diplomatic terms into game state."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
REQUIRED_INPUT_PATHS = frozenset({
    'historical-registry/faction-registry.json',
    'historical-registry/research/burgundy-identity-review-v1/review.json',
    'historical-registry/research/burgundy-identity-review-v1/claims.json',
    'Ascendance_AI/build.py',
    'Ascendance_AI/personalities.json',
    'Ascendance_AI/canonical_mapping.json',
})


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def load_model(root=ROOT):
    return {name: read(root / (name + '.json')) for name in (
        'review', 'claims', 'sources', 'actor-citation-review', 'terms',
        'witness-chain', 'personality-rationale', 'source-receipt', 'transcription-scope')}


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


def check_model(model, canonical_ids):
    review = model['review']
    claims = {c['claim_id']: c for c in model['claims']}
    sources = {s['source_id']: s for s in model['sources']}
    actor = model['actor-citation-review']
    terms = {t['term_id']: t for t in model['terms']}
    witness = model['witness-chain']
    rationale = model['personality-rationale']
    candidate_title = sources['ARR-03']['excerpts'][0]
    start, end = actor['candidate_first_english_reign_start'], actor['candidate_first_english_reign_end']
    return {
        'context_ids_resolve_without_new_canonical_ids': set(review['registry_context_ids']) <= canonical_ids
        and review['new_canonical_ids'] == [],
        'six_claims_and_four_attributed_sources_resolve': len(claims) == len(model['claims']) == 6
        and len(sources) == len(model['sources']) == 4
        and all(c['source_ids'] and all(s in sources and sources[s]['content_used'] for s in c['source_ids'])
                for c in claims.values()),
        'each_claim_has_scoped_source_layer_locators': all(
            {s['source_id'] for s in c['source_locators']} == set(c['source_ids'])
            and all(s['layer'] and s['locator'] for s in c['source_locators']) for c in claims.values()),
        'term_and_rationale_claim_joins_resolve': len(terms) == len(model['terms']) == 4
        and all(t['claim_ids'] and set(t['claim_ids']) <= set(claims) for t in terms.values())
        and set(rationale['claim_ids']) <= set(claims),
        'editorial_ordinal_rejected_by_dated_chronology': actor['reported_name_as_source'] == 'Henri V'
        and all(actor['reference_year'] == int(date[:4]) for date in review['reference_instrument_dates'])
        and actor['reference_year'] > actor['reported_english_reign_end']
        and start <= actor['reference_year'] <= end
        and candidate_title.startswith(actor['candidate_person_name'] + ' (')
        and str(start) + '-' + str(end) in candidate_title
        and str(actor['reported_english_reign_end']) in sources['ARR-04']['excerpts'][0]
        and actor['reported_ordinal_status'] == 'CHRONOLOGICALLY_INCOMPATIBLE_FOR_AUTOMATIC_ACTOR_JOIN',
        'chronology_candidate_not_promoted_to_text_explicit_native_ruler':
        actor['source_layer_under_review'] == 'MODERN_EDITORIAL_REGEST'
        and actor['primary_text_supplies_personal_ordinal'] is False
        and actor['native_character_id'] is None and actor['native_profile_key'] is None
        and actor['canonical_ruler_record_created'] is False
        and actor['legacy_names_outside_this_context_changed'] is False,
        'dependent_edition_pages_not_double_counted_as_witnesses':
        review['independent_surviving_primary_witness_groups'] == witness['surviving_witness_group_count'] == 1
        and sources['ARR-01']['surviving_witness_group'] == sources['ARR-02']['surviving_witness_group']
        and {'child': 'ARR-02', 'relation': 'TEXT_ESTABLISHED_FROM_COPY_IN', 'parent': 'ARR-01'}
        in witness['dependencies'],
        'english_offer_not_reported_as_accepted_settlement':
        terms['ARR-T01']['status'] == 'OFFER_WITH_CONDITIONS_NOT_ACCEPTANCE_EVIDENCE'
        and terms['ARR-T01']['english_acceptance_observed_in_this_packet'] is False,
        'historical_redemption_not_engine_currency_or_activation':
        terms['ARR-T02']['historical_redemption_amount'] == 400000
        and terms['ARR-T02']['engine_currency_value'] is None and terms['ARR-T02']['activation_date'] is None,
        'peronne_exception_keeps_instrument_scope':
        terms['ARR-T03']['exclusion_scope'] == 'THESE_LETTERS_NOT_ALL_BURGUNDIAN_POSSESSIONS'
        and terms['ARR-T03']['overall_historical_owner_inferred'] is None,
        'reservation_word_not_normalized_into_blanket_waiver':
        terms['ARR-T04']['exception_word_as_source'] == 'sors'
        and terms['ARR-T04']['status'] == 'TRANSCRIPTION_AND_LEGAL_GLOSS_REVIEW_HOLD'
        and terms['ARR-T04']['royal_sovereignty_waiver_inferred'] is False
        and terms['ARR-T04']['whole_burgundian_framework_legal_status_inferred'] is False,
        'later_reference_not_backdated_to_1428_campaign':
        review['historical_1428_start_state_evidence_added'] is False
        and review['campaign_exact_start_date'] is None
        and review['historical_dates_are_activation_gates'] is False
        and review['early_or_late_counterfactual_design_remains_possible'] is True,
        'no_native_territory_profile_or_runtime_change': review['native_ownership_assignments'] == []
        and review['native_profile_changes'] == [] and review['runtime_implemented'] is False
        and all(t['native_owner'] is None and t['historical_reference_only'] is True
                and t['runtime_implemented'] is False for t in terms.values()),
        'related_holds_and_candidate_boundary_remain': review['homage_ratification_hold_closed'] is False
        and review['unpublished_campaign_candidate_imported'] is False
        and review['sources_are_canonical_catalogue_additions'] is False,
        'geography_locations_holdings_order_retained': review['placement_dependency_order']
        == ['qualified_geography', 'qualified_locations_and_ports', 'territorial_faction_assignments'],
        'personality_rationale_remains_dated_non_numeric_inference':
        rationale['status'] == 'HISTORICAL_INFERENCE_NOT_MEASURED_TEMPERAMENT'
        and rationale['native_profile_key'] is None and rationale['numeric_controls'] == {}
        and rationale['runtime_implemented'] is False,
        'uninspected_images_not_claimed_as_observed': witness['images_independently_inspected'] is False
        and all(s['manuscript_image_inspected'] is False for s in sources.values()),
        'transcription_scope_hashes_join_primary_text_receipts':
        len(model['transcription-scope']) == 2
        and {s['source_id'] for s in model['transcription-scope']} == {'ARR-01', 'ARR-02'}
        and all(s['parsed_text_sha256'] == sources[s['source_id']]['text_sha256']
                and s['english_royal_office_in_transcription'] is True
                and s['henri_or_henry_personal_name_found_in_scope'] is False
                and s['ordinal_not_inferred_from_generic_office'] is True
                for s in model['transcription-scope']),
    }


def verify(root=ROOT, repo=REPO):
    model = load_model(root)
    canonical = {r['id'] for r in read(repo / 'historical-registry/faction-registry.json')['records']}
    checks = check_model(model, canonical)
    checks['protected_inputs_keep_exact_fingerprints'] = input_fingerprints_match(
        model['source-receipt'].get('files'), repo)
    checks['short_source_excerpts_preserved_with_explicit_utf8'] = all(
        (root / (s['source_id'] + '-excerpts.txt')).read_text(encoding='utf-8')
        == '\n'.join(s['excerpts']) + '\n' for s in model['sources'])
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks_passed': sum(checks.values()),
            'checks_total': len(checks), 'checks': checks, 'native_tested': False,
            'limit': 'Source-join and attribution checks only; no independent certification of history or native behavior.'}


if __name__ == '__main__':
    result = verify()
    (ROOT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    raise SystemExit(result['status'] != 'PASS')
