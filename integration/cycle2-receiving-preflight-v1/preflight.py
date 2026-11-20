"""Compare pinned receiving evidence; all outputs are read-only dispositions."""
import argparse
import hashlib
import json
from pathlib import Path
import re

SCHEMA = 'dlva-receiving-preflight/1'
REPOSITORY = 'KingSav3ge/Deus-Lo-Vult'
DESTINATIONS = ('github', 'cloud_authoring', 'msi_authoring')
NATIVE_PROOFS = ('method', 'protection', 'capacity', 'release')
MAX_JSON_BYTES = 16 * 1024 * 1024
HELD_FILENAMES = {'map_heights.tga', 'map_regions.tga', 'descr_regions.txt', 'descr_strat.txt'}
DOS_DEVICE = re.compile(r'(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)', re.I)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def fields(value, names, label):
    need(type(value) is dict and set(value) == set(names.split()), f'Unexpected {label} fields')
    return value


def hex_pin(value, size=64):
    return type(value) is str and re.fullmatch(f'[0-9a-f]{{{size}}}', value) is not None


def nonnegative(value):
    return type(value) is int and value >= 0


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inventory_binding(rows):
    raw = json.dumps(rows, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    return {'files': len(rows), 'bytes': sum(row['bytes'] for row in rows.values()),
            'binding_sha256': sha(raw)}


def file_pin(row):
    fields(row, 'bytes sha256', 'file pin')
    need(nonnegative(row['bytes']) and hex_pin(row['sha256']), 'Malformed file pin')


def path_set(rows):
    need(type(rows) is dict, 'Expected file map')
    folded = set()
    for name in rows:
        need(type(name) is str and not re.search(r'[\\:*?"<>|\x00-\x1f]', name), 'Unsafe path')
        parts = name.split('/')
        need(all(part and part not in ('.', '..') and not part.endswith((' ', '.'))
                 and not DOS_DEVICE.match(part) for part in parts), 'Unsafe path component')
        key = name.casefold()
        need(key not in folded, 'Case-colliding paths')
        folded.add(key)
    for key in folded:
        for index, char in enumerate(key):
            if char == '/':
                need(key[:index] not in folded, 'File/directory path collision')


def file_map(rows):
    path_set(rows)
    for row in rows.values():
        file_pin(row)
    return rows


def binding_pin(value):
    fields(value, 'files bytes binding_sha256', 'inventory binding')
    need(nonnegative(value['files']) and value['files'] > 0 and nonnegative(value['bytes'])
         and hex_pin(value['binding_sha256']), 'Malformed inventory binding')


def git_tuple(value):
    fields(value, 'commit tree', 'Git identity')
    need(all(hex_pin(value[key], 40) for key in value), 'Malformed Git identity')


def source_tuple(value):
    fields(value, 'commit tree inputs manifest_sha256 native_files provider_routes provider_sha256',
           'authoring identity')
    git_tuple({key: value[key] for key in ('commit', 'tree')})
    binding_pin(value['inputs'])
    need(all(nonnegative(value[key]) for key in ('native_files', 'provider_routes'))
         and all(hex_pin(value[key]) for key in ('manifest_sha256', 'provider_sha256')),
         'Malformed source pins')


def safe_delta(name):
    untrusted = name.casefold().split('/')
    return (untrusted[0] == 'data' and len(untrusted) > 1
            and not {'saves', 'save', 'cache', 'preferences'}.intersection(untrusted)
            and untrusted[-1] not in HELD_FILENAMES
            and not untrusted[-1].endswith(('.rwm', '.sav', '.exe', '.dll', '.cfg', '.ini')))


def check_plan(plan):
    fields(plan, 'schema operation_id source runtime', 'plan')
    need(plan['schema'] == SCHEMA and hex_pin(plan['operation_id']), 'Wrong schema or operation')
    source = fields(plan['source'], 'repository ref base candidate', 'source plan')
    need(source['repository'] == REPOSITORY and type(source['ref']) is str
         and re.fullmatch(r'refs/heads/codex/[a-z0-9][a-z0-9-]*', source['ref']) is not None,
         'Unexpected repository or private iteration ref')
    source_tuple(source['base'])
    source_tuple(source['candidate'])
    need(source['base']['commit'] != source['candidate']['commit'], 'Candidate must be distinct')
    runtime = fields(plan['runtime'], 'receiver_binding before after changes', 'runtime plan')
    need(hex_pin(runtime['receiver_binding']), 'Missing exact receiver binding')
    binding_pin(runtime['before'])
    binding_pin(runtime['after'])
    path_set(runtime['changes'])
    for name, pair in runtime['changes'].items():
        need(safe_delta(name), 'Protected or held runtime path: ' + name)
        fields(pair, 'before after', 'target')
        file_pin(pair['before'])
        file_pin(pair['after'])
        need(pair['before'] != pair['after'], 'Redundant runtime target')
    need(runtime['before']['files'] == runtime['after']['files'], 'Runtime membership changed')
    expected_size = runtime['before']['bytes'] + sum(
        pair['after']['bytes'] - pair['before']['bytes'] for pair in runtime['changes'].values())
    need(expected_size == runtime['after']['bytes'], 'Runtime byte count does not match changes')
    need(bool(runtime['changes']) == (runtime['before'] != runtime['after']),
         'Runtime changes and inventory bindings disagree')
    return source, runtime


def readback_sources(source, observations):
    fields(observations, 'github cloud_authoring msi_authoring', 'source destinations')
    candidates = {}
    for name in DESTINATIONS:
        row = observations[name]
        if row is None:
            candidates[name] = 'MISSING'
            continue
        if name == 'github':
            fields(row, 'repository ref visibility identity', 'GitHub observation')
            git_tuple(row['identity'])
            expected = {key: source['candidate'][key] for key in ('commit', 'tree')}
            destination_ok = (row['repository'] == source['repository']
                              and row['ref'] == source['ref'] and row['visibility'] == 'private')
            exact = destination_ok and row['identity'] == expected
            at_base = destination_ok and all(row['identity'][key] == source['base'][key]
                                             for key in ('commit', 'tree'))
        else:
            fields(row, 'clean identity', 'authoring observation')
            source_tuple(row['identity'])
            exact = row['clean'] is True and row['identity'] == source['candidate']
            at_base = row['clean'] is True and row['identity'] == source['base']
        candidates[name] = 'MATCH' if exact else 'AT_BASE' if at_base else 'MISMATCH'
    return candidates


def source_gate(gate, source):
    if gate is None:
        return False
    fields(gate, 'identity result receipt_sha256', 'independent source gate')
    git_tuple(gate['identity'])
    return (gate['result'] == 'PASS' and hex_pin(gate['receipt_sha256'])
            and all(gate['identity'][key] == source['candidate'][key] for key in gate['identity']))


def prove_maps(runtime, actual):
    """Reconstruct both complete inventory pins even for mixed exact rows."""
    changes = runtime['changes']
    seen = {}
    for name, pair in changes.items():
        seen[name] = next((side for side in ('before', 'after') if actual.get(name) == pair[side]),
                          'drift')
    if 'drift' in seen.values():
        return 'DRIFT', seen
    if changes:
        for side in ('before', 'after'):
            projected = actual | {name: pair[side] for name, pair in changes.items()}
            if inventory_binding(projected) != runtime[side]:
                return 'DRIFT', seen
    elif inventory_binding(actual) != runtime['before']:
        return 'DRIFT', seen
    states = set(seen.values())
    state = 'MIXED' if len(states) == 2 else 'EXACT_' + next(iter(states), 'retained').upper()
    return state, seen


def classify_runtime(runtime, evidence, operation, direction, source_ready):
    if evidence is None:
        return 'HOLD_NO_RUNTIME_READBACK', {}
    fields(evidence, 'operation_id receiver_binding inventory staged backup proofs', 'runtime evidence')
    if (evidence['receiver_binding'] != runtime['receiver_binding']
            or evidence['operation_id'] != operation):
        return 'HOLD_WRONG_RECEIVER_OR_OPERATION', {}
    state, rows = prove_maps(runtime, file_map(evidence['inventory']))
    if state in ('DRIFT', 'MIXED'):
        return 'STOP_' + state, rows
    if not runtime['changes']:
        status = 'RETAIN_VERIFIED_PLAYABLE_BYTES' if source_ready else 'HOLD_SOURCE_PARITY_PENDING'
        return status, rows
    start, end = ('before', 'after') if direction == 'forward' else ('after', 'before')
    if state == 'EXACT_' + end.upper():
        return 'AT_DESTINATION_READBACK_ONLY', rows
    if not source_ready:
        return 'HOLD_SOURCE_PARITY_PENDING', rows
    for key, side in (('staged', end), ('backup', start)):
        expected = {name: pair[side] for name, pair in runtime['changes'].items()}
        if evidence[key] is None or file_map(evidence[key]) != expected:
            return 'HOLD_' + key.upper() + '_PINS', rows
    proofs = evidence['proofs']
    if proofs is None:
        return 'HOLD_OPERATOR_PROOFS', rows
    fields(proofs, ' '.join(NATIVE_PROOFS), 'operator proofs')
    if not all(hex_pin(proofs[name]) for name in NATIVE_PROOFS):
        return 'HOLD_OPERATOR_PROOFS', rows
    return 'EXACT_DELTA_READY_FOR_OPERATOR_REVIEW', rows


def assess(plan, observed, direction):
    need(direction in ('forward', 'rollback'), 'Explicit forward or rollback required')
    source, runtime = check_plan(plan)
    fields(observed, 'schema operation_id direction source source_gate runtime', 'observations')
    need(observed['schema'] == SCHEMA and observed['operation_id'] == plan['operation_id']
         and observed['direction'] == direction, 'Observations belong to another operation or direction')
    destinations = readback_sources(source, observed['source'])
    independent = source_gate(observed['source_gate'], source)
    source_ready = independent and all(value == 'MATCH' for value in destinations.values())
    runtime_result, rows = classify_runtime(
        runtime, observed['runtime'], plan['operation_id'], direction, source_ready)
    return {'schema': SCHEMA, 'direction': direction, 'operation_id': plan['operation_id'],
            'source_destinations': destinations, 'independent_source_gate': independent,
            'source_parity': source_ready, 'runtime_result': runtime_result,
            'runtime_target_states': rows, 'execution_authorized': False,
            'native_stages': 'NOT_RUN_BY_PREFLIGHT'}


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def pinned_json(path, expected):
    need(hex_pin(expected), 'External SHA-256 pin required')
    with path.open('rb') as stream:
        raw = stream.read(MAX_JSON_BYTES + 1)
    need(len(raw) <= MAX_JSON_BYTES and sha(raw) == expected, 'Pinned JSON differs or exceeds size limit')
    return json.loads(raw, object_pairs_hook=unique_pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('plan', 'observations'):
        parser.add_argument('--' + name, type=Path, required=True)
        parser.add_argument('--' + name + '-sha256', required=True)
    parser.add_argument('--direction', choices=('forward', 'rollback'), required=True)
    args = parser.parse_args()
    try:
        result = assess(pinned_json(args.plan, args.plan_sha256),
                        pinned_json(args.observations, args.observations_sha256), args.direction)
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        print(json.dumps({'status': 'REFUSED', 'reason': str(error), 'execution_authorized': False}))
        return 2
    print(json.dumps(result, sort_keys=True))
    held = result['runtime_result'].startswith(('HOLD_', 'STOP_'))
    return 0 if result['source_parity'] and not held else 2


if __name__ == '__main__':
    raise SystemExit(main())
