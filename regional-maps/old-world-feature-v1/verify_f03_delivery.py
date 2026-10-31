"""Independently consume pinned F03, both reference sets and all three reversals."""
import argparse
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
CONTROL_SHA = '5c34e7199f4f86cde897b060c3edcd51acaeff973012b232b811836c40a2ced1'
MANIFEST_SHA = '932112e7c575fef5831515e0d37a85b8c1d580b6429a89178ce9e0d4c0184cbf'
FEATURE_SHA = '5b3bf2241d6fa53228a60a19d13ddfb33faf91506d0e1f16cda31406f91b78d6'
ORIGINAL_SHA = '801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root):
    return {path.relative_to(root/'data').as_posix(): {'bytes': path.stat().st_size, 'sha256': sha(path)}
            for path in (root/'data').rglob('*') if path.is_file()}


def consume(source, control, packet, temporary_root):
    evidence = packet.parent
    receipt = json.loads(packet.with_suffix('.zip.receipt.json').read_text())
    parent = json.loads((control/'CANDIDATE.json').read_text())
    published = json.loads((source/'CURRENT-BUILD.json').read_text())
    expected_parent = dict(published['native_data'])
    for name, row in parent['maps'].items():
        expected_parent['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
    checks = {'exact_packet_hash': sha(packet) == receipt['sha256'],
        'exact_pinned_C06_control_and_published_build_metadata': sha(control/'CANDIDATE.json') == CONTROL_SHA and sha(source/'CURRENT-BUILD.json') == parent['baseline_build_sha256'],
        'all391_parent_files_match_qualified_source_plus_three_C06_rasters': inventory(control) == expected_parent and len(expected_parent) == 391,
        'exact_original_qualified_native_feature_control': sha(control/BASE/'map_features.tga') == ORIGINAL_SHA}
    if not all(checks.values()):
        raise ValueError('Wrong source, exact control or F03 packet')
    spec = importlib.util.spec_from_file_location('independent_f03_byte_geometry_methods', source/'regional-maps/old-world-feature-v1/verify_f02_delivery.py')
    independent = importlib.util.module_from_spec(spec); spec.loader.exec_module(independent)
    with tempfile.TemporaryDirectory(prefix='dlva-f03-independent-consumer-', dir=temporary_root) as temporary:
        fresh = Path(temporary)
        shutil.copytree(control/'data', fresh/'data'); shutil.copytree(control/'validation', fresh/'validation')
        for name in ('CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
                     'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png'):
            shutil.copyfile(control/name, fresh/name)
        with zipfile.ZipFile(packet) as archive:
            checks['exact_two_members_and_CRC'] = len(archive.namelist()) == 2 and set(archive.namelist()) == {(BASE/'map_features.tga').as_posix(), 'CANDIDATE.json'} and archive.testzip() is None
            if not checks['exact_two_members_and_CRC']:
                raise ValueError('Unexpected F03 feature-overlay members')
            archive.extractall(fresh)
        manifest = json.loads((fresh/'CANDIDATE.json').read_text())
        if sha(fresh/'CANDIDATE.json') != MANIFEST_SHA or manifest['id'] != 'F03-two-reference-rhone':
            raise ValueError('Reviewer is scoped to the exact F03 delivery')
        checks['exact_pinned_F03_manifest_and_native_feature_file'] = sha(fresh/BASE/'map_features.tga') == FEATURE_SHA == manifest['maps']['map_features.tga']['after_sha256']
        actual = inventory(fresh)
        checks['all390_other_native_files_exact_C06_including_terrain_coasts_and_markers'] = len(actual) == 391 and all(row == expected_parent[name] for name, row in actual.items() if name != 'world/maps/base/map_features.tga')
        checks['all_four_cumulative_map_hashes_exact'] = all(sha(fresh/BASE/name) == row['after_sha256'] for name, row in manifest['maps'].items())
        old = independent.decode_tga(control/BASE/'map_features.tga')
        pixels = independent.decode_tga(fresh/BASE/'map_features.tga')
        changed = np.any(old != pixels, axis=2)
        new_blue = np.all(pixels == [0, 0, 255], axis=2) & ~np.all(old == [0, 0, 255], axis=2)
        removed_blue = np.all(old == [0, 0, 255], axis=2) & ~np.all(pixels == [0, 0, 255], axis=2)
        checks['independent_TGA_reader_sees_exactly_four_blue_black_changes'] = (int(changed.sum()) == 4
            and int(new_blue.sum()) == int(removed_blue.sum()) == 2
            and bool(np.all(new_blue | removed_blue | ~changed)) and bool(np.all(old[new_blue] == 0)) and bool(np.all(pixels[removed_blue] == 0)))
        regions = independent.decode_tga(control/BASE/'map_regions.tga')
        markers = np.all(regions == 0, axis=2) | np.all(regions == 255, axis=2)
        nonblue = np.any(old != 0, axis=2) & ~np.all(old == [0, 0, 255], axis=2)
        checks['all_nonblue_sources_fords_crossings_and_town_port_features_exact'] = bool(np.array_equal(pixels[markers | nonblue], old[markers | nonblue]))
        source_spec_path = evidence.parent/'inputs/sources.json'
        source_spec = json.loads(source_spec_path.read_text())
        secondary = source_spec['source_curve_secondary_reference']
        checks['both_source_receipts_are_exactly_pinned_to_F03_and_original_F01'] = (sha(source_spec_path) == manifest['source_receipt_sha256']
            and secondary['source_receipt_path'] == 'regional-maps/old-world-feature-v1/inputs/sources.json'
            and sha(source/secondary['source_receipt_path']) == secondary['source_receipt_sha256'] == manifest['feature_refinement_chain'][0]['source_receipt_sha256'])
        geometry = json.loads((evidence/'geometry-review.json').read_text())['source_curve_coverage']
        points = np.asarray(geometry['sample_points_microtiles'], dtype='int64')
        before = independent.independent_coverage(points, independent.independent_path(old), 1817)
        after = independent.independent_coverage(points, independent.independent_path(pixels), 1817)
        checks['separate_Swiss1284_and_NaturalEarth533_sample_sets_retained'] = geometry['separate_reference_sample_counts'] == [1284, 533]
        checks['independent_cardinal_geometry_reproduces_all1817_exact_sample_pairs'] = before == list(map(int, geometry['before_squared_fixed_units'])) and after == list(map(int, geometry['after_squared_fixed_units']))
        checks['every_sample_of_both_references_retains_or_improves_original_coverage'] = all(b <= a for a, b in zip(before, after))
        expected_parents = ['6e9ae334ac06a75812eb06ee6cf1512b1970c9cd6439d4c9d4d6926023e54605',
                            'f4a1dc6da339268db9cf9ee8986245adb8335647cc1b4041a5300668747d52d9', ORIGINAL_SHA]
        if [row['id'] for row in manifest['feature_refinement_chain']] != ['F01-upper-rhone', 'F02-upper-rhone-swiss', 'F03-two-reference-rhone']:
            raise ValueError('Wrong exact three-step feature chain')
        for row, expected_hash in zip(reversed(manifest['feature_refinement_chain']), expected_parents):
            relative = Path(row['delta_path'])
            if relative.is_absolute() or '..' in relative.parts or sha(source/relative) != row['delta_sha256']:
                raise ValueError('Feature delta source differs')
            with np.load(source/relative, allow_pickle=False) as delta:
                x1, y1, x2, y2 = map(int, delta['box'])
                if not np.array_equal(pixels[y1:y2, x1:x2], delta['after']):
                    raise ValueError('Feature delta order differs')
                pixels[y1:y2, x1:x2] = delta['before']
            checks[row['id']+'_independently_reverses_to_exact_named_parent'] = hashlib.sha256(independent.encode_tga(pixels)).hexdigest() == row['before_feature_sha256'] == expected_hash
        checks['independent_three_delta_reversal_restores_exact_original_native_RGB_and_file_hash'] = bool(np.array_equal(pixels, old)) and hashlib.sha256(independent.encode_tga(pixels)).hexdigest() == ORIGINAL_SHA
        checks['source_attribution_and_inherited_quality_hold_retained'] = manifest['source_attributions'] == ['\u00a9swisstopo'] and manifest['source_quality_holds'] == ['C06-Carpathian-isolated-zoom7-source-spike']
        checks['native_Chur_and_river_holds_remain_explicit_without_runtime_claim'] = manifest.get('native_runtime_tested') is False and 'Chur' in manifest['native_access_hold'] and 'river-centre' in manifest['native_access_hold']
        sys.path.insert(0, str(source/'tools'))
        from audit_physical_refinement import audit
        physical = audit(fresh)
        checks['freshly_extracted_overlay_passes_all16_physical_checks'] = physical['status'] == 'PASS'
    checks = {key: bool(value) for key, value in checks.items()}
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks, 'id': manifest['id'],
        'packet_sha256': sha(packet), 'candidate_manifest_sha256': MANIFEST_SHA,
        'physical': physical, 'native_runtime_tested': False, 'native_access_hold': manifest['native_access_hold']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--terrain-control', type=Path, required=True)
    parser.add_argument('--packet', type=Path, default=HERE/'increments/F03-two-reference-rhone/evidence/DLVA-F03-two-reference-rhone-feature-overlay.zip')
    parser.add_argument('--temporary-root', type=Path, default=Path('/tmp'))
    args = parser.parse_args()
    result = consume(args.source.resolve(), args.terrain_control.resolve(), args.packet.resolve(), args.temporary_root.resolve())
    (args.packet.resolve().parent/'independent-fresh-consumer-validation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    if result['status'] != 'PASS': raise SystemExit(1)
