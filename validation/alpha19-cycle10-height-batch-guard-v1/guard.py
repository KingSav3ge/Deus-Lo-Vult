"""Read-only Alpha 1.0 height-batch QA. Emit one stable JSON result to stdout."""

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys


WORLD_TILES = (3400, 1540)
A_PIN = '511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8'
REGIONS_PIN = 'eed30b49f4492f9afbdf032c7d2034bc0a955d015d6fd52ec5fdbf1637c9fa14'
FEATURES_PIN = 'd6964d2bc92323e607d3c8ef971953f536edbe283b96822fe5e38f5302cca676'
C_PIN = '013945ceb089b45707cf80af71cda1ff78efdd9141384ef789ecdb302fda9782'
FULL_R_PIN = 'a2b5d61225fbd84a7dfd981f587cbae921758ccea9084e2e281c49c687821fb6'
SEA, TOWN, PORT = b'\xe9\x8c\x29', bytes(3), b'\xff'*3  # stored BGR
MAX_EDITS = 4096
MAX_DETAILS = 16
NEIGHBORS = tuple((dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy)
WATCH = {'salalah': (6552, 1034), 'huallaga': (2519, 114)}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_input(path, expected_size, expected_hash, role):
    with path.open('rb') as stream:
        data = stream.read(expected_size + 1)
    require(len(data) == expected_size, f'{role}: size mismatch')
    require(sha256(data) == expected_hash, f'{role}: SHA-256 mismatch')
    return data


def parse_plan(document, high_grid):
    require(isinstance(document, dict) and set(document) == {
        'schema', 'candidate_sha256', 'edits'
    } and document['schema'] == 'dlva-height-batch-plan/1', 'invalid plan envelope')
    pin, rows = document['candidate_sha256'], document['edits']
    require(isinstance(pin, str) and re.fullmatch(r'[0-9a-f]{64}', pin), 'invalid candidate SHA-256')
    require(isinstance(rows, list) and len(rows) <= MAX_EDITS, 'edit limit exceeded or invalid edits')
    width, height = high_grid
    edits = {}
    for row in rows:
        require(isinstance(row, dict) and set(row) == {
            'raw_bottom_xy', 'before_hex', 'after_hex', 'allow_sign_change'
        }, 'invalid edit fields')
        xy = row['raw_bottom_xy']
        require(isinstance(xy, list) and len(xy) == 2
                and all(type(v) is int for v in xy)
                and 0 <= xy[0] < width and 0 <= xy[1] < height, 'invalid edit coordinate')
        index = xy[1]*width + xy[0]
        require(index not in edits, 'duplicate edit coordinate')
        for key in ('before_hex', 'after_hex'):
            require(isinstance(row[key], str) and re.fullmatch(r'[0-9a-f]{8}', row[key]),
                    'invalid little-endian edit word')
        require(row['before_hex'] != row['after_hex'], 'declared edit is byte-identical')
        require(type(row['allow_sign_change']) is bool, 'invalid sign approval')
        edits[index] = (bytes.fromhex(row['before_hex']), bytes.fromhex(row['after_hex']),
                        row['allow_sign_change'])
    return pin, edits


def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON plan key')
        result[key] = value
    return result


def known_plan(variant):
    pins = {'A': A_PIN, 'C': C_PIN, 'full-R': FULL_R_PIN}
    edits = [] if variant != 'C' else [
        {'raw_bottom_xy': [5001, 2171], 'before_hex': '008c0244',
         'after_hex': 'b671f243', 'allow_sign_change': False}
    ]
    return {'schema': 'dlva-height-batch-plan/1', 'candidate_sha256': pins[variant], 'edits': edits}


def height_view(body, width, height):
    require(sys.byteorder == 'little' and struct.calcsize('I') == 4, 'requires little-endian 32-bit words')
    require(len(body) == 8 + 4*width*height and body[:8] == struct.pack('<II', width, height),
            'invalid HGT frame')
    return memoryview(body)[8:].cast('I')


def tile_view(body, width, height):
    header = bytes([0,0,2]) + bytes(9) + struct.pack('<HHBB', width, height, 24, 0)
    require(len(body) == 18 + 3*width*height and body[:18] == header,
            'invalid raw BGR24 TGA frame')
    return memoryview(body)[18:]


def incident_axis(node, tiles):
    if node % 2:
        return (node//2,)
    return tuple(i for i in (node//2-1, node//2) if 0 <= i < tiles)


def support(x, y, w, h, regions, features):
    points = [(tx, ty) for ty in incident_axis(y,h) for tx in incident_axis(x,w)]
    colors, flags = [], []
    for tx,ty in points:
        start = 3*(w*ty+tx)
        colors.append(bytes(regions[start:start+3]))
        flags.append(bytes(features[start:start+3]) != bytes(3))
    sea_count = colors.count(SEA)
    region_type = 'water' if sea_count == len(points) else 'mixed_coast' if sea_count else 'land'
    return {'class':region_type, 'incident_tiles':[list(p) for p in points],
            'land_count':len(points)-sea_count, 'sea_count':sea_count,
            'town':TOWN in colors, 'port':PORT in colors, 'feature':any(flags),
            'one_ordinary_region':len(set(colors)) == 1 and colors[0] not in (SEA,TOWN,PORT)}


def inspect_node(index, a, c, regions, features, tile_size, sign_approved):
    lw,lh = tile_size
    width,height = 2*lw+1,2*lh+1
    y,x = divmod(index,width)
    raw_a,raw_c = struct.pack('<I',a[index]),struct.pack('<I',c[index])
    before, after = struct.unpack('<f',raw_a)[0], struct.unpack('<f',raw_c)[0]
    authored = support(x,y,lw,lh,regions,features)
    result = {'raw_bottom_xy':[x,y], 'hgt_byte_offset':8+4*index,
              'before_hex':raw_a.hex(), 'after_hex':raw_c.hex(),
              'authored_support':authored, 'reasons':[]}
    reasons = result['reasons']
    if not math.isfinite(before) or not math.isfinite(after):
        reasons.append('NONFINITE_HEIGHT')
        return result
    if raw_a == raw_c:
        return result
    if (before > 0) != (after > 0) and not sign_approved:
        reasons.append('UNAPPROVED_SIGN_FLIP')
    if authored['class'] != 'land':
        reasons.append('AUTHORED_WATER_OR_COAST')
        if before <= 0 < after:
            reasons.append('COAST_BRIDGE_RISK')
    if authored['town'] or authored['port'] or authored['feature']:
        reasons.append('PROTECTED_AUTHORED_SUPPORT')
    if authored['class'] == 'land' and not authored['one_ordinary_region']:
        reasons.append('REGION_BOUNDARY_OR_MARKER_SUPPORT')
    if authored['class'] == 'land' and after <= 0:
        reasons.append('NONPOSITIVE_LAND_OUTPUT')
    if not (0 < x < width-1 and 0 < y < height-1):
        reasons.append('INCOMPLETE_EIGHT_NEIGHBORHOOD')
        return result

    # Read both endpoints from each whole case, including adjacent edits.
    neighbors = [index+dy*width+dx for dx,dy in NEIGHBORS]
    a_neighbors = [struct.unpack('<f',struct.pack('<I',a[i]))[0] for i in neighbors]
    c_neighbors = [struct.unpack('<f',struct.pack('<I',c[i]))[0] for i in neighbors]
    if not all(map(math.isfinite,a_neighbors+c_neighbors)):
        reasons.append('NONFINITE_NEIGHBORHOOD')
        return result
    a_center,c_center = Fraction.from_float(before),Fraction.from_float(after)
    a_values,c_values = list(map(Fraction.from_float,a_neighbors)),list(map(Fraction.from_float,c_neighbors))
    worst = max(abs(c_center-cn)-abs(a_center-an) for an,cn in zip(a_values,c_values))
    result['max_edge_step_increase_exact'] = str(worst)
    if worst > 0:
        reasons.append('EDGE_STEP_INCREASE')
    if c_center < min(a_center,*a_values):
        reasons.append('BELOW_BASELINE_STENCIL_MIN')
    if c_center > max(a_center,*a_values):
        reasons.append('ABOVE_BASELINE_STENCIL_MAX')
    return result


def evaluate(a_body, candidate, region_body, feature_body, tile_size, edits, watch=None):
    lw,lh = tile_size
    width,height = 2*lw+1,2*lh+1
    a,c = height_view(a_body,width,height),height_view(candidate,width,height)
    regions,features = tile_view(region_body,lw,lh),tile_view(feature_body,lw,lh)
    changed, extra, extra_sign_flips, extra_nonfinite, first_extra = 0, 0, 0, 0, []
    if a_body != candidate:
        for index,(old,new) in enumerate(zip(a,c)):
            if old == new:
                continue
            changed += 1
            if index not in edits:
                extra += 1
                if (old & 0x7f800000) == 0x7f800000 or (new & 0x7f800000) == 0x7f800000:
                    extra_nonfinite += 1
                else:
                    # Positive signed class for finite binary32 words, including subnormals.
                    extra_sign_flips += (0 < old < 0x7f800000) != (0 < new < 0x7f800000)
                if len(first_extra) < MAX_DETAILS:
                    first_extra.append([index%width,index//width])

    counts, findings, diagnostics = Counter(),[],{}
    def matches(index, edit):
        before, after, _ = edit
        return a[index] == int.from_bytes(before, 'little') and c[index] == int.from_bytes(after, 'little')

    for index, edit in sorted(edits.items()):
        matching = matches(index, edit)
        detail = inspect_node(index,a,c,regions,features,tile_size,matching and edit[2])
        if not matching:
            detail['reasons'].append('DECLARED_WORD_MISMATCH')
        counts.update(detail['reasons'])
        if detail['reasons'] and len(findings) < MAX_DETAILS:
            findings.append(detail)
    if extra:
        counts['UNDECLARED_WORD_CHANGE'] = extra
    if extra_sign_flips:
        counts['UNAPPROVED_SIGN_FLIP'] += extra_sign_flips
    if extra_nonfinite:
        counts['NONFINITE_HEIGHT'] += extra_nonfinite
    for name,(x,y) in (watch or {}).items():
        index = y*width+x
        edit = edits.get(index)
        approved = edit is not None and edit[2] and matches(index, edit)
        diagnostics[name] = inspect_node(index,a,c,regions,features,tile_size,approved)
    status = 'REJECT' if counts else 'PASS' if changed else 'NO_OP'
    return {'schema':'dlva-height-batch-guard-result/1','status':status,'native':'NOT_RUN',
            'changed_words':changed,'undeclared_words':extra,'declared_words':len(edits),
            'reason_counts':dict(counts),'first_undeclared_raw_xy':first_extra,
            'first_rejected_edits':findings,'watch':diagnostics}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('a-hgt','candidate-hgt','regions','features'):
        parser.add_argument('--'+option, type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--reference', choices=('A','C','full-R'))
    mode.add_argument('--plan', type=Path)
    parser.add_argument('--plan-sha256')
    args = parser.parse_args()
    try:
        if args.plan is not None:
            with args.plan.open('rb') as stream:
                raw = stream.read(2**20+1)
            require(len(raw) <= 2**20 and args.plan_sha256 == sha256(raw), 'plan SHA-256 mismatch or too large')
            plan = json.loads(raw, object_pairs_hook=reject_duplicate_keys)
        else:
            require(args.plan_sha256 is None, 'unexpected plan SHA-256 for reference mode')
            plan = known_plan(args.reference)
        lw,lh = WORLD_TILES
        high = (2*lw+1,2*lh+1)
        candidate_pin,edits = parse_plan(plan,high)
        hgt_size,tga_size = 8+4*high[0]*high[1],18+3*lw*lh
        a = read_input(args.a_hgt,hgt_size,A_PIN,'A HGT')
        c = read_input(args.candidate_hgt,hgt_size,candidate_pin,'candidate HGT')
        regions = read_input(args.regions,tga_size,REGIONS_PIN,'regions')
        features = read_input(args.features,tga_size,FEATURES_PIN,'features')
        result = evaluate(a,c,regions,features,WORLD_TILES,edits,WATCH)
        result['input_sha256'] = {'A':A_PIN,'candidate':candidate_pin,'regions':REGIONS_PIN,'features':FEATURES_PIN}
        result['plan_sha256'] = args.plan_sha256
        result['reference'] = args.reference
    except (OSError,ValueError) as exc:
        result = {'schema':'dlva-height-batch-guard-result/1','status':'HOLD',
                  'reason':str(exc),'native':'NOT_RUN'}
    print(json.dumps(result,sort_keys=True,separators=(',',':')))
    return 0 if result['status'] in ('PASS','NO_OP') else 2


if __name__ == '__main__':
    raise SystemExit(main())
