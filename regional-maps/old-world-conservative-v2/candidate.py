"""Cold rebuild four frozen regions while retaining qualified Alpine/Iberian control.

No new area, reference, river geometry or stronger platform apron is introduced.
The known Carpathian source exclusion is applied to every weight calculation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'regional-maps/old-world-physical-sequence'))
import sequence as terrain
sys.path.insert(0, str(ROOT/'regional-maps/old-world-conservative-v1'))
import importlib.util
_helper_spec = importlib.util.spec_from_file_location('qualified_conservative_v1_recipe', ROOT/'regional-maps/old-world-conservative-v1/candidate.py')
_helper = importlib.util.module_from_spec(_helper_spec); _helper_spec.loader.exec_module(_helper)
step, inventory, safe_path = _helper.step, _helper.inventory, _helper.safe_path
from policy import retain_exclusions
c = terrain.c
BASE = c.BASE
EVIDENCE = HERE/'evidence'
ORIGINAL_IDS = ['02-pyrenees', '03-balkans', '04-carpathians', '06-british-isles']


def load(source):
    specpath = HERE/'inputs/sources.json'; spec = json.loads(specpath.read_text())
    _, published = c.metadata(source)
    if (spec['id'] != 'J04-conservative-old-world' or spec['kind'] != 'CONSERVATIVE_ALPINE_IBERIAN_HOLD_SOURCE_CANDIDATE'
            or c.sha(source/'CURRENT-BUILD.json') != spec['baseline_build_sha256']
            or c.sha(terrain.V1/'inputs/projection.json') != spec['projection_sha256']):
        raise ValueError('Wrong exact baseline or conservative source plan')
    items = spec['applied_frozen_regions_in_order']
    if [item['original_id'] for item in items] != ORIGINAL_IDS or spec['withheld_original_refinements'] != [
            '01-alps', '05-iberia', 'F01-upper-rhone', 'F02-upper-rhone-swiss', 'F03-two-reference-rhone']:
        raise ValueError('Conservative plan must retain the exact four regions and withhold the Alpine/Iberian/feature increments')
    if c.sha(safe_path(source, spec['source_exclusion_policy_path'])) != spec['source_exclusion_policy_sha256']:
        raise ValueError('Explicit reviewed source exclusion policy differs')
    # Validate the exclusion even when the first applied region does not cover it.
    retain_exclusions(np.zeros((2, 2)), np.ones((2, 2)), [0, 0, 2, 2], spec['source_quality_exclusions'])
    for index, item in enumerate(items, 1):
        path = safe_path(source, item['source_receipt_path']); original = json.loads(path.read_text())
        if (c.sha(path) != item['source_receipt_sha256'] or c.sha(path.parent/'dem.npz') != item['sample_array_sha256']
                or original['sample_array_sha256'] != item['sample_array_sha256']
                or original['id'] != item['original_id'] or item['id'] != f'J{index:02d}-'+item['original_id'].split('-', 1)[1]
                or original['geographic_scope_degrees'] != item['scope'] or original['geographic_apron_degrees'] != item['apron']
                or original['baseline_build_sha256'] != spec['baseline_build_sha256']
                or original['projection_sha256'] != spec['projection_sha256']):
            raise ValueError('Frozen regional reference, scope or acquisition differs: '+item['id'])
    return spec, published


def build(source, output):
    if output.exists() or source in output.parents:
        raise ValueError('Use a new external output; preserve qualified source and prior candidates')
    spec, published = load(source)
    sys.path.insert(0, str(ROOT/'tools'))
    from audit_physical_refinement import audit
    before_physical = audit(source)
    if before_physical['status'] != 'PASS':
        raise ValueError('Original qualified geography/physical gate failed before elevation work')
    output.mkdir(parents=True)
    shutil.copytree(source/'data', output/'data'); shutil.copytree(source/'validation', output/'validation')
    for name in ('CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
                 'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png'):
        shutil.copyfile(source/name, output/name)
    heights = c.rgb(source/BASE/'map_heights.tga'); roughness = c.rgb(source/BASE/'map_roughness.tga')
    source_roughness = roughness.copy(); scopes = []; chain = []; reports = []
    EVIDENCE.mkdir(exist_ok=True)
    for item in spec['applied_frozen_regions_in_order']:
        before_maps = {name: c.sha(output/BASE/name) for name in c.CHANGED}
        r = step(source, item, scopes, heights, roughness, spec, source_roughness)
        (output/BASE/'map_heights.tga').write_bytes(c.tga_bytes(heights))
        (output/BASE/'map_roughness.tga').write_bytes(c.tga_bytes(roughness))
        temp_hgt = output/(item['id']+'.hgt.tmp')
        c.write_hgt_patch(output/BASE/'map_heights.hgt', temp_hgt, r['after'], r['box'], -3122.256, 9511.272)
        os.replace(temp_hgt, output/BASE/'map_heights.hgt')
        evidence = EVIDENCE/item['id']; evidence.mkdir(exist_ok=True)
        np.savez_compressed(evidence/'native-delta.npz', box=r['box'], height_before=r['before'],
            height_after=r['after'], roughness_before=r['roughness_before'], roughness_after=r['roughness_after'])
        entry = {'id': item['id'], 'original_reference_id': item['original_id'], 'scope': item['scope'], 'apron': item['apron'],
            'box': r['box'], 'delta_path': (evidence/'native-delta.npz').relative_to(ROOT).as_posix(),
            'delta_sha256': c.sha(evidence/'native-delta.npz'), 'source_receipt_sha256': item['source_receipt_sha256'],
            'maps': {name: {'before_sha256': before_maps[name], 'after_sha256': c.sha(output/BASE/name),
                            'bytes': (output/BASE/name).stat().st_size} for name in c.CHANGED}}
        chain.append(entry); scopes.append((item['scope'], item['apron']))
        report = {key: r[key] for key in ('quality', 'excluded_nodes_in_source_window', 'height_nodes_changed', 'roughness_nodes_changed')}
        report.update({'id': item['id'], 'original_reference_id': item['original_id'],
            'reference_arrays_unchanged': True, 'coast_platform_exclusion_and_overlap_guards_pass': True,
            'native_runtime_tested': False})
        c.dump(evidence/'step-review.json', report); reports.append(report)
        print(json.dumps({'completed': item['id'], 'height_nodes_changed': r['height_nodes_changed'],
                          'roughness_nodes_changed': r['roughness_nodes_changed']}), flush=True)
    maps = {name: {'before_sha256': c.sha(source/BASE/name), 'after_sha256': c.sha(output/BASE/name),
        'bytes': (output/BASE/name).stat().st_size} for name in c.CHANGED}
    manifest = {'kind': spec['kind'], 'id': spec['id'], 'format_version': 1,
        'status': 'UNPROMOTED_CONSERVATIVE_SOURCE_REVIEW_CANDIDATE', 'baseline_commit': spec['baseline_commit'],
        'baseline_edition': spec['baseline_edition'], 'baseline_build_sha256': spec['baseline_build_sha256'],
        'source_plan_sha256': c.sha(HERE/'inputs/sources.json'), 'maps': maps, 'height_refinement_chain': chain,
        'source_quality_exclusions': spec['source_quality_exclusions'],
        'withheld_original_refinements': spec['withheld_original_refinements'],
        'reason_for_withholding': spec['reason_for_withholding'],
        'retained_qualified_baseline_windows': spec['retained_qualified_baseline_windows'],
        'all_original_native_features_sources_fords_crossings_exact': True,
        'all_other_388_native_files_exact_to_qualified_baseline': True,
        'native_runtime_tested': False, 'promotable': False,
        'native_gate_note': 'Chur and Upper Rhone source windows, the two held Iberian worst-edge windows and original river features retain exact earlier qualified source bytes. All158 diagnostic profile maxima must also be no worse than baseline. This is a source reversion/withholding, not a native game test. All native release/access/rendering gates remain unrun; Castile remains unverified.',
        'packet_application': 'One full cumulative conservative three-terrain-map packet from exact published6142260. Rebuilds only four frozen regions without original Alpine/Iberian/feature increments and retains the one-node source exclusion. Apply once to exact baseline; never stack with C06/C07/F03/full-review or any cumulative packet. Deltas belong only to this separate J01–J04 chain.',
        'published_native_current_package_and_runtime_control_unchanged': True}
    c.dump(output/'CANDIDATE.json', manifest); c.dump(EVIDENCE/'CANDIDATE.json', manifest)
    c.dump(EVIDENCE/'step-reviews.json', reports); c.dump(EVIDENCE/'geography-before-elevation.json', before_physical)
    return manifest


def verify(source, output):
    spec, published = load(source)
    manifest = json.loads((output/'CANDIDATE.json').read_text())
    heights = c.rgb(source/BASE/'map_heights.tga'); roughness = c.rgb(source/BASE/'map_roughness.tga')
    source_roughness = roughness.copy(); scopes = []; report_rows = []
    for item in spec['applied_frozen_regions_in_order']:
        r = step(source, item, scopes, heights, roughness, spec, source_roughness)
        scopes.append((item['scope'], item['apron']))
        report_rows.append(r['quality'])
    expected = dict(published['native_data'])
    for name, row in manifest['maps'].items():
        expected['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
    actual = inventory(output)
    reports = json.loads((EVIDENCE/'step-reviews.json').read_text())
    hgt = np.memmap(output/BASE/'map_heights.hgt', mode='r', offset=8, dtype='<u4', shape=(4081, 8161))[::-1]
    original_hgt = np.memmap(source/BASE/'map_heights.hgt', mode='r', offset=8, dtype='<u4', shape=(4081, 8161))[::-1]
    current_height = c.rgb(output/BASE/'map_heights.tga'); original_height = c.rgb(source/BASE/'map_heights.tga')
    current_rough = c.rgb(output/BASE/'map_roughness.tga'); original_rough = c.rgb(source/BASE/'map_roughness.tga')
    window_checks = {}
    for name, row in spec['retained_qualified_baseline_windows'].items():
        x1, y1, x2, y2 = row['physical_box_half_open']
        sl = (slice(y1, y2), slice(x1, x2))
        window_checks[name] = bool(np.array_equal(hgt[sl], original_hgt[sl])
            and np.array_equal(current_height[sl], original_height[sl]) and np.array_equal(current_rough[sl], original_rough[sl]))
    reverse = terrain.reverse_chain(source, output, {'refinement_chain': manifest['height_refinement_chain']})
    sys.path.insert(0, str(ROOT/'tools'))
    from audit_physical_refinement import audit
    from verify_runtime_map import verify as original_verify
    physical = audit(output); original = original_verify(source)
    from audit_river_terrain import audit as river_audit
    river = river_audit(source, output)
    c.dump(EVIDENCE/'river-height-diagnostics.json', river)
    checks = {
        'exact_qualified_baseline_four_original_source_receipts_arrays_and_exclusion_policy': True,
        'manifest_matches_frozen_evidence_and_exact_source_plan': c.sha(output/'CANDIDATE.json') == c.sha(EVIDENCE/'CANDIDATE.json') and manifest['source_plan_sha256'] == c.sha(HERE/'inputs/sources.json'),
        'all391_native_files_match_exact_three_terrain_map_receipt': len(actual) == 391 and actual == expected,
        'all388_other_native_files_including_features_coasts_regions_markers_and_access_exact_to_source': all(row == published['native_data'][name] for name, row in actual.items() if name not in {'world/maps/base/'+n for n in c.CHANGED}),
        'cold_height_and_roughness_recipe_reproduces_exact_native_file_bytes': hashlib.sha256(c.tga_bytes(heights)).hexdigest() == c.sha(output/BASE/'map_heights.tga') and hashlib.sha256(c.tga_bytes(roughness)).hexdigest() == c.sha(output/BASE/'map_roughness.tga'),
        'all_four_height_quality_reports_reproduce_with_established_scalar_tolerance_only': len(reports) == len(report_rows) == 4 and all(c.measurements_agree(record['quality'], observed) for record, observed in zip(reports, report_rows)),
        'Chur_and_UpperRhone_all_three_native_terrain_windows_exact_qualified_baseline': all(window_checks.values()) and len(window_checks) == 4,
        'excluded_Carpathian_node_HGT_and_TGA_are_exact_qualified_baseline': hgt[1228, 6278] == original_hgt[1228, 6278] and np.array_equal(current_height[1228, 6278], original_height[1228, 6278]),
        'four_exact_J_chain_reversals_reconstruct_qualified_native_source': reverse['status'] == 'PASS',
        'all158_qualified_diagnostic_profile_maxima_nonincreasing': profile_gate(river),
        'all16_physical_topology_passage_water_and_marker_checks_pass': physical['status'] == 'PASS',
        'original18_plus8_qualified_source_proofs_pass': original['status'] == 'PASS',
        'Alpine_Iberian_and_feature_refinements_explicitly_withheld_without_dropping_exclusion': manifest['withheld_original_refinements'] == spec['withheld_original_refinements'] and manifest['source_quality_exclusions'] == spec['source_quality_exclusions'],
        'native_gates_remain_unrun_and_promotion_blocked': manifest.get('native_runtime_tested') is False and manifest.get('promotable') is False and 'unrun' in manifest['native_gate_note'],
    }
    checks = {key: bool(value) for key, value in checks.items()}
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'id': manifest['id'], 'candidate_manifest_sha256': c.sha(output/'CANDIDATE.json'),
        'baseline_commit': manifest['baseline_commit'], 'exact_retained_baseline_windows': window_checks,
        'reversal': reverse, 'physical': physical, 'original_chain': original,
        'river_diagnostic_counts': river['counts'],
        'native_runtime_tested': False, 'promotable': False, 'native_gate_note': manifest['native_gate_note']}


def profile_gate(report):
    """Reject increased diagnostic maxima without claiming surveyed flow."""
    rows = [row for row in report['components'] if 'candidate' in row]
    return (report['status'] == 'PASS' and len(rows) == 158
            and report['counts']['unique_tree_profiles'] == 158
            and report['counts']['components'] == 519
            and all(row['candidate']['maximum_rising_step_metres']
                    <= row['baseline']['maximum_rising_step_metres'] for row in rows))


def package(output):
    manifest = json.loads((output/'CANDIDATE.json').read_text())
    files = [BASE/name for name in c.CHANGED]+[Path('CANDIDATE.json')]
    path = EVIDENCE/'DLVA-J04-conservative-old-world.zip'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for relative in files:
            archive.write(output/relative, relative.as_posix())
    with zipfile.ZipFile(path) as archive:
        checks = {'exact_four_members': len(archive.namelist()) == 4 and set(archive.namelist()) == {p.as_posix() for p in files},
            'CRC_verified': archive.testzip() is None,
            'all_member_hashes_exact': all(hashlib.sha256(archive.read(p.as_posix())).hexdigest() == c.sha(output/p) for p in files)}
    result = {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'bytes': path.stat().st_size, 'sha256': c.sha(path), 'application': manifest['packet_application'],
        'native_runtime_tested': False, 'promotable': False}
    c.dump(path.with_suffix('.zip.receipt.json'), result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'verify', 'package'))
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--candidate', type=Path, required=True)
    args = parser.parse_args(); source, output = args.source.resolve(), args.candidate.resolve()
    if args.action == 'build': result = build(source, output)
    elif args.action == 'verify':
        result = verify(source, output); c.dump(EVIDENCE/'validation.json', result)
    else: result = package(output)
    print(json.dumps(result, indent=2))
    if result.get('status') == 'FAIL': raise SystemExit(1)
