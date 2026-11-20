"""Rank full R terrain differences against staged A. Read only, stdout JSON."""

import argparse
from collections import Counter
import hashlib
import heapq
import json
import math
from pathlib import Path
import struct
import sys


PINS = {
    'a_hgt': '511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8',
    'r_hgt': 'a2b5d61225fbd84a7dfd981f587cbae921758ccea9084e2e281c49c687821fb6',
    'regions': 'eed30b49f4492f9afbdf032c7d2034bc0a955d015d6fd52ec5fdbf1637c9fa14',
    'features': 'd6964d2bc92323e607d3c8ef971953f536edbe283b96822fe5e38f5302cca676',
}
WIDTH, HEIGHT = 3400, 1540
WATER, TOWN, PORT, FEATURE = 1, 2, 4, 8
WATER_BGR = (233, 140, 41)
BLACK, WHITE = (0, 0, 0), (255, 255, 255)
TERRAIN = ('mixed_coast', 'wholly_land', 'wholly_water')
RISKS = (*TERRAIN, 'high_gradient', 'town_support', 'port_support', 'feature_incident')
GRADIENT_THRESHOLD = 150.0


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_pinned(path, pin):
    body = path.read_bytes()
    need(hashlib.sha256(body).hexdigest() == pin, f'wrong pinned bytes for {path.name}')
    return body


def hgt(raw, width, height):
    need(sys.byteorder == 'little' and struct.calcsize('f') == 4, 'requires little-endian float32 host')
    need(len(raw) == 8 + 4 * width * height and raw[:8] == struct.pack('<II', width, height),
         'unexpected HGT frame or size')
    return memoryview(raw)[8:].cast('f')


def tga(raw, width, height):
    header = b'\0\0\x02' + b'\0' * 9 + struct.pack('<HHBB', width, height, 24, 0)
    need(len(raw) == 18 + 3 * width * height and raw[:18] == header,
         'TGA must be raw 24-bit bottom-left BGR with no additional data')
    return memoryview(raw)[18:]


def tile_tags(region_pixels, feature_pixels, width, height):
    """Tag authored tiles and stamp a 5×5 node pad at each town/port centre."""
    node_width, node_height = 2 * width + 1, 2 * height + 1
    tiles = bytearray(width * height)
    support = bytearray(node_width * node_height)
    for i, (region, feature) in enumerate(zip(struct.iter_unpack('BBB', region_pixels),
                                            struct.iter_unpack('BBB', feature_pixels))):
        tag = WATER if region == WATER_BGR else TOWN if region == BLACK else PORT if region == WHITE else 0
        tiles[i] = tag | (FEATURE if feature != BLACK else 0)
        if tag in (TOWN, PORT):
            y, x = divmod(i, width)
            cx, cy = 2 * x + 1, 2 * y + 1
            for yy in range(max(0, cy - 2), min(node_height, cy + 3)):
                for xx in range(max(0, cx - 2), min(node_width, cx + 3)):
                    support[yy * node_width + xx] |= tag
    return tiles, support


def incident(node, size):
    """Tile centres have one incident tile, edges two, and corners up to four."""
    if node % 2:
        return (node // 2,)
    if node == 0:
        return (0,)
    if node == 2 * size:
        return (size - 1,)
    return (node // 2 - 1, node // 2)


def authored_context(x, y, tiles, width, height):
    wet = dry = feature = False
    for ty in incident(y, height):
        for tx in incident(x, width):
            tag = tiles[ty * width + tx]
            wet |= bool(tag & WATER)
            dry |= not bool(tag & WATER)
            feature |= bool(tag & FEATURE)
    return ('mixed_coast' if wet and dry else 'wholly_water' if wet else 'wholly_land'), feature


def edge_increase(a, r, i, x, y, width, height):
    """Largest R−A increase in absolute step, comparing each cardinal edge to itself."""
    neighbors = []
    if x > 0:
        neighbors.append(i - 1)
    if x + 1 < width:
        neighbors.append(i + 1)
    if y > 0:
        neighbors.append(i - width)
    if y + 1 < height:
        neighbors.append(i + width)
    # Resolve equal edge increases by raw row-major neighbor order.
    return max((abs(r[i] - r[j]) - abs(a[i] - a[j]), -j) for j in neighbors)


def offer(heap, key, limit):
    if len(heap) < limit:
        heapq.heappush(heap, key)
    elif key > heap[0]:
        heapq.heapreplace(heap, key)


def diagnose(a_raw, r_raw, region_raw, feature_raw, width, height, top):
    need(width > 0 and height > 0 and 1 <= top <= 100, 'invalid frame or shortlist size')
    nw, nh = 2 * width + 1, 2 * height + 1
    a, r = hgt(a_raw, nw, nh), hgt(r_raw, nw, nh)
    need(all(map(math.isfinite, a)) and all(map(math.isfinite, r)), 'nonfinite HGT value')
    tiles, supports = tile_tags(tga(region_raw, width, height), tga(feature_raw, width, height), width, height)
    counts, flips = Counter(), Counter()
    heaps = {key: [] for key in RISKS}
    most_rise, most_drop = (0, 0), (0, 0)
    changed = 0

    for i, (av, rv) in enumerate(zip(a, r)):
        if av == rv:
            continue
        changed += 1
        y, x = divmod(i, nw)
        delta = rv - av
        most_rise = max(most_rise, (delta, -i))
        most_drop = max(most_drop, (-delta, -i))
        flipped = (av > 0) != (rv > 0)
        terrain, feature = authored_context(x, y, tiles, width, height)
        increase, _ = edge_increase(a, r, i, x, y, nw, nh)
        groups = [terrain]
        if increase >= GRADIENT_THRESHOLD:
            groups.append('high_gradient')
        if supports[i] & TOWN:
            groups.append('town_support')
        if supports[i] & PORT:
            groups.append('port_support')
        if feature:
            groups.append('feature_incident')
        for kind in groups:
            counts[kind] += 1
            flips[kind] += flipped
            score = (increase, abs(delta), flipped, -i) if kind == 'high_gradient' else (flipped, abs(delta), increase, -i)
            offer(heaps[kind], score, top)

    def describe(i):
        y, x = divmod(i, nw)
        increase, neg_neighbor = edge_increase(a, r, i, x, y, nw, nh)
        neighbor = -neg_neighbor
        ny, nx = divmod(neighbor, nw)
        terrain, feature = authored_context(x, y, tiles, width, height)
        return {
            'raw_bottom_xy': [x, y], 'top_origin_xy': [x, nh - 1 - y],
            'a': a[i], 'r': r[i], 'delta': r[i] - a[i], 'sign_changed': (a[i] > 0) != (r[i] > 0),
            'terrain': terrain, 'feature_incident': feature,
            'town_support': bool(supports[i] & TOWN), 'port_support': bool(supports[i] & PORT),
            'incident_tiles_bottom_xy': [[tx, ty] for ty in incident(y, height) for tx in incident(x, width)],
            'max_edge_step_increase': increase, 'edge_neighbor_bottom_xy': [nx, ny],
            'edge_step_a': abs(a[i] - a[neighbor]), 'edge_step_r': abs(r[i] - r[neighbor]),
        }

    need(sum(counts[key] for key in TERRAIN) == changed, 'authored terrain classes do not partition changes')
    return {
        'grid': [nw, nh], 'nodes': len(a), 'changed_nodes': changed,
        'gradient_threshold_encoded_units_per_node': GRADIENT_THRESHOLD,
        'buckets': {kind: {'changed_nodes': counts[kind], 'sign_changed_nodes': flips[kind],
                           'shortlist': [describe(-key[-1]) for key in sorted(heaps[kind], reverse=True)]}
                    for kind in RISKS},
        'largest_rise': describe(-most_rise[1]) if most_rise[0] > 0 else None,
        'largest_drop': describe(-most_drop[1]) if most_drop[0] > 0 else None,
    }


def validate_world_result(report, a_raw, r_raw):
    expected_sign_changes = {'mixed_coast': 36636, 'wholly_land': 14761, 'wholly_water': 0}
    need(report['nodes'] == 20953881 and report['changed_nodes'] == 8065079,
         'world counts differ from the audited A and full R pair')
    for kind, count in expected_sign_changes.items():
        need(report['buckets'][kind]['sign_changed_nodes'] == count, 'audited sign class differs for ' + kind)
    u, v = 4663, 2182
    offset = 8 + 4 * (v * (2 * WIDTH + 1) + u)
    need(a_raw[offset:offset + 4].hex() == '01e843c1' and r_raw[offset:offset + 4].hex() == '49321542',
         'Normandy authored witness does not match')
    report['normandy_witness'] = {'raw_bottom_xy': [u, v], 'a_hex': '01e843c1', 'r_hex': '49321542',
                                  'matches_prior_observation': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for role in PINS:
        parser.add_argument('--' + role.replace('_', '-'), type=Path, required=True)
    parser.add_argument('--top', type=int, default=8, choices=range(1, 101), metavar='1..100')
    args = parser.parse_args()
    bodies = {role: read_pinned(getattr(args, role), pin) for role, pin in PINS.items()}
    report = diagnose(bodies['a_hgt'], bodies['r_hgt'], bodies['regions'], bodies['features'],
                      WIDTH, HEIGHT, args.top)
    validate_world_result(report, bodies['a_hgt'], bodies['r_hgt'])
    report.update(input_sha256=PINS, status='OFFLINE_DIAGNOSTIC_ONLY', native_navigation='NOT_RUN')
    print(json.dumps(report, allow_nan=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print('HOLD: ' + str(exc), file=sys.stderr)
        raise SystemExit(2)
