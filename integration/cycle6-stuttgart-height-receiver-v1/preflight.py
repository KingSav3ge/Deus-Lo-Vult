"""Read pinned Stuttgart receiver metadata and emit an advisory verdict."""

import argparse
import hashlib
import json
from pathlib import Path
import re

MANIFEST = Path(__file__).with_name('MANIFEST.json')
MANIFEST_SHA256 = 'a38fe175febd67c79bc118f66868721cd491be94dc1b8edcca77322227740dc7'
MAX_JSON_BYTES = 65536
MEASUREMENT_KINDS = {'ENGINE_TERRAIN_QUERY', 'FRESH_COMPILED_GEOMETRY'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def tag_document(doc):
    return digest(json.dumps(doc, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii'))


def is_digest(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def fields(value, names):
    return isinstance(value, dict) and value.keys() == set(names.split())


def unique_object(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError('DUPLICATE_KEY')
    return values


def read_document(path, pin):
    if not is_digest(pin):
        raise ValueError('MISSING_OR_INVALID_DOCUMENT_SHA256')
    with Path(path).open('rb') as stream:
        raw = stream.read(MAX_JSON_BYTES + 1)
    if len(raw) > MAX_JSON_BYTES or digest(raw) != pin:
        raise ValueError('DOCUMENT_BYTES_MISMATCH')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object)


def receiver_matches(value, manifest):
    if not fields(value, 'binding_sha256 enforcement containment_receipt_sha256 launch_stack_receipt_sha256 a_inventory'):
        return False
    inventory = value['a_inventory']
    return (
        value['enforcement'] == 'OS_ENFORCED_TEST_ONLY'
        and all(is_digest(value[k]) for k in ('binding_sha256', 'containment_receipt_sha256',
                                             'launch_stack_receipt_sha256'))
        and fields(inventory, 'receipt_sha256 files bytes without_hgt_sha256')
        and is_digest(inventory['receipt_sha256']) and is_digest(inventory['without_hgt_sha256'])
        and type(inventory['files']) is int and inventory['files'] == manifest['a_footprint']['reported_files']
        and type(inventory['bytes']) is int and inventory['bytes'] > manifest['variants']['A']['bytes']
    )


def measurement_matches(value, receiver, manifest):
    return (
        fields(value, 'method qualification_receipt_sha256 receiver_sha256 bottom_xy coverage resolution')
        and isinstance(value['method'], str) and value['method'] in MEASUREMENT_KINDS
        and is_digest(value['qualification_receipt_sha256'])
        and value['receiver_sha256'] == receiver['binding_sha256']
        and value['bottom_xy'] == manifest['stuttgart']['bottom_xy']
        and all(type(axis) is int for axis in value['bottom_xy'])
        and value['coverage'] == 'CENTRE_AND_EIGHT_NEIGHBORS'
        and value['resolution'] == 'RESOLVES_EXPECTED_STUTTGART_DELTA'
    )


def input_matches(value, receiver, manifest, variant):
    if not fields(value, 'receipt_sha256 receiver_sha256 hgt common_map_sha256 without_hgt_sha256 cold'):
        return False
    hgt = value['hgt']
    expected = manifest['variants'][variant]
    return (
        fields(hgt, 'path bytes sha256 word_le_hex')
        and hgt['path'] == manifest['selected_hgt']
        and type(hgt['bytes']) is int
        and all(hgt[key] == expected[key] for key in expected)
        and is_digest(value['receipt_sha256'])
        and value['receiver_sha256'] == receiver['binding_sha256']
        and value['common_map_sha256'] == manifest['common_map_sha256']
        and value['without_hgt_sha256'] == receiver['a_inventory']['without_hgt_sha256']
        and value['cold'] == {
            'prior_game_process': 'CLOSED',
            'effective_mod_and_base_cache': 'ABSENT',
            'inherited_saves': 'ABSENT',
        }
    )


def control_matches(value, receiver, method, manifest):
    return (
        fields(value, 'receipt_sha256 disposition receiver_sha256 measurement_sha256 a_hgt_sha256')
        and is_digest(value['receipt_sha256'])
        and value['disposition'] == 'INDEPENDENTLY_ACCEPTED_CLOSED_A_CONTROL'
        and value['receiver_sha256'] == receiver['binding_sha256']
        and value['measurement_sha256'] == tag_document(method)
        and value['a_hgt_sha256'] == manifest['variants']['A']['sha256']
    )


def evaluate(variant, evidence, manifest):
    notes = []
    result = {
        'status': 'HOLD',
        'variant': variant,
        'manifest_sha256': MANIFEST_SHA256,
        'source': manifest['source'],
        'expected_hgt': manifest['variants'][variant],
        'execution_authorized': False,
        'native': 'NOT_RUN',
        'reasons': notes,
    }
    if evidence is None:
        evidence = dict(schema='dlva-stuttgart-receiver-evidence/1', manifest_sha256=MANIFEST_SHA256,
                        variant=variant, receiver=None, measurement=None, input=None, a_control=None)
    if (not fields(evidence, 'schema manifest_sha256 variant receiver measurement input a_control')
            or evidence['schema'] != 'dlva-stuttgart-receiver-evidence/1'
            or evidence['manifest_sha256'] != MANIFEST_SHA256 or evidence['variant'] != variant):
        notes.append('EVIDENCE_BINDING_MISMATCH')
        return result

    receiver, method, observed, control = (evidence[k] for k in ('receiver', 'measurement', 'input', 'a_control'))
    receiver_ok = receiver_matches(receiver, manifest)
    method_ok = receiver_ok and measurement_matches(method, receiver, manifest)
    if not receiver_ok:
        notes.append('CONTAINED_RECEIVER_UNVERIFIED')
    if not method_ok:
        notes.append('ENGINE_OBSERVABLE_MEASUREMENT_UNVERIFIED')
    if not receiver_ok or not input_matches(observed, receiver, manifest, variant):
        notes.append('COLD_INPUT_READBACK_UNVERIFIED')
    if variant != 'A' and (not method_ok or not control_matches(control, receiver, method, manifest)):
        notes.append('COLD_A_CONTROL_UNVERIFIED')
    if variant == 'R':
        notes.append('WHOLE_R_REQUIRES_SEPARATE_MAP_WIDE_REVIEW')
    if not notes:
        result['status'] = 'METADATA_MATCHES_FOR_OPERATOR_REVIEW'
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', choices=('A', 'R', 'C'), required=True)
    parser.add_argument('--evidence')
    parser.add_argument('--evidence-sha256')
    args = parser.parse_args(argv)
    try:
        manifest = read_document(MANIFEST, MANIFEST_SHA256)
        if bool(args.evidence) != bool(args.evidence_sha256):
            raise ValueError('EVIDENCE_AND_EXPECTED_SHA256_REQUIRED_TOGETHER')
        evidence = read_document(args.evidence, args.evidence_sha256) if args.evidence else None
        result = evaluate(args.variant, evidence, manifest)
    except (OSError, ValueError, RecursionError) as error:
        reason = str(error) if type(error) is ValueError else type(error).__name__
        result = {'status': 'HOLD', 'variant': args.variant, 'execution_authorized': False,
                  'native': 'NOT_RUN', 'reasons': [reason]}
    print(json.dumps(result, sort_keys=True))
    return 2 if result['status'] == 'HOLD' else 0


if __name__ == '__main__':
    raise SystemExit(main())
