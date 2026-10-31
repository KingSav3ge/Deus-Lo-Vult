"""Consume cumulative C07 on fresh614, verify one-node fallback, reverse to C06.

Uses native byte layouts and pinned hashes without importing the producer.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
BASE = Path('data/world/maps/base')
CONTROL_SHA = '5c34e7199f4f86cde897b060c3edcd51acaeff973012b232b811836c40a2ced1'
MANIFEST_SHA = '369da970353c5065e6ec6751d2d6f94654b5b931cc4726ae56ed2d97cc6dc417'
MAP_HASHES = {'map_heights.tga': '4f6beeb3458c193749aab25bb834714f01c86bc73d710e202d0c435d11763c95',
              'map_heights.hgt': '91e9d588c371e9ad78e2c97240dbd51b2eeeb90cd02175da50a222da6b4092df',
              'map_roughness.tga': 'fa74a57131ea7b613c723612f8e1cdb4d6cf929f0816beab249da56a6bcea2ff'}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root):
    return {path.relative_to(root/'data').as_posix(): {'bytes': path.stat().st_size, 'sha256': sha(path)}
            for path in (root/'data').rglob('*') if path.is_file()}


def native_rgb(path, writable=False):
    with path.open('rb') as stream:
        header = struct.unpack('<BBBHHBHHHHBB', stream.read(18))
        width, height = header[8:10]
        if header != (0, 0, 2, 0, 0, 0, 0, 0, width, height, 24, 0):
            raise ValueError('Expected original uncompressed bottom-up BGR24 layout')
        stream.seek(18+width*height*3)
        if stream.read() != b'\0'*8+b'TRUEVISION-XFILE.\0':
            raise ValueError('Unexpected native TGA length/footer')
    store = np.memmap(path, mode='r+' if writable else 'r', dtype='u1', offset=18, shape=(height, width, 3))
    return store, store[::-1, :, ::-1]


def consume(source, control, packet, temporary_root):
    receipt = json.loads(packet.with_suffix('.zip.receipt.json').read_text())
    control_manifest = json.loads((control/'CANDIDATE.json').read_text())
    published = json.loads((source/'CURRENT-BUILD.json').read_text())
    original_inventory = inventory(source)
    expected_parent = dict(published['native_data'])
    for name, row in control_manifest['maps'].items():
        expected_parent['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
    checks = {'exact_packet_hash': sha(packet) == receipt['sha256'],
        'exact_pinned_C06_parent_manifest': sha(control/'CANDIDATE.json') == CONTROL_SHA,
        'exact_qualified_source_metadata_and_all391_original_native_files': sha(source/'CURRENT-BUILD.json') == control_manifest['baseline_build_sha256'] and original_inventory == published['native_data'] and len(original_inventory) == 391,
        'all391_C06_control_files_match_exact_baseline_plus_three_rasters': inventory(control) == expected_parent}
    if not all(checks.values()):
        raise ValueError('Wrong source, control or packet')
    with tempfile.TemporaryDirectory(prefix='dlva-c07-independent-consumer-', dir=temporary_root) as temporary:
        fresh = Path(temporary)
        shutil.copytree(source/'data', fresh/'data'); shutil.copytree(source/'validation', fresh/'validation')
        for name in ('CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
                     'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png'):
            shutil.copyfile(source/name, fresh/name)
        with zipfile.ZipFile(packet) as archive:
            required = {(BASE/name).as_posix() for name in MAP_HASHES} | {'CANDIDATE.json'}
            checks['exact_four_members_and_CRC'] = len(archive.namelist()) == 4 and set(archive.namelist()) == required and archive.testzip() is None
            if not checks['exact_four_members_and_CRC']:
                raise ValueError('Unexpected cumulative terrain packet contents')
            archive.extractall(fresh)
        manifest = json.loads((fresh/'CANDIDATE.json').read_text())
        if manifest['id'] != '07-carpathian-source-withhold' or manifest['kind'] != 'SOURCE_QUALITY_WITHHOLD_CANDIDATE':
            raise ValueError('Consumer is scoped to pinned C07')
        checks['exact_pinned_C07_manifest_and_all_three_native_map_hashes'] = sha(fresh/'CANDIDATE.json') == MANIFEST_SHA and all(sha(fresh/BASE/name) == value == manifest['maps'][name]['after_sha256'] for name, value in MAP_HASHES.items())
        expected = dict(published['native_data'])
        for name, row in manifest['maps'].items():
            expected['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
        actual = inventory(fresh)
        checks['fresh614_plus_cumulative_packet_matches_all391_native_files'] = actual == expected
        checks['all389_other_files_including_every_roughness_feature_coast_marker_and_access_file_exact_to_C06'] = all(value == expected_parent[name] for name, value in actual.items() if name not in ('world/maps/base/map_heights.tga', 'world/maps/base/map_heights.hgt'))
        old_store, old = native_rgb(control/BASE/'map_heights.tga')
        new_store, new = native_rgb(fresh/BASE/'map_heights.tga', True)
        baseline_store, baseline = native_rgb(source/BASE/'map_heights.tga')
        yy, xx = np.where(np.any(old != new, axis=2))
        checks['native_TGA_reader_sees_exactly_one_changed_pixel_at6278_1228'] = list(zip(map(int, xx), map(int, yy))) == [(6278, 1228)]
        checks['restored_RGB_is_exact_published_baseline_6_6_6'] = tuple(map(int, new[1228, 6278])) == tuple(map(int, baseline[1228, 6278])) == (6, 6, 6)
        hgt_store = np.memmap(fresh/BASE/'map_heights.hgt', mode='r+', offset=8, dtype='<u4', shape=(4081, 8161))
        old_hgt = np.memmap(control/BASE/'map_heights.hgt', mode='r', offset=8, dtype='<u4', shape=(4081, 8161))[::-1]
        baseline_hgt = np.memmap(source/BASE/'map_heights.hgt', mode='r', offset=8, dtype='<u4', shape=(4081, 8161))[::-1]
        hgt = hgt_store[::-1]
        yy, xx = np.where(old_hgt != hgt)
        checks['native_HGT_reader_sees_exactly_one_changed_float_at6278_1228'] = list(zip(map(int, xx), map(int, yy))) == [(6278, 1228)]
        checks['restored_HGT_float_bits_are_exact_qualified_baseline'] = int(hgt[1228, 6278]) == int(baseline_hgt[1228, 6278])
        sys.path.insert(0, str(source/'tools'))
        from audit_physical_refinement import audit
        physical = audit(fresh)
        checks['freshly_extracted_cumulative_packet_passes_all16_physical_checks'] = physical['status'] == 'PASS'
        entry = manifest['refinement_chain'][-1]; delta = source/entry['delta_path']
        if sha(delta) != entry['delta_sha256']:
            raise ValueError('Exact incremental delta differs')
        with np.load(delta, allow_pickle=False) as patch:
            x1, y1, x2, y2 = map(int, patch['box'])
            checks['fresh_patch_matches_exact_recorded_after_and_unchanged_roughness'] = np.array_equal(new[y1:y2, x1:x2], patch['height_after']) and np.array_equal(patch['roughness_before'], patch['roughness_after'])
            new[y1:y2, x1:x2] = patch['height_before']
        hgt[1228, 6278] = old_hgt[1228, 6278]
        new_store.flush(); hgt_store.flush()
        checks['independent_increment_reversal_restores_all_three_exact_C06_native_map_hashes'] = all(sha(fresh/BASE/name) == row['after_sha256'] for name, row in control_manifest['maps'].items())
        checks['source_exclusion_and_native_holds_retained_without_runtime_claim'] = (manifest.get('native_runtime_tested') is False
            and manifest['source_quality_exclusions'][0]['native_positive_support_nodes'] == [[6278, 1228]]
            and 'Chur' in manifest['native_access_hold'] and 'river-centre' in manifest['native_access_hold'])
        del old_store, old, new_store, new, baseline_store, baseline, hgt, hgt_store, old_hgt, baseline_hgt
    checks = {key: bool(value) for key, value in checks.items()}
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks, 'id': manifest['id'],
        'packet_sha256': sha(packet), 'candidate_manifest_sha256': MANIFEST_SHA,
        'physical': physical, 'native_access_hold': manifest['native_access_hold'], 'native_runtime_tested': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=HERE.parents[1])
    parser.add_argument('--terrain-control', type=Path, required=True)
    parser.add_argument('--packet', type=Path, default=HERE/'evidence/DLVA-C07-carpathian-source-withhold-terrain.zip')
    parser.add_argument('--temporary-root', type=Path, default=Path('/tmp'))
    args = parser.parse_args()
    result = consume(args.source.resolve(), args.terrain_control.resolve(), args.packet.resolve(), args.temporary_root.resolve())
    (args.packet.resolve().parent/'independent-fresh-consumer-validation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    if result['status'] != 'PASS': raise SystemExit(1)
