"""Verify the exact river-source successor delta before replaying the runtime receipt."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
from verify_faction_display_names import historical_native_manifest

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = 'validation/map-refinement-v1/changes.json'
FEATURES = 'world/maps/base/map_features.tga'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def tga_bytes(image):
    output = io.BytesIO()
    Image.fromarray(image).save(output, format='TGA', compression=None)
    return output.getvalue()


def restore_predecessor(image, receipt):
    """Reject undeclared pixels and restore the exact e47832b feature raster."""
    item = receipt['maps']['map_features.tga']
    if hashlib.sha256(tga_bytes(image)).hexdigest() != item['current_sha256']:
        raise ValueError('Feature raster differs from the exact declared successor')
    changes = item['pixel_changes']
    if len(changes) != 1:
        raise ValueError('This successor permits exactly one source-marker repair')
    restored = image.copy()
    for row in changes:
        x, y = row['image_xy']
        if (row['image_xy'] != [3478, 1021] or row['game_xy'] != [3478, image.shape[0] - 1 - y]
                or row['before_RGB'] != [0, 0, 255] or row['after_RGB'] != [255, 255, 255]
                or image[y, x].tolist() != row['after_RGB']):
            raise ValueError('Invalid source-marker repair or coordinate convention')
        restored[y, x] = row['before_RGB']
    if hashlib.sha256(tga_bytes(restored)).hexdigest() != item['predecessor_sha256']:
        raise ValueError('Successor does not reconstruct the exact runtime predecessor')
    return restored


def verify(root=ROOT):
    receipt = json.loads((root / RECEIPT).read_text())
    build = json.loads((root / 'CURRENT-BUILD.json').read_text())
    before_path = root / 'validation/map-refinement-v1/predecessor-CURRENT-BUILD.json'
    before = json.loads(before_path.read_text())
    proof_path = root / 'validation/runtime-map-compatibility/changes.json'
    proof = json.loads(proof_path.read_text())
    checks = {
        'predecessor_source_commit_pinned': receipt['baseline_commit'] == 'e47832befd58fa5f21b938829d6bb6ac248d935d',
        'predecessor_native_manifest_exact': sha(before_path) == receipt['predecessor_build_sha256'],
        'original_runtime_receipt_unchanged': sha(proof_path) == receipt['runtime_amendment_receipt_sha256'],
        'only_features_declared_in_successor': set(receipt['maps']) == {'map_features.tga'},
        'build_selects_successor_receipt': build.get('map_refinement') == RECEIPT,
    }
    native = {p.relative_to(root / 'data').as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p)}
              for p in (root / 'data').rglob('*') if p.is_file()}
    historical = historical_native_manifest(root, native)
    from verify_region_map_amendment import predecessor_native_manifest, reconstruct
    normalized = predecessor_native_manifest(root, native)
    changed = {name for name, item in historical.items() if item != before['native_data'].get(name)}
    unchanged_check = ('other_390_historical_identities_reconstructed_after_verified_naming_delta'
                       if build.get('faction_display_names') else 'all_other_390_native_files_exact_predecessor')
    checks[unchanged_check] = (
        set(historical) == set(before['native_data']) and changed == {FEATURES} and len(native) == 391)
    item = receipt['maps']['map_features.tga']
    checks['feature_manifest_and_delta_hashes_agree'] = (
        native[FEATURES] == build['native_data'][FEATURES]
        and normalized[FEATURES]['sha256'] == item['current_sha256']
        and item['predecessor_sha256'] == before['native_data'][FEATURES]['sha256']
        == proof['maps']['map_features.tga']['current_sha256'])
    amendment = reconstruct(root) if build.get('region_map_amendment') else None
    feature_input = (io.BytesIO(amendment.features) if amendment and amendment.features is not None
                     else root / 'data' / FEATURES)
    image = np.asarray(Image.open(feature_input).convert('RGB'))
    errors = []
    try:
        restore_predecessor(image, receipt)
        checks['single_pixel_delta_reconstructs_exact_runtime_predecessor'] = True
    except (ValueError, IndexError) as error:
        checks['single_pixel_delta_reconstructs_exact_runtime_predecessor'] = False
        errors.append(str(error))
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
            'baseline_commit': receipt['baseline_commit'], 'errors': errors,
            'runtime_tested_this_run': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    result = verify(args.root.resolve())
    print(json.dumps(result, indent=2))
    raise SystemExit(result['status'] != 'PASS')
