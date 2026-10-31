"""Read-only full native-grid bilinear support scan for one pinned source pixel."""
import argparse
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from pyproj import Proj

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROJECTION_SHA = '91930c4453ce83ce23076bd32f57bfebb841d5e42901aa78537d2570cb4a4a3a'


def bilinear_pixel_weight(longitude, latitude, zoom, pixel):
    """Positive weight means this exact raw pixel participates in the sample."""
    size = 256*2**zoom
    with np.errstate(invalid='ignore', over='ignore'):
        x = (longitude+180)/360*size-.5
        y = (1-np.arcsinh(np.tan(np.radians(latitude)))/np.pi)/2*size-.5
        weight = np.maximum(0, 1-np.abs(x-pixel[0]))*np.maximum(0, 1-np.abs(y-pixel[1]))
    return np.where(np.isfinite(weight), weight, 0)


def scan(projection_path, zoom, pixel, chunk_rows=64):
    raw = projection_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PROJECTION_SHA:
        raise ValueError('Native projection differs from the pinned cropped frame')
    if not (zoom == 7 and tuple(pixel) == (18134, 11097)):
        raise ValueError('This review is scoped to the one explicitly flagged Carpathian source pixel')
    config = json.loads(raw); projection = Proj(config['proj_string'])
    edge_x, edge_y = config['projected_top_left_edge']
    resolution = config['metres_per_projected_pixel']
    width, height = 8161, 4081
    findings = []; started = time.monotonic()
    for y1 in range(0, height, chunk_rows):
        y2 = min(height, y1+chunk_rows)
        xx, yy = np.meshgrid(np.arange(width), np.arange(y1, y2))
        # Preserve the recorded cropped-origin evaluation order exactly.
        longitude, latitude = projection(edge_x+xx*resolution/2, edge_y-yy*resolution/2, inverse=True)
        weights = bilinear_pixel_weight(longitude, latitude, zoom, pixel)
        ys, xs = np.where(weights > 0)
        for y, x in zip(ys, xs):
            findings.append({'physical_xy': [int(x), int(y+y1)],
                'longitude_latitude': [float(longitude[y, x]), float(latitude[y, x])],
                'positive_bilinear_weight': float(weights[y, x]),
                'is_roughness_regional_centre': bool(x % 2 == (y+y1) % 2 == 1)})
        if y1 % 512 == 0:
            print(json.dumps({'scanned_rows': y2, 'total_rows': height,
                              'positive_support_nodes_so_far': len(findings)}), flush=True)
    return {'status': 'PASS', 'kind': 'READ_ONLY_COMPLETE_NATIVE_GRID_SOURCE_PIXEL_SUPPORT',
        'physical_grid_width_height': [width, height], 'physical_nodes_scanned': width*height,
        'zoom': zoom, 'source_world_pixel_xy': list(pixel), 'projection_sha256': PROJECTION_SHA,
        'sampling_arithmetic': 'cropped-origin', 'positive_support_nodes': findings,
        'positive_support_roughness_centres': sum(row['is_roughness_regional_centre'] for row in findings),
        'elapsed_seconds': time.monotonic()-started, 'native_files_modified': False,
        'native_runtime_tested': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--projection', type=Path, default=ROOT/'regional-maps/old-world-physical-v1/inputs/projection.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = scan(args.projection, 7, (18134, 11097))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
