"""Recompute the Bolu core-only proposal from exact cd25 into a NEW directory.

The old .5 delivery is neither read nor applied. This is a fresh source-bound
build of its bounded core-buffer recipe; all active native files remain read-only.
"""
import argparse
import copy
import hashlib
import io
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Proj
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
BASELINE = 'cd25dcbf4a99e652f0adf759a3afed986041047a'
SOURCE_ID, TARGET_ID = 347, 756
RADIUS = 3.0
SCOPE = (3414, 796, 3432, 812)  # x0,y0,x1,y1 image, half-open


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(image, fmt):
    out = io.BytesIO()
    Image.fromarray(image).save(out, format=fmt, compression=None)
    return out.getvalue()


def checked_source(root):
    baseline = json.loads((HERE / 'inputs/baseline.json').read_text(encoding='utf-8'))
    if baseline['commit'] != BASELINE:
        raise ValueError('This builder requires the exact cd25 baseline contract')
    for path, expected in list(baseline['metadata'].items()) + [
            ('data/' + p, v) for p, v in baseline['native_data'].items()]:
        raw = (root / path).read_bytes()
        if raw.startswith(b'version https://git-lfs.github.com/spec/v1'):
            raise ValueError('LFS pointer: ' + path)
        if len(raw) != expected['bytes'] or sha(raw) != expected['sha256']:
            raise ValueError('Wrong baseline bytes: ' + path)
    return baseline


def filled_labels(image, crosswalk):
    code = image[:, :, 0].astype(np.uint32) * 65536 + image[:, :, 1].astype(np.uint32) * 256 + image[:, :, 2]
    lut = np.zeros(16777216, dtype=np.int16)
    for r in crosswalk:
        lut[sum(v << shift for v, shift in zip(r['rgb'], (16, 8, 0)))]=r['index']
    labels = lut[code]
    h = labels.shape[0]
    for r in crosswalk:
        for xy in ([r['city_game_xy']] if r['city_game_xy'] else []) + r['ports_game_xy']:
            x, gy = xy
            labels[h - 1 - gy, x] = r['index']
    return labels


def protected(root, image, crosswalk):
    labels = filled_labels(image, crosswalk)
    markers = np.all(image == 0, axis=2) | np.all(image == 255, axis=2)
    features = np.asarray(Image.open(root / 'data/world/maps/base/map_features.tga').convert('RGB'))
    barrier = np.asarray(Image.open(root / 'validation/world-redraw-v3/physical-barrier-mask.png').convert('L')) > 0
    return (ndi.maximum_filter(markers, size=3) | ndi.maximum_filter(np.any(features != 0, axis=2), size=3)
            | ndi.maximum_filter(labels == 0, size=5) | barrier)


def anchor(root):
    sources = json.loads((HERE / 'inputs/pleiades-anchors.json').read_text(encoding='utf-8'))
    place = next(r for r in sources['places'] if r['id'] == '844879')
    projection = json.loads((root / 'regional-maps/world-redraw-review/projection.json').read_text(encoding='utf-8'))
    px, py = Proj(projection['proj_string'])(float(place['reprLong']), float(place['reprLat']))
    left, top = projection['projected_top_left_edge']
    step = projection['metres_per_projected_pixel']
    return [(px - left) / step - .5, (top - py) / step - .5]


def proposed_mask(image, crosswalk, protected_mask, core, radius=RADIUS):
    x0, y0, x1, y1 = SCOPE
    labels = filled_labels(image, crosswalk)
    target = next(r for r in crosswalk if r['index'] == TARGET_ID)
    town = np.array([target['city_game_xy'][0], labels.shape[0] - 1 - target['city_game_xy'][1]])
    core = np.asarray(core)
    delta = town - core
    yy, xx = np.mgrid[y0:y1, x0:x1]
    t = np.clip(((xx - core[0]) * delta[0] + (yy - core[1]) * delta[1]) / (delta @ delta), 0, 1)
    distance = np.hypot(xx - (core[0] + t * delta[0]), yy - (core[1] + t * delta[1]))
    mask = np.zeros(labels.shape, dtype=bool)
    mask[y0:y1, x0:x1] = ((distance <= radius) & (labels[y0:y1, x0:x1] == SOURCE_ID)
                          & ~protected_mask[y0:y1, x0:x1])
    return mask


def build(root, output):
    if output.resolve().is_relative_to((root/'data').resolve()):
        raise ValueError('Output must not be inside active data')
    baseline = checked_source(root)  # Reject changed or already-applied input before writing.
    if output.exists():
        raise ValueError('Output must be a new directory')
    crosswalk = json.loads((root / 'CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8'))
    source = np.asarray(Image.open(root / 'data/world/maps/base/map_regions.tga').convert('RGB'))
    protected_mask = protected(root, source, crosswalk)
    core = anchor(root)
    mask = proposed_mask(source, crosswalk, protected_mask, core)
    if int(mask.sum()) != 64:
        raise ValueError('Recipe must recompute exactly 64 source cells')
    src = next(r for r in crosswalk if r['index'] == SOURCE_ID)
    target = next(r for r in crosswalk if r['index'] == TARGET_ID)
    candidate = source.copy()
    candidate[mask] = target['rgb']
    updated = copy.deepcopy(crosswalk)
    n = int(mask.sum())
    for r in updated:
        if r['index'] in (SOURCE_ID, TARGET_ID):
            r['candidate_tiles'] += n if r['index'] == TARGET_ID else -n
    output.mkdir(parents=True)
    (output / 'candidate').mkdir()
    native = blob(candidate, 'TGA')
    (output / 'candidate/map_regions.tga').write_bytes(native)
    Image.fromarray(candidate).save(output / 'candidate/map_regions.native.png')
    # Preserve the current source's CRLF/spacing/order, changing two numeric
    # tokens only. Do not normalize the accepted source's formatting.
    crosswalk_bytes = (root/'CURRENT-REGION-CROSSWALK.json').read_bytes()
    for row in (src,target):
        new_row = next(r for r in updated if r['index'] == row['index'])
        pattern = (rb'("region": "'+row['region'].encode('ascii')
                   +rb'"[\s\S]*?"candidate_tiles": )'+str(row['candidate_tiles']).encode('ascii')+rb'\b')
        crosswalk_bytes,hits = re.subn(pattern,lambda m:m[1]+str(new_row['candidate_tiles']).encode('ascii'),crosswalk_bytes)
        if hits != 1:
            raise ValueError('Expected one derived-area token for '+row['region'])
    (output / 'candidate/CURRENT-REGION-CROSSWALK.json').write_bytes(crosswalk_bytes)
    Image.fromarray((protected_mask * 255).astype(np.uint8)).save(output / 'protected-mask.png')
    pixels = [dict(image_xy=[int(x), int(y)], before_RGB=src['rgb'], after_RGB=target['rgb'])
              for y, x in np.argwhere(mask)]
    changes = dict(baseline_commit=baseline['commit'], from_region=src['region'], to_region=target['region'],
                   image_scope_half_open=list(SCOPE), radius_tiles=RADIUS,
                   geographic_core_image_xy=core, existing_town_image_xy=[3429, 804],
                   geographic_core_marker_offset_tiles=float(np.linalg.norm(np.array(core) - [3429, 804])),
                   changed_pixels=n, pixels=pixels)
    (output / 'changes.json').write_text(json.dumps(changes, indent=2) + '\n', encoding='utf-8', newline='\n')
    files = {p.relative_to(output).as_posix(): dict(bytes=p.stat().st_size, sha256=sha(p.read_bytes()))
             for p in sorted(output.rglob('*')) if p.is_file()}
    manifest = dict(schema='dlva-region-candidate/1', baseline_commit=baseline['commit'],
                    baseline_checkpoint=baseline['checkpoint'], kind='optional_review_only',
                    native_runtime_tested=False, promotable=False,
                    changed_native_paths=['data/world/maps/base/map_regions.tga'],
                    changed_metadata_paths=['map_regions.native.png', 'CURRENT-REGION-CROSSWALK.json'],
                    changed_region_ids=[src['region'], target['region']], files=files,
                    protected_tiles=int(protected_mask.sum()),
                    larger_holds=['Eregli inland Cybistra vs Black Sea Heraclea identity unresolved; ID347 not rebound',
                                  'Kizilirmak reach absent from native feature coverage; dry route is not access proof',
                                  'Pleiades supplies core geography, not a historical frontier',
                                  'Bithynium inherited town offset retained; no marker relocation',
                                  'Eight Heraclea fine/coarse shoreline cells remain provisional',
                                  'Historical-metadata owner review and native/editor/navigation gates remain separate'],
                    source_inputs={p.relative_to(HERE).as_posix(): sha(p.read_bytes())
                                   for p in sorted((HERE / 'inputs').glob('*.json'))})
    (output / 'CANDIDATE.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')
    return dict(status='BUILT_REVIEW_ONLY', changed_pixels=n, output=str(output), geographic_core_image_xy=core)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-root', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.baseline_root.resolve(), args.output.resolve()), indent=2))
