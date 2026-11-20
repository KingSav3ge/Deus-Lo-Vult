"""Evaluate one inland height word from a bounded, bottom-origin JSON readback."""

import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import struct


EPOCH = 'dlva-interior-height-window/1'
NORMANDY = (4663, 2182)
BLACK, WHITE, SEA = (0, 0, 0), (255, 255, 255), (41, 140, 233)
WIDTH, HEIGHT = 6801, 3081
PINS = {
    'a_hgt': '511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8',
    'full_r_hgt': 'a2b5d61225fbd84a7dfd981f587cbae921758ccea9084e2e281c49c687821fb6',
    'height_tga': '7ccb989aee87553242568b56745fc33a1bec495c4398357d8cdcbc350128bde4',
    'regions': 'eed30b49f4492f9afbdf032c7d2034bc0a955d015d6fd52ec5fdbf1637c9fa14',
    'features': 'd6964d2bc92323e607d3c8ef971953f536edbe283b96822fe5e38f5302cca676',
}
NEIGHBOR_INDICES = (0, 1, 2, 3, 5, 6, 7, 8)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode_word(word):
    require(isinstance(word, str) and len(word) == 8, 'expected a four-byte hex word')
    raw = bytes.fromhex(word)
    require(raw.hex() == word, 'expected canonical lower-case hex')
    value, = struct.unpack('<f', raw)
    require(math.isfinite(value), 'nonfinite height word')
    return Fraction.from_float(value)


def rgb(value):
    require(isinstance(value, list) and len(value) == 3
            and all(type(channel) is int and 0 <= channel <= 255 for channel in value),
            'invalid RGB')
    return tuple(value)


def grid(rows, width, height, label):
    require(isinstance(rows, list) and len(rows) == height
            and all(isinstance(row, list) and len(row) == width for row in rows),
            f'wrong {label} window shape')
    return [value for row in rows for value in row]


def endpoints(index):
    # Tiles touching any of nodes index-1..index+1, plus a one-tile margin.
    return (index - 2) // 2 - 1, (index + 1) // 2 + 1


def inward_float32(bound, upper):
    word = struct.pack('<f', float(bound))
    value = decode_word(word.hex())
    if (upper and value > bound) or (not upper and value < bound):
        bits, = struct.unpack('<I', word)
        # All admitted bounds are positive, where unsigned bits increase with value.
        word = struct.pack('<I', bits - 1 if upper else bits + 1)
    return word.hex()


def evaluate(window):
    """Return a source-only recipe from supplied values. The caller attests provenance."""
    require(isinstance(window, dict) and window.get('schema') == EPOCH, 'wrong window schema')
    evidence = window.get('evidence')
    require(evidence in ('synthetic', 'staged_a_readback'), 'wrong evidence class')
    if evidence == 'staged_a_readback':
        require(window.get('input_sha256') == PINS, 'staged input pins differ')
    node = window.get('node_bottom_xy')
    require(isinstance(node, list) and len(node) == 2
            and all(type(coord) is int for coord in node), 'expected integer high-grid node')
    x, y = node
    require(0 < x < WIDTH - 1 and 0 < y < HEIGHT - 1, 'node outside complete high window')
    left, right = endpoints(x)
    bottom, top = endpoints(y)
    require(0 <= left <= right < 3400 and 0 <= bottom <= top < 1540,
            'incomplete authored tile halo')
    require(window.get('high_window_bottom_left') == [x - 1, y - 1]
            and window.get('tile_halo_bottom_left') == [left, bottom], 'wrong window origin')
    a_words = grid(window.get('a_heights_hex'), 3, 3, 'A height')
    r_words = grid(window.get('r_heights_hex'), 3, 3, 'R height')
    a_heights = [decode_word(word) for word in a_words]
    r_heights = [decode_word(word) for word in r_words]
    regions = [rgb(value) for value in grid(window.get('regions_rgb'), right - left + 1,
                                            top - bottom + 1, 'region')]
    features = [rgb(value) for value in grid(window.get('features_rgb'), right - left + 1,
                                             top - bottom + 1, 'feature')]
    result = {
        'evidence': evidence,
        'native_qualified': False,
        'node_bottom_xy': node,
        'node_top_xy': [x, HEIGHT - 1 - y],
        'tile_halo_bottom_xy_inclusive': [left, bottom, right, top],
        'status': 'KEEP_A',
        'operations': [],
        'inverse_operations': [],
    }

    if tuple(node) == NORMANDY:
        result['reason'] = 'Normandy coastal control is outside the interior proposal'
        return result
    if len(set(regions)) != 1 or regions[0] in (BLACK, WHITE, SEA):
        result['reason'] = 'authored halo is not one ordinary region color'
        return result
    if any(color != BLACK for color in features):
        result['reason'] = 'authored halo contains a feature'
        return result
    if window.get('ordinary_region_verified') is not True:
        result['reason'] = 'ordinary region classification was not supplied'
        return result
    if min(a_heights) <= 0 or r_heights[4] <= 0:
        result['reason'] = 'A window and R centre must be strictly positive'
        return result

    a, target = a_heights[4], r_heights[4]
    adjacent = [a_heights[index] for index in NEIGHBOR_INDICES]
    before = [abs(a - height) for height in adjacent]
    low = max(min(a, target), min(adjacent),
              max(height - step for height, step in zip(adjacent, before)))
    high = min(max(a, target), max(adjacent),
               min(height + step for height, step in zip(adjacent, before)))
    if low > high or a == target:
        result['reason'] = 'no nonzero blend within the eight edge limits and A neighbor range'
        return result

    upper = target > a
    word = inward_float32(high if upper else low, upper)
    value = decode_word(word)
    if not low <= value <= high or value == a:
        result['reason'] = 'no changed float32 value inside the admissible interval'
        return result
    after = [abs(value - height) for height in adjacent]
    require(all(new <= old for old, new in zip(before, after)), 'edge bound violated')

    offset = 8 + 4 * (WIDTH * y + x)
    result.update({
        'status': 'PROPOSE_ONE_WORD',
        'a_hex': a_words[4],
        'r_hex': r_words[4],
        'proposed_hex': word,
        'edge_steps_a': [float(step) for step in before],
        'edge_steps_proposed': [float(step) for step in after],
        'r_neighbors_equal_a': sum(a_words[index] == r_words[index] for index in NEIGHBOR_INDICES),
        'operations': [{'offset': offset, 'before_hex': a_words[4], 'after_hex': word}],
        'inverse_operations': [{'offset': offset, 'before_hex': word, 'after_hex': a_words[4]}],
    })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('window', type=Path)
    args = parser.parse_args()
    try:
        result = evaluate(json.loads(args.window.read_text(encoding='utf-8')))
    except (OSError, ValueError) as exc:
        parser.exit(2, f'{exc}\n')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
