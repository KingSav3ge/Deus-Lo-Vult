"""Independently extract J04 on fresh source and prove exact retained controls."""
import argparse
from fractions import Fraction
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = Path('data/world/maps/base')
MANIFEST_SHA = 'f66b889481fa3e8492410a0414bd7f88841ff34feeece67027b378225675e299'
MAP_HASHES = {'map_heights.tga': '4e1438e4c099cebc17f71dbabd46f70e841a7805f032b920d24133245d0bc180',
    'map_heights.hgt': 'd97fbddfe77ad907208dac1cebf0efede5abb1633f982db2fb6c8b97752b1e30',
    'map_roughness.tga': '627ed8e3d0fd378f7748161b46eb41e0c40e3276395bbd54b39644725b04199f'}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root):
    return {path.relative_to(root/'data').as_posix(): {'bytes': path.stat().st_size, 'sha256': sha(path)}
            for path in (root/'data').rglob('*') if path.is_file()}


def independent_profiles(features, regions, before, after):
    """Trace unchanged cardinal feature trees with this consumer's own reader."""
    height, width = regions.shape[:2]
    river = np.any(np.all(features[..., None, :] == np.array(
        [[0, 0, 255], [0, 255, 255], [255, 255, 255]]), axis=-1), axis=-1)
    unseen = set(map(int, np.flatnonzero(river)))
    sources = set(map(int, np.flatnonzero(np.all(features == 255, axis=-1))))
    water = np.all(regions == [41, 140, 233], axis=-1).ravel()
    def adjacent(p):
        y, x = divmod(p, width)
        return [q for q, valid in ((p-1, x > 0), (p+1, x+1 < width),
            (p-width, y > 0), (p+width, y+1 < height)) if valid]
    rows = []; components = 0; ambiguous = 0
    while unseen:
        seed = min(unseen); unseen.remove(seed); group = {seed}; queue = [seed]
        for point in queue:
            for q in adjacent(point):
                if q in unseen:
                    unseen.remove(q); group.add(q); queue.append(q)
        components += 1
        roots = group & sources
        if len(roots) != 1:
            raise ValueError('Independent trace found an ambiguous source count')
        root, = roots
        graph = {p: [q for q in adjacent(p) if q in group] for p in group}
        if sum(map(len, graph.values())) != 2*(len(group)-1):
            raise ValueError('Independent trace found a non-tree component')
        exits = [p for p in group if p != root and len(graph[p]) <= 1
                 and any(water[q] for q in adjacent(p))]
        if len(exits) != 1:
            ambiguous += 1; continue
        parents = {root: None}; queue = [root]
        for p in queue:
            for q in graph[p]:
                if q not in parents:
                    parents[q] = p; queue.append(q)
        path = []; p = exits[0]
        while p is not None:
            path.append(p); p = parents[p]
        xy = np.array([divmod(p, width)[::-1] for p in path[::-1]])
        old = before[2*xy[:, 1]+1, 2*xy[:, 0]+1].view('<f4').astype('float64')
        new = after[2*xy[:, 1]+1, 2*xy[:, 0]+1].view('<f4').astype('float64')
        rows.append({'anchor_image_xy': [root % width, root // width],
            'nodes': len(path), 'changed_centres': int((old != new).sum()),
            'baseline_maximum_positive_step_metres': float(max(0, np.diff(old).max(initial=0))),
            'candidate_maximum_positive_step_metres': float(max(0, np.diff(new).max(initial=0)))})
    return {'components': components, 'ambiguous_exit_components': ambiguous,
            'profiles': sorted(rows, key=lambda row: row['anchor_image_xy'])}


def consume(source, packet, temporary_root):
    receipt = json.loads(packet.with_suffix('.zip.receipt.json').read_text())
    published = json.loads((source/'CURRENT-BUILD.json').read_text())
    checks = {'exact_packet_hash': sha(packet) == receipt['sha256'],
        'exact_qualified_build_metadata_and_all391_original_native_files': sha(source/'CURRENT-BUILD.json') == '3062e41dc69fde3f2a678f6d2f97fe0a893df5eeeea59d7a14904d93e40e5ef1' and len(published['native_data']) == 391 and inventory(source) == published['native_data']}
    if not all(checks.values()):
        raise ValueError('Wrong qualified source or conservative packet')
    helper_path = source/'regional-maps/old-world-source-quality-v1/verify_delivery.py'
    spec = importlib.util.spec_from_file_location('independent_conservative_native_byte_reader', helper_path)
    byte_reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(byte_reader)
    with tempfile.TemporaryDirectory(prefix='dlva-J04-independent-consumer-', dir=temporary_root) as temporary:
        fresh = Path(temporary)
        shutil.copytree(source/'data', fresh/'data'); shutil.copytree(source/'validation', fresh/'validation')
        for name in ('CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
                     'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png'):
            shutil.copyfile(source/name, fresh/name)
        with zipfile.ZipFile(packet) as archive:
            expected = {(BASE/name).as_posix() for name in MAP_HASHES} | {'CANDIDATE.json'}
            checks['exact_four_members_and_CRC'] = len(archive.namelist()) == 4 and set(archive.namelist()) == expected and archive.testzip() is None
            if not checks['exact_four_members_and_CRC']:
                raise ValueError('Unexpected conservative packet contents')
            archive.extractall(fresh)
        manifest = json.loads((fresh/'CANDIDATE.json').read_text())
        if sha(fresh/'CANDIDATE.json') != MANIFEST_SHA or manifest['id'] != 'J04-conservative-old-world':
            raise ValueError('Reviewer is scoped to pinned J04')
        checks['exact_pinned_manifest_and_all_three_result_map_hashes'] = all(sha(fresh/BASE/name) == value == manifest['maps'][name]['after_sha256'] for name, value in MAP_HASHES.items())
        expected = dict(published['native_data'])
        for name, row in manifest['maps'].items():
            expected['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
        actual = inventory(fresh)
        checks['fresh_source_plus_packet_matches_all391_native_files'] = actual == expected
        checks['all388_nonterrain_files_including_full_native_features_exact_to_qualified_source'] = all(row == published['native_data'][name] for name, row in actual.items() if name not in {'world/maps/base/'+n for n in MAP_HASHES})
        old_height_store, old_height = byte_reader.native_rgb(source/BASE/'map_heights.tga')
        height_store, height = byte_reader.native_rgb(fresh/BASE/'map_heights.tga')
        old_rough_store, old_rough = byte_reader.native_rgb(source/BASE/'map_roughness.tga')
        rough_store, rough = byte_reader.native_rgb(fresh/BASE/'map_roughness.tga')
        hgt = np.memmap(fresh/BASE/'map_heights.hgt', mode='r', offset=8, dtype='<u4', shape=(4081, 8161))[::-1]
        original_hgt = np.memmap(source/BASE/'map_heights.hgt', mode='r', offset=8, dtype='<u4', shape=(4081, 8161))[::-1]
        rgb_change = np.any(height != old_height, axis=2); hgt_change = hgt != original_hgt
        checks['independent_native_TGA_and_HGT_readers_agree_on_every_changed_node'] = bool(np.array_equal(rgb_change, hgt_change))
        # Derive the native quantization table from exact decimal terrain
        # limits; do not import the producer's float decoder or HGT writer.
        land_table = np.array([float(Fraction(1188909, 125)*g/255) for g in range(256)], dtype='<f4')
        water_table = np.array([float(Fraction(-390282, 125)*(255-b)/255) for b in range(256)], dtype='<f4')
        canonical = True
        for y1 in range(0, 4081, 128):
            pixels = height[y1:y1+128]
            land = (pixels[..., 0] > 0) & np.all(pixels == pixels[..., :1], axis=2)
            expected_values = water_table[pixels[..., 2]].copy()
            expected_values[land] = land_table[pixels[..., 0][land]]
            if not np.array_equal(hgt[y1:y1+128].view('<f4'), expected_values):
                canonical = False; break
        checks['all33305041_HGT_values_equal_the_independent_signed_native_TGA_quantization'] = canonical
        retained = {}
        for name, row in manifest['retained_qualified_baseline_windows'].items():
            x1, y1, x2, y2 = row['physical_box_half_open']; sl = (slice(y1, y2), slice(x1, x2))
            retained[name] = bool(np.array_equal(height[sl], old_height[sl]) and np.array_equal(rough[sl], old_rough[sl]) and np.array_equal(hgt[sl], original_hgt[sl]))
        checks['all_four_retained_control_RGB_roughness_HGT_windows_exact_baseline'] = len(retained) == 4 and all(retained.values())
        checks['Carpathian_excluded_node_exact_qualified_RGB_and_HGT_bits'] = tuple(map(int, height[1228, 6278])) == tuple(map(int, old_height[1228, 6278])) == (6, 6, 6) and int(hgt[1228, 6278]) == int(original_hgt[1228, 6278])
        checks['original_complete_feature_raster_and_prior_source_fix_exact'] = sha(fresh/BASE/'map_features.tga') == sha(source/BASE/'map_features.tga') == '801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88'
        fpath = source/'regional-maps/old-world-feature-v1/verify_f02_delivery.py'
        spec = importlib.util.spec_from_file_location('independent_conservative_river_path_reader', fpath)
        path_reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(path_reader)
        features = path_reader.decode_tga(fresh/BASE/'map_features.tga')
        xy = path_reader.independent_path(features)//1000000
        current_values = hgt[2*xy[:, 1]+1, 2*xy[:, 0]+1]
        original_values = original_hgt[2*xy[:, 1]+1, 2*xy[:, 0]+1]
        checks['all35_original_Rhone_centre_height_float_bits_exact_qualified_control'] = len(xy) == 35 and bool(np.array_equal(current_values, original_values))
        # Read region/feature layouts independently, then trace all profiles.
        region_store, native_regions = byte_reader.native_rgb(fresh/BASE/'map_regions.tga')
        feature_store, native_features = byte_reader.native_rgb(fresh/BASE/'map_features.tga')
        profiles = independent_profiles(native_features, native_regions, original_hgt, hgt)
        checks['all158_independently_traced_profile_maxima_nonincreasing'] = (
            profiles['components'] == 519 and profiles['ambiguous_exit_components'] == 361
            and len(profiles['profiles']) == 158 and all(
                row['candidate_maximum_positive_step_metres'] <= row['baseline_maximum_positive_step_metres']
                for row in profiles['profiles']))
        held = [row for row in profiles['profiles'] if row['anchor_image_xy'] in ([2806, 758], [2835, 780])]
        checks['both_held_Iberian_profile_maxima_exact_qualified_baseline'] = len(held) == 2 and all(
            row['candidate_maximum_positive_step_metres'] == row['baseline_maximum_positive_step_metres'] for row in held)
        centre_step = float(np.diff(current_values.view('<f4').astype('float64')).max())
        dx, dy = 6018, 1362
        platform_step = abs(float(hgt[dy+1, dx:dx+1].view('<f4')[0])-float(hgt[dy, dx:dx+1].view('<f4')[0]))
        plan_path = HERE/'inputs/sources.json'
        checks['source_plan_and_four_region_chain_exactly_pinned_without_Alpine_Iberian_feature_increments'] = (sha(plan_path) == manifest['source_plan_sha256']
            and [row['original_reference_id'] for row in manifest['height_refinement_chain']] == ['02-pyrenees', '03-balkans', '04-carpathians', '06-british-isles']
            and manifest['withheld_original_refinements'] == ['01-alps', '05-iberia', 'F01-upper-rhone', 'F02-upper-rhone-swiss', 'F03-two-reference-rhone'])
        checks['explicit_exclusion_ledger_preserved'] = manifest['source_quality_exclusions'][0]['native_positive_support_nodes'] == [[6278, 1228]] and manifest['source_quality_exclusions'][0]['replacement'] == 'retain-exact-qualified-published-baseline-native-height'
        checks['native_runtime_gates_stay_unrun_and_promotion_blocked'] = manifest.get('promotable') is False and manifest.get('native_runtime_tested') is False and 'unrun' in manifest['native_gate_note']
        sys.path.insert(0, str(source/'tools'))
        from audit_physical_refinement import audit
        physical = audit(fresh)
        checks['freshly_extracted_packet_passes_all16_physical_checks'] = physical['status'] == 'PASS'
        unique_height = int(rgb_change.sum()); unique_roughness = int(np.any(rough != old_rough, axis=2).sum())
        del old_height_store, old_height, height_store, height, old_rough_store, old_rough, rough_store, rough, hgt, original_hgt
    checks = {key: bool(value) for key, value in checks.items()}
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'candidate_manifest_sha256': MANIFEST_SHA, 'packet_sha256': sha(packet), 'baseline_commit': manifest['baseline_commit'],
        'retained_baseline_windows': retained, 'unique_changed_height_nodes': unique_height,
        'unique_changed_roughness_nodes': unique_roughness, 'Rhone_original_path_maximum_positive_centre_step_metres': centre_step,
        'Chur_reported_cardinal_boundary_edge_metres': platform_step, 'physical': physical,
        'independent_profile_diagnostics': profiles,
        'native_runtime_tested': False, 'promotable': False, 'native_gate_note': manifest['native_gate_note']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--packet', type=Path, default=HERE/'evidence/DLVA-J04-conservative-old-world.zip')
    parser.add_argument('--temporary-root', type=Path, default=Path('/tmp'))
    args = parser.parse_args()
    result = consume(args.source.resolve(), args.packet.resolve(), args.temporary_root.resolve())
    (args.packet.resolve().parent/'independent-fresh-consumer-validation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    if result['status'] != 'PASS': raise SystemExit(1)
