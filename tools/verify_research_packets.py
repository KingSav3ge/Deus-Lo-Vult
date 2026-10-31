"""Check the scoped registry/personality evidence packets without network or writes.

These are source-structure and provenance checks. They do not independently
verify quotations, external HTTP bodies, historical claims or native behavior.
The triage receipt may resolve its exact baseline bytes in the current tree or
only in the pinned 2026.10.30.2 history directory after a combined edition moves.
"""
import argparse
import csv
import datetime
import hashlib
import io
import json
import math
from pathlib import Path
import re
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
BASELINE = '72bd500173a0ba7ca828a62d027c1e27ee9acbf6'
HISTORY = 'reports/coordinator/history/2026.10.30.2'
TRIAGE = 'historical-registry/research/empty-actor-review/'
DATED = 'historical-registry/research/dated-identity-review/'
PACKET_FILES = (
    TRIAGE + 'receipt.json', TRIAGE + 'evidence.json', TRIAGE + 'evidence.csv',
    DATED + 'claims.json', DATED + 'claims.csv', DATED + 'sources.json',
    DATED + 'access-limits.json',
)
BASELINE_HASHES = {
    'reports/coordinator/runtime-registry-context.json': 'ddebd1c5d0f15043f08dc97fd2eb7f32692def35292d8c533a875edb4f44bd5f',
    'historical-registry/faction-registry.json': '1f44e5b8aebd9eeeb83e05da9e533f109352c309b78a91395de7ef900ee5ee9f',
    'historical-registry/registry-editor-crosswalk.csv': '589ed857886a37acf42a2a6eaef421e13c597ea849809af3bc39192e93e59f64',
}
BASELINE_INPUTS = tuple(BASELINE_HASHES)
CURRENT_INPUTS = ('FACTION-ROSTER.csv', 'historical-registry/tables/sources.csv')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('Duplicate JSON key: ' + key)
        result[key] = value
    return result


def json_data(raw):
    def invalid_constant(value):
        raise ValueError('Non-finite JSON number: ' + value)

    def finite_float(value):
        result = float(value)
        if not math.isfinite(result):
            raise ValueError('Non-finite JSON numeric magnitude')
        return result

    return json.loads(raw, object_pairs_hook=unique_object,
                      parse_constant=invalid_constant, parse_float=finite_float)


def same_json(left, right):
    """Preserve JSON types: Python otherwise equates 1, 1.0 and true."""
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return set(left) == set(right) and all(same_json(value, right[key]) for key, value in left.items())
    if isinstance(left, list):
        return len(left) == len(right) and all(same_json(a, b) for a, b in zip(left, right))
    return left == right


def object_value(value, label):
    if not isinstance(value, dict):
        raise ValueError(label + ' must be a JSON object')
    return value


def object_rows(value, label):
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError(label + ' must be a JSON array of objects')
    return value


def csv_data(raw):
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''))
    fields = reader.fieldnames
    if not fields or len(fields) != len(set(fields)):
        raise ValueError('CSV headers are missing or duplicated')
    rows = list(reader)
    if any(set(row) != set(fields) or any(value is None for value in row.values()) for row in rows):
        raise ValueError('CSV rows do not match their header fields')
    return rows


def csv_agrees(records, rows):
    if not isinstance(records, list) or len(records) != len(rows):
        return False
    for record, row in zip(records, rows):
        if not isinstance(record, dict) or set(record) != set(row):
            return False
        for key, value in record.items():
            if isinstance(value, (list, dict)):
                try:
                    if not same_json(json_data(row[key]), value):
                        return False
                except (ValueError, TypeError):
                    return False
            elif row[key] != ('' if value is None else str(value)):
                return False
    return True


def https_url(value):
    if not isinstance(value, str):
        return False
    parsed = urlsplit(value)
    return parsed.scheme == 'https' and bool(parsed.hostname) and parsed.username is None and parsed.password is None


def calendar_date(value):
    try:
        return isinstance(value, str) and datetime.date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def verify(root=ROOT):
    checks, details, inputs = {}, {}, {}

    def check(name, good, detail=None):
        checks[name] = bool(good)
        if detail is not None:
            details[name] = detail

    def finish():
        return {
            'status': 'PASS' if checks and all(checks.values()) else 'FAIL',
            'checks': checks, 'details': details, 'inputs': inputs,
            'native_tested': False, 'historical_claims_verified': False,
            'external_quotes_or_http_bodies_revalidated': False,
            'network_access_performed': False, 'source_or_owner_packet_modified': False,
            'scope': 'Read-only packet structure, exact baseline provenance and scoped reference joins; not historical or native certification.',
        }

    root = Path(root).absolute()

    def read(name, optional=False):
        path = root / name
        if any(item.is_symlink() for item in (path, *path.parents)):
            raise ValueError('Symlink traversal is not permitted: ' + name)
        if not path.is_file():
            if optional:
                return None
            raise ValueError('Required evidence file is missing: ' + name)
        raw = path.read_bytes()
        if raw.startswith(b'version https://git-lfs.github.com/spec/v1'):
            raise ValueError('Unhydrated evidence pointer: ' + name)
        inputs[name] = {'bytes': len(raw), 'sha256': digest(raw)}
        return raw

    try:
        raw = {name: read(name) for name in PACKET_FILES}
        receipt = object_value(json_data(raw[TRIAGE + 'receipt.json']), 'Triage receipt')
        declared = receipt.get('inputs')
        check('receipt_names_the_exact_combined_baseline', receipt.get('baseline_sha') == BASELINE)
        check('receipt_input_set_is_bounded', isinstance(declared, dict) and set(declared) == set(BASELINE_INPUTS)
              and all(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) for value in declared.values())
              and same_json(declared, BASELINE_HASHES),
              {'policy': 'Hashes are independently pinned to the reviewed fixed baseline; editing the packet receipt cannot bless replacement evidence.'})
        check('triage_receipt_keeps_native_gate_open', receipt.get('native_tested') is False)
        if not checks['receipt_input_set_is_bounded']:
            return finish()
        baseline_raw, resolved = {}, {}
        for name in BASELINE_INPUTS:
            expected = BASELINE_HASHES[name]
            current = read(name, optional=True)
            candidate = name
            if name == BASELINE_INPUTS[0] and (current is None or digest(current) != expected):
                candidate = HISTORY + '/' + Path(name).name
                current = read(candidate, optional=True)
            matched = current is not None and digest(current) == expected
            check('baseline_input_' + Path(name).name, matched,
                  {'declared_path': name, 'resolved_path': candidate if matched else None,
                   'expected_sha256': expected})
            if not matched:
                continue
            baseline_raw[name] = current
            resolved[name] = candidate
        if len(baseline_raw) != len(BASELINE_INPUTS):
            return finish()
        details['resolved_baseline_inputs'] = resolved
        context = object_value(json_data(baseline_raw[BASELINE_INPUTS[0]]), 'Baseline context')
        master = object_rows(object_value(json_data(baseline_raw[BASELINE_INPUTS[1]]), 'Baseline registry')['records'], 'Master records')
        crosswalk = csv_data(baseline_raw[BASELINE_INPUTS[2]])
        roster = csv_data(read(CURRENT_INPUTS[0]))
        catalogue = csv_data(read(CURRENT_INPUTS[1]))
        actor_rows = object_rows(context['actors'], 'Context actors')
        actors = {row['engine_id']: row for row in actor_rows}
        records = {row['id']: row for row in master}
        cross = {row['entity_id']: row for row in crosswalk}
        canonical_sources = {row['source_id'] for row in catalogue}
        check('context_retains_93_unique_engine_ids', len(actors) == len(actor_rows) == 93)
        check('current_roster_engine_ids_match_context', len(roster) == 93 and {row['canonical_id'] for row in roster} == set(actors))
        check('registry_and_crosswalk_ids_are_complete_unique', len(records) == len(master) == len(cross) == len(crosswalk) == 366 and set(records) == set(cross))
        check('canonical_source_ids_are_unique', len(canonical_sources) == len(catalogue) == 110)
        check('context_is_not_native_or_historical_certification', context.get('native_tested') is False
              and context.get('campaign_start_verified') is False
              and context.get('historical_entry_certification_performed') is False)
        source_bad, cross_bad = [], []
        for entity, record in records.items():
            link, row = record['editor_integration'], cross[entity]
            if not set(record['source_ids'] + link['source_ids']) <= canonical_sources:
                source_bad.append(entity)
            if (not set(link['editor_faction_ids']) <= set(actors)
                    or not same_json(json_data(row['editor_faction_ids']), link['editor_faction_ids'])
                    or not same_json(json_data(row['source_ids']), link['source_ids'])
                    or row['snapshot_1180_01_01_presence'] != link['snapshot_1180_01_01_presence']
                    or row['identity_relation'] != link['identity_relation']
                    or link['automatic_ownership_assignment'] is not False
                    or link['summer_1180_identity_certified'] is not False):
                cross_bad.append(entity)
        check('registry_record_and_link_sources_resolve', not source_bad, source_bad)
        check('registry_crosswalk_links_match_without_ownership_certification', not cross_bad, cross_bad)

        evidence = object_rows(json_data(raw[TRIAGE + 'evidence.json']), 'Triage evidence')
        check('triage_csv_json_cells_agree', csv_agrees(evidence, csv_data(raw[TRIAGE + 'evidence.csv'])))
        expected_unknown = {name for name, row in actors.items()
                            if row['engine_classification'] == 'empty_engine_actor' and not row['registry_correspondences']}
        expected_present = {name for name, row in actors.items()
                            if row['engine_classification'] == 'empty_engine_actor'
                            and any(item['january_1180_research_snapshot']['presence'] == 'provisional_present'
                                    for item in row['registry_correspondences'])}
        expected_actors = expected_unknown | expected_present
        check('triage_queue_has_eight_unknown_five_provisional_actors', len(expected_unknown) == 8 and len(expected_present) == 5 and len(expected_actors) == 13)
        pairs = [(row['engine_id'], row['entity_id']) for row in evidence]
        expected_pairs = {(name, item['entity_id']) for name in expected_actors for item in actors[name]['registry_correspondences']} | {(name, '') for name in expected_unknown}
        check('triage_15_pairs_cover_the_exact_13_actor_queue', len(pairs) == len(set(pairs)) == 15 and set(pairs) == expected_pairs)
        expected_counts = {'actors': 13, 'rows': 15, 'unlinked_actors': 8, 'actors_with_provisional_present_correspondence': 5}
        check('triage_receipt_counts_match_packet', all(same_json(receipt.get(key), value) for key, value in expected_counts.items()))
        engine_bad, record_bad, flags_bad = [], [], []
        for row in evidence:
            actor = actors.get(row['engine_id'])
            if actor is None:
                engine_bad.append(row['engine_id'])
                continue
            runtime = actor['engine_context']
            if (row['ai_label'] != runtime['ai_label'] or row['effective_family_tree'] != runtime['has_family_tree']
                    or not same_json(row['effective_lifecycle_flags'], runtime['lifecycle_flags'])
                    or type(row['runtime_characters']) is not int or row['runtime_characters'] != runtime['characters']
                    or type(row['runtime_holdings']) is not int or row['runtime_holdings'] != runtime['runtime_towns']
                    or runtime['characters'] != 0 or runtime['runtime_towns'] != 0 or runtime['units'] != 0):
                engine_bad.append(row['engine_id'])
            if row['summer_1180_identity_certified'] is not False or not isinstance(row['decision'], str) or not row['decision'].startswith('Unresolved:'):
                flags_bad.append(row['engine_id'])
            entity = row['entity_id']
            if not entity:
                if (row['canonical_name'] != '' or row['january_1180_presence'] != 'no_correspondence'
                        or any(row[key] is not None for key in ('start_year', 'end_year'))
                        or any(row[key] != 'unknown' for key in ('start_precision', 'end_precision'))
                        or any(row[key] != [] for key in ('record_source_ids', 'link_source_ids', 'verified_fields'))):
                    record_bad.append(row['engine_id'])
                continue
            record = records.get(entity)
            if record is None:
                record_bad.append(entity)
                continue
            link = record['editor_integration']
            if (row['engine_id'] not in link['editor_faction_ids']
                    or row['canonical_name'] != record['canonical_name']
                    or row['january_1180_presence'] != link['snapshot_1180_01_01_presence']
                    or any(not same_json(row[key], record[key]) for key in ('start_year', 'end_year', 'start_precision', 'end_precision', 'verified_fields'))
                    or not same_json(row['record_source_ids'], record['source_ids']) or not same_json(row['link_source_ids'], link['source_ids'])):
                record_bad.append(entity)
        check('triage_engine_observations_match_empty_source_actors', not engine_bad, engine_bad)
        check('triage_record_correspondences_and_unknowns_are_preserved', not record_bad, record_bad)
        check('triage_does_not_certify_summer_identity_or_owner_decisions', not flags_bad, flags_bad)

        claims = object_rows(json_data(raw[DATED + 'claims.json']), 'Dated claims')
        sources = object_rows(json_data(raw[DATED + 'sources.json']), 'Dated sources')
        limits = object_value(json_data(raw[DATED + 'access-limits.json']), 'Source access limits')
        local_sources = {row['source_id']: row for row in sources}
        check('dated_claims_are_five_unique_packet_ids', len(claims) == 5 and {row['claim_id'] for row in claims} == {f'DIR-C{number:02}' for number in range(1, 6)})
        check('dated_sources_are_five_distinct_local_ids', len(local_sources) == len(sources) == 5
              and set(local_sources) == {f'DIR-{number:02}' for number in range(1, 6)}
              and not set(local_sources) & canonical_sources)
        check('dated_claim_csv_json_cells_agree', csv_agrees(claims, csv_data(raw[DATED + 'claims.csv'])))
        join_bad, scope_bad = [], []
        allowed_status = {'supported_source_scope', 'conflicting_chronology', 'primary_narrative_with_perspective_limits'}
        claim_fields = {'claim_id', 'engine_id', 'entity_ids', 'source_ids', 'locator', 'claim',
                        'short_excerpt', 'status', 'interpretation', 'not_established'}
        for claim in claims:
            entities, citations = claim['entity_ids'], claim['source_ids']
            if (claim['engine_id'] not in actors or not isinstance(entities, list) or not entities
                    or len(entities) != len(set(entities)) or not set(entities) <= set(records)
                    or not isinstance(citations, list) or not citations or len(citations) != len(set(citations))
                    or not set(citations) <= set(local_sources)
                    or any(claim['engine_id'] not in records[entity]['editor_integration']['editor_faction_ids'] for entity in entities if entity in records)):
                join_bad.append(claim['claim_id'])
            if (set(claim) != claim_fields or claim.get('status') not in allowed_status
                    or any(not isinstance(claim.get(key), str) or not claim[key].strip()
                           for key in ('locator', 'claim', 'short_excerpt', 'interpretation', 'not_established'))):
                scope_bad.append(claim['claim_id'])
        check('dated_claim_sources_entities_and_engine_correspondences_resolve', not join_bad, join_bad)
        check('dated_claims_retain_field_scope_interpretation_and_limits', not scope_bad, scope_bad)
        check('dated_kyiv_chronology_conflict_remains_explicit', any(row['claim_id'] == 'DIR-C02' and row['status'] == 'conflicting_chronology' for row in claims))
        source_bad = []
        for row in sources:
            if (type(row.get('status')) is not int or row['status'] != 200
                    or not calendar_date(row.get('accessed_on'))
                    or not isinstance(row.get('sha256'), str) or not re.fullmatch(r'[0-9a-f]{64}', row['sha256'])
                    or not https_url(row.get('url')) or not https_url(row.get('final_url'))
                    or any(not isinstance(row.get(key), str) or not row[key].strip() for key in ('title', 'kind', 'scope'))):
                source_bad.append(row.get('source_id'))
        check('dated_source_access_metadata_is_well_formed_not_live_verified', not source_bad, source_bad)
        failed = object_rows(limits['failed_access'], 'Failed access records')
        failed_urls = {row['url'] for row in failed}
        consulted_urls = {row[key] for row in sources for key in ('url', 'final_url')}
        check('failed_sources_are_explicitly_unconsulted', bool(failed)
              and all(row.get('content_consulted') is False and type(row.get('status')) is int
                      and 400 <= row['status'] <= 599 and https_url(row.get('url')) for row in failed)
              and not failed_urls & consulted_urls and calendar_date(limits.get('attempted_on')))
        excluded = object_value(limits['excluded_namesake'], 'Excluded namesake')
        check('excluded_namesake_is_not_a_consulted_source', https_url(excluded.get('url'))
              and excluded['url'] not in consulted_urls and bool(excluded.get('reason')))
        details['counts'] = {'triage_rows': len(evidence), 'triage_actors': len({row['engine_id'] for row in evidence}),
                             'claims': len(claims), 'packet_local_sources': len(sources),
                             'canonical_registry_records': len(master), 'canonical_sources': len(canonical_sources)}
        details['limitations'] = [
            'Receipt hashes prove the compared baseline bytes, not historical truth or fresh HTTP retrieval.',
            'Quoted passages and supplied HTTP body hashes are owner-recorded evidence; no network readback is performed.',
            'Engine-empty actors are not evidence of historical absence. January 1 research status is not the summer editor fixture.',
            'DIR packet sources remain separate from the canonical S-number source catalogue; no master, profile, map, ownership or overlay changes are performed.',
            'Ownership reassignment and external PR/chat activity are source-document claims outside this validator; no routing authority is inferred.',
        ]
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
        check('packet_inputs_are_complete_and_unambiguous', False, type(error).__name__ + ': ' + str(error))
    return finish()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    result = verify(args.root)
    print(json.dumps(result, indent=2))
    raise SystemExit(result['status'] != 'PASS')
