"""Review a one-word Normandy HGT candidate from a bounded JSON window."""

import argparse
import json
import math
from pathlib import Path
import struct
import sys


NODE = (4663, 2182)
OFFSET = 59377788
BEFORE = '01e843c1'
FULL_R = '49321542'
BLACK, WHITE, SEA = (0, 0, 0), (255, 255, 255), (41, 140, 233)
INCIDENT = ((2331, 1090), (2331, 1091))
EPOCH = 'dlva-normandy-blend-window/1'
PINS = {
    'a_hgt': '511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8',
    'full_r_hgt': 'a2b5d61225fbd84a7dfd981f587cbae921758ccea9084e2e281c49c687821fb6',
    'height_tga': '7ccb989aee87553242568b56745fc33a1bec495c4398357d8cdcbc350128bde4',
    'regions': 'eed30b49f4492f9afbdf032c7d2034bc0a955d015d6fd52ec5fdbf1637c9fa14',
    'features': 'd6964d2bc92323e607d3c8ef971953f536edbe283b96822fe5e38f5302cca676',
}


def need(condition, text):
    if not condition:
        raise ValueError(text)


def decode_word(word):
    need(isinstance(word, str) and len(word) == 8, 'expected an eight-digit float32 hex word')
    raw = bytes.fromhex(word)
    need(len(raw) == 4, 'expected four float32 bytes')
    value, = struct.unpack('<f', raw)
    need(math.isfinite(value), 'nonfinite A height')
    return value


def rgb(value):
    need(isinstance(value, list) and len(value) == 3
         and all(type(channel) is int and 0 <= channel <= 255 for channel in value), 'invalid RGB')
    return tuple(value)


def grid(rows, columns, count, label):
    need(isinstance(rows, list) and len(rows) == count
         and all(isinstance(row, list) and len(row) == columns for row in rows), f'wrong {label} window shape')
    return rows


def hold(reason):
    return {'status': 'KEEP_A', 'reason': reason, 'operations': [], 'inverse_operations': []}


def local_blend(window):
    """Compute the best eligible float32 height from the supplied readback.

    The caller's readback is evidence; this routine cannot attest to its origin.
    """
    need(window.get('schema') == EPOCH, 'wrong window schema')
    need(window.get('evidence') in ('synthetic', 'staged_a_readback'), 'wrong evidence class')
    need(window.get('node_bottom_xy') == list(NODE), 'only the Normandy control is in scope')
    need(window.get('high_window_bottom_left') == [4662, 2181]
         and window.get('tile_halo_bottom_left') == [2330, 1089], 'wrong window origin')
    if window['evidence'] == 'staged_a_readback':
        need(window.get('input_sha256') == PINS, 'staged input pins differ')
    need(window.get('r_at_node_hex') == FULL_R, 'R at the Normandy node differs')
    heights = grid(window.get('a_heights_hex'), 3, 3, 'height')
    need(heights[1][1] == BEFORE, 'A at the Normandy node differs')
    regions = [[rgb(v) for v in row] for row in grid(window.get('regions_rgb'), 3, 4, 'region')]
    features = [[rgb(v) for v in row] for row in grid(window.get('features_rgb'), 3, 4, 'feature')]
    values = [[decode_word(value) for value in row] for row in heights]

    # Hold whenever this footprint is coastal or overlaps a protected authored tile.
    if any(color in (BLACK, WHITE, SEA) for row in regions for color in row):
        return hold('water or town/port marker in the authored tile halo')
    if regions[1][1] != regions[2][1]:
        return hold('incident tiles do not share an authored land region')
    if any(color != BLACK for row in features for color in row):
        return hold('feature in the authored tile halo')

    a, r = values[1][1], decode_word(FULL_R)
    neighbors = [height for y, row in enumerate(values) for x, height in enumerate(row) if (x, y) != (1, 1)]
    if min(neighbors) <= 0:
        return hold('nonpositive A height in the immediate land support')

    # Positive neighbors and a negative A bound each edge above by h + |h − a|.
    # Keep the replacement in the existing neighbor range and at or below R.
    low = min(neighbors)
    high = min(r, max(neighbors), min(h + abs(h - a) for h in neighbors))
    if high < low:
        return hold('no convex blend from A to R within the neighboring land range')

    word = struct.pack('<f', high)
    value, = struct.unpack('<f', word)
    if value > high:
        bits, = struct.unpack('<I', word)
        word = struct.pack('<I', bits - 1)
        value, = struct.unpack('<f', word)
    old_steps = [abs(h - a) for h in neighbors]
    new_steps = [abs(h - value) for h in neighbors]
    if value < low or any(new > old for old, new in zip(old_steps, new_steps)):
        return hold('no float32 blend satisfies each local A edge bound')

    # Only the inland centre word changes. The eight neighbors remain input observations.
    after = word.hex()
    operation = {'kind': 'native_pixel', 'source_offset': OFFSET, 'postimage_offset': OFFSET,
                 'before_hex': BEFORE, 'after_hex': after}
    inverse = {**operation, 'before_hex': after, 'after_hex': BEFORE}
    return {
        'status': 'LOCAL_MATH_PASS', 'a': a, 'r': r, 'candidate': value,
        'admissible_bounds': [low, high],
        'largest_step_a': max(old_steps), 'largest_step_candidate': max(new_steps),
        'remaining_difference_to_unmodified_tga': value != r,
        'incident_game_tiles': INCIDENT,
        'operations': [operation], 'inverse_operations': [inverse],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('window_json', type=Path)
    args = parser.parse_args()
    with args.window_json.open(encoding='utf-8') as file:
        window = json.load(file)
    need(isinstance(window, dict), 'window JSON must be an object')
    result = local_blend(window)
    result.update(evidence=window['evidence'], input_attestation='REQUIRED', native_result='NOT_RUN')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print('HOLD: ' + str(exc), file=sys.stderr)
        raise SystemExit(2)
