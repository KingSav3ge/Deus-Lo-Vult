"""Reconstruct the exact b3 region source before replaying historical proofs.

This narrow profile permits region-color/area changes only. It checks declared
native identities; the enclosing source verifier still hashes all native files.
Rollback consistency does not certify geography, owner approval or engine use.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
BASELINE_COMMIT = 'b3b84e4b88bbbea56fdfe12614a154b691132b3d'
FOLDER = 'validation/region-map-amendment-b3'
RECEIPT = FOLDER + '/changes.json'
REGIONS = 'world/maps/base/map_regions.tga'
CROSSWALK = 'CURRENT-REGION-CROSSWALK.json'
BASELINE_RECORDS = {
    'CURRENT-BUILD.json': {'bytes': 74253, 'sha256':
        'b8875279a25830ad074cbc473159124587c6ab9b59ed28f388520e3b784bba4c'},
    CROSSWALK: {'bytes': 921975, 'sha256':
        '45edac643488fe285635e8daad9bc2ff973ec703118eb74412883d9d5c8813fe'},
}
AREA_TOKEN = re.compile(rb'"candidate_tiles"\s*:\s*(\d+)')
RESERVED_RGB = {(0, 0, 0), (255, 255, 255), (41, 140, 233)}


def require(value, message):
    if not value:
        raise ValueError(message)


def fingerprint(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    def constant(value):
        raise ValueError('Nonfinite JSON value: ' + value)
    def number(value):
        result = float(value)
        require(math.isfinite(result), 'Nonfinite JSON number')
        return result
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant, parse_float=number)


def record(value):
    require(type(value) is dict and set(value) == {'bytes', 'sha256'}
            and type(value['bytes']) is int and value['bytes'] >= 0
            and type(value['sha256']) is str
            and re.fullmatch('[0-9a-f]{64}', value['sha256']), 'Invalid file identity')
    return value


def read_file(root, name):
    path = root
    for part in Path(name).parts:
        path /= part
        require(not path.is_symlink(), 'Symlink in amendment input: ' + name)
    raw = path.read_bytes()
    require(not raw.startswith(b'version https://git-lfs.github.com/spec/v1'),
            'Unhydrated amendment input: ' + name)
    return raw


def rgb(value):
    require(type(value) is list and len(value) == 3
            and all(type(n) is int and 0 <= n <= 255 for n in value), 'Invalid RGB')
    return tuple(value)


def rollback_regions(raw, pixels, baseline_rows, width, height):
    """Restore sparse RGB edits in raw bottom-up 24-bit TGA bytes, not a re-encode."""
    header = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0,
                         width, height, 24, 0)
    require(len(raw) == 18 + 3 * width * height + 26 and raw[:18] == header,
            'Region TGA header or length differs')
    require(type(pixels) is list and 0 < len(pixels) <= width * height,
            'Missing or invalid pixel inventory')
    palette = {rgb(row['rgb']) for row in baseline_rows}
    require(len(palette) == len(baseline_rows), 'Duplicate baseline palette')
    restored, seen, areas = bytearray(raw), set(), Counter()
    for row in pixels:
        require(type(row) is dict and set(row) ==
                {'image_xy', 'game_xy', 'before_RGB', 'after_RGB'}, 'Invalid pixel row')
        point = row['image_xy']
        require(type(point) is list and len(point) == 2
                and all(type(n) is int for n in point), 'Invalid pixel coordinates')
        x, y = point
        game = row['game_xy']
        require(type(game) is list and len(game) == 2
                and all(type(n) is int for n in game) and game == [x, height - 1 - y],
                'Image/game coordinates disagree')
        require(0 <= x < width and 0 <= y < height and (x, y) not in seen,
                'Duplicate or out-of-bounds pixel')
        seen.add((x, y))
        before, after = rgb(row['before_RGB']), rgb(row['after_RGB'])
        require(before != after and before in palette and after in palette
                and before not in RESERVED_RGB and after not in RESERVED_RGB,
                'Unregistered, reserved or unchanged region color')
        offset = 18 + 3 * ((height - 1 - y) * width + x)
        require(raw[offset:offset + 3] == bytes(after[::-1]), 'Pixel after-value differs')
        restored[offset:offset + 3] = bytes(before[::-1])
        areas[before] -= 1
        areas[after] += 1
    return bytes(restored), areas


def rollback_crosswalk(raw, before_raw, area_delta, declared_changes):
    """Accept only complete carrier-inclusive area updates, preserving other bytes."""
    before, current = strict_json(before_raw), strict_json(raw)
    require(type(before) is list and type(current) is list and len(current) == len(before),
            'Crosswalk row inventory differs')
    indices, names, expected_changes = set(), set(), []
    for old, new in zip(before, current):
        require(type(old) is dict and type(new) is dict and set(new) == set(old),
                'Crosswalk row shape differs')
        require(type(old['index']) is int and old['index'] > 0
                and old['index'] not in indices and old['region'] not in names,
                'Duplicate baseline region identity')
        indices.add(old['index']); names.add(old['region'])
        require(all(new[key] == value for key, value in old.items()
                    if key != 'candidate_tiles'), 'Unrelated crosswalk field changed')
        old_area, new_area = old['candidate_tiles'], new['candidate_tiles']
        require(type(old_area) is int and old_area >= 0
                and type(new_area) is int and new_area >= 0
                and new_area == old_area + area_delta[rgb(old['rgb'])],
                'Crosswalk area differs from exact pixel delta')
        if new_area != old_area:
            expected_changes.append({'index': old['index'], 'region': old['region'],
                                     'before_tiles': old_area, 'after_tiles': new_area})
    # Exact types matter: Python equality alone would accept True as integer1.
    require(type(declared_changes) is list, 'Invalid crosswalk change inventory')
    for row in declared_changes:
        require(type(row) is dict and set(row) ==
                {'index', 'region', 'before_tiles', 'after_tiles'}
                and all(type(row[k]) is int for k in ('index', 'before_tiles', 'after_tiles'))
                and type(row['region']) is str, 'Invalid crosswalk change row')
    require(declared_changes == expected_changes, 'Crosswalk change inventory incomplete')
    old_tokens, new_tokens = list(AREA_TOKEN.finditer(before_raw)), list(AREA_TOKEN.finditer(raw))
    require(len(old_tokens) == len(new_tokens) == len(before), 'Crosswalk area token count differs')
    restored = bytearray(raw)
    for i in range(len(before) - 1, -1, -1):
        old_token, new_token = old_tokens[i], new_tokens[i]
        require(int(old_token[1]) == before[i]['candidate_tiles']
                and int(new_token[1]) == current[i]['candidate_tiles'], 'Crosswalk area token differs')
        restored[new_token.start(1):new_token.end(1)] = old_token[1]
    require(bytes(restored) == before_raw, 'Crosswalk changed outside area tokens')
    return bytes(restored)


@dataclass(frozen=True)
class Predecessor:
    build: dict
    regions: bytes
    crosswalk: bytes
    report: dict


def reconstruct(root=ROOT):
    """Return a b3 view only after validating the selected current amendment."""
    root = Path(root)
    current = strict_json(read_file(root, 'CURRENT-BUILD.json'))
    require(type(current) is dict, 'Current build must be a JSON object')
    require(current.get('region_map_amendment') == RECEIPT,
            'The b3 region amendment profile is not selected')
    snapshots = {}
    for name, expected in BASELINE_RECORDS.items():
        raw = read_file(root, FOLDER + '/baseline/' + name)
        require(fingerprint(raw) == expected, 'Frozen b3 snapshot differs: ' + name)
        snapshots[name] = raw
    baseline = strict_json(snapshots['CURRENT-BUILD.json'])
    before_rows = strict_json(snapshots[CROSSWALK])
    receipt = strict_json(read_file(root, RECEIPT))
    require(type(receipt) is dict and set(receipt) ==
            {'schema', 'baseline_commit', 'owner_commit', 'region_map', 'crosswalk', 'pixels'}
            and receipt['schema'] == 'dlva-b3-region-map-amendment/1'
            and receipt['baseline_commit'] == BASELINE_COMMIT, 'Wrong amendment schema or baseline')
    require(type(receipt['owner_commit']) is str
            and re.fullmatch('[0-9a-f]{40}', receipt['owner_commit'])
            and receipt['owner_commit'] != BASELINE_COMMIT
            and current.get('region_map_amendment_owner_commit') == receipt['owner_commit'],
            'Owner delivery identity differs')
    require(current.get('native_data_changed_from_previous_edition') is True
            and json.dumps(current['frame'], sort_keys=True) == json.dumps(baseline['frame'], sort_keys=True)
            and json.dumps(current['counts'], sort_keys=True) == json.dumps(baseline['counts'], sort_keys=True),
            'Unrecognized frame/count/native-change declaration')
    before_native, native = baseline['native_data'], current['native_data']
    require(type(native) is dict, 'Invalid native manifest')
    for item in native.values():
        record(item)
    require(type(native) is dict and set(native) == set(before_native) and len(native) == 391
            and {n for n in native if native[n] != before_native[n]} == {REGIONS},
            'Undeclared native manifest change')
    require(type(receipt['region_map']) is dict and set(receipt['region_map']) == {'before', 'after'},
            'Invalid region identity declaration')
    require(record(receipt['region_map']['before']) == before_native[REGIONS]
            and record(receipt['region_map']['after']) == native[REGIONS], 'Region manifest differs')
    regions = read_file(root, 'data/' + REGIONS)
    require(fingerprint(regions) == native[REGIONS], 'Current region bytes differ')
    restored, area_delta = rollback_regions(regions, receipt['pixels'], before_rows,
                                            current['frame']['width'], current['frame']['height'])
    require(fingerprint(restored) == before_native[REGIONS], 'Pixel delta does not reconstruct b3')
    cw = receipt['crosswalk']
    require(type(cw) is dict and set(cw) == {'before', 'after', 'area_changes'},
            'Invalid crosswalk declaration')
    current_cw = read_file(root, CROSSWALK)
    require(record(cw['before']) == BASELINE_RECORDS[CROSSWALK]
            and record(cw['after']) == fingerprint(current_cw), 'Crosswalk identity differs')
    restored_cw = rollback_crosswalk(current_cw, snapshots[CROSSWALK], area_delta, cw['area_changes'])
    report = {'status': 'PASS_EXACT_B3_REGION_ROLLBACK', 'baseline_commit': BASELINE_COMMIT,
              'owner_commit': receipt['owner_commit'], 'changed_pixels': len(receipt['pixels']),
              'changed_area_rows': len(cw['area_changes']), 'native_manifest_rows': 391,
              'other_declared_native_records_unchanged': True,
              'actual_all_native_hashes_checked_here': False,
              'geographic_or_editor_native_runtime_qualification': False}
    return Predecessor(baseline, restored, restored_cw, report)


def predecessor_native_manifest(root, native):
    """No amendment means no normalization; old gates will reject new geometry."""
    build = strict_json(read_file(Path(root), 'CURRENT-BUILD.json'))
    require(type(build) is dict, 'Current build must be a JSON object')
    if not build.get('region_map_amendment'):
        return native
    proof = reconstruct(root)
    require(native == build['native_data'], 'Caller native manifest differs')
    return dict(proof.build['native_data'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        result = reconstruct(args.root.resolve()).report
    except (OSError, ValueError, KeyError, TypeError, struct.error) as exc:
        result = {'status': 'FAIL', 'error': str(exc)}
    print(json.dumps(result, indent=2))
    raise SystemExit(not result['status'].startswith('PASS'))
