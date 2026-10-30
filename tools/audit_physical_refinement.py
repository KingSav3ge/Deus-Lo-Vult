"""Read-only terrain, river-source, and passage checks for a checkout or current ZIP."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = 'validation/map-refinement-v1'
WATER = {(64, 0, 0), (128, 0, 0), (196, 0, 0), (0, 0, 64)}


def rgbmask(array, colors):
    result = np.zeros(array.shape[:2], dtype=bool)
    for color in colors:
        result |= np.all(array == color, axis=2)
    return result


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def neighbors(pixel, width, height):
    x, y = pixel % width, pixel // width
    return [yy * width + xx for xx, yy in
            ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
            if 0 <= xx < width and 0 <= yy < height]


def components(mask):
    height, width = mask.shape
    unseen = set(map(int, np.flatnonzero(mask)))
    while unseen:
        seed = min(unseen)
        unseen.remove(seed)
        group, stack = {seed}, [seed]
        while stack:
            for pixel in neighbors(stack.pop(), width, height):
                if pixel in unseen:
                    unseen.remove(pixel)
                    group.add(pixel)
                    stack.append(pixel)
        yield group


def audit(root, feature_path=None):
    base = root / 'data/world/maps/base'
    evidence = root / EVIDENCE
    inputs = json.loads((evidence / 'inputs.json').read_text())
    regions = np.asarray(Image.open(base / 'map_regions.tga').convert('RGB'))
    feature_path = feature_path or base / 'map_features.tga'
    with Image.open(feature_path) as image:
        if image.mode != 'RGB':
            raise ValueError('Feature raster must be RGB24')
        features = np.asarray(image)
    height, width = regions.shape[:2]
    if features.shape != regions.shape or inputs['frame'] != [width, height]:
        raise ValueError('Physical inputs must use the current cropped region frame')
    masks = {}
    for name, item in inputs['masks'].items():
        path = evidence / name
        if sha(path) != item['sha256']:
            raise ValueError(f'Physical evidence mask hash mismatch: {name}')
        with Image.open(path) as image:
            array = np.asarray(image)
            if image.mode != 'L' or array.shape != (height, width) or not np.isin(array, [0, 255]).all():
                raise ValueError(f'Invalid physical evidence mask: {name}')
            mask = array == 255
        if (hashlib.sha256(mask.tobytes()).hexdigest() != item['mask_array_sha256']
                or int(mask.sum()) != item['white_cells']):
            raise ValueError(f'Physical evidence array mismatch: {name}')
        masks[name] = mask
    channels = masks['gameplay-channel-water.png']
    crossings = masks['strategic-crossings.png']
    reference_land = masks['reference-land-with-lakes.png']
    land = ~rgbmask(regions, {(41, 140, 233)})
    ground = np.asarray(Image.open(base / 'map_ground_types.tga').convert('RGB'))
    if ground.shape != (2 * height + 1, 2 * width + 1, 3):
        raise ValueError('Ground dimensions disagree with the physical-node grid')
    ground_water = rgbmask(ground, WATER)
    values = np.memmap(base / 'map_heights.hgt', mode='r', dtype='<f4', offset=8,
                       shape=(2 * height + 1, 2 * width + 1))[::-1]
    river = rgbmask(features, {(0, 0, 255), (0, 255, 255), (255, 255, 255)})
    white = rgbmask(features, {(255, 255, 255)})
    green = rgbmask(features, {(0, 255, 0)})
    river_groups = list(components(river))
    white_pixels = set(map(int, np.flatnonzero(white)))
    missing = []
    for group in river_groups:
        if not group & white_pixels:
            points = sorted(group)
            missing.append({'tiles': len(points),
                            'image_xy': [[p % width, p // width] for p in points],
                            'game_xy': [[p % width, height - 1 - p // width] for p in points]})
    transit = rgbmask(features, {(0, 0, 255), (0, 255, 255)})
    edges = int((transit[:-1] & transit[1:]).sum() +
                (transit[:, :-1] & transit[:, 1:]).sum())
    cycles = edges - int(transit.sum()) + sum(1 for _ in components(transit))
    routing = river | green
    degree = np.zeros(routing.shape, dtype=np.uint8)
    degree[1:] += routing[:-1]
    degree[:-1] += routing[1:]
    degree[:, 1:] += routing[:, :-1]
    degree[:, :-1] += routing[:, 1:]
    wet_green = green & ~land
    # The generator uses floor(node_index / 2) for cells changed to water.
    # Unchanged natural shorelines retain independently sampled shared nodes.
    new_water = reference_land & ~land
    bad_cut_nodes = 0
    for y in range(0, height, 64):
        block = new_water[y:y + 64]
        bands = np.repeat(np.repeat(block, 2, axis=0), 2, axis=1)
        node_slice = (slice(2 * y, 2 * (y + len(block))), slice(0, 2 * width))
        bad_cut_nodes += int(np.count_nonzero(bands &
                             (~ground_water[node_slice] | ~(values[node_slice] < 0))))
    edge_review = []
    for y, x in np.argwhere(channels):
        band = ground_water[2*y:2*y+2, 2*x:2*x+2]
        heights = values[2*y:2*y+2, 2*x:2*x+2]
        if not (band.all() and np.all(heights < 0)):
            edge_review.append({'image_xy': [int(x), int(y)],
                                'game_xy': [int(x), int(height - 1 - y)],
                                'reference_land': bool(reference_land[y, x]),
                                'disposition': 'unchanged_natural_shore_nodes' if not reference_land[y, x]
                                               else 'water_cut_node_mismatch'})
    passages = []
    for group in components(channels):
        points = np.array(sorted(group))
        yy, xx = points // width, points % width
        passages.append({'image_bbox_inclusive': [int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())],
                         'cells': len(group), 'new_water_cells': int(reference_land[yy, xx].sum()),
                         'natural_water_cells': int((~reference_land[yy, xx]).sum())})
    markers = rgbmask(regions, {(0, 0, 0), (255, 255, 255)})
    barrier = np.asarray(Image.open(root / 'validation/world-redraw-v3/physical-barrier-mask.png').convert('L')) == 255
    checks = {
        'feature_palette_legal': bool(np.all(rgbmask(features, {(0, 0, 0), (0, 0, 255), (0, 255, 255),
                                                              (255, 255, 255), (0, 255, 0), (255, 0, 0), (255, 255, 0)}))),
        'every_river_component_has_white_source': not missing,
        'river_pixels_on_land': not np.any(river & ~land),
        'blue_cyan_routing_acyclic': cycles == 0,
        'no_four_way_routing_nodes': not np.any(routing & (degree > 3)),
        'strategic_crossings_preserved': bool(np.array_equal(green, crossings)),
        'wet_crossings_have_water_ground_and_negative_height': bool(
            np.all(ground_water[1::2, 1::2][wet_green]) and
            np.all(values[1::2, 1::2][wet_green] < 0)),
        'all_600_channel_centres_water_and_negative': int(channels.sum()) == 600 and bool(
            np.all(~land[channels]) and np.all(ground_water[1::2, 1::2][channels]) and
            np.all(values[1::2, 1::2][channels] < 0)),
        'three_authored_passages_cardinally_contiguous': sorted(p['cells'] for p in passages) == [116, 212, 272],
        'all_explicit_water_cuts_have_full_water_node_bands': int(new_water.sum()) == 3371 and bad_cut_nodes == 0,
        'passage_edge_flags_are_only_unchanged_natural_water': all(not r['reference_land'] for r in edge_review),
        'ground_water_matches_region_water': np.array_equal(ground_water[1::2, 1::2], ~land),
        'all_physical_node_ground_water_matches_signed_height': bool(
            np.all(np.isfinite(values)) and np.array_equal(ground_water, values < 0)),
        'impassable_land_matches_physical_barrier_mask': np.array_equal(
            rgbmask(ground[1::2, 1::2], {(64, 64, 64)}) & land, barrier),
        'town_and_port_carriers_passable': bool(np.all(land[markers]) and not np.any(barrier[markers])),
        'town_features_clear': bool(np.all(features[np.all(regions == 0, axis=2)] == 0)),
    }
    files = [base / name for name in ['map_regions.tga', 'map_ground_types.tga', 'map_heights.hgt']]
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
            'feature_sha256': sha(feature_path),
            'physical_input_sha256': {p.name: sha(p) for p in files},
            'evidence_inputs_sha256': sha(evidence / 'inputs.json'),
            'counts': {'river_components': len(river_groups), 'white_sources': int(white.sum()),
                       'green_crossings': int(green.sum()), 'wet_crossings': int(wet_green.sum()),
                       'channel_cells': int(channels.sum()), 'explicit_water_cut_cells': int(new_water.sum()),
                       'bad_water_cut_nodes': bad_cut_nodes, 'resolved_natural_shore_edge_flags': len(edge_review)},
            'passages': passages, 'unanchored_river_components': missing, 'passage_edge_review': edge_review,
            'runtime_tested_this_run': False,
            'scope': 'Static physical consistency; movement, compilation, and campaign playability are untested.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--features', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = audit(args.root.resolve(), args.features)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in {'unanchored_river_components', 'passage_edge_review'}}, indent=2))
    return int(result['status'] != 'PASS')


if __name__ == '__main__':
    raise SystemExit(main())
