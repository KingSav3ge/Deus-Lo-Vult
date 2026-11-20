"""Read-only paired marker-window test. No height, terrain or runtime writer."""

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import struct


WIDTH, HEIGHT = 3400, 1540
BLACK = bytes(3)
HALF_HIGH_NODE = Fraction(1, 2)
HEADER = bytes([0, 0, 2]) + bytes(9) + struct.pack('<HHBB', WIDTH, HEIGHT, 24, 0)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(body):
    return hashlib.sha256(body).hexdigest()


def read_regions(path, pin):
    with path.open('rb') as stream:
        body = stream.read(pin['bytes'] + 1)
    require(len(body) == pin['bytes'] and digest(body) == pin['sha256'],
            'regions size or SHA-256 mismatch')
    require(len(body) == 18 + 3 * WIDTH * HEIGHT and body[:18] == HEADER,
            'wrong raw bottom-origin region frame')
    return body


def pixel(body, x, y):
    start = 18 + 3 * (y * WIDTH + x)
    return body[start:start + 3]


def scan_window(body, x, y, host):
    require(2 <= x < WIDTH - 2 and 2 <= y < HEIGHT - 2, 'incomplete marker window')
    window = b''.join(pixel(body, u, v)
                      for v in range(y - 2, y + 3) for u in range(x - 2, x + 3))
    matches = []
    for v in range(y - 1, y + 2):
        for u in range(x - 1, x + 2):
            if pixel(body, u, v) != BLACK:
                continue
            count = sum(pixel(body, u + dx, v + dy) == host
                        for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy)
            if count:
                matches.append({'logical_xy': [u, v], 'host_support8_count': count})
    return matches, window.hex()


def measure(panel, body):
    rows = []
    for anchor in panel['anchors']:
        x, y = anchor['archive_logical_xy']
        host = bytes.fromhex(anchor['expected_host_bgr_hex'])
        candidates, window = scan_window(body, x, y, host)
        mirror, mirror_window = scan_window(body, x, HEIGHT - 1 - y, host)
        paired = candidates[0]['logical_xy'] if len(candidates) == 1 and not mirror else None
        rows.append({
            'id': anchor['id'], 'role': anchor['role'], 'seat': anchor['seat'],
            'archive_logical_xy': [x, y], 'paired_logical_xy': paired,
            'raw_candidates': candidates, 'mirror_candidates': mirror,
            'regions_5x5_bgr_hex': window, 'mirror_regions_5x5_bgr_hex': mirror_window,
            'same_archive_window': window == anchor['archive_region_5x5_bgr_hex'],
        })
    return rows


def residuals(rows):
    if any(row['paired_logical_xy'] is None for row in rows):
        return {'disposition': 'HOLD_MISSING_OR_AMBIGUOUS_MARKER', 'models': []}

    # A logical tile step is two high-grid nodes. This does not establish geodetic registration.
    changes = [tuple(2 * (b - a) for a, b in zip(row['archive_logical_xy'], row['paired_logical_xy']))
               for row in rows]
    fit = [d for row, d in zip(rows, changes) if row['role'] == 'fit']
    require(len(fit) == 4 and len(rows) == 6, 'wrong fixed fit or holdout partition')
    shift = tuple(sum((Fraction(p[axis]) for p in fit), Fraction()) / len(fit)
                  for axis in (0, 1))

    models = []
    for name, offset in (('identity', (0, 0)), ('translation', shift)):
        details = []
        for row, delta in zip(rows, changes):
            err = (delta[0] - offset[0], delta[1] - offset[1])
            max_abs = max(map(abs, err))
            details.append({'id': row['id'], 'role': row['role'], 'residual_high_xy': list(map(str, err)),
                            'max_abs_high': str(max_abs), 'within_half_high_node': max_abs <= HALF_HIGH_NODE})
        train = [Fraction(d['max_abs_high']) for d in details if d['role'] == 'fit']
        held = [Fraction(d['max_abs_high']) for d in details if d['role'] != 'fit']
        models.append({'model': name, 'offset_high_xy': list(map(str, offset)),
                       'fit_max_abs_high': str(max(train)), 'held_out_max_abs_high': str(max(held)),
                       'residuals': details, 'passes': all(d['within_half_high_node'] for d in details)})
    passing = sum(m['passes'] for m in models)
    if passing == 0:
        status = 'HOLD_HALF_CELL_EXCEEDED'
    elif passing == 2 and shift != (0, 0):
        status = 'HOLD_DISTINCT_MODELS_PASS'
    else:
        status = 'AUTHORED_MARKER_PANEL_ONLY'
    relation = 'SAME_MAPPING' if shift == (0, 0) else 'DISTINCT_MAPPINGS'
    return {'disposition': status, 'models': models, 'identity_translation_relation': relation}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panel-sha256', required=True)
    parser.add_argument('--role', choices=('observed47', 'source70-map-comparator', 'current'), required=True)
    parser.add_argument('--regions', type=Path, required=True)
    args = parser.parse_args()
    try:
        raw = Path(__file__).with_name('PANEL.json').read_bytes()
        require(digest(raw) == args.panel_sha256, 'panel SHA-256 mismatch')
        panel = json.loads(raw)
        require(panel.get('schema') == 'dlva-current-authored-marker-registration-panel/1', 'unexpected panel schema')
        pin = panel['region_inputs'][args.role]
        result = measure(panel, read_regions(args.regions, pin))
        fit = residuals(result)
        if (args.role == 'current' and fit['disposition'] == 'AUTHORED_MARKER_PANEL_ONLY'
                and fit['identity_translation_relation'] != 'SAME_MAPPING'):
            fit['disposition'] = 'HOLD_MASK_TRANSLATION_WITH_FIXED_FEATURES'
        report = {'input_role': args.role, 'regions_sha256': pin['sha256'],
                  'panel_sha256': args.panel_sha256, 'anchors': result, **fit,
                  'hgt_geodetic_registration': 'HELD', 'native': 'NOT_RUN'}
    except (OSError, ValueError) as exc:
        report = {'disposition': 'HOLD', 'reason': str(exc), 'native': 'NOT_RUN'}
    print(json.dumps(report, sort_keys=True))
    return 0 if report['disposition'] == 'AUTHORED_MARKER_PANEL_ONLY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
