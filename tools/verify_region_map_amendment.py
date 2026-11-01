"""Reconstruct the exact b3 region source before replaying historical proofs.

This profile permits region colors/areas, one answered provisional port binding
and an optional six-cell black/blue route amendment. It checks declared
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
FEATURES = 'world/maps/base/map_features.tga'
CROSSWALK = 'CURRENT-REGION-CROSSWALK.json'
REGION_CONTRACT = 'REGION-COUNT-CONTRACT.json'
BASELINE_REGION_CONTRACT = {'bytes': 558538, 'sha256':
    '24acd8586dc8416c71d8e182e64f1eda7213771a2a6009a1b3efd075cd533443'}
PROVISIONAL_TIOS_ASSOCIATION = {
    'from_index': 347, 'from_region': 'Eregli_Province',
    'to_index': 822, 'to_region': 'Tios_Province',
    'image_xy': [3417, 790], 'game_xy': [3417, 1249],
    'user_message': '01a19728-afed-76c7-b38c-10a3e7dc5d6a',
}
BASELINE_RECORDS = {
    'CURRENT-BUILD.json': {'bytes': 74253, 'sha256':
        'b8875279a25830ad074cbc473159124587c6ab9b59ed28f388520e3b784bba4c'},
    CROSSWALK: {'bytes': 921975, 'sha256':
        '45edac643488fe285635e8daad9bc2ff973ec703118eb74412883d9d5c8813fe'},
}
AREA_TOKEN = re.compile(rb'"candidate_tiles"\s*:\s*(\d+)')
PORT_TOKEN = re.compile(rb'"ports_game_xy"\s*:\s*(\[\s*(?:\[\s*\d+\s*,\s*\d+\s*\]\s*,?\s*)*\])')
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


def port_association_rows(associations, before_rows):
    """Only the already answered Tios fixture choice is admitted by this profile."""
    require(json.dumps(associations, sort_keys=True) ==
            json.dumps([PROVISIONAL_TIOS_ASSOCIATION], sort_keys=True),
            'Unrecognized provisional port association')
    item = associations[0]
    by_index = {row['index']: row for row in before_rows}
    source, target = by_index[item['from_index']], by_index[item['to_index']]
    require(source['region'] == item['from_region'] and target['region'] == item['to_region']
            and source['ports_game_xy'] == [item['game_xy']] and target['ports_game_xy'] == []
            and source['owner'] == target['owner'], 'Port association baseline differs')
    return source, target


def rollback_crosswalk(raw, before_raw, area_delta, declared_changes, associations=None):
    """Restore complete areas and the one approved port-list transfer byte-exactly."""
    before, current = strict_json(before_raw), strict_json(raw)
    require(type(before) is list and type(current) is list and len(current) == len(before),
            'Crosswalk row inventory differs')
    port_rows = {}
    delta = Counter(area_delta)
    if associations is not None:
        source, target = port_association_rows(associations, before)
        port_rows = {source['index']: [], target['index']: [associations[0]['game_xy']]}
        delta[rgb(source['rgb'])] -= 1
        delta[rgb(target['rgb'])] += 1
    indices, names, expected_changes = set(), set(), []
    for old, new in zip(before, current):
        require(type(old) is dict and type(new) is dict and set(new) == set(old),
                'Crosswalk row shape differs')
        require(type(old['index']) is int and old['index'] > 0
                and old['index'] not in indices and old['region'] not in names,
                'Duplicate baseline region identity')
        indices.add(old['index']); names.add(old['region'])
        require(all(new[key] == value for key, value in old.items()
                    if key != 'candidate_tiles' and not (
                        key == 'ports_game_xy' and old['index'] in port_rows)),
                'Unrelated crosswalk field changed')
        if old['index'] in port_rows:
            require(json.dumps(new['ports_game_xy']) == json.dumps(port_rows[old['index']]),
                    'Provisional port list differs')
        old_area, new_area = old['candidate_tiles'], new['candidate_tiles']
        require(type(old_area) is int and old_area >= 0
                and type(new_area) is int and new_area >= 0
                and new_area == old_area + delta[rgb(old['rgb'])],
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
    replacements = []
    for i in range(len(before) - 1, -1, -1):
        old_token, new_token = old_tokens[i], new_tokens[i]
        require(int(old_token[1]) == before[i]['candidate_tiles']
                and int(new_token[1]) == current[i]['candidate_tiles'], 'Crosswalk area token differs')
        replacements.append((new_token.start(1), new_token.end(1), old_token[1]))
    if port_rows:
        old_ports, new_ports = list(PORT_TOKEN.finditer(before_raw)), list(PORT_TOKEN.finditer(raw))
        require(len(old_ports) == len(new_ports) == len(before), 'Port token inventory differs')
        for i, old in enumerate(before):
            if old['index'] not in port_rows:
                continue
            require(strict_json(old_ports[i][1]) == old['ports_game_xy']
                    and strict_json(new_ports[i][1]) == current[i]['ports_game_xy'],
                    'Port token values differ')
            replacements.append((new_ports[i].start(1), new_ports[i].end(1), old_ports[i][1]))
    restored = bytearray(raw)
    for start, end, value in sorted(replacements, reverse=True):
        restored[start:end] = value
    require(bytes(restored) == before_raw, 'Crosswalk changed outside declared tokens')
    return bytes(restored)


def rollback_route_features(raw, pixels, width, height):
    """Undo the explicitly reviewed six black/blue route cells, never crossings."""
    header = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, width, height, 24, 0)
    require(len(raw) == 18 + 3 * width * height + 26 and raw[:18] == header,
            'Feature TGA header or length differs')
    require(type(pixels) is list and len(pixels) == 6, 'Feature profile requires exactly six route cells')
    restored, seen = bytearray(raw), set()
    for row in pixels:
        require(type(row) is dict and set(row) ==
                {'image_xy', 'game_xy', 'before_RGB', 'after_RGB'}, 'Invalid feature row')
        point, game = row['image_xy'], row['game_xy']
        require(type(point) is list and len(point) == 2 and all(type(n) is int for n in point)
                and type(game) is list and len(game) == 2 and all(type(n) is int for n in game),
                'Invalid feature coordinates')
        x, y = point
        require(game == [x, height - 1 - y] and 0 <= x < width and 0 <= y < height
                and (x, y) not in seen, 'Duplicate or out-of-bounds feature coordinates')
        seen.add((x, y))
        before, after = rgb(row['before_RGB']), rgb(row['after_RGB'])
        require(before != after and {before, after} == {(0, 0, 0), (0, 0, 255)},
                'Feature profile permits only black/blue route edits')
        offset = 18 + 3 * ((height - 1 - y) * width + x)
        require(raw[offset:offset + 3] == bytes(after[::-1]), 'Feature after-value differs')
        restored[offset:offset + 3] = bytes(before[::-1])
    return bytes(restored)


def amended_region_contract(before_raw, source, target, item):
    """Change one pin in place, its schema and one added chain pointer only."""
    expected = strict_json(before_raw)
    pins = [p for p in expected['baseline_marker_pins']
            if p.get('kind') == 'port' and p.get('game_xy') == item['game_xy']]
    require(len(pins) == 1 and pins[0]['region'] == source['region']
            and pins[0]['settlement'] == source['settlement'] and pins[0]['owner'] == source['owner']
            and pins[0]['port_ordinal'] == 0, 'Frozen port fixture pin differs')
    old_pin = pins[0]
    matches = [m for m in re.finditer(rb'\{[^{}]*\}', before_raw)
               if strict_json(m[0]) == old_pin]
    require(len(matches) == 1, 'Frozen port pin token differs')
    pin = matches[0]
    token = pin[0]
    for key in ('region', 'settlement'):
        pattern = re.compile(rb'("' + key.encode('ascii') + rb'"\s*:\s*)("(?:[^"\\]|\\.)*")')
        require(len(list(pattern.finditer(token))) == 1, 'Frozen port string token differs')
        value = json.dumps(target[key]).encode('ascii')
        token = pattern.sub(lambda m: m[1] + value, token)
    schemas = list(re.finditer(rb'"schema_version"\s*:\s*(\d+)', before_raw))
    require(len(schemas) == 1 and int(schemas[0][1]) == expected['schema_version'],
            'Frozen schema token differs')
    edits = [(pin.start(), pin.end(), token),
             (schemas[0].start(1), schemas[0].end(1), str(expected['schema_version'] + 1).encode('ascii'))]
    result = bytearray(before_raw)
    for start, end, value in sorted(edits, reverse=True):
        result[start:end] = value
    require(result[:1] == b'{', 'Frozen marker contract prefix differs')
    newline = b'\r\n' if b'\r\n' in before_raw else b'\n'
    pointer = newline + b'  "fixture_port_association_amendment": ' + json.dumps(RECEIPT).encode('ascii') + b','
    return bytes(result[:1]) + pointer + bytes(result[1:])


def verify_port_fixture(root, raw, receipt, before_rows, width, height):
    item = receipt['port_associations'][0]
    source, target = port_association_rows(receipt['port_associations'], before_rows)
    x, y = item['image_xy']
    require(item['game_xy'] == [x, height - 1 - y] and 0 < x < width - 1
            and 0 < y < height - 1, 'Port fixture coordinates differ')
    def pixel(px, py):
        offset = 18 + 3 * ((height - 1 - py) * width + px)
        return tuple(raw[offset:offset + 3][::-1])
    require(pixel(x, y) == (255, 255, 255), 'Provisional port pixel changed')
    around = [pixel(x + dx, y + dy) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))]
    target_rgb, sea = rgb(target['rgb']), (41, 140, 233)
    require(target_rgb in around and sea in around and set(around) <= {target_rgb, sea},
            'Provisional port carrier or sea adjacency differs')
    before_raw = read_file(root, FOLDER + '/baseline/' + REGION_CONTRACT)
    require(fingerprint(before_raw) == BASELINE_REGION_CONTRACT, 'Frozen b3 marker contract differs')
    expected = amended_region_contract(before_raw, source, target, item)
    current_raw = read_file(root, REGION_CONTRACT)
    require(current_raw == expected,
            'Marker contract changed outside the explicit fixture amendment')
    identities = receipt['region_count_contract']
    require(type(identities) is dict and set(identities) == {'before', 'after'}
            and record(identities['before']) == BASELINE_REGION_CONTRACT
            and record(identities['after']) == fingerprint(current_raw), 'Marker contract identity differs')
    return before_raw


@dataclass(frozen=True)
class Predecessor:
    build: dict
    regions: bytes
    crosswalk: bytes
    report: dict
    region_contract: bytes | None = None
    features: bytes | None = None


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
    base_fields = {'schema', 'baseline_commit', 'owner_commit', 'region_map', 'crosswalk', 'pixels'}
    port_fields = {'port_associations', 'region_count_contract'}
    feature_fields = {'feature_map', 'feature_pixels'}
    require(type(receipt) is dict and set(receipt) in (
            base_fields, base_fields | port_fields, base_fields | feature_fields,
            base_fields | port_fields | feature_fields)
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
    changed_native = {REGIONS, FEATURES} if 'feature_map' in receipt else {REGIONS}
    require(type(native) is dict and set(native) == set(before_native) and len(native) == 391
            and {n for n in native if native[n] != before_native[n]} == changed_native,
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
    restored_features = None
    if 'feature_map' in receipt:
        item = receipt['feature_map']
        require(type(item) is dict and set(item) == {'before', 'after', 'kind'}
                and item['kind'] == 'six_route_only_black_blue_cells'
                and record(item['before']) == before_native[FEATURES]
                and record(item['after']) == native[FEATURES], 'Feature manifest or profile differs')
        actual_features = read_file(root, 'data/' + FEATURES)
        require(fingerprint(actual_features) == native[FEATURES], 'Current feature bytes differ')
        restored_features = rollback_route_features(actual_features, receipt['feature_pixels'],
                           current['frame']['width'], current['frame']['height'])
        require(fingerprint(restored_features) == before_native[FEATURES],
                'Feature delta does not reconstruct b3')
    cw = receipt['crosswalk']
    require(type(cw) is dict and set(cw) == {'before', 'after', 'area_changes'},
            'Invalid crosswalk declaration')
    current_cw = read_file(root, CROSSWALK)
    require(record(cw['before']) == BASELINE_RECORDS[CROSSWALK]
            and record(cw['after']) == fingerprint(current_cw), 'Crosswalk identity differs')
    associations = receipt.get('port_associations')
    restored_cw = rollback_crosswalk(current_cw, snapshots[CROSSWALK], area_delta,
                                     cw['area_changes'], associations)
    require('port_associations' not in receipt or associations is not None,
            'Missing port association inventory')
    region_contract = (verify_port_fixture(root, regions, receipt, before_rows,
                      current['frame']['width'], current['frame']['height'])
                      if associations is not None else None)
    report = {'status': 'PASS_EXACT_B3_MAP_ROLLBACK', 'baseline_commit': BASELINE_COMMIT,
              'owner_commit': receipt['owner_commit'], 'changed_pixels': len(receipt['pixels']),
              'changed_area_rows': len(cw['area_changes']), 'native_manifest_rows': 391,
              'provisional_port_associations': int(associations is not None),
              'changed_feature_pixels': 6 if restored_features is not None else 0,
              'changed_native_paths': sorted(changed_native),
              'other_declared_native_records_unchanged': True,
              'actual_all_native_hashes_checked_here': False,
              'geographic_or_editor_native_runtime_qualification': False}
    return Predecessor(baseline, restored, restored_cw, report, region_contract, restored_features)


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
