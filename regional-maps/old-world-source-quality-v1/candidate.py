"""Restore exact qualified native height at one explicitly excluded source pixel.

All outputs are isolated review candidates. Published source, raw references,
coastlines, protected platforms, features and every roughness byte stay exact.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'regional-maps/old-world-physical-sequence'))
import sequence as terrain
from policy import flagged_pixel_evidence
from scan_source_pixel import bilinear_pixel_weight, scan
c = terrain.c
BASE = c.BASE
CONTROL_SHA = '5c34e7199f4f86cde897b060c3edcd51acaeff973012b232b811836c40a2ced1'
NATIVE_HOLD = ('Chur protected footprint is exact, but adjacent edge step447.59->745.98m needs native access review. '
               'Remaining large river-centre height steps need native rendering/representation review. '
               'No protected terrain/coast/marker constraint is relaxed.')


def inventory(root):
    return {path.relative_to(root/'data').as_posix(): {'bytes': path.stat().st_size, 'sha256': c.sha(path)}
            for path in (root/'data').rglob('*') if path.is_file()}


def inputs(source, parent):
    specpath = HERE/'inputs/sources.json'; spec = json.loads(specpath.read_text())
    _, published = c.metadata(source)
    if (c.sha(source/'CURRENT-BUILD.json') != spec['baseline_build_sha256']
            or c.sha(parent/'CANDIDATE.json') != spec['parent_candidate_manifest_sha256']):
        raise ValueError('Wrong published source or exact terrain control')
    if c.sha(parent/'CANDIDATE.json') != CONTROL_SHA or spec['parent_candidate_manifest_sha256'] != CONTROL_SHA:
        raise ValueError('Source-quality fallback requires the exact C06 control')
    control = json.loads((parent/'CANDIDATE.json').read_text())
    if control['id'] != spec['parent_candidate_id'] or len(control['refinement_chain']) != 6:
        raise ValueError('Wrong named six-step terrain parent')
    expected = dict(published['native_data'])
    for name, row in control['maps'].items():
        expected['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
    if inventory(parent) != expected or len(expected) != 391:
        raise ValueError('Control native inventory differs')
    projection = terrain.V1/'inputs/projection.json'
    original_source = terrain.HERE/'increments/04-carpathians/inputs'
    if (c.sha(projection) != spec['projection_sha256']
            or c.sha(original_source/'sources.json') != spec['original_C04_source_receipt_sha256']
            or c.sha(original_source/'dem.npz') != spec['original_C04_sample_array_sha256']):
        raise ValueError('Frozen original projection or Carpathian source differs')
    if (c.sha(HERE/'inputs/independent-raw-point-replay.json') != spec['raw_point_replay_sha256']
            or c.sha(HERE/'inputs/complete-native-grid-influence.json') != spec['complete_grid_scan_sha256']):
        raise ValueError('Independent replay or complete influence proof differs')
    if (spec['source_zoom'] != 7 or spec['source_world_pixel_xy'] != [18134, 11097]
            or spec['source_tile_path'] != 'terrarium/7/70/43.png'
            or spec['source_tile_pixel_xy'] != [214, 89] or spec['expected_RGB'] != [142, 220, 0]
            or spec['explicit_positive_support_nodes'] != [[6278, 1228]]
            or spec['positive_support_roughness_centres'] != 0
            or spec['minimum_jump_above_each_neighbour_metres'] != 3000
            or spec['maximum_eight_neighbour_range_metres'] != 100):
        raise ValueError('Explicit one-pixel source exclusion policy differs')
    verified = {}
    for row in spec['tiles']:
        relative = Path(row['path'])
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Raw tile must stay within frozen inputs')
        path = HERE/'inputs'/relative
        if (row['url'] != 'https://s3.amazonaws.com/elevation-tiles-prod/'+relative.as_posix()
                or path.stat().st_size != row['bytes'] or c.sha(path) != row['sha256']):
            raise ValueError('Pinned public raw tile differs')
        verified[row['path']] = row
    if len(verified) != 3 or set(verified) != {'terrarium/5/17/10.png', 'terrarium/7/70/43.png', 'terrarium/8/141/86.png'}:
        raise ValueError('Expected the three independent point-replay source tiles')
    with Image.open(HERE/'inputs'/spec['source_tile_path']) as image:
        if image.mode != 'RGB':
            raise ValueError('Expected native RGB Terrarium source')
        tile = np.asarray(image)
    evidence = flagged_pixel_evidence(tile, spec['source_tile_pixel_xy'], spec['expected_RGB'],
        spec['minimum_jump_above_each_neighbour_metres'], spec['maximum_eight_neighbour_range_metres'])
    frozen_scan = json.loads((HERE/'inputs/complete-native-grid-influence.json').read_text())
    if (frozen_scan['physical_nodes_scanned'] != 8161*4081
            or [row['physical_xy'] for row in frozen_scan['positive_support_nodes']] != spec['explicit_positive_support_nodes']
            or frozen_scan['positive_support_roughness_centres'] != 0):
        raise ValueError('Complete support proof does not match the explicit exclusion')
    return spec, published, control, projection, evidence


def recipe(source, parent):
    spec, published, control, projection, raw_evidence = inputs(source, parent)
    box = spec['delta_box_half_open']
    if box != [6276, 1226, 6282, 1232]:
        raise ValueError('Wrong exact physical fallback box')
    x1, y1, x2, y2 = box
    full = c.rgb(parent/BASE/'map_heights.tga')
    original = c.rgb(source/BASE/'map_heights.tga')
    before = full[y1:y2, x1:x2].copy(); after = before.copy()
    for x, y in spec['explicit_positive_support_nodes']:
        after[y-y1, x-x1] = original[y, x]
    heights, land = c.decode(before, -3122.256, 9511.272)
    restored, restored_land = c.decode(after, -3122.256, 9511.272)
    regions = c.rgb(parent/BASE/'map_regions.tga')
    protected = c.protection(regions, land, box)
    if (not np.array_equal(land, restored_land) or not np.array_equal(before[protected | ~land], after[protected | ~land])
            or int(np.any(before != after, axis=2).sum()) != 1):
        raise ValueError('Baseline fallback would change a coast, platform or more than one height node')
    x, y = spec['explicit_positive_support_nodes'][0]
    _, inland = c.decode(full[y-4:y+5, x-4:x+5], -3122.256, 9511.272)
    if not inland.all():
        raise ValueError('Explicit fallback is not outside the unchanged fixed coast bands')
    with np.load(terrain.HERE/'increments/04-carpathians/inputs/dem.npz', allow_pickle=False) as data:
        bx, by, _, _ = map(int, data['box'])
        samples = {name: float(data[name][y-by, x-bx]) for name in ('z5', 'z7', 'z8')}
    original_height = float(restored[y-y1, x-x1])
    review = {'source_policy': spec['source_data_policy'], 'physical_xy': [x, y],
        'raw_source_evidence': raw_evidence, 'frozen_zoom_samples_metres': samples,
        'candidate_C06_height_metres': float(heights[y-y1, x-x1]),
        'exact_published_baseline_restored_height_metres': original_height,
        'held_out_zoom8_used_to_select_or_fit_replacement': False,
        'roughness_centre_samples_with_positive_raw_pixel_support': 0,
        'roughness_disposition': 'Every byte retained: model samples odd/odd physical centres; no such sample has positive support from the excluded source pixel.',
        'native_access_hold': NATIVE_HOLD, 'native_runtime_tested': False}
    full[y1:y2, x1:x2] = after
    return {'spec': spec, 'published': published, 'control': control, 'projection': projection,
            'box': box, 'full': full, 'before': before, 'after': after, 'review': review}


def build(source, parent, output):
    if output.exists() or source in output.parents or parent in output.parents:
        raise ValueError('Use a new external output; preserve source, parent and prior candidates')
    r = recipe(source, parent)
    output.mkdir(parents=True)
    shutil.copytree(parent/'data', output/'data'); shutil.copytree(parent/'validation', output/'validation')
    for name in ('CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
                 'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png'):
        shutil.copyfile(parent/name, output/name)
    (output/BASE/'map_heights.tga').write_bytes(c.tga_bytes(r['full']))
    c.write_hgt_patch(parent/BASE/'map_heights.hgt', output/BASE/'map_heights.hgt', r['after'], r['box'], -3122.256, 9511.272)
    evidence = HERE/'evidence'; evidence.mkdir(exist_ok=True)
    x1, y1, x2, y2 = r['box']
    rough = c.rgb(parent/BASE/'map_roughness.tga')[y1:y2, x1:x2]
    np.savez_compressed(evidence/'native-delta.npz', box=r['box'], height_before=r['before'], height_after=r['after'],
                        roughness_before=rough, roughness_after=rough)
    maps = {name: {'before_sha256': c.sha(source/BASE/name), 'parent_sha256': c.sha(parent/BASE/name),
        'after_sha256': c.sha(output/BASE/name), 'bytes': (output/BASE/name).stat().st_size} for name in c.CHANGED}
    spec = r['spec']
    entry = {'id': spec['id'], 'title': spec['title'], 'box': r['box'],
        'delta_path': (evidence/'native-delta.npz').relative_to(ROOT).as_posix(), 'delta_sha256': c.sha(evidence/'native-delta.npz'),
        'operation': 'withhold-explicit-fine-source-pixel-and-restore-exact-qualified-native-baseline',
        'maps': {name: {'before_sha256': row['parent_sha256'], 'after_sha256': row['after_sha256'], 'bytes': row['bytes']}
                 for name, row in maps.items()}}
    manifest = {'kind': 'SOURCE_QUALITY_WITHHOLD_CANDIDATE', 'status': 'UNPROMOTED_SOURCE_REVIEW_CANDIDATE',
        'format_version': 1, 'id': spec['id'], 'index': 7,
        'baseline_commit': spec['baseline_commit'], 'baseline_edition': spec['baseline_edition'],
        'baseline_build_sha256': spec['baseline_build_sha256'], 'parent_delivery_commit': spec['parent_delivery_commit'],
        'parent_candidate_manifest_sha256': c.sha(parent/'CANDIDATE.json'), 'source_receipt_sha256': c.sha(HERE/'inputs/sources.json'),
        'maps': maps, 'refinement_chain': r['control']['refinement_chain']+[entry],
        'source_quality_exclusions': [{'source_zoom': 7, 'world_pixel_xy': [18134, 11097],
            'native_positive_support_nodes': [[6278, 1228]], 'replacement': 'exact-qualified-published-baseline-native-height',
            'raw_tile_sha256': next(row['sha256'] for row in spec['tiles'] if row['path'] == spec['source_tile_path'])}],
        'increment_height_RGB_pixels_changed': 1, 'increment_roughness_RGB_pixels_changed': 0,
        'all_other_389_native_files_exact_to_parent': True,
        'packet_application': 'Cumulative terrain packet includes all six original terrain increments plus this one-node baseline fallback. Apply once only to exact published6142260; never stack cumulative terrain packets. Incremental delta requires exactC06. FeatureF02 was built against exactC06; do not blindly stack it on this new control. Explicit combined integration/requalification is required.',
        'future_recipe_guard': 'Ordinary geographic sequence recipes reject this control until they explicitly retain the source exclusion; never silently reintroduce the flagged fine-source pixel.',
        'native_access_hold': NATIVE_HOLD, 'provider_processing_cause_or_surveyed_truth_established': False,
        'published_native_and_current_package_unchanged': True, 'native_runtime_tested': False}
    c.dump(output/'CANDIDATE.json', manifest); c.dump(evidence/'CANDIDATE.json', manifest)
    c.dump(evidence/'source-quality-review.json', r['review'])
    return manifest


def verify(source, parent, output):
    r = recipe(source, parent); evidence = HERE/'evidence'
    manifest = json.loads((output/'CANDIDATE.json').read_text())
    expected = dict(r['published']['native_data'])
    for name, row in manifest['maps'].items():
        expected['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
    actual, inherited = inventory(output), inventory(parent)
    reproduced_scan = scan(r['projection'], 7, (18134, 11097))
    scan_nodes = [row['physical_xy'] for row in reproduced_scan['positive_support_nodes']]
    before_hgt = np.memmap(parent/BASE/'map_heights.hgt', mode='r', dtype='<u4', offset=8, shape=(4081, 8161))[::-1]
    after_hgt = np.memmap(output/BASE/'map_heights.hgt', mode='r', dtype='<u4', offset=8, shape=(4081, 8161))[::-1]
    original_hgt = np.memmap(source/BASE/'map_heights.hgt', mode='r', dtype='<u4', offset=8, shape=(4081, 8161))[::-1]
    hgt_y, hgt_x = np.where(before_hgt != after_hgt)
    reversal = terrain.reverse_chain(source, output, manifest)
    sys.path.insert(0, str(ROOT/'tools'))
    from audit_physical_refinement import audit
    physical = audit(output)
    from verify_runtime_map import verify as original_verify
    original = original_verify(source)
    checks = {
        'exact_pinned_source_control_raw_tiles_projection_and_explicit_policy': True,
        'candidate_manifest_matches_frozen_evidence_and_source_receipt': c.sha(output/'CANDIDATE.json') == c.sha(evidence/'CANDIDATE.json') and manifest['source_receipt_sha256'] == c.sha(HERE/'inputs/sources.json'),
        'complete_33305041_node_source_support_scan_reproduces_one_node_and_no_roughness_centres': scan_nodes == [[6278, 1228]] and reproduced_scan['physical_nodes_scanned'] == 8161*4081 and reproduced_scan['positive_support_roughness_centres'] == 0,
        'all_391_native_files_match_exact_three_terrain_map_receipt': len(actual) == 391 and actual == expected,
        'all_389_other_files_including_roughness_features_regions_markers_and_access_exact_to_C06': all(row == inherited[name] for name, row in actual.items() if name not in ('world/maps/base/map_heights.tga', 'world/maps/base/map_heights.hgt')),
        'height_TGA_recipe_reproduces_exact_native_file': hashlib.sha256(c.tga_bytes(r['full'])).hexdigest() == c.sha(output/BASE/'map_heights.tga'),
        'exactly_one_HGT_float_changes_at_named_node': list(zip(map(int, hgt_x), map(int, hgt_y))) == [(6278, 1228)],
        'restored_HGT_float_is_bit_identical_to_qualified_published_baseline': after_hgt[1228, 6278] == original_hgt[1228, 6278],
        'all_baseline_parent_result_map_hashes_pinned': all(row['before_sha256'] == c.sha(source/BASE/name) and row['parent_sha256'] == c.sha(parent/BASE/name) for name, row in manifest['maps'].items()),
        'seven_terrain_deltas_reverse_to_exact_original_native_baseline': reversal['status'] == 'PASS',
        'all_16_physical_topology_water_passage_and_marker_checks_pass': physical['status'] == 'PASS',
        'original_18_plus_8_qualified_source_proofs_pass': original['status'] == 'PASS',
        'explicit_source_exclusion_and_future_recipe_guard_retained': manifest.get('source_quality_exclusions') == [{'source_zoom': 7, 'world_pixel_xy': [18134, 11097], 'native_positive_support_nodes': [[6278, 1228]], 'replacement': 'exact-qualified-published-baseline-native-height', 'raw_tile_sha256': 'b43679dafae2861877ec81afb9eb50452863e5f86f23666d465e873711276965'}] and manifest.get('kind') == 'SOURCE_QUALITY_WITHHOLD_CANDIDATE' and 'exclusion' in manifest.get('future_recipe_guard', ''),
        'native_Chur_and_river_holds_remain_explicit_without_runtime_claim': manifest.get('native_access_hold') == NATIVE_HOLD and manifest.get('native_runtime_tested') is False,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'id': manifest['id'], 'candidate_manifest_sha256': c.sha(output/'CANDIDATE.json'),
        'source_baseline_commit': manifest['baseline_commit'], 'parent_delivery_commit': manifest['parent_delivery_commit'],
        'complete_grid_source_support': reproduced_scan, 'reversal': reversal, 'physical': physical,
        'original_chain': original, 'native_access_hold': NATIVE_HOLD, 'native_runtime_tested': False}


def package(output):
    evidence = HERE/'evidence'; path = evidence/'DLVA-C07-carpathian-source-withhold-terrain.zip'
    files = [BASE/name for name in c.CHANGED]+[Path('CANDIDATE.json')]
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for relative in files:
            archive.write(output/relative, relative.as_posix())
    with zipfile.ZipFile(path) as archive:
        checks = {'CRC_verified': archive.testzip() is None, 'exact_four_members': set(archive.namelist()) == {p.as_posix() for p in files},
            'all_member_hashes_exact': all(hashlib.sha256(archive.read(p.as_posix())).hexdigest() == c.sha(output/p) for p in files)}
    receipt = {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'bytes': path.stat().st_size, 'sha256': c.sha(path),
        'application': json.loads((output/'CANDIDATE.json').read_text())['packet_application'], 'native_runtime_tested': False}
    c.dump(path.with_suffix('.zip.receipt.json'), receipt)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'verify', 'package'))
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--parent', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    args = parser.parse_args()
    source, parent, output = args.source.resolve(), args.parent.resolve(), args.candidate.resolve()
    if args.action == 'build': result = build(source, parent, output)
    elif args.action == 'verify':
        result = verify(source, parent, output); c.dump(HERE/'evidence/validation.json', result)
    else: result = package(output)
    print(json.dumps(result, indent=2))
    if result.get('status') == 'FAIL': raise SystemExit(1)
