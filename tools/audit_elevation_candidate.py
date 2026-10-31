"""Read-only, bounded elevation-candidate review against a hydrated baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

import numpy as np
from PIL import Image

from verify_runtime_map import verify as verify_chain

BASE = 'data/world/maps/base/'
ALLOWED = {BASE + name for name in ('map_heights.tga', 'map_heights.hgt', 'map_roughness.tga')}
PROTECTED = ('CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
             'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png')


def identity(path):
    with path.open('rb') as stream:
        return {'bytes': path.stat().st_size,
                'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}


def validate_bounds(bounds, width, height):
    boxes = [bounds] if len(bounds) == 4 and all(isinstance(v, (int, np.integer)) for v in bounds) else bounds
    if not boxes or any(len(b) != 4 or not (0 <= b[0] <= b[2] < width and
                                          0 <= b[1] <= b[3] < height) for b in boxes):
        raise ValueError('Bounds must be inclusive image/node coordinates inside the grid')
    return boxes


def outside_union(xx, yy, boxes):
    covered = np.zeros(len(xx), dtype=bool)
    for x0, y0, x1, y1 in boxes:
        covered |= (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
    return int(np.count_nonzero(~covered))


def roughness_delta(before, after, bounds):
    if before.shape != after.shape or after.ndim != 3 or after.shape[2] != 3:
        raise ValueError('Roughness TGAs must share an RGB grid')
    count = outside = invalid = 0
    for y in range(0, after.shape[0], 64):
        b = after[y:y+64]
        changed = np.any(before[y:y+64] != b, axis=2)
        yy, xx = np.nonzero(changed)
        count += len(xx)
        outside += outside_union(xx, yy + y, bounds)
        invalid += int(np.count_nonzero(changed &
                       (~np.all(b == b[..., :1], axis=2) | (b[..., 0] > 47))))
    return {'changed_roughness_pixels': int(count), 'outside_approved_bounds': outside,
            'changed_pixels_with_invalid_palette': invalid}


def marker_platform_delta(regions, before, after):
    # Each region tile's marker platform occupies node [2x:2x+3, 2y:2y+3].
    if before.shape != after.shape or before.shape[:2] != (2*regions.shape[0]+1, 2*regions.shape[1]+1):
        raise ValueError('Marker region grid and height node grid disagree')
    yy, xx = np.nonzero(np.all(regions == 0, axis=2) | np.all(regions == 255, axis=2))
    changed = set()
    for x, y in zip(xx, yy):
        cy, cx = np.nonzero(np.any(before[2*y:2*y+3, 2*x:2*x+3] !=
                                  after[2*y:2*y+3, 2*x:2*x+3], axis=2))
        changed.update((int(2*x+dx), int(2*y+dy)) for dx, dy in zip(cx, cy))
    return {'marker_tiles_checked': len(xx), 'changed_platform_nodes': len(changed),
            'first_changed_node_coordinates': [list(p) for p in sorted(changed)[:20]]}


def height_delta(before, after, values, low, high, bounds):
    if before.shape != after.shape or after.ndim != 3 or after.shape[2] != 3:
        raise ValueError('Height TGAs must share an RGB node grid')
    if values.shape != after.shape[:2]:
        raise ValueError('HGT dimensions differ from TGA')
    h, w = after.shape[:2]
    boxes = validate_bounds(bounds, w, h)
    changed_count = outside = mismatch = nonfinite = sign_changed = water_changed = bad_sign = 0
    bbox = None
    for y in range(0, h, 64):
        a, b, v = before[y:y+64], after[y:y+64], values[y:y+64]
        changed = np.any(a != b, axis=2)
        yy, xx = np.nonzero(changed)
        if len(xx):
            yy = yy + y
            row_box = [int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())]
            bbox = row_box if bbox is None else [min(bbox[0], row_box[0]), min(bbox[1], row_box[1]),
                                                  max(bbox[2], row_box[2]), max(bbox[3], row_box[3])]
            changed_count += len(xx)
            outside += outside_union(xx, yy, boxes)
        land_before = np.all(a == a[..., :1], axis=2) & (a[..., 0] > 0)
        land_after = np.all(b == b[..., :1], axis=2) & (b[..., 0] > 0)
        sign_changed += int(np.count_nonzero(land_before != land_after))
        water_changed += int(np.count_nonzero(changed & ~land_before))
        expected = np.where(land_after, b[..., 0].astype('float64') * (high / 255),
                            low * (255 - b[..., 2].astype('float64')) / 255).astype('float32')
        mismatch += int(np.count_nonzero(v != expected))
        nonfinite += int(np.count_nonzero(~np.isfinite(v)))
        bad_sign += int(np.count_nonzero(v[land_after] <= 0) + np.count_nonzero(v[~land_after] >= 0))
    return {'changed_height_nodes': int(changed_count), 'changed_node_bbox_inclusive': bbox,
            'outside_approved_node_bounds': outside, 'land_water_sign_changes': sign_changed,
            'changed_existing_water_nodes': water_changed, 'HGT_decode_mismatches': mismatch,
            'nonfinite_HGT_values': nonfinite, 'invalid_HGT_signs': bad_sign}


def audit(baseline, candidate, bounds):
    if verify_chain(baseline)['status'] != 'PASS':
        raise ValueError('Baseline chained map proof failed')
    build = json.loads((baseline / 'CURRENT-BUILD.json').read_text())
    declared = {'data/' + name: row for name, row in build['native_data'].items()}
    actual = {p.relative_to(baseline).as_posix(): identity(p)
              for p in (baseline / 'data').rglob('*') if p.is_file()}
    if actual != declared:
        raise ValueError('Baseline native bytes differ from its manifest')
    proposed = {p.relative_to(candidate).as_posix(): identity(p)
                for p in (candidate / 'data').rglob('*') if p.is_file()}
    changed = {name for name in set(actual) | set(proposed) if actual.get(name) != proposed.get(name)}
    protected_exact = all((candidate / name).is_file() and
                          identity(baseline / name) == identity(candidate / name) for name in PROTECTED)
    before = np.asarray(Image.open(baseline / BASE / 'map_heights.tga').convert('RGB'))
    after = np.asarray(Image.open(candidate / BASE / 'map_heights.tga').convert('RGB'))
    h, w = after.shape[:2]
    hgt = candidate / BASE / 'map_heights.hgt'
    with hgt.open('rb') as stream:
        header = struct.unpack('<II', stream.read(8))
    if header != (w, h) or hgt.stat().st_size != 8 + 4 * w * h:
        raise ValueError('HGT header or length disagrees with TGA')
    values = np.memmap(hgt, mode='r', dtype='<f4', offset=8, shape=(h, w))[::-1]
    terrain = (baseline / BASE / 'descr_terrain.txt').read_text(encoding='utf-8-sig')
    low = float(re.search(r'min_sea_height\s+(-?[\d.]+)', terrain)[1])
    high = float(re.search(r'max_land_height\s+(-?[\d.]+)', terrain)[1])
    boxes = validate_bounds(bounds, w, h)
    delta = height_delta(before, after, values, low, high, boxes)
    regions = np.asarray(Image.open(baseline / BASE / 'map_regions.tga').convert('RGB'))
    platforms = marker_platform_delta(regions, before, after)
    rough_before = np.asarray(Image.open(baseline / BASE / 'map_roughness.tga').convert('RGB'))
    rough_after = np.asarray(Image.open(candidate / BASE / 'map_roughness.tga').convert('RGB'))
    if rough_after.shape[:2] != (h-1, w-1):
        raise ValueError('Roughness dimensions must be one less than the node grid')
    rough = roughness_delta(rough_before, rough_after, boxes)
    checks = {'marker_platform_heights_preserved': platforms['changed_platform_nodes'] == 0,
              'roughness_changes_inside_approved_bounds': rough['outside_approved_bounds'] == 0,
              'changed_roughness_palette_legal': rough['changed_pixels_with_invalid_palette'] == 0,
              'native_file_set_preserved': set(actual) == set(proposed),
              'only_height_and_roughness_files_changed': not bool(changed - ALLOWED),
              'protected_contracts_and_region_PNG_exact': protected_exact,
              'height_change_present': delta['changed_height_nodes'] > 0,
              'height_changes_inside_approved_node_bounds': delta['outside_approved_node_bounds'] == 0,
              'land_water_classification_preserved': delta['land_water_sign_changes'] == 0,
              'existing_water_nodes_unchanged': delta['changed_existing_water_nodes'] == 0,
              'signed_HGT_exact_TGA_decode': delta['HGT_decode_mismatches'] == delta['nonfinite_HGT_values'] == delta['invalid_HGT_signs'] == 0}
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
            'baseline_build_sha256': identity(baseline / 'CURRENT-BUILD.json')['sha256'],
            'changed_native_files': {name: {'before': actual.get(name), 'after': proposed.get(name)}
                                     for name in sorted(changed)}, 'height_delta': delta, 'approved_node_bounds_union': boxes,
            'roughness_delta': rough, 'marker_platforms': platforms,
            'native_tested': False,
            'scope': 'Elevation-only scope and encoding audit. Physical gameplay '
                     'checks, independent terrain accuracy, seam quality, receipt reversal and cache plan '
                     'require separate review. A PASS is not candidate acceptance.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--node-bounds', type=int, nargs=4, action='append', required=True,
                        metavar=('X0', 'Y0', 'X1', 'Y1'))
    args = parser.parse_args()
    result = audit(args.baseline.resolve(), args.candidate.resolve(), args.node_bounds)
    print(json.dumps(result, indent=2))
    raise SystemExit(result['status'] != 'PASS')
