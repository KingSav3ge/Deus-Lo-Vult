"""Explicitly requalify fixed C07 terrain and F03 features into one review packet.

Reads exact native candidates and writes a new external output from qualified
source. This is not blind packet stacking and does not promote or run the map.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import zipfile

import numpy as np

import candidate as q

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EVIDENCE = HERE/'evidence/combined-C07-F03'
BASE = q.BASE
c = q.c
QUALITY_SHA = '369da970353c5065e6ec6751d2d6f94654b5b931cc4726ae56ed2d97cc6dc417'
FEATURE_SHA = '932112e7c575fef5831515e0d37a85b8c1d580b6429a89178ce9e0d4c0184cbf'
KIND = 'COMBINED_SOURCE_QUALITY_FEATURE_CANDIDATE'
IDENTITY = 'C07-F03-old-world-source-review'


def inputs(source, quality, feature):
    _, published = c.metadata(source)
    if c.sha(quality/'CANDIDATE.json') != QUALITY_SHA or c.sha(feature/'CANDIDATE.json') != FEATURE_SHA:
        raise ValueError('Combination requires exact pinned C07 and bend-preserving F03, not a trial or different cumulative packet')
    qm = json.loads((quality/'CANDIDATE.json').read_text())
    fm = json.loads((feature/'CANDIDATE.json').read_text())
    if qm['id'] != '07-carpathian-source-withhold' or fm['id'] != 'F03-two-reference-rhone':
        raise ValueError('Candidate baseline identities differ')
    if any(m['baseline_build_sha256'] != c.sha(source/'CURRENT-BUILD.json') for m in (qm, fm)):
        raise ValueError('Both inputs must name the exact qualified published source')
    for root, manifest in ((quality, qm), (feature, fm)):
        expected = dict(published['native_data'])
        for name, row in manifest['maps'].items():
            if row['before_sha256'] != c.sha(source/BASE/name):
                raise ValueError('Input map does not share the qualified original native control')
            expected['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
        if len(expected) != 391 or q.inventory(root) != expected:
            raise ValueError('Input candidate native inventory differs')
        if manifest.get('native_runtime_tested') is not False or manifest.get('native_access_hold') != q.NATIVE_HOLD:
            raise ValueError('Input native review holds cannot be discarded')
    if (qm['parent_candidate_manifest_sha256'] != fm['terrain_control_manifest_sha256']
            or any(qm['maps'][name]['parent_sha256'] != fm['maps'][name]['after_sha256'] for name in c.CHANGED)
            or fm['maps']['map_features.tga']['before_sha256'] != c.sha(quality/BASE/'map_features.tga')):
        raise ValueError('Terrain correction and feature overlay do not share the exact C06 control')
    if qm['parent_candidate_manifest_sha256'] != q.CONTROL_SHA or fm['terrain_control_manifest_sha256'] != q.CONTROL_SHA:
        raise ValueError('Both inputs must independently name exact C06')
    if qm.get('source_quality_exclusions') != [{'source_zoom': 7, 'world_pixel_xy': [18134, 11097],
            'native_positive_support_nodes': [[6278, 1228]], 'replacement': 'exact-qualified-published-baseline-native-height',
            'raw_tile_sha256': 'b43679dafae2861877ec81afb9eb50452863e5f86f23666d465e873711276965'}]:
        raise ValueError('Explicit source exclusion differs')
    return published, qm, fm


def build(source, quality, feature, output):
    if output.exists() or source in output.parents or quality in output.parents or feature in output.parents:
        raise ValueError('Use a new external output; preserve source and both named candidates')
    published, qm, fm = inputs(source, quality, feature)
    output.mkdir(parents=True)
    shutil.copytree(source/'data', output/'data'); shutil.copytree(source/'validation', output/'validation')
    for name in ('CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
                 'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png'):
        shutil.copyfile(source/name, output/name)
    for name in c.CHANGED:
        shutil.copyfile(quality/BASE/name, output/BASE/name)
    shutil.copyfile(feature/BASE/'map_features.tga', output/BASE/'map_features.tga')
    maps = {name: {'before_sha256': c.sha(source/BASE/name), 'after_sha256': c.sha(output/BASE/name),
        'bytes': (output/BASE/name).stat().st_size} for name in sorted(set(c.CHANGED) | {'map_features.tga'})}
    manifest = {'kind': KIND, 'id': IDENTITY, 'format_version': 1, 'status': 'UNPROMOTED_COMBINED_SOURCE_REVIEW_CANDIDATE',
        'baseline_commit': qm['baseline_commit'], 'baseline_edition': qm['baseline_edition'],
        'baseline_build_sha256': qm['baseline_build_sha256'],
        'terrain_delivery_commit': 'fe753fa87cc8c73fd075d1f51eecdf1d4047f59e',
        'terrain_candidate_manifest_sha256': QUALITY_SHA, 'feature_delivery_commit': '222ab7d4f6bc6d844e314bbf5b400fc0db4d5bee',
        'feature_candidate_manifest_sha256': FEATURE_SHA, 'original_shared_C06_manifest_sha256': q.CONTROL_SHA,
        'maps': maps, 'terrain_refinement_chain': qm['refinement_chain'], 'feature_refinement_chain': fm['feature_refinement_chain'],
        'source_quality_exclusions': qm['source_quality_exclusions'],
        'inherited_source_quality_holds': fm['source_quality_holds'],
        'source_quality_hold_disposition': {'C06-Carpathian-isolated-zoom7-source-spike':
            'Fine-source contribution withheld at its sole positive-support native node; exact qualified published native baseline restored. Provider processing cause and surveyed truth remain unestablished.'},
        'source_attributions': fm['source_attributions'],
        'native_access_hold': q.NATIVE_HOLD,
        'open_native_review_gates': ['Chur protected-platform adjacent terrain/access/rendering',
            'Upper Rhone river-grid representation/terrain rendering', 'All native editor/campaign/movement/port/crossing/battle/end-turn/save-reload qualification'],
        'promotable': False, 'native_runtime_tested': False,
        'future_recipe_guard': 'Source exclusion and feature topology require explicit aware successors. Ordinary terrain sequence builders reject this combined control.',
        'packet_application': 'One full cumulative four-map source-review packet from exact published6142260. Includes terrain01–06, C07 one-node baseline fallback, and bend-preserving featuresF01–F03. Apply once to exact baseline; never stack any cumulative terrain or feature packet. Incremental historical deltas still require their named parents.',
        'published_native_current_package_and_runtime_control_unchanged': True}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    c.dump(output/'CANDIDATE.json', manifest); c.dump(EVIDENCE/'CANDIDATE.json', manifest)
    return manifest


def verify(source, quality, feature, output):
    published, qm, fm = inputs(source, quality, feature)
    manifest = json.loads((output/'CANDIDATE.json').read_text())
    expected = dict(published['native_data'])
    for name, row in manifest['maps'].items():
        expected['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
    actual = q.inventory(output)
    spec = importlib.util.spec_from_file_location('dlva_feature_combination_proof', ROOT/'regional-maps/old-world-feature-v1/candidate.py')
    f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
    feature_reversal = f.reverse_features(source, output, manifest)
    terrain_reversal = q.terrain.reverse_chain(source, output, {'refinement_chain': manifest['terrain_refinement_chain']})
    from coverage_review import bounded_reference_samples, compare
    reference_spec = ROOT/'regional-maps/old-world-feature-v1/increments/F03-two-reference-rhone/inputs/sources.json'
    reference = json.loads(reference_spec.read_text()); fixed, config = f.reference(source, reference_spec, reference)
    units = reference['reference_fixed_units_per_regional_tile']
    swiss_points = bounded_reference_samples(fixed, reference['region_box_half_open'], units, 50000)
    secondary = reference['source_curve_secondary_reference']
    secondary_path = source/secondary['source_receipt_path']
    if c.sha(secondary_path) != secondary['source_receipt_sha256']:
        raise ValueError('Original secondary Natural Earth source receipt differs')
    ne_fixed, _ = f.reference(source, secondary_path, json.loads(secondary_path.read_text()))
    ne_points = bounded_reference_samples(ne_fixed, reference['region_box_half_open'], units, 50000)
    points = sorted(set(swiss_points) | set(ne_points))
    old_path = f.component_path(c.rgb(source/BASE/'map_features.tga'), reference['source_component_anchor_image_xy'])
    new_path = f.component_path(c.rgb(output/BASE/'map_features.tga'), reference['source_component_anchor_image_xy'])
    coverage = compare(points, old_path, new_path, units, config['metres_per_projected_pixel'])
    swiss_coverage = compare(swiss_points, old_path, new_path, units, config['metres_per_projected_pixel'])
    ne_coverage = compare(ne_points, old_path, new_path, units, config['metres_per_projected_pixel'])
    current_hgt = np.memmap(output/BASE/'map_heights.hgt', mode='r', dtype='<u4', offset=8, shape=(4081, 8161))[::-1]
    feature_control_hgt = np.memmap(feature/BASE/'map_heights.hgt', mode='r', dtype='<u4', offset=8, shape=(4081, 8161))[::-1]
    baseline_hgt = np.memmap(source/BASE/'map_heights.hgt', mode='r', dtype='<u4', offset=8, shape=(4081, 8161))[::-1]
    yy, xx = np.where(current_hgt != feature_control_hgt)
    sys.path.insert(0, str(ROOT/'tools'))
    from audit_physical_refinement import audit
    from verify_runtime_map import verify as original_verify
    physical = audit(output); original = original_verify(source)
    checks = {
        'both_exact_inputs_share_published_baseline_C06_and_retained_native_holds': True,
        'combined_manifest_matches_frozen_evidence_and_exact_input_identities': c.sha(output/'CANDIDATE.json') == c.sha(EVIDENCE/'CANDIDATE.json') and manifest['terrain_candidate_manifest_sha256'] == QUALITY_SHA and manifest['feature_candidate_manifest_sha256'] == FEATURE_SHA,
        'all391_native_files_match_exact_four_map_combined_receipt': len(actual) == 391 and actual == expected,
        'all387_nonfourmap_native_files_exact_to_published_source': all(row == published['native_data'][name] for name, row in actual.items() if name not in {'world/maps/base/'+n for n in manifest['maps']}),
        'all_three_terrain_maps_exact_C07_and_feature_map_exact_F03': all(c.sha(output/BASE/name) == qm['maps'][name]['after_sha256'] for name in c.CHANGED) and c.sha(output/BASE/'map_features.tga') == fm['maps']['map_features.tga']['after_sha256'],
        'one_HGT_float_changed_from_C06_at_explicit_source_exclusion_only': list(zip(map(int, xx), map(int, yy))) == [(6278, 1228)] and current_hgt[1228, 6278] == baseline_hgt[1228, 6278],
        'Rhone_and_Chur_height_windows_exact_to_F03_control_so_native_holds_cannot_be_claimed_resolved': np.array_equal(current_hgt[1366:1399, 5928:5991], feature_control_hgt[1366:1399, 5928:5991]) and np.array_equal(current_hgt[1358:1365, 6014:6021], feature_control_hgt[1358:1365, 6014:6021]),
        'all1817_Swiss_and_NaturalEarth_samples_keep_nonworsening_original_curve_coverage': coverage['exact_pointwise_nonworsening'] and coverage['before']['samples'] == 1817 and swiss_coverage['before']['samples'] == 1284 and ne_coverage['before']['samples'] == 533 and swiss_coverage['exact_pointwise_nonworsening'] and ne_coverage['exact_pointwise_nonworsening'],
        'all_three_feature_deltas_reverse_to_exact_original_features': feature_reversal['status'] == 'PASS',
        'all_seven_terrain_deltas_reverse_to_exact_qualified_native_source': terrain_reversal['status'] == 'PASS',
        'all16_physical_topology_passage_water_marker_checks_pass': physical['status'] == 'PASS',
        'original18_plus8_qualified_source_proofs_pass': original['status'] == 'PASS',
        'source_exclusion_and_Swiss_credit_preserved': manifest.get('source_quality_exclusions') == qm['source_quality_exclusions'] and manifest.get('source_attributions') == ['\u00a9swisstopo'],
        'explicit_native_gates_block_promotion_and_runtime_claim': manifest.get('promotable') is False and manifest.get('native_runtime_tested') is False and manifest.get('native_access_hold') == q.NATIVE_HOLD and len(manifest.get('open_native_review_gates', [])) == 3,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    c.dump(EVIDENCE/'two-reference-curve-coverage.json', {'status': 'PASS' if coverage['exact_pointwise_nonworsening'] else 'FAIL',
        'union': coverage, 'Swiss': swiss_coverage, 'NaturalEarth': ne_coverage})
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'id': IDENTITY, 'candidate_manifest_sha256': c.sha(output/'CANDIDATE.json'),
        'baseline_commit': manifest['baseline_commit'], 'terrain_reversal': terrain_reversal,
        'feature_reversal': feature_reversal, 'physical': physical, 'original_chain': original,
        'promotable': False, 'native_runtime_tested': False, 'native_access_hold': q.NATIVE_HOLD}


def package(output):
    manifest = json.loads((output/'CANDIDATE.json').read_text())
    files = [BASE/name for name in sorted(manifest['maps'])]+[Path('CANDIDATE.json')]
    path = EVIDENCE/'DLVA-C07-F03-combined-source-review.zip'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for relative in files:
            archive.write(output/relative, relative.as_posix())
    with zipfile.ZipFile(path) as archive:
        checks = {'exact_five_members': set(archive.namelist()) == {p.as_posix() for p in files} and len(archive.namelist()) == 5,
            'CRC_verified': archive.testzip() is None,
            'all_member_hashes_exact': all(hashlib.sha256(archive.read(p.as_posix())).hexdigest() == c.sha(output/p) for p in files)}
    receipt = {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks, 'bytes': path.stat().st_size,
        'sha256': c.sha(path), 'application': manifest['packet_application'], 'promotable': False, 'native_runtime_tested': False}
    c.dump(path.with_suffix('.zip.receipt.json'), receipt)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'verify', 'package'))
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--terrain', type=Path, required=True)
    parser.add_argument('--features', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    args = parser.parse_args()
    source, terrain, features, output = (p.resolve() for p in (args.source, args.terrain, args.features, args.candidate))
    if args.action == 'build': result = build(source, terrain, features, output)
    elif args.action == 'verify':
        result = verify(source, terrain, features, output); c.dump(EVIDENCE/'validation.json', result)
    else: result = package(output)
    print(json.dumps(result, indent=2))
    if result.get('status') == 'FAIL': raise SystemExit(1)
