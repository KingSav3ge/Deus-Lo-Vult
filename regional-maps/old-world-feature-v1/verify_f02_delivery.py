"""Independently consume pinned F02 on C06 and reverse both feature deltas.

This consumer does not import the producer or routing implementation. It parses
native TGA bytes directly and treats the two-member ZIP as a cumulative overlay.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import struct
import sys
import tempfile
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
BASE = Path('data/world/maps/base')
CONTROL_SHA = '5c34e7199f4f86cde897b060c3edcd51acaeff973012b232b811836c40a2ced1'
FEATURE_SHA = '6e9ae334ac06a75812eb06ee6cf1512b1970c9cd6439d4c9d4d6926023e54605'
F01_SHA = 'f4a1dc6da339268db9cf9ee8986245adb8335647cc1b4041a5300668747d52d9'
ORIGINAL_SHA = '801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root):
    return {path.relative_to(root/'data').as_posix():
            {'bytes': path.stat().st_size, 'sha256': sha(path)}
            for path in (root/'data').rglob('*') if path.is_file()}


def decode_tga(path):
    raw = path.read_bytes()
    head = struct.unpack('<BBBHHBHHHHBB', raw[:18])
    width, height = head[8:10]
    if head != (0, 0, 2, 0, 0, 0, 0, 0, width, height, 24, 0):
        raise ValueError('Expected exact uncompressed bottom-up RGB24 TGA')
    size = width*height*3
    if raw[18+size:] != b'\0'*8+b'TRUEVISION-XFILE.\0':
        raise ValueError('Unexpected TGA footer or data length')
    return np.frombuffer(raw[18:18+size], dtype='uint8').reshape(height, width, 3)[::-1, :, ::-1].copy()


def encode_tga(pixels):
    return (struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0,
                        pixels.shape[1], pixels.shape[0], 24, 0)
            + pixels[::-1, :, ::-1].tobytes()+b'\0'*8+b'TRUEVISION-XFILE.\0')


def independent_path(pixels):
    anchor = (2990, 687)
    path, seen, previous = [], set(), None
    point = anchor
    while point is not None:
        if point in seen:
            raise ValueError('River component has a cycle')
        path.append(point); seen.add(point)
        x, y = point
        choices = [(xx, yy) for xx, yy in ((x-1, y), (x+1, y), (x, y-1), (x, y+1))
                   if (xx, yy) != previous and 0 <= xx < pixels.shape[1] and 0 <= yy < pixels.shape[0]
                   and tuple(pixels[yy, xx]) in ((0, 0, 255), (0, 255, 255), (255, 255, 255))]
        if len(choices) > 1:
            raise ValueError('Expected the pinned unbranched component')
        previous, point = point, choices[0] if choices else None
    if tuple(pixels[anchor[1], anchor[0]]) != (255, 255, 255):
        raise ValueError('Original white source anchor differs')
    return np.asarray(path, dtype='int64')*1000000


def independent_coverage(points, path, expected_samples=1284):
    if (points.shape != (expected_samples, 2) or not np.all(points >= [2963500000, 682500000])
            or not np.all(points <= [2994500000, 698500000])):
        raise ValueError('Coverage samples differ from the bounded fixed source frame')
    a, b = path[:-1], path[1:]
    if not np.all(np.sum(np.abs(b-a), axis=1) == 1000000):
        raise ValueError('Native path edges must be cardinal one-tile steps')
    # Differences are below32million in this pinned box; squared int64 terms
    # cannot overflow. This uses axis-aligned rectangles, no producer geometry.
    low, high = np.minimum(a, b), np.maximum(a, b)
    delta = np.maximum(np.maximum(low[None, :, :]-points[:, None, :],
                                  points[:, None, :]-high[None, :, :]), 0)
    return np.min(np.sum(delta*delta, axis=2), axis=1).tolist()


def consume(source, control, packet, temporary_root):
    evidence = packet.parent
    receipt = json.loads(packet.with_suffix('.zip.receipt.json').read_text())
    parent_inventory = inventory(control)
    control_manifest = json.loads((control/'CANDIDATE.json').read_text())
    expected_parent = dict(json.loads((source/'CURRENT-BUILD.json').read_text())['native_data'])
    for name, row in control_manifest['maps'].items():
        expected_parent['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
    checks = {
        'exact_packet_hash': sha(packet) == receipt['sha256'],
        'exact_pinned_C06_control_manifest': sha(control/'CANDIDATE.json') == receipt['terrain_control_manifest_sha256'] == CONTROL_SHA,
        'exact_source_build_metadata': sha(source/'CURRENT-BUILD.json') == control_manifest['baseline_build_sha256'],
        'all_391_control_files_match_published_baseline_plus_three_terrain_rasters': len(parent_inventory) == 391 and parent_inventory == expected_parent,
    }
    if not all(checks.values()):
        raise ValueError('Wrong or modified published source / terrain control')
    with tempfile.TemporaryDirectory(prefix='dlva-f02-independent-consumer-', dir=temporary_root) as temporary:
        fresh = Path(temporary)
        shutil.copytree(control/'data', fresh/'data')
        shutil.copytree(control/'validation', fresh/'validation')
        for name in ('CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
                     'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png'):
            shutil.copyfile(control/name, fresh/name)
        with zipfile.ZipFile(packet) as archive:
            checks['exact_two_members_and_CRC'] = (set(archive.namelist()) == {(BASE/'map_features.tga').as_posix(), 'CANDIDATE.json'}
                                                    and len(archive.namelist()) == 2 and archive.testzip() is None)
            if not checks['exact_two_members_and_CRC']:
                raise ValueError('Unexpected overlay members')
            archive.extractall(fresh)
        manifest = json.loads((fresh/'CANDIDATE.json').read_text())
        if (manifest['id'] != 'F02-upper-rhone-swiss'
                or [row['id'] for row in manifest['feature_refinement_chain']] != ['F01-upper-rhone', 'F02-upper-rhone-swiss']):
            raise ValueError('Consumer is scoped to the exact F02 cumulative overlay')
        checks['packet_manifest_matches_frozen_evidence'] = sha(fresh/'CANDIDATE.json') == sha(evidence/'CANDIDATE.json')
        actual = inventory(fresh)
        checks['all_390_nonfeature_files_exact_to_C06'] = (len(actual) == 391 and all(
            value == parent_inventory[name] for name, value in actual.items() if name != 'world/maps/base/map_features.tga'))
        checks['exact_four_cumulative_map_hashes'] = all(sha(fresh/BASE/name) == row['after_sha256'] for name, row in manifest['maps'].items())
        checks['pinned_F02_native_feature_hash'] = sha(fresh/BASE/'map_features.tga') == FEATURE_SHA
        old = decode_tga(control/BASE/'map_features.tga')
        pixels = decode_tga(fresh/BASE/'map_features.tga')
        changed = np.any(pixels != old, axis=2)
        new_blue = np.all(pixels == [0, 0, 255], axis=2) & ~np.all(old == [0, 0, 255], axis=2)
        removed_blue = np.all(old == [0, 0, 255], axis=2) & ~np.all(pixels == [0, 0, 255], axis=2)
        checks['independent_TGA_reader_sees_12_blue_black_changes'] = (int(changed.sum()) == 12
            and bool(np.all(new_blue | removed_blue | ~changed))
            and bool(np.all(old[new_blue] == 0)) and bool(np.all(pixels[removed_blue] == 0)))
        nonblue = np.any(old != 0, axis=2) & ~np.all(old == [0, 0, 255], axis=2)
        regions = decode_tga(control/BASE/'map_regions.tga')
        markers = np.all(regions == 0, axis=2) | np.all(regions == 255, axis=2)
        checks['every_nonblue_and_town_port_feature_exact'] = bool(np.array_equal(pixels[nonblue | markers], old[nonblue | markers]))
        spec_path = evidence.parent/'inputs/sources.json'
        source_spec = json.loads(spec_path.read_text())
        coverage = json.loads((evidence/'geometry-review.json').read_text())['source_curve_coverage']
        points = np.asarray(coverage['sample_points_microtiles'], dtype='int64')
        before_squared = independent_coverage(points, independent_path(old))
        after_squared = independent_coverage(points, independent_path(pixels))
        checks['source_receipt_pins_original_control_coverage_policy'] = (sha(spec_path) == manifest['source_receipt_sha256']
            and source_spec['source_curve_coverage_policy'] == {'mode': 'bounded-exact-pointwise-c06-v1',
                'control_feature_sha256': ORIGINAL_SHA, 'sampling_step_fixed_units': 50000,
                'sampling_cover_bound_fixed_units': 40000})
        checks['independent_cardinal_geometry_reproduces_all_1284_exact_coverage_pairs'] = (
            before_squared == list(map(int, coverage['before_squared_fixed_units']))
            and after_squared == list(map(int, coverage['after_squared_fixed_units'])))
        checks['every_primary_sample_retains_or_improves_original_C06_coverage'] = all(b <= a for a, b in zip(before_squared, after_squared))
        for row, expected_hash in zip(reversed(manifest['feature_refinement_chain']), (F01_SHA, ORIGINAL_SHA)):
            relative = Path(row['delta_path'])
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError('Delta path leaves source repository')
            delta = source/relative
            if sha(delta) != row['delta_sha256']:
                raise ValueError('Delta checksum differs')
            with np.load(delta, allow_pickle=False) as patch:
                x1, y1, x2, y2 = map(int, patch['box'])
                if not np.array_equal(pixels[y1:y2, x1:x2], patch['after']):
                    raise ValueError('Feature delta order differs')
                if row['id'] == 'F02-upper-rhone-swiss':
                    checks['F02_increment_changes_exactly_eight_pixels'] = int(np.any(patch['before'] != patch['after'], axis=2).sum()) == 8
                pixels[y1:y2, x1:x2] = patch['before']
            checks[row['id']+'_reverses_to_exact_named_parent'] = hashlib.sha256(encode_tga(pixels)).hexdigest() == row['before_feature_sha256'] == expected_hash
        checks['independent_two_delta_reversal_restores_exact_C06_feature_RGB'] = bool(np.array_equal(pixels, old))
        checks['independent_TGA_encoding_restores_original_native_file'] = hashlib.sha256(encode_tga(pixels)).hexdigest() == sha(control/BASE/'map_features.tga') == ORIGINAL_SHA
        checks['Swiss_credit_and_inherited_source_quality_hold_present'] = (manifest.get('source_attributions') == ['\u00a9swisstopo']
            and manifest.get('source_quality_holds') == ['C06-Carpathian-isolated-zoom7-source-spike'])
        checks['native_claim_remains_false_and_both_native_holds_explicit'] = (manifest.get('native_runtime_tested') is False
            and 'Chur' in manifest.get('native_access_hold', '') and 'river-centre' in manifest['native_access_hold'])
        sys.path.insert(0, str(source/'tools'))
        from audit_physical_refinement import audit
        physical = audit(fresh)
        checks['fresh_overlay_passes_all_16_physical_checks'] = physical['status'] == 'PASS'
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
            'candidate_id': manifest['id'], 'packet_sha256': sha(packet),
            'candidate_manifest_sha256': sha(evidence/'CANDIDATE.json'),
            'source_baseline_commit': manifest['baseline_commit'], 'terrain_control_commit': manifest['terrain_control_commit'],
            'cumulative_feature_pixels_changed': int(changed.sum()), 'new_blue': int(new_blue.sum()),
            'removed_blue': int(removed_blue.sum()), 'physical': physical,
            'native_runtime_tested': False, 'native_holds': manifest['native_access_hold']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=HERE.parents[1])
    parser.add_argument('--terrain-control', type=Path, required=True)
    parser.add_argument('--packet', type=Path, default=HERE/'increments/F02-upper-rhone-swiss/evidence/DLVA-F02-upper-rhone-swiss-feature-overlay.zip')
    parser.add_argument('--temporary-root', type=Path, default=Path('/tmp'))
    args = parser.parse_args()
    result = consume(args.source.resolve(), args.terrain_control.resolve(), args.packet.resolve(), args.temporary_root.resolve())
    (args.packet.resolve().parent/'independent-fresh-consumer-validation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    if result['status'] != 'PASS':
        raise SystemExit(1)
