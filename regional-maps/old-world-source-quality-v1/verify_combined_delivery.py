"""Independently consume the fixed four-map combined packet on fresh614 source."""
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
MANIFEST_SHA = '4dbfbb3ef9185d03d24a142663ce11739d43c4997ef2f73b6d201606a6f727fb'
QUALITY_SHA = '369da970353c5065e6ec6751d2d6f94654b5b931cc4726ae56ed2d97cc6dc417'
FEATURE_SHA = '932112e7c575fef5831515e0d37a85b8c1d580b6429a89178ce9e0d4c0184cbf'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root):
    return {path.relative_to(root/'data').as_posix(): {'bytes': path.stat().st_size, 'sha256': sha(path)}
            for path in (root/'data').rglob('*') if path.is_file()}


def consume(source, packet, temporary_root):
    receipt = json.loads(packet.with_suffix('.zip.receipt.json').read_text())
    qm_path = source/'regional-maps/old-world-source-quality-v1/evidence/CANDIDATE.json'
    fm_path = source/'regional-maps/old-world-feature-v1/increments/F03-two-reference-rhone/evidence/CANDIDATE.json'
    qm, fm = (json.loads(path.read_text()) for path in (qm_path, fm_path))
    published = json.loads((source/'CURRENT-BUILD.json').read_text())
    checks = {'exact_packet_hash': sha(packet) == receipt['sha256'],
        'exact_pinned_C07_and_F03_input_manifests': sha(qm_path) == QUALITY_SHA and sha(fm_path) == FEATURE_SHA,
        'exact_published_metadata_and_all391_qualified_source_files': sha(source/'CURRENT-BUILD.json') == qm['baseline_build_sha256'] == fm['baseline_build_sha256'] and inventory(source) == published['native_data'] and len(published['native_data']) == 391}
    if not all(checks.values()):
        raise ValueError('Wrong qualified source, input evidence or packet')
    # Reuse the separate reviewer's byte-layout and cardinal-geometry methods;
    # neither producer nor routing implementation is imported by this consumer.
    spec = importlib.util.spec_from_file_location('independent_f03_delivery_methods', source/'regional-maps/old-world-feature-v1/verify_f02_delivery.py')
    independent = importlib.util.module_from_spec(spec); spec.loader.exec_module(independent)
    with tempfile.TemporaryDirectory(prefix='dlva-combined-independent-consumer-', dir=temporary_root) as temporary:
        fresh = Path(temporary)
        shutil.copytree(source/'data', fresh/'data'); shutil.copytree(source/'validation', fresh/'validation')
        for name in ('CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
                     'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png'):
            shutil.copyfile(source/name, fresh/name)
        maps = dict(qm['maps']); maps['map_features.tga'] = fm['maps']['map_features.tga']
        with zipfile.ZipFile(packet) as archive:
            required = {(BASE/name).as_posix() for name in maps} | {'CANDIDATE.json'}
            checks['exact_five_members_and_CRC'] = len(archive.namelist()) == 5 and set(archive.namelist()) == required and archive.testzip() is None
            if not checks['exact_five_members_and_CRC']:
                raise ValueError('Unexpected combined packet members')
            archive.extractall(fresh)
        manifest = json.loads((fresh/'CANDIDATE.json').read_text())
        checks['exact_pinned_combined_manifest'] = sha(fresh/'CANDIDATE.json') == MANIFEST_SHA
        if not checks['exact_pinned_combined_manifest']:
            raise ValueError('This reviewer is scoped to the fixed combined delivery')
        expected = dict(published['native_data'])
        for name, row in maps.items():
            expected['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
        checks['fresh614_plus_four_map_packet_matches_all391_exact_native_files'] = inventory(fresh) == expected
        checks['all_four_result_map_hashes_match_their_independently_pinned_inputs'] = all(sha(fresh/BASE/name) == row['after_sha256'] == manifest['maps'][name]['after_sha256'] for name, row in maps.items())
        old = independent.decode_tga(source/BASE/'map_features.tga')
        pixels = independent.decode_tga(fresh/BASE/'map_features.tga')
        changed = np.any(old != pixels, axis=2)
        new_blue = np.all(pixels == [0, 0, 255], axis=2) & ~np.all(old == [0, 0, 255], axis=2)
        removed_blue = np.all(old == [0, 0, 255], axis=2) & ~np.all(pixels == [0, 0, 255], axis=2)
        checks['native_TGA_reader_sees_exact4_blue_black_feature_changes'] = (int(changed.sum()) == 4
            and int(new_blue.sum()) == int(removed_blue.sum()) == 2
            and bool(np.all(new_blue | removed_blue | ~changed)) and bool(np.all(old[new_blue] == 0)) and bool(np.all(pixels[removed_blue] == 0)))
        regions = independent.decode_tga(source/BASE/'map_regions.tga')
        markers = np.all(regions == 0, axis=2) | np.all(regions == 255, axis=2)
        nonblue = np.any(old != 0, axis=2) & ~np.all(old == [0, 0, 255], axis=2)
        checks['all_nonblue_sources_fords_crossings_and_town_port_features_exact'] = bool(np.array_equal(pixels[markers | nonblue], old[markers | nonblue]))
        geometry = json.loads((fm_path.parent/'geometry-review.json').read_text())['source_curve_coverage']
        points = np.asarray(geometry['sample_points_microtiles'], dtype='int64')
        before = independent.independent_coverage(points, independent.independent_path(old), 1817)
        after = independent.independent_coverage(points, independent.independent_path(pixels), 1817)
        checks['independent_cardinal_geometry_reproduces_all1817_exact_source_coverage_pairs'] = before == list(map(int, geometry['before_squared_fixed_units'])) and after == list(map(int, geometry['after_squared_fixed_units']))
        checks['all1817_samples_of_both_sources_keep_nonworsening_original_coverage'] = geometry['separate_reference_sample_counts'] == [1284, 533] and all(b <= a for a, b in zip(before, after))
        current_hgt = np.memmap(fresh/BASE/'map_heights.hgt', mode='r', offset=8, dtype='<u4', shape=(4081, 8161))[::-1]
        baseline_hgt = np.memmap(source/BASE/'map_heights.hgt', mode='r', offset=8, dtype='<u4', shape=(4081, 8161))[::-1]
        checks['explicit_Carpathian_node_restored_to_exact_qualified_HGT_float_bits'] = int(current_hgt[1228, 6278]) == int(baseline_hgt[1228, 6278])
        for row in reversed(manifest['feature_refinement_chain']):
            relative = Path(row['delta_path'])
            if relative.is_absolute() or '..' in relative.parts or sha(source/relative) != row['delta_sha256']:
                raise ValueError('Feature reversal source differs')
            with np.load(source/relative, allow_pickle=False) as delta:
                x1, y1, x2, y2 = map(int, delta['box'])
                if not np.array_equal(pixels[y1:y2, x1:x2], delta['after']):
                    raise ValueError('Wrong feature reversal order')
                pixels[y1:y2, x1:x2] = delta['before']
            checks[row['id']+'_independent_reversal_restores_exact_named_parent'] = hashlib.sha256(independent.encode_tga(pixels)).hexdigest() == row['before_feature_sha256']
        checks['three_feature_reversals_reconstruct_exact_qualified_native_feature_file'] = hashlib.sha256(independent.encode_tga(pixels)).hexdigest() == sha(source/BASE/'map_features.tga')
        checks['source_exclusion_and_Swiss_attribution_exactly_retained'] = manifest['source_quality_exclusions'] == qm['source_quality_exclusions'] and manifest['source_attributions'] == ['\u00a9swisstopo']
        checks['native_holds_and_promotion_block_remain_explicit'] = (manifest.get('native_runtime_tested') is False
            and manifest.get('promotable') is False and manifest.get('native_access_hold') == qm['native_access_hold'] == fm['native_access_hold']
            and len(manifest['open_native_review_gates']) == 3)
        sys.path.insert(0, str(source/'tools'))
        from audit_physical_refinement import audit
        physical = audit(fresh)
        checks['freshly_extracted_combination_passes_all16_physical_checks'] = physical['status'] == 'PASS'
        del current_hgt, baseline_hgt
    checks = {key: bool(value) for key, value in checks.items()}
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'candidate_manifest_sha256': MANIFEST_SHA, 'packet_sha256': sha(packet),
        'baseline_commit': qm['baseline_commit'], 'physical': physical,
        'promotable': False, 'native_runtime_tested': False, 'native_access_hold': manifest['native_access_hold']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--packet', type=Path, default=HERE/'evidence/combined-C07-F03/DLVA-C07-F03-combined-source-review.zip')
    parser.add_argument('--temporary-root', type=Path, default=Path('/tmp'))
    args = parser.parse_args()
    result = consume(args.source.resolve(), args.packet.resolve(), args.temporary_root.resolve())
    (args.packet.resolve().parent/'independent-fresh-consumer-validation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    if result['status'] != 'PASS': raise SystemExit(1)
