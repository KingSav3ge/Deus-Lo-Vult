"""Audit retained sparse features and marker platforms against an exact candidate.

Relief and platform-edge changes are diagnostics, not engine passability tests.
No native map is modified, and the archived feature policy is not reinterpreted.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
from scipy import ndimage as ndi

import sequence as s

SPARSE_PATH = 'terrain-audit/world-candidate-v3/sparse-feature-disposition.json'
SPARSE_SHA = '36c754e6547e7fd28268e0ded092cabf71bac8af1624bacf007e588f18907e9e'
COLOURS = {'volcano_red': [255, 0, 0], 'cliff_yellow': [255, 255, 0]}


def hgt(root, shape):
    return np.memmap(root / s.BASE / 'map_heights.hgt', mode='r', dtype='<f4',
                     offset=8, shape=shape)[::-1]


def local_relief(values, land, x, y):
    """Use the generator's 5x5 land-only regional relief, in metres."""
    sl = (slice(max(0, y-2), y+3), slice(max(0, x-2), x+3))
    selected = np.maximum(values[sl][land[sl]], 0)
    return float(np.max(selected)-np.min(selected)) if selected.size else 0.


def cliff_supported(relief, distance):
    return bool((distance <= 2 and relief >= 150) or relief >= 400)


def platform_edge(values, land, x, y):
    """Maximum adjacent land-node jump across a protected 3x3 platform edge."""
    cx, cy = 2*x+1, 2*y+1
    differences = []
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        for offset in (-1, 0, 1):
            ox, oy = cx+dx+(offset if dy else 0), cy+dy+(offset if dx else 0)
            ix, iy = ox-int(np.sign(dx)), oy-int(np.sign(dy))
            if (0 <= oy < values.shape[0] and 0 <= ox < values.shape[1]
                    and land[oy, ox] and land[iy, ix]):
                differences.append(abs(float(values[oy, ox])-float(values[iy, ix])))
    return max(differences, default=0.)


def audit(source, candidate):
    receipt, build = s.c.metadata(source)
    manifest = json.loads((candidate/'CANDIDATE.json').read_text())
    expected = dict(build['native_data'])
    for name, item in manifest['maps'].items():
        expected['world/maps/base/'+name] = {'bytes': item['bytes'], 'sha256': item['after_sha256']}
    actual = {p.relative_to(candidate/'data').as_posix():
              {'bytes': p.stat().st_size, 'sha256': s.c.sha(p)}
              for p in (candidate/'data').rglob('*') if p.is_file()}
    if actual != expected:
        raise ValueError('Candidate native inventory differs from its baseline-plus-three-raster receipt')
    method = source/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
    if s.c.sha(method) != receipt['method_archive_sha256']:
        raise ValueError('Method archive identity differs')
    with zipfile.ZipFile(method) as archive:
        raw = archive.read(SPARSE_PATH)
        if hashlib.sha256(raw).hexdigest() != SPARSE_SHA:
            raise ValueError('Cropped sparse-feature ledger differs')
        sparse = json.loads(raw)
        coarse = np.load(io.BytesIO(archive.read('grid/elevation-metres.npy')), allow_pickle=False)
    regions = s.c.rgb(source/s.BASE/'map_regions.tga')
    features = s.c.rgb(candidate/s.BASE/'map_features.tga')
    land = ~np.all(regions == [41, 140, 233], axis=2)
    shape = (2*land.shape[0]+1, 2*land.shape[1]+1)
    before, after = hgt(source, shape), hgt(candidate, shape)
    centre_before, centre_after = before[1::2, 1::2], after[1::2, 1::2]
    physical_land = after > 0
    coast_distance = ndi.distance_transform_edt(land)
    towns = np.all(regions == 0, axis=2)
    ports = np.all(regions == 255, axis=2)
    sparse_protected = ndi.binary_dilation(towns, structure=np.ones((3, 3), bool)) | ports
    rows, target_sets = [], {kind: set() for kind in COLOURS}
    for row in sparse['points']:
        if row['disposition'] != 'retained_relocated':
            continue
        kind = row['source_type']; x, y = row['target_image_xy']
        target_sets[kind].add((x, y))
        diagnostic = {'kind': kind, 'source_component': row['source_component'],
            'reference': row.get('physical_reference'), 'image_xy': [x, y],
            'game_xy': [x, land.shape[0]-1-y], 'reference_url': row.get('source_url'),
            'source_raw_height_metres': float(coarse[y, x]),
            'baseline_encoded_height_metres': float(centre_before[y, x]),
            'candidate_encoded_height_metres': float(centre_after[y, x]),
            'source_raw_5x5_land_relief_metres': local_relief(coarse, land, x, y),
            'baseline_encoded_5x5_land_relief_metres': local_relief(centre_before, land, x, y),
            'candidate_encoded_5x5_land_relief_metres': local_relief(centre_after, land, x, y),
            'distance_to_water_region_tiles': float(coast_distance[y, x]),
            'exact_RGB_and_land_and_marker_exclusion': bool(np.array_equal(features[y, x], COLOURS[kind])
                and land[y, x] and physical_land[2*y+1, 2*x+1] and not sparse_protected[y, x])}
        if kind == 'cliff_yellow':
            for stage in ('source_raw', 'baseline_encoded', 'candidate_encoded'):
                diagnostic[stage+'_provisional_relief_support'] = cliff_supported(
                    diagnostic[stage+'_5x5_land_relief_metres'], coast_distance[y, x])
        rows.append(diagnostic)
    feature_sets = {kind: {(int(x), int(y)) for y, x in np.argwhere(np.all(features == colour, axis=2))}
                    for kind, colour in COLOURS.items()}
    platform_rows = []
    all_platforms_exact = True
    for y, x in np.argwhere(towns | ports):
        x, y = int(x), int(y)
        sl = (slice(2*y, 2*y+3), slice(2*x, 2*x+3))
        exact = bool(np.array_equal(before[sl], after[sl]))
        all_platforms_exact &= exact
        old_edge = platform_edge(before, physical_land, x, y)
        new_edge = platform_edge(after, physical_land, x, y)
        if old_edge != new_edge:
            platform_rows.append({'kind': 'town' if towns[y, x] else 'port', 'image_xy': [x, y],
                'protected_3x3_physical_nodes_exact': exact,
                'baseline_maximum_adjacent_land_edge_jump_metres': old_edge,
                'candidate_maximum_adjacent_land_edge_jump_metres': new_edge,
                'change_metres': new_edge-old_edge})
    platform_rows.sort(key=lambda row: row['change_metres'], reverse=True)
    cliffs = [row for row in rows if row['kind'] == 'cliff_yellow']
    checks = {
        'baseline_method_archive_and_candidate_native_inventory_exact': True,
        'feature_raster_unchanged_from_baseline': s.c.sha(source/s.BASE/'map_features.tga') == s.c.sha(candidate/s.BASE/'map_features.tga'),
        'cropped_sparse_ledger_76_retained_targets_match_all_11_red_and_65_yellow_pixels':
            feature_sets == target_sets and len(rows) == 76 and len(target_sets['volcano_red']) == 11 and len(target_sets['cliff_yellow']) == 65,
        'all_retained_sparse_targets_land_positive_exact_RGB_and_avoid_protected_objects':
            all(row['exact_RGB_and_land_and_marker_exclusion'] for row in rows),
        'all_2469_town_port_3x3_physical_platforms_exact':
            int(towns.sum()) == 1844 and int(ports.sum()) == 625 and all_platforms_exact,
        'prior_accepted_river_source_fix_unchanged': bool(np.array_equal(features[1021, 3478], [255, 255, 255])),
    }
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'baseline_commit': receipt['baseline_commit'], 'candidate_manifest_sha256': s.c.sha(candidate/'CANDIDATE.json'),
        'candidate_id': manifest.get('id', manifest.get('candidate_id')),
        'method_archive_sha256': receipt['method_archive_sha256'],
        'sparse_cropped_ledger': {'path': SPARSE_PATH, 'sha256': SPARSE_SHA},
        'features_sha256': s.c.sha(candidate/s.BASE/'map_features.tga'),
        'cliff_diagnostics': {'retained': len(cliffs),
            'raw_source_support': sum(row['source_raw_provisional_relief_support'] for row in cliffs),
            'baseline_encoded_support': sum(row['baseline_encoded_provisional_relief_support'] for row in cliffs),
            'candidate_encoded_support': sum(row['candidate_encoded_provisional_relief_support'] for row in cliffs),
            'lost_encoded_support': [row['image_xy'] for row in cliffs if row['baseline_encoded_provisional_relief_support'] and not row['candidate_encoded_provisional_relief_support']]},
        'sparse_features': rows,
        'platform_edge_diagnostics': {'platforms_checked': 2469, 'changed_edges': len(platform_rows),
            'increased_edges': sum(row['change_metres'] > 0 for row in platform_rows),
            'decreased_edges': sum(row['change_metres'] < 0 for row in platform_rows), 'rows': platform_rows},
        'limitations': ['The archived cliff rule is a provisional land-relief scaffold, not a surveyed vertical cliff or medieval passability claim.',
            'Encoded-height relief includes the existing approximately 37.30m land quantization; a threshold disagreement does not itself justify adding, moving or removing a feature.',
            'Platform preservation proves exact protected node heights; edge jumps are diagnostics only and do not establish engine movement, terrain rendering or settlement/port access.',
            'Volcano pixels represent landforms, not dated eruption claims. A reference summit elevation is not the sampled native-node height.'],
        'native_files_modified': False, 'native_runtime_tested': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=s.ROOT)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.source.resolve(), args.candidate.resolve())
    s.c.dump(args.output, result)
    print(json.dumps({key: result[key] for key in ('status', 'checks', 'cliff_diagnostics')}, indent=2))
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
