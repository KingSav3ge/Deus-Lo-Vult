"""Verify a supplied, independently pinned Stuttgart cold A/C/A receipt."""

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import struct

CONTRACT = Path(__file__).with_name('CONTRACT.json')
CONTRACT_SHA256 = '60e11b8b542b6fcd1d7d5a89f3053cfb88f7965e6c88173f372865aa3d8b472b'
MAX_JSON_BYTES = 128 * 1024
FORMATS = {'IEEE754_BINARY32_LE': ('<f', 8), 'IEEE754_BINARY64_LE': ('<d', 16)}


class Hold(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def fields(value, names):
    return isinstance(value, dict) and value.keys() == set(names.split())


def is_sha(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def no_duplicates(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), 'DUPLICATE_JSON_KEY')
    return result


def read_document(path, expected_sha):
    require(is_sha(expected_sha), 'EXACT_DOCUMENT_PIN_REQUIRED')
    with Path(path).open('rb') as source:
        raw = source.read(MAX_JSON_BYTES + 1)
    require(len(raw) <= MAX_JSON_BYTES and sha(raw) == expected_sha, 'DOCUMENT_BYTES_MISMATCH')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=no_duplicates)


def float_bits(value, format_name, allow_zero=False):
    fmt, length = FORMATS[format_name]
    require(isinstance(value, str) and len(value) == length and re.fullmatch('[0-9a-f]+', value),
            'MISSING_OR_WRONG_FLOAT_PRECISION')
    number = struct.unpack(fmt, bytes.fromhex(value))[0]
    require(math.isfinite(number) and (allow_zero or number != 0.0), 'ZERO_OR_NONFINITE_HEIGHT')
    return Fraction.from_float(number)


def coordinate(value, grid):
    return isinstance(value, list) and len(value) == 2 and all(
        type(axis) is int and 0 <= axis < limit for axis, limit in zip(value, grid)
    )


def map_points(plan, contract):
    require(fields(plan, 'schema base points') and plan['schema'] == 'dlva-stuttgart-map-sites/1'
            and plan['base'] == contract['base'] and isinstance(plan['points'], list),
            'MAP_CONTROLS_NOT_BOUND_TO_BASE')
    points, coords = {}, set()
    for point in plan['points']:
        require(fields(point, 'id role bottom_xy')
                and isinstance(point['id'], str)
                and re.fullmatch(r'[a-z0-9_-]+', point['id'])
                and point['role'] in ('PROBE', 'FIXED_CONTROL', 'HELD_OUT')
                and coordinate(point['bottom_xy'], contract['grid']), 'INVALID_MAP_SITE')
        xy = tuple(point['bottom_xy'])
        require(point['id'] not in points and xy not in coords, 'DUPLICATE_MAP_SITE')
        coords.add(xy)
        points[point['id']] = point
    probes = [p for p in points.values() if p['role'] == 'PROBE']
    require(len(probes) == 1 and probes[0]['bottom_xy'] == contract['probe_bottom_xy'],
            'STUTTGART_PROBE_MISMATCH')
    require(set(contract['required_negatives']).issubset(p['role'] for p in points.values()),
            'FIXED_AND_HELD_OUT_NEGATIVE_CONTROLS_REQUIRED')
    return points, probes[0]['id']


def receiver(value):
    require(fields(value, 'platform scope vm_sha256 cold_snapshot_sha256 launch_stack_sha256 '
                          'non_hgt_inventory_sha256 containment_receipt_sha256')
            and value['platform'] == 'ISOLATED_WINDOWS_STEAM_VM'
            and value['scope'] == 'OS_ENFORCED_NO_LIVE_ROOTS_OR_CACHE'
            and all(is_sha(value[k]) for k in ('vm_sha256', 'cold_snapshot_sha256', 'launch_stack_sha256',
                                              'non_hgt_inventory_sha256', 'containment_receipt_sha256')),
            'CONTAINED_WINDOWS_STEAM_VM_UNVERIFIED')
    return value


def measurement(value):
    require(fields(value, 'method_sha256 calibration_sha256 mapping_sha256 format units '
                          'repeat_tolerance_f64_le minimum_drop_f64_le')
            and all(is_sha(value[k]) for k in ('method_sha256', 'calibration_sha256', 'mapping_sha256'))
            and isinstance(value['format'], str) and value['format'] in FORMATS
            and isinstance(value['units'], str) and value['units'].strip(),
            'EXACT_BUILD_MEASUREMENT_UNVERIFIED')
    tolerance = float_bits(value['repeat_tolerance_f64_le'], 'IEEE754_BINARY64_LE', allow_zero=True)
    minimum = float_bits(value['minimum_drop_f64_le'], 'IEEE754_BINARY64_LE')
    require(0 <= tolerance < minimum, 'UNRESOLVABLE_CALIBRATED_DELTA')
    return tolerance, minimum


def run_samples(run, phase, contract, context, method, points):
    require(fields(run, 'phase process_sha256 active_vm_sha256 context_sha256 measurement_sha256 engine hgt '
                        'common_map_sha256 cold cache trace_sha256 closed_receipt_sha256 samples')
            and run['phase'] == phase, 'EXPECTED_COLD_A1_C_A2_ORDER')
    require(all(is_sha(run[key]) for key in ('process_sha256', 'active_vm_sha256', 'trace_sha256',
                                            'closed_receipt_sha256')), 'ACTIVE_VM_OR_RUN_EVIDENCE_MISSING')
    require(run['context_sha256'] == canonical_pin(context), 'RUN_CONTEXT_CHANGED')
    require(run['measurement_sha256'] == canonical_pin(method), 'RUN_MEASUREMENT_CHANGED')
    engine = {key: contract['m2ex'][key] for key in ('sha256', 'version')}
    require(run['engine'] == engine, 'ENGINE_IDENTITY_MISMATCH')
    variant = 'C' if phase == 'C' else 'A'
    expected = dict(contract['variants'][variant], path=contract['selected_hgt'])
    require(run['hgt'] == expected and type(run['hgt']['bytes']) is int
            and run['common_map_sha256'] == contract['common_map_sha256'], 'WRONG_EFFECTIVE_HEIGHT_OR_MAP_INPUT')
    require(run['cold'] == {
        'snapshot_sha256': context['cold_snapshot_sha256'],
        'prior_process': 'CLOSED',
        'mod_and_fallback_caches': 'ABSENT_BEFORE_LAUNCH',
        'active_game_vm': 'CAMPAIGN_TERRAIN_MEASURED',
        'trace_scope': 'GUEST_ONLY_RESOLVED_PROVIDERS',
        'writes': 'EXPECTED_GUEST_ONLY',
    }, 'COLD_RUN_OR_ACTIVE_GAME_VM_UNVERIFIED')
    cache = run['cache']
    require(fields(cache, 'status body_sha256 route_receipt_sha256') and is_sha(cache['route_receipt_sha256']),
            'CACHE_ROUTE_AMBIGUOUS')
    require((cache['status'] == 'FRESH_CLOSED_GUEST_CACHE' and is_sha(cache['body_sha256']))
            or (cache['status'] == 'NO_CACHE_USED_OR_EMITTED' and cache['body_sha256'] is None),
            'CACHE_ROUTE_AMBIGUOUS')
    require(isinstance(run['samples'], dict) and run['samples'].keys() == points.keys(),
            'COMPLETE_MAP_SITE_SAMPLES_REQUIRED')
    return {name: float_bits(raw, method['format']) for name, raw in run['samples'].items()}


def canonical_pin(value):
    return sha(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii'))


def verify(contract, plan, map_pin, evidence):
    require(fields(evidence, 'schema contract_sha256 map_sha256 kind receiver measurement runs')
            and evidence['schema'] == 'dlva-stuttgart-aca-receipt/1'
            and evidence['contract_sha256'] == CONTRACT_SHA256
            and is_sha(map_pin) and evidence['map_sha256'] == map_pin, 'RECEIPT_INPUT_BINDING_MISMATCH')
    require(evidence['kind'] in ('SYNTHETIC', 'INDEPENDENT_NATIVE_CAPTURE'), 'UNRECOGNIZED_CAPTURE_KIND')
    points, probe = map_points(plan, contract)
    context = receiver(evidence['receiver'])
    method = evidence['measurement']
    tolerance, minimum = measurement(method)
    runs = evidence['runs']
    require(isinstance(runs, list) and len(runs) == len(contract['phases']), 'EXPECTED_COLD_A1_C_A2_ORDER')
    first, changed, last = [
        run_samples(run, phase, contract, context, method, points)
        for run, phase in zip(runs, contract['phases'])
    ]
    for key in ('process_sha256', 'active_vm_sha256', 'trace_sha256',
                'closed_receipt_sha256'):
        require(len({run[key] for run in runs}) == 3, 'RUN_CAPTURE_REUSED')
    require(len({run['cache']['route_receipt_sha256'] for run in runs}) == 3,
            'CACHE_ROUTE_RECEIPT_REUSED')
    for site in points:
        require(abs(first[site] - last[site]) <= tolerance, 'A_RESTORATION_NOT_OBSERVED')
        if site != probe:
            require(all(abs(a[site] - changed[site]) <= tolerance for a in (first, last)),
                    'NEGATIVE_CONTROL_CHANGED')
    require(all(a[probe] - changed[probe] >= minimum for a in (first, last)),
            'STUTTGART_DROP_NOT_OBSERVED')
    synthetic = evidence['kind'] == 'SYNTHETIC'
    return {
        'status': 'SYNTHETIC_PATTERN_MATCH' if synthetic else 'SUPPLIED_RECEIPT_MATCHES_ONE_TILE',
        'native': 'NOT_RUN' if synthetic else 'INDEPENDENT_CAPTURE_METADATA_ONLY',
        'execution_authorized': False,
        'scope': 'ONE_TILE_HEIGHT_OBSERVATION_ONLY',
        'negative_control_sites': len(points) - 1,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--map-sites')
    parser.add_argument('--map-sha256')
    parser.add_argument('--capture')
    parser.add_argument('--capture-sha256')
    args = parser.parse_args(argv)
    try:
        contract = read_document(CONTRACT, CONTRACT_SHA256)
        require(args.map_sites and args.map_sha256, 'PINNED_MAP_CONTROLS_NOT_RECEIVED')
        require(args.capture and args.capture_sha256, 'PINNED_NATIVE_RECEIPT_NOT_RECEIVED')
        plan = read_document(args.map_sites, args.map_sha256)
        evidence = read_document(args.capture, args.capture_sha256)
        result = verify(contract, plan, args.map_sha256, evidence)
    except Hold as exc:
        result = {'status': 'HOLD', 'native': 'NOT_RUN', 'execution_authorized': False, 'reason': str(exc)}
    except (OSError, ValueError, RecursionError) as exc:
        result = {'status': 'HOLD', 'native': 'NOT_RUN', 'execution_authorized': False,
                  'reason': type(exc).__name__}
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'SUPPLIED_RECEIPT_MATCHES_ONE_TILE' else 2


if __name__ == '__main__':
    raise SystemExit(main())
