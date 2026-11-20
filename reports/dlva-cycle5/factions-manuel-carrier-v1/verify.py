"""Reproduce the Alpha 1.4 one-incumbent preview, entirely in memory."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import struct
import sys


BASE = {
    'commit': '49ab5592fd28680e5391c82275154d2b5c074fe4',
    'tree': '441414e451b66f2dcba57894aff4399f6db7893c',
    'ref': 'codex/alpha14-source-sync-20261120',
}
CAMPAIGN = 'data/world/maps/campaign/imperial_campaign/'
MAP = 'data/world/maps/base/'
NATIVE = {
    'scene': CAMPAIGN + 'descr_strat.txt', 'script': CAMPAIGN + 'campaign_script.txt',
    'pool': 'data/descr_names.txt', 'regions': MAP + 'descr_regions.txt', 'map': MAP + 'map_regions.tga',
}
PATHS = {
    'manifest': 'CURRENT-SOURCE-BASELINE.json',
    'providers': 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json',
    'prior': 'reports/dlva-cycle4/factions-byzantine-household-v1/FEASIBILITY.json',
    **{role: 'authoring/current-source36/' + path for role, path in NATIVE.items()},
}
# Git blobs verified through the exact Alpha 1.4 commit.
GIT_BLOBS = {
    'manifest': '88b7515b8c3d589a8d3f2e10f7957158c8246196',
    'providers': 'c15396c0bde1de2beca6301948fccb854860f5f0',
    'prior': 'e233defdd2f3e07a7398cf81fc335bca349d401f',
    'scene': '112d93a4e9d010575aa5fb8ea86380fcedf7b1cc',
    'script': '34fb40758f9ebdf4158d499b70f96d162d452699',
    'pool': '8f89ceffdc780ec10d27505c57ccbbbd223dfe06',
    'regions': 'cd153ac77a4f1336f141fc6a5e7cfd355b1224ef',
}
MAP_POINTER = '078319da4b69faa78ee561858b0dae9a78516235'
MAP_PIN = (15708018, '411617c7178f2902503d744585d2e603da745d464da8a2da66c837799924f5e7')
CAPTIONS = (618554, '8448a077609696c80354882476df4665de43098d6fa4fe8d82ecf4c196dbd83d')
SCENE_BEFORE = (536290, 'afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22')
SCENE_AFTER = (536298, '05923d70db2c455d5b973ba5fc5a87b7862d032773112f26aacfaeb6f1287f22')
OLD_ACTOR = (131, 'c9283866a4803a362198d1f266428437012670ccf9954b9133eaba7e35983a3e')
NEW_ACTOR = (139, 'fcf304a42942243e69ebc292f14288ee2b9767071e75ec02794d98acb32ce737')
OWNER = b'byzantine_empire'
REGION = b'Durres_Province'
XY = (2662, 951)
OLD_NAME, NEW_NAME = b'Adrianos', b'Manouil Komnenos'
OLD_AGE, NEW_AGE = b'35', b'61'
FACTIONS = rb'^faction[ \t]+([a-z0-9_]+),'
ACTORS = rb'^character[ \t]+([^,\r\n]+),([^\r\n]*)'
LEADER_TAIL = rb' named character, male, leader, age ([0-9]+), x ([0-9]+), y ([0-9]+)'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def exact(raw, expected):
    return pin(raw) == {'bytes': expected[0], 'sha256': expected[1]}


def git_blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def section(raw, pattern, target):
    headings = list(re.finditer(pattern, raw, re.M))
    matches = [i for i, row in enumerate(headings) if row[1] == target]
    need(len(matches) == 1, 'Requested section is absent or ambiguous')
    i = matches[0]
    start = headings[i].start()
    end = headings[i+1].start() if i+1 < len(headings) else len(raw)
    return start, raw[start:end]


def locate(scene, expected_name, expected_age):
    base, byz = section(scene, FACTIONS, OWNER)
    leaders = [m for m in re.finditer(ACTORS, byz, re.M) if b' leader' in m[2].split(b',')]
    need(len(leaders) == 1, 'Byzantine leader slot differs')
    leader = leaders[0]
    fields = re.fullmatch(LEADER_TAIL, leader[2])
    need(fields is not None and leader[1] == expected_name and fields[1] == expected_age
         and tuple(map(int, fields.groups()[1:])) == XY, 'Durrës leader identity differs')
    start, header_end = base + leader.start(), base + leader.end()
    finish = scene.index(b'\n\n', header_end) + 1
    return start, header_end, finish


def carrier_preview(scene, inverse=False):
    """Accept only the exact preimage or postimage for the requested direction."""
    source, dest = (SCENE_AFTER, SCENE_BEFORE) if inverse else (SCENE_BEFORE, SCENE_AFTER)
    need(exact(scene, source), 'Scene preimage mismatch')
    old, new = ((NEW_NAME, NEW_AGE), (OLD_NAME, OLD_AGE)) if inverse else ((OLD_NAME, OLD_AGE), (NEW_NAME, NEW_AGE))
    before_actor, after_actor = (NEW_ACTOR, OLD_ACTOR) if inverse else (OLD_ACTOR, NEW_ACTOR)
    start, header_end, finish = locate(scene, *old)
    need(start == 18930 and exact(scene[start:finish], before_actor), 'Precise carrier span differs')
    header = scene[start:header_end]
    revised = header.replace(old[0]+b',', new[0]+b',', 1)
    revised = revised.replace(b'age '+old[1]+b',', b'age '+new[1]+b',', 1)
    record_after = revised + scene[header_end:finish]
    result = scene[:start] + revised + scene[header_end:]
    need(exact(record_after, after_actor) and exact(result, dest), 'Carrier postimage differs')
    return result


def host_from_map(raw, regions):
    width, height = struct.unpack_from('<HH', raw, 12)
    need(raw[:12] == b'\0\0\x02' + b'\0'*9 and raw[16:18] == b'\x18\0'
         and (width, height) == (3400, 1540) and len(raw) == 18+3*width*height,
         'Pinned raster format differs')
    # TGA payload is BGR, bottom-left origin, so raw row == game y.
    x, y = XY
    offset = 18 + 3*(y*width+x)
    marker = list(raw[offset:offset+3][::-1])
    east = list(raw[offset+3:offset+6][::-1])
    matcher = (rb'^Durres_Province\n[ \t]+legion: LDurres\n[ \t]+Durres\n'
               rb'[ \t]+([a-z_]+)\n[^\n]*\n[ \t]+(\d+ \d+ \d+)\n')
    rows = re.findall(matcher, regions, re.M)
    need(len(rows) == 1, 'Durrës descriptor differs')
    colour = list(map(int, rows[0][1].split()))
    need(marker == [0, 0, 0] and colour == east == [221, 70, 195], 'Durrës raster join differs')
    return {'settlement': 'Durrës', 'region': REGION.decode(), 'game_xy': list(XY),
            'top_down_image_xy': [x, height-1-y], 'marker_rgb': marker, 'east_region_rgb': east,
            'descriptor_creator_or_base': rows[0][0].decode(), 'live_passability': None,
            'historical_presence_of_manuel': None}


def verify(inputs):
    for role, expected in GIT_BLOBS.items():
        need(git_blob(inputs[role]) == expected, 'Exact input mismatch: '+role)
    for role, expected in (('map', MAP_PIN), ('english_dictionary', CAPTIONS)):
        need(exact(inputs[role], expected), 'Exact input mismatch: '+role)

    manifest = json.loads(inputs['manifest'])
    selected = manifest['active_authoring_data']
    provider_rows = json.loads(inputs['providers'])['targets']
    routes = {r['runtime_target_path']: r for r in provider_rows}
    need(len(selected) == 414 and len(routes) == len(provider_rows) == 40, 'Selected input set differs')
    for role, path in NATIVE.items():
        need(selected[path] == pin(inputs[role]), 'Selected digest differs: '+role)
        if role != 'map':
            need(routes[path]['after'] == selected[path] and routes[path]['canonical_authoring_path'] == PATHS[role],
                 'Selected provider differs: '+role)
    caption_paths = ('data/text/names.txt', 'data/text/english/names.txt')
    need(all(p not in routes and p not in selected for p in caption_paths), 'Selected names routing was changed')

    scene = inputs['scene']
    need(b'\nstart_date 1180 summer\n' in scene and b'\ntimescale 0.50\n' in scene, 'Opening header differs')
    byz_start, byz = section(scene, FACTIONS, OWNER)
    site_pattern = rb'^[ \t]*region[ \t]+Durres_Province[ \t]*$'
    need(len(re.findall(site_pattern, byz, re.M)) == len(re.findall(site_pattern, scene, re.M)) == 1,
         'Durrës scene owner differs')
    host = host_from_map(inputs['map'], inputs['regions'])
    host['scene_owner'] = OWNER.decode()
    host['scene_region_line'] = scene[:re.search(site_pattern, scene, re.M).start()].count(b'\n') + 1
    start, line_end, finish = locate(scene, OLD_NAME, OLD_AGE)
    projected = carrier_preview(scene)
    need(carrier_preview(projected, inverse=True) == scene, 'Exact inverse failed')
    serbia_start, serbia = section(scene, FACTIONS, b'serbia')
    foreign, = re.finditer(rb'^character[ \t]+Adrianos,[^\r\n]+', serbia, re.M)
    adult, = re.finditer(rb'^character[ \t]+Aleksios, general, male, age 20, x 2689, y 944$', byz, re.M)
    collision_lines = {
        'serbia_adrianos': scene.count(b'\n', 0, serbia_start+foreign.start())+1,
        'byzantine_aleksios_age_20': scene.count(b'\n', 0, byz_start+adult.start())+1,
    }
    need(collision_lines == {'serbia_adrianos': 30515, 'byzantine_aleksios_age_20': 1593},
         'Other actor locators differ')

    prior = json.loads(inputs['prior'])
    old_projected = prior['carrier_only_replay']
    need(old_projected['scene_after'] == pin(projected)
         and prior['mapping'][0]['source_carrier']['byte_offset'] == start,
         'Prior incumbent receipt does not join')
    names = section(inputs['pool'], rb'^faction:[ \t]+([a-z0-9_]+)', OWNER)[1]
    category = rb'^[ \t]+(characters|surnames|women)[ \t]*$'
    for role, key in ((b'characters', b'Manouil'), (b'surnames', b'Komnenos')):
        need(section(names, category, role)[1].split().count(key) == 1, 'Expected token is absent or ambiguous')
    captions = inputs['english_dictionary'].decode('utf-16').splitlines()
    for key in ('Manouil', 'Komnenos'):
        need([row for row in captions if row.startswith('{'+key+'}')] == ['{'+key+'}'+key],
             'Retained caption differs: '+key)
    identity_words = rb'\b(?:Adrianos|Manouil|Manuel|Komnenos|Alexios|Aleksios)\b'
    active_script_lines = [row.split(b';', 1)[0] for row in inputs['script'].splitlines()]
    need(not any(re.search(identity_words, row, re.I) for row in active_script_lines),
         'Exact selected starting script has a direct name reference')

    born, opening = date(1118, 11, 28), date(1180, 4, 14)
    age = opening.year-born.year-((opening.month, opening.day)<(born.month,born.day))
    need(age == int(NEW_AGE), 'Manuel opening age differs')
    return {
        'schema': 'dlva-manuel-one-incumbent-preview/1', 'base': BASE,
        'readset': {k: {'path': PATHS.get(k), **pin(raw)} for k, raw in inputs.items()},
        'map_lfs_pointer_blob': MAP_POINTER,
        'design_opening': '1180-04-14 Julian', 'source_opening': 'Summer 1180 / timescale 0.50',
        'host': host,
        'incumbent': {'person_id': 'manuel_i_komnenos', 'historical_age': age,
                      'source_line': scene.count(b'\n', 0, start)+1, 'source_byte_offset': start,
                      'before_tokens': ['Adrianos', 35], 'after_tokens': ['Manouil Komnenos', 61],
                      'before_actor': pin(scene[start:finish]),
                      'after_actor': pin(projected[start:finish+len(projected)-len(scene)]),
                      'unchanged_army_suffix': pin(scene[line_end:finish]), 'operational_actor_id': None},
        'projection': {'before': pin(scene), 'after': pin(projected), 'changed_fields': ['name', 'age'],
                       'exact_inverse': True, 'same_as_prior_carrier_postimage': True},
        'preserved_other_actor_lines': collision_lines,
        'held': {'effective_captions': None, 'younger_alexios': None, 'maria_regency': None,
                 'event_effect': None, 'native_activation': None},
        'active_data_edits': 0,
    }


def self_test(inputs, result):
    def rejects(call, reason):
        try:
            call()
        except ValueError as error:
            need(reason in str(error), 'Unexpected test result: '+str(error))
        else:
            raise ValueError('Unexpected acceptance: '+reason)

    for role, raw in inputs.items():
        changed = bytes([raw[0] ^ 1]) + raw[1:]
        rejects(lambda: verify({**inputs, role: changed}), 'Exact input mismatch: '+role)
    scene = inputs['scene']
    after = carrier_preview(scene)
    rejects(lambda: carrier_preview(after), 'Scene preimage mismatch')
    rejects(lambda: carrier_preview(scene, inverse=True), 'Scene preimage mismatch')
    start = result['incumbent']['source_byte_offset']
    rejects(lambda: locate(scene[:start]+scene[start:].replace(b'x 2662', b'x 2673', 1), OLD_NAME, OLD_AGE),
            'Durrës leader identity differs')
    rejects(lambda: locate(scene, b'Aleksios', b'20'), 'Durrës leader identity differs')
    serbia = section(scene, FACTIONS, b'serbia')[1]
    rejects(lambda: locate(serbia, OLD_NAME, OLD_AGE), 'Requested section')
    return len(inputs)+5


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--retained-names', type=Path, required=True)
    parser.add_argument('--compare', type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    try:
        inputs = {key: (args.root/path).read_bytes() for key, path in PATHS.items()}
        inputs['english_dictionary'] = args.retained_names.read_bytes()
        result = verify(inputs)
        report = (json.dumps(result, indent=2, ensure_ascii=True)+'\n').encode()
        if args.compare:
            need(report == args.compare.read_bytes(), 'Stored receipt differs')
        if args.self_test:
            print(f'{self_test(inputs, result)} rejection checks passed.', file=sys.stderr)
        sys.stdout.buffer.write(report)
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, str(error)+'\n')


if __name__ == '__main__':
    main()
