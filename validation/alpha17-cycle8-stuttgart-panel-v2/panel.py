"""Read-only exact A/C replay of the frozen Stuttgart alternate panel."""

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import struct


CORNERS = (0, 2, 6, 8)
STATS = ('centre', 'mean9', 'corners')
DELTAS = tuple((x, y) for y in (-1, 0, 1) for x in (-1, 0, 1))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def stats(words):
    decoded = [struct.unpack('<f', word)[0] for word in words]
    if not all(math.isfinite(value) and value > 0 for value in decoded):
        return None
    values = tuple(Fraction.from_float(value) for value in decoded)
    return values[4], sum(values) / 9, sum(values[i] for i in CORNERS) / 4


def choose(eligible, a_probe, c_probe):
    flats = [row for row in eligible if row[2][0] == row[2][1] == row[2][2]]
    require(bool(flats), 'no estimator-invariant fit sites')
    low = min(flats, key=lambda row: (row[2][0], row[1], row[0]))
    high = min(flats, key=lambda row: (-row[2][0], row[1], row[0]))
    require(low[2][0] < c_probe < a_probe < high[2][0], 'flat fits do not bracket the probe')

    def held_out(left, right):
        bracket = [row for row in eligible if left < row[2][0] < right]
        require(bool(bracket), 'empty open held-out bracket')
        return min(bracket, key=lambda row: (-abs(row[2][0] - row[2][1]), row[1], row[0]))

    held_low = held_out(low[2][0], c_probe)
    held_high = held_out(a_probe, high[2][0])
    require(all(held[2][0] != held[2][1] for held in (held_low, held_high)),
            'held-out site does not discriminate centre and mean9')
    return {'flat_low':low, 'flat_high':high, 'held_low':held_low, 'held_high':held_high}


def read_pinned(path, pin):
    with path.open('rb') as stream:
        data = stream.read(pin['bytes'] + 1)
    require(len(data) == pin['bytes'] and sha256(data) == pin['sha256'],
            f'input size or SHA-256 mismatch for {path.name}')
    return data


def require_one_word(a, c, operation):
    off = operation['offset']
    left, right = memoryview(a), memoryview(c)
    require(len(left) == len(right)
            and left[off:off+4].hex() == operation['before_hex']
            and right[off:off+4].hex() == operation['after_hex']
            and left[:off] == right[:off]
            and left[off+4:] == right[off+4:], 'A/C differ outside the exact probe word')


def verify_reported(exact_value, quoted):
    places = len(quoted.split('.')[1]) if '.' in quoted else 0
    return round(exact_value, places) == Fraction(quoted)


def replay(manifest, bodies):
    m = manifest
    a, c, regions, features = (bodies[key] for key in (
        'A_hgt', 'C_hgt', 'common_regions_tga', 'common_features_tga'))
    logical_w, logical_h = m['selection']['logical_grid']
    high_w, high_h = m['selection']['high_grid']
    header = struct.pack('<II', high_w, high_h)
    require(a[:8] == c[:8] == header, 'HGT header differs')
    tga_header = bytes([0,0,2]) + bytes(9) + struct.pack('<HHBB', logical_w, logical_h, 24, 0)
    require(regions[:18] == features[:18] == tga_header, 'authored TGA header differs')
    require_one_word(a, c, m['probe'])

    def rgb(body, x, y):
        i = 18 + 3 * (logical_w * y + x)
        return body[i:i+3][::-1]

    def stencil(body, x, y):
        u,v = 2*x+1, 2*y+1
        offsets = (8+4*(high_w*(v+dy)+u+dx) for dx,dy in DELTAS)
        return tuple(body[off:off+4] for off in offsets)

    def authored_halo(body, x, y, color):
        return all(rgb(body,x+dx,y+dy) == color for dx,dy in DELTAS)

    q = m['selection']
    x0,y0 = q['centre_tile']
    radius = q['radius_inclusive']
    require(radius+1 <= x0 < logical_w-radius-1 and radius+1 <= y0 < logical_h-radius-1,
            'incomplete candidate halo')
    eligible = []
    feature_clear = 0
    for y in range(y0-radius,y0+radius+1):
        for x in range(x0-radius,x0+radius+1):
            if max(abs(x-x0),abs(y-y0)) < q['excluded_chebyshev_distance_lt']:
                continue
            if not authored_halo(features,x,y,bytes(q['feature_rgb'])):
                continue
            feature_clear += 1
            if authored_halo(regions,x,y,bytes(q['regional_rgb'])):
                values = stats(stencil(a,x,y))
                if values is not None:
                    eligible.append((x,y,values))
    require(feature_clear == m['local_readback']['empty_feature_halos_outside_exclusion'],
            'exact feature-halo count differs')
    require(len(eligible) == q['reported_eligible'], 'reported eligibility count differs')
    a_probe, c_probe = stats(stencil(a,x0,y0)), stats(stencil(c,x0,y0))
    require(a_probe is not None and c_probe is not None, 'nonpositive probe support')
    drops = {k:str(v1-v2) for k,v1,v2 in zip(STATS,a_probe,c_probe)}
    require(all(Fraction(drops[key]) == Fraction(expected)
                for key,expected in m['probe']['expected_source_drop_A_minus_C'].items()),
            'probe hypothesis drop differs')
    ranked = choose(eligible,a_probe[0],c_probe[0])
    xn,yn = q['adjacent_negative_tile']
    negative_words = stencil(a,xn,yn)
    negative = stats(negative_words)
    require(negative is not None and len(set(negative_words)) == 1,
            'adjacent negative lost its estimator-invariant support')
    ranked['adjacent_negative'] = (xn,yn,negative)

    points = {}
    for role,(x,y,values) in ranked.items():
        reported = m['reported_points'][role]
        require([x,y] == reported['tile_bottom_xy'], f'reported {role} coordinate differs')
        u,v = 2*x+1,2*y+1
        require([u,v] == reported['hgt_bottom_xy']
                and 8+4*(high_w*v+u) == reported['hgt_center_offset'],
                f'reported {role} offset differs')
        require(all(verify_reported(val,reported['reported_A_stats_decimal'][k])
                    for k,val in zip(STATS,values)), f'reported {role} summaries differ')
        sample_a, sample_c = stencil(a,x,y), stencil(c,x,y)
        require(sample_a == sample_c, f'{role} is not an A/C-equal source stencil')
        points[role] = {'tile_bottom_xy':[x,y], 'hgt_bottom_xy':[u,v],
                        'words_A_C_le_hex':[word.hex() for word in sample_a],
                        'stats_exact':{k:str(v) for k,v in zip(STATS,values)}}
    return {'status':'OFFLINE_SOURCE_PANEL_REPLAY_MATCH', 'eligible':len(eligible),
            'points':points, 'probe_drops_in_encoded_units':drops,
            'probe_A_words_le_hex':[w.hex() for w in stencil(a,x0,y0)],
            'probe_C_words_le_hex':[w.hex() for w in stencil(c,x0,y0)],
            'registration':'HELD', 'native':'NOT_RUN'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panel-sha256', required=True)
    forms = {'a-hgt':'A_hgt','c-hgt':'C_hgt','regions':'common_regions_tga',
             'features':'common_features_tga'}
    for name in forms:
        parser.add_argument('--'+name, required=True, type=Path)
    args = parser.parse_args()
    try:
        raw = Path(__file__).with_name('PANEL.json').read_bytes()
        require(sha256(raw) == args.panel_sha256, 'panel SHA-256 mismatch')
        manifest = json.loads(raw)
        require(manifest.get('schema') == 'dlva-stuttgart-offline-alternate-panel/2', 'wrong panel schema')
        bodies = {key:read_pinned(getattr(args,cli.replace('-','_')),manifest['inputs'][key])
                  for cli,key in forms.items()}
        result = replay(manifest,bodies)
    except (OSError, ValueError) as exc:
        print(json.dumps({'status':'HOLD','native':'NOT_RUN','reason':str(exc)}, sort_keys=True))
        return 2
    result['panel_sha256'] = args.panel_sha256
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
