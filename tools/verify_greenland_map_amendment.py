"""Admit the frozen Greenland surface before replaying accepted Old World proofs.

Uses the default NumPy/Pillow dependencies only. The nine-TIFF quadrature replay
is separate frozen evidence; this gate checks its exact delivered arrays, current
native bytes, land support, interpolation, all platform levels and raw reversal.
It neither changes source files nor certifies editor rendering or gameplay.
"""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path, PurePosixPath
import struct

import numpy as np
from PIL import Image

from verify_region_map_amendment import fingerprint, read_file, record, require, strict_json

BASELINE = '2c455baa0cf690614ab8d91005bbd7e52983fe13'
OWNER = '7d0e65f97b8da88dc9c293823b8e06937c83bbeb'
FOLDER = 'validation/greenland-surface-v1'
RECEIPT = FOLDER + '/RECIPE.json'
PROFILE = 'supported-centres-land-only-platforms-v1'
PACKET_SHA = 'e7e1ed26be4ef3801344bd41a709f284159c741172cd10a513a9ab0d1a2835a9'
BUILD_SHA = '360160bbdc9c48aa73097cfe93f8bc1fd3bacc6e1c433046ceba58de1dfd96a8'
NATIVE = 'world/maps/base/'
NAMES = ('map_heights.tga', 'map_heights.hgt', 'map_roughness.tga')
OUTPUTS = {
    'map_heights.tga': {'bytes': 99915167, 'sha256': 'f821a448eb9e35de6d00334d0226d2d210e63e572efa678d1dcdba700918ae92'},
    'map_heights.hgt': {'bytes': 133220172, 'sha256': '4f20d04466116dd137acba9884dcf7ba98bdd6571bcaf66922809f0b7ebcaad2'},
    'map_roughness.tga': {'bytes': 99878444, 'sha256': '14d20a491820bef9019f4eda5d408a73330eb4c6af6e4dd29db855214b9b53e2'},
}
RB, PB, CB = (1727, 30, 2419, 424), (3455, 61, 4839, 848), (1723, 26, 2423, 428)
TOOLS = {'tools/' + s + '.py' for s in (
    'greenland_surface', 'build_greenland_surface', 'verify_greenland_surface',
    'rollback_greenland_surface', 'render_greenland_surface', 'verify_greenland_packet',
    'verify_greenland_platform_profile')}
ARRAYS = {
    'mainland-mask': ('bool', (394, 692)),
    'physical-write-mask': ('bool', (787, 1384)),
    'centre-support-mask': ('bool', (402, 700)),
    'centre-context-land': ('bool', (402, 700)),
    'node-field-metres': ('<f4', (523818,)),
    'centre-field-metres': ('<f4', (132074,)),
    'centre-source-positive-means': ('<f8', (132074,)),
    'centre-source-positive-counts': ('u1', (132074,)),
    'centre-baseline-metres': ('<f4', (132074,)),
    'height-before-grey': ('u1', (523818,)),
    'height-before-f32bits': ('<u4', (523818,)),
    'height-after-grey': ('u1', (523818,)),
    'roughness-before-grey': ('u1', (527668,)),
    'roughness-after-grey': ('u1', (527668,)),
}


def load(root, name):
    # A source JSON contract is UTF-8, never implicit UTF-16 or a host codepage.
    return strict_json(read_file(root, name).decode('utf-8'))


def safe_path(name):
    require(type(name) is str and name and '\\' not in name and ':' not in name,
            'Unsafe Greenland inventory path')
    p = PurePosixPath(name)
    require(not p.is_absolute() and p.as_posix() == name
            and all(s not in ('.', '..', '') for s in name.split('/')),
            'Unsafe Greenland inventory path')
    return name


def verify_packet(root):
    name = FOLDER + '/PACKET-INVENTORY.json'
    raw = read_file(root, name)
    require(hashlib.sha256(raw).hexdigest() == PACKET_SHA, 'Frozen Greenland inventory differs')
    packet = strict_json(raw.decode('utf-8'))
    require(set(packet) == {'schema', 'baseline_commit', 'files'}
            and packet['schema'] == 'dlva-frozen-greenland-packet/1'
            and packet['baseline_commit'] == BASELINE, 'Wrong Greenland packet identity')
    entries = packet['files']
    require(type(entries) is dict, 'Invalid Greenland packet inventory')
    actual = {p.relative_to(root).as_posix() for p in (root/FOLDER).rglob('*')
              if p.is_file() and p != root/name} | TOOLS | {'data/' + NATIVE + n for n in NAMES}
    require(set(entries) == actual, 'Strict Greenland whole-packet inventory differs')
    for relative, expected in entries.items():
        require(fingerprint(read_file(root, safe_path(relative))) == record(expected),
                'Frozen Greenland bytes differ: ' + relative)
    return packet


def tga(raw, size):
    require(len(raw) >= 18 and raw[1] == 0 and raw[2] == 2 and raw[16] == 24
            and not raw[17] & 16, 'Invalid Greenland TGA encoding')
    w, h = struct.unpack_from('<HH', raw, 12)
    require((w, h) == size and len(raw) >= 18 + raw[0] + 3*w*h, 'Invalid Greenland TGA dimensions')
    v = np.ndarray((h, w, 3), dtype='u1', buffer=raw, offset=18+raw[0])
    return (v if raw[17] & 32 else v[::-1])[..., ::-1]


def hgt(raw):
    require(len(raw) == 8 + 4*8161*4081 and struct.unpack_from('<II', raw) == (8161, 4081),
            'Invalid Greenland HGT header or length')
    return np.ndarray((4081, 8161), dtype='<f4', buffer=raw, offset=8)[::-1]


def roughness(land, supported, centres):
    """Original land-only 5x5 range, using NumPy shifts instead of SciPy."""
    z = np.zeros(land.shape, dtype='float32'); z[supported] = centres
    z = np.maximum(z, 0)
    low_input = np.pad(np.where(land, z, np.inf), 2, mode='edge')
    high_input = np.pad(np.where(land, z, -np.inf), 2, mode='edge')
    low = np.full(land.shape, np.inf, dtype='float32')
    high = np.full(land.shape, -np.inf, dtype='float32')
    for dy in range(5):
        for dx in range(5):
            low = np.minimum(low, low_input[dy:dy+land.shape[0], dx:dx+land.shape[1]])
            high = np.maximum(high, high_input[dy:dy+land.shape[0], dx:dx+land.shape[1]])
    relief = np.where(land, np.maximum(0, high-low), 0).astype('float32')
    relief[~np.isfinite(relief)] = 0
    raw = np.clip(relief/40, 0, 47).astype('float32'); raw[~land] = 0
    resized = np.asarray(Image.fromarray(raw).resize((2*land.shape[1], 2*land.shape[0]), Image.Resampling.BILINEAR))
    result = np.clip(np.rint(resized), 0, 47).astype('uint8')
    result[~np.repeat(np.repeat(land, 2, 0), 2, 1)] = 0
    return result


def model_and_reversal(root, before):
    """Check all selected-model nodes and all global marker footprints."""
    evidence = FOLDER + '/evidence/'
    build_report = load(root, evidence + 'BUILD-REPORT.json')
    require(set(build_report['array_inventory']) == {n+'.npy' for n in ARRAYS}, 'Greenland array inventory differs')
    arrays = {}
    for name, (dtype, shape) in ARRAYS.items():
        path = evidence + name + '.npy'
        require(fingerprint(read_file(root, path)) == record(build_report['array_inventory'][name+'.npy']),
                'Greenland array identity differs: ' + name)
        value = np.load(root/path, allow_pickle=False)
        require(value.dtype == np.dtype(dtype) and value.shape == shape and not value.dtype.hasobject,
                'Greenland array type/shape differs: ' + name)
        require(np.isfinite(value).all(), 'Nonfinite Greenland array: ' + name)
        arrays[name] = value
    mask, nodes = arrays['mainland-mask'], arrays['physical-write-mask']
    x0, y0, x1, y1 = RB; px0, py0, px1, py1 = PB; a, b, c, d = CB
    require(int(mask.sum()) == 131917 and int(nodes.sum()) == 523818, 'Greenland mask counts differ')
    region_raw = read_file(root, 'data/' + NATIVE + 'map_regions.tga')
    regions = tga(region_raw, (4080, 2040)); land = ~np.all(regions == [41, 140, 233], axis=2)
    # Flood the actual unchanged native mainland, including any escaping cells.
    sy, sx = np.argwhere(mask)[0]; sy += y0; sx += x0
    mainland = np.zeros(land.shape, dtype=bool); mainland[sy, sx] = True
    queue = deque([(int(sx), int(sy))])
    while queue:
        x, y = queue.popleft()
        for xx, yy in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
            if 0 <= xx < 4080 and 0 <= yy < 2040 and land[yy, xx] and not mainland[yy, xx]:
                mainland[yy, xx] = True; queue.append((xx, yy))
    require(int(mainland.sum()) == 131917 and np.array_equal(mainland[y0:y1, x0:x1], mask),
            'Greenland mainland mask differs from current native land')
    context = mainland.copy()
    for _ in range(3):
        padded = np.pad(context, 1)
        context = np.logical_or.reduce([padded[dy:dy+2040, dx:dx+4080] for dy in range(3) for dx in range(3)])
    context &= land
    require(np.array_equal(context[b:d, a:c], arrays['centre-support-mask'])
            and np.array_equal(land[b:d, a:c], arrays['centre-context-land'])
            and int(context.sum()) == 132074, 'Greenland land-only support differs')
    del region_raw, regions, context
    raw = bytearray(read_file(root, 'data/' + NATIVE + 'map_heights.hgt'))
    old_hgt = hgt(raw)
    yy, xx = np.nonzero(nodes); yy += py0; xx += px0
    actual_bits = np.array(old_hgt[yy, xx].view('<u4'), copy=True)
    old_hgt.view('<u4')[yy, xx] = arrays['height-before-f32bits']
    require(fingerprint(raw) == before[NATIVE+'map_heights.hgt'], 'Greenland HGT ledger does not reconstruct exact 2c')
    after_hgt = np.memmap(root/'data'/NATIVE/'map_heights.hgt', mode='r', dtype='<f4', offset=8, shape=(4081, 8161))[::-1]
    touch = np.zeros((2*mask.shape[0]+1, 2*mask.shape[1]+1), dtype=bool)
    for dy in range(3):
        for dx in range(3):
            touch[dy:dy+2*mask.shape[0]:2, dx:dx+2*mask.shape[1]:2] |= mask
    active = touch & (old_hgt[2*y0:2*y1+1, 2*x0:2*x1+1] > 0)
    require(int(active.sum()) == 523818 and np.array_equal(active[py0-2*y0:py1-2*y0, px0-2*x0:px1-2*x0], nodes),
            'Greenland physical mask differs from accepted positive land stencils')
    sy, sx = np.nonzero(arrays['centre-support-mask']); sx += a; sy += b
    old_centres = np.asarray(old_hgt[2*sy+1, 2*sx+1])
    require(np.array_equal(old_centres, arrays['centre-baseline-metres']), 'Greenland fallback baseline differs')
    counts, means = arrays['centre-source-positive-counts'], arrays['centre-source-positive-means']
    require(np.all(counts <= 64), 'Greenland positive support counts exceed64')
    centres = np.where(counts >= 32, means, old_centres).astype('float32')
    require(np.array_equal(centres, arrays['centre-field-metres']), 'Greenland majority-support/fallback model differs')
    grid = np.zeros((d-b, c-a), dtype='float64'); grid[arrays['centre-support-mask']] = centres
    u, v = (xx-1)/2-a, (yy-1)/2-b; ix, iy = np.floor(u).astype(int), np.floor(v).astype(int)
    fx, fy = u-ix, v-iy; numerator, denominator = np.zeros(len(xx)), np.zeros(len(xx))
    for dx, dy, weight in ((0, 0, (1-fx)*(1-fy)), (1, 0, fx*(1-fy)), (0, 1, (1-fx)*fy), (1, 1, fx*fy)):
        weight = weight * arrays['centre-context-land'][iy+dy, ix+dx]
        numerator += weight * grid[iy+dy, ix+dx]; denominator += weight
    require(np.all(denominator > 0), 'Greenland interpolation lacks land support')
    field = (numerator/denominator).astype('float32')
    require(np.array_equal(field, arrays['node-field-metres']), 'Greenland land-normalized node field differs')
    rows = load(root, 'CURRENT-REGION-CROSSWALK.json')
    index = np.full(nodes.shape, -1, dtype='int32'); index[nodes] = np.arange(len(xx))
    towns, groups, claimed = [], [], set(); final = field.copy()
    for row in rows:
        if not row['city_game_xy']:
            continue
        x, gy = row['city_game_xy']; y = 2039-gy
        if not mainland[y, x]:
            continue
        points = sorted(int(index[ny-py0, nx-px0]) for ny in range(2*y, 2*y+3) for nx in range(2*x, 2*x+3)
                        if 0 <= ny-py0 < nodes.shape[0] and 0 <= nx-px0 < nodes.shape[1] and index[ny-py0, nx-px0] >= 0)
        require(points and not claimed.intersection(points), 'Greenland platform stencil empty or overlapping')
        claimed.update(points); positive = field[points][field[points] > 0]
        median = float(np.median(positive)) if len(positive) else 9511.272/255
        grey = int(min(255, max(1, round(median/(9511.272/255)))))
        level = np.float32(grey*9511.272/255); final[points] = level
        require(np.all(after_hgt[yy[points], xx[points]].view('<u4') == level.view('<u4')),
                'Greenland platform level differs from selected-model positive median')
        towns.append({'id': row['index'], 'region': row['region'], 'image_xy': [x, y], 'node_indices': points})
        groups.append({'town_ids': [row['index']], 'nodes': points, 'positive_input_median_metres': median,
                       'grey': grey, 'height_metres': float(level)})
    require(len(towns) == 31 and len(claimed) == 262 and load(root, evidence+'PLATFORMS.json') ==
            {'towns': towns, 'groups': groups, 'unique_positive_nodes': 262, 'ports_flattened': False, 'water_nodes_modified': 0},
            'Greenland explicit platform model/profile differs')
    quantized = np.clip(np.rint(final.astype('float64')*255/9511.272), 1, 255).astype('uint8')
    expected_bits = (quantized.astype('float64')*9511.272/255).astype('float32').view('<u4')
    require(np.array_equal(actual_bits, expected_bits) and np.array_equal(quantized, arrays['height-after-grey']),
            'Greenland native heights differ from selected model and platform policy')
    changed_towns, changed_ports, changed_nodes = [], [], set()
    for row in rows:
        for kind, positions in (('town', [row['city_game_xy']] if row['city_game_xy'] else []), ('port', row['ports_game_xy'])):
            for x, gy in positions:
                y = 2039-gy
                changed = old_hgt[2*y:2*y+3, 2*x:2*x+3].view('<u4') != after_hgt[2*y:2*y+3, 2*x:2*x+3].view('<u4')
                if changed.any():
                    (changed_towns if kind == 'town' else changed_ports).append(row['index'])
                    dy, dx = np.nonzero(changed); changed_nodes.update(zip((dx+2*x).tolist(), (dy+2*y).tolist()))
    allowed_nodes = {(int(xx[i]), int(yy[i])) for i in claimed}
    require(len(changed_towns) == 19 and len(changed_nodes) == 161 and changed_nodes <= allowed_nodes and not changed_ports,
            'Greenland global marker footprint exception differs')
    profile = load(root, evidence+'PLATFORM-EXCEPTION-PROFILE.json')
    require(profile['declared_town_ids'] == sorted(r['id'] for r in towns)
            and profile['changed_town_ids'] == sorted(changed_towns) and profile['changed_port_ids'] == []
            and profile['changed_platform_nodes'] == 161, 'Greenland marker profile readback differs')
    del old_hgt, raw, after_hgt
    raw = bytearray(read_file(root, 'data/' + NATIVE + 'map_heights.tga')); image = tga(raw, (8161, 4081))
    require(np.array_equal(image[yy, xx], quantized[:, None]*np.ones((1, 3), dtype='uint8')),
            'Greenland TGA after ledger/model differs')
    image[yy, xx] = arrays['height-before-grey'][:, None]
    require(fingerprint(raw) == before[NATIVE+'map_heights.tga'], 'Greenland TGA ledger does not reconstruct exact 2c')
    del image, raw
    rm = np.repeat(np.repeat(mask, 2, 0), 2, 1)
    expected = roughness(arrays['centre-context-land'], arrays['centre-support-mask'], centres)
    expected = expected[2*(y0-b):2*(y1-b), 2*(x0-a):2*(x1-a)][rm]
    require(np.array_equal(expected, arrays['roughness-after-grey']), 'Greenland roughness selected-model ledger differs')
    raw = bytearray(read_file(root, 'data/' + NATIVE + 'map_roughness.tga')); image = tga(raw, (8160, 4080))
    band = image[2*y0:2*y1, 2*x0:2*x1]
    require(np.array_equal(band[rm], expected[:, None]*np.ones((1, 3), dtype='uint8')), 'Greenland roughness native model differs')
    band[rm] = arrays['roughness-before-grey'][:, None]
    require(fingerprint(raw) == before[NATIVE+'map_roughness.tga'], 'Greenland roughness ledger does not reconstruct exact 2c')
    return {'model_nodes': len(xx), 'platform_towns': 31, 'platform_positive_nodes': 262,
            'changed_platform_towns': 19, 'changed_platform_nodes': 161, 'unchanged_port_footprints': 625,
            'raw_preimages_reconstructed': list(NAMES), 'raw_TIFF_quadrature_replayed_here': False}


def unwind(root, current):
    if not current.get('greenland_surface_amendment'):
        return current, None
    root = Path(root)
    require(current['greenland_surface_amendment'] == RECEIPT
            and current.get('greenland_surface_amendment_owner_commit') == OWNER
            and current.get('greenland_surface_amendment_profile') == PROFILE, 'Greenland selected owner/profile differs')
    raw = read_file(root, FOLDER+'/BASELINE-CURRENT-BUILD.json')
    require(hashlib.sha256(raw).hexdigest() == BUILD_SHA, 'Frozen Greenland 2c build differs')
    baseline = strict_json(raw.decode('utf-8')); before, native = baseline['native_data'], current['native_data']
    for key in ('frame', 'counts', 'region_map_amendment', 'region_map_amendment_owner_commit',
                'kizilirmak_map_amendment', 'kizilirmak_map_amendment_owner_commit', 'map_refinement'):
        require(json.dumps(current.get(key), sort_keys=True) == json.dumps(baseline.get(key), sort_keys=True),
                'Greenland changed predecessor binding: ' + key)
    require(current.get('native_data_changed_from_previous_edition') is True and type(native) is dict
            and len(native) == 391 and set(native) == set(before), 'Greenland native inventory/declaration differs')
    for item in native.values():
        record(item)
    require({n for n in native if native[n] != before[n]} == {NATIVE+n for n in NAMES}
            and all(native[NATIVE+n] == OUTPUTS[n] for n in NAMES), 'Greenland undeclared native identity differs')
    verify_packet(root)
    recipe = load(root, RECEIPT)
    require(recipe['baseline_commit'] == BASELINE and recipe['sampling_policy']['positive_support_threshold'] == 32
            and recipe['platform_positive_nodes'] == 262, 'Greenland selected recipe differs')
    for name, expected in recipe['bindings'].items():
        actual = raw if name == 'CURRENT-BUILD.json' else read_file(root, safe_path(name))
        require(fingerprint(actual) == record(expected), 'Greenland protected binding differs: ' + name)
    proof = model_and_reversal(root, before)
    return baseline, {'status': 'PASS_EXACT_2C_GREENLAND_ROLLBACK', 'baseline_commit': BASELINE,
                      'owner_commit': OWNER, 'profile': PROFILE, 'changed_native_paths': [NATIVE+n for n in NAMES],
                      'packet_inventory_sha256': PACKET_SHA, 'model_and_reversal': proof,
                      'other_388_declared_native_records_unchanged': True,
                      'actual_all_native_hashes_checked_here': False, 'editor_or_gameplay_qualified_here': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args(); root = args.root.resolve()
    result = unwind(root, load(root, 'CURRENT-BUILD.json'))[1]
    require(result is not None, 'Greenland profile is not selected')
    print(json.dumps(result, indent=2))
