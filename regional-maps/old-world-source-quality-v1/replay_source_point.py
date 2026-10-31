"""Independently replay one pinned public Terrarium point; writes cache only."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import urllib.request

import numpy as np
from PIL import Image


def decode_pixel(rgb):
    r, g, b = map(int, rgb)
    return r*256 + g + b/256 - 32768


def sample_point(longitude, latitude, zoom, pixel):
    if not (-180 <= longitude < 180 and -85 <= latitude <= 85 and 0 <= zoom <= 20):
        raise ValueError('Unsupported point/zoom')
    size = 256 * 2**zoom
    x = (longitude+180)/360*size - .5
    y = (1-math.asinh(math.tan(math.radians(latitude)))/math.pi)/2*size - .5
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x-ix, y-iy
    corners = []
    for px, py, weight in [(ix, iy, (1-fx)*(1-fy)), (ix+1, iy, fx*(1-fy)),
                            (ix, iy+1, (1-fx)*fy), (ix+1, iy+1, fx*fy)]:
        rgb = tuple(map(int, pixel(px, py)))
        corners.append({'world_pixel_xy': [px, py], 'tile_xy': [px//256, py//256],
                        'tile_pixel_xy': [px%256, py%256], 'RGB': rgb,
                        'decoded_metres': decode_pixel(rgb), 'weight': weight})
    return {'zoom': zoom, 'source_pixel_xy': [x, y], 'corners': corners,
            'sample_float32': float(np.float32(sum(c['decoded_metres']*c['weight'] for c in corners)))}


def fetch_tile(cache, item):
    relative = Path(item['path'])
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('Unsafe tile path')
    if item['url'] != 'https://s3.amazonaws.com/elevation-tiles-prod/' + relative.as_posix():
        raise ValueError('Expected a pinned public elevation-tiles-prod URL')
    path = cache / relative
    if path.exists():
        raw = path.read_bytes()
    else:
        request = urllib.request.Request(item['url'], headers={'Accept-Encoding': 'identity',
                                         'User-Agent': 'DLVA-independent-point-review/1.0'})
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
    if len(raw) != item['bytes'] or hashlib.sha256(raw).hexdigest() != item['sha256']:
        raise ValueError('Tile differs from pinned receipt: ' + relative.as_posix())
    with Image.open(io.BytesIO(raw)) as im:
        if im.mode != 'RGB' or im.size != (256, 256):
            raise ValueError('Expected a 256x256 RGB Terrarium tile')
        array = np.asarray(im).copy()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
    return array


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--projection', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--node', type=int, nargs=2, required=True)
    args = parser.parse_args()
    receipt = json.loads(args.receipt.read_text())
    cfg = json.loads(args.projection.read_text())
    def sha(p):
        with p.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()
    if sha(args.projection) != receipt['projection_sha256']:
        raise ValueError('Projection differs from source receipt')
    arrays_path = args.receipt.parent / 'dem.npz'
    if sha(arrays_path) != receipt['sample_array_sha256']:
        raise ValueError('Sample arrays differ from source receipt')
    x, y = args.node
    x0, y0, x1, y1 = receipt['physical_node_box_half_open']
    if not (x0 <= x < x1 and y0 <= y < y1):
        raise ValueError('Node is outside the source receipt')
    from pyproj import Proj
    edge_x, edge_y = cfg['projected_top_left_edge']
    resolution = cfg['metres_per_projected_pixel']
    # This point review implements cropped-origin receipts only. Never silently
    # approximate the separately recorded original-pre-crop acquisition arithmetic.
    if receipt.get('sampling_coordinate_arithmetic', 'cropped-origin') != 'cropped-origin':
        raise ValueError('Original-pre-crop arithmetic needs a separate reviewed implementation')
    longitude, latitude = Proj(cfg['proj_string'])(edge_x+x*resolution/2,
                                                edge_y-y*resolution/2, inverse=True)
    tiles = {row['path']: row for row in receipt['tiles']}
    loaded, sampled = {}, []
    with np.load(arrays_path, allow_pickle=False) as expected:
        for zoom in (5, 7, 8):
            def pixel(px, py):
                path = f'terrarium/{zoom}/{px//256}/{py//256}.png'
                if path not in tiles:
                    raise ValueError('Required tile absent from receipt: ' + path)
                if path not in loaded:
                    loaded[path] = fetch_tile(args.cache, tiles[path])
                return loaded[path][py%256, px%256]
            result = sample_point(longitude, latitude, zoom, pixel)
            result['recorded_sample_float32'] = float(expected[f'z{zoom}'][y-y0, x-x0])
            result['exact_sample_match'] = result['sample_float32'] == result['recorded_sample_float32']
            sampled.append(result)
    report = {'status': 'PASS' if all(r['exact_sample_match'] for r in sampled) else 'FAIL',
              'node_xy': [x, y], 'longitude_latitude': [longitude, latitude], 'samples': sampled,
              'verified_tiles': {path: tiles[path] for path in loaded},
              'source_receipt_sha256': sha(args.receipt), 'projection_sha256': sha(args.projection),
              'sample_array_sha256': sha(arrays_path), 'native_files_modified': False,
              'scope': 'One-point raw-tile replay, not full-window reproduction or surveyed accuracy.'}
    print(json.dumps(report, indent=2))
    raise SystemExit(report['status'] != 'PASS')
