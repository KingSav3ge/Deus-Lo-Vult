"""Reproduce the held France opening role audit against Alpha 1.5 source bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys


BASE = {
    'ref': 'codex/alpha15-source-sync-20261120',
    'commit': '2cf38d1af78cb5a83d06d66503b9d136df51a71a',
    'tree': 'dcbb23f308f1da0cdbd2286f4d548a2b0673a68c',
}
NATIVE = {
    'scene': 'data/world/maps/campaign/imperial_campaign/descr_strat.txt',
    'pool': 'data/descr_names.txt',
    'characters': 'data/descr_character.txt',
    'traits': 'data/export_descr_character_traits.txt',
    'factions': 'data/descr_sm_factions.txt',
    'regions': 'data/world/maps/base/descr_regions.txt',
    'region_map': 'data/world/maps/base/map_regions.tga',
}
PATHS = {
    'manifest': 'CURRENT-SOURCE-BASELINE.json',
    'providers': 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json',
    'writing': 'docs/CAMPAIGN_1180_WRITING_01.md',
    **{role: 'authoring/current-source36/' + path for role, path in NATIVE.items()},
}
BLOBS = {
    'manifest': '88b7515b8c3d589a8d3f2e10f7957158c8246196',
    'providers': 'c15396c0bde1de2beca6301948fccb854860f5f0',
    'writing': '726d141cf2467e21fe742cb75661015c76681afd',
    'scene': '112d93a4e9d010575aa5fb8ea86380fcedf7b1cc',
    'pool': '8f89ceffdc780ec10d27505c57ccbbbd223dfe06',
    'characters': '4f3b0a7d2ca7af8ecd0e27add390ff747241609c',
    'traits': '72a66f43bcf8e24d271341d7ab75d3ce5db28c04',
    'factions': 'c23d8d86b085ef05a9e48e23b25927ee6877e1fb',
    'regions': 'cd153ac77a4f1336f141fc6a5e7cfd355b1224ef',
}
LFS_POINTER = '078319da4b69faa78ee561858b0dae9a78516235'
LFS_SHA = '411617c7178f2902503d744585d2e603da745d464da8a2da66c837799924f5e7'
CAPTIONS = '8448a077609696c80354882476df4665de43098d6fa4fe8d82ecf4c196dbd83d'
FACTIONS = rb'^faction[ \t]+([a-z0-9_]+),'
ACTORS = rb'^character[ \t]+([^,\r\n]+),([^\r\n]*)'
PARIS_XY = (2378, 1082)
CAPETIANS = (('louis_vii', 'senior_king'), ('philippe_ii', 'crowned_junior_king'))
ALAIN = b'Alain'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def partition(raw, pattern):
    heads = list(re.finditer(pattern, raw, re.M))
    starts = [m.start() for m in heads] + [len(raw)]
    return [(head[1], starts[i], raw[starts[i]:starts[i+1]]) for i, head in enumerate(heads)]


def only(rows, key):
    picked = [(at, body) for label, at, body in rows if label == key]
    need(len(picked) == 1, 'Missing or ambiguous section: ' + key.decode())
    return picked[0]


def located(scene, owner, at, match):
    return {'faction': owner.decode(), 'name_token': match[1].decode('cp1252'),
            'scene_line': scene.count(b'\n', 0, at+match.start())+1,
            'byte_offset': at+match.start(), 'header': pin(match[0])}


def paris(raw, regions):
    width, height = struct.unpack_from('<HH', raw, 12)
    need(raw[:12] == b'\0\0\x02'+b'\0'*9 and raw[16:18] == b'\x18\0'
         and (width, height) == (3400, 1540) and len(raw) == 18+3*width*height, 'Unexpected raster layout')
    x, y = PARIS_XY
    def rgb(px, py):
        offset = 18 + 3*(py*width+px)
        return list(raw[offset:offset+3][::-1])
    marker, neighbours = rgb(x,y), [rgb(px,py) for px,py in ((x+1,y),(x-1,y),(x,y+1),(x,y-1))]
    descriptor = rb'^Ile_de_France_Province\n[ \t]+legion: LIle_de_France\n[ \t]+Paris\n[ \t]+france\n[^\n]+\n[ \t]+124 106 198[ \t]*$'
    need(marker == [0,0,0] and neighbours == [[124,106,198]]*4
         and len(re.findall(descriptor, regions, re.M)) == 1, 'Paris map/descriptor join differs')
    return {'settlement': 'Paris', 'region': 'Ile_de_France_Province', 'game_xy': list(PARIS_XY),
            'marker_rgb': marker, 'orthogonal_region_rgb': neighbours[0]}


def check_bindings(rows, royal_slot):
    need(len(rows) == 2 and tuple((r['person_id'],r['historical_role']) for r in rows) == CAPETIANS,
         'Historical royal roles collapsed or reordered')
    need(all(r['runtime_actor_id'] is None and r['source_binding'] is None for r in rows),
         'Historical identity promoted to a source or runtime binding')
    need(rows[0]['possible_carrier'] == royal_slot and rows[1]['possible_carrier'] is None,
         'Carrier shared or claimed by the junior king')


def verify(inputs):
    for role, expected in BLOBS.items():
        data = inputs[role]
        actual = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        need(actual == expected, 'Input fingerprint differs: '+role)
    for role, size, sha in (('region_map',15708018,LFS_SHA),('retained_names',618554,CAPTIONS)):
        need(pin(inputs[role]) == {'bytes':size,'sha256':sha}, 'Input fingerprint differs: '+role)

    selected = json.loads(inputs['manifest'])['active_authoring_data']
    routes = json.loads(inputs['providers'])['targets']
    providers = {row['runtime_target_path']:row for row in routes}
    need(len(selected) == 414 and len(routes) == len(providers) == 40, 'Selected source inventory differs')
    for role,path in NATIVE.items():
        need(selected[path] == pin(inputs[role]), 'Selected provider digest differs: '+role)
        if role != 'region_map':
            need(providers[path]['canonical_authoring_path'] == PATHS[role]
                 and providers[path]['after'] == selected[path], 'Selected provider route differs: '+role)
    need(all(p not in selected and p not in providers for p in ('data/text/names.txt','data/text/english/names.txt')),
         'Effective caption inventory differs')

    scene = inputs['scene']
    need(b'\nstart_date 1180 summer\n' in scene and b'\ntimescale 0.50\n' in scene, 'Native opening differs')
    sections = partition(scene, FACTIONS)
    at, france = only(sections, b'france')
    actors = list(re.finditer(ACTORS, france, re.M))
    leaders = [m for m in actors if b' leader' in m[2].split(b',')]
    heirs = [m for m in actors if b' heir' in m[2].split(b',')]
    household = re.findall(rb'^[ \t]*(?:character_record|relative)[ \t]', france, re.M)
    need(len(actors) == 22 and len(leaders) == 1 and not heirs and not household, 'French household or slots differ')
    leader = leaders[0]
    slot = located(scene,b'france',at,leader)
    need(leader[1] == ALAIN and leader[2] == b' named character, male, leader, age 35, x 2378, y 1082'
         and slot['scene_line'] == 3401 and slot['byte_offset'] == 48988, 'French slot locator differs')
    end = scene.index(b'\n\n',slot['byte_offset'])+1
    slot['actor_record'] = pin(scene[slot['byte_offset']:end])
    need(slot['actor_record']['sha256'] == '9485afb0e3dea674857ef0f866a194ebadbd8d2eda57fee865a8d808dab64bf1',
         'French bodyguard record differs')
    region_pattern = rb'^[ \t]*region[ \t]+Ile_de_France_Province[ \t]*$'
    need(len(re.findall(region_pattern,france,re.M)) == len(re.findall(region_pattern,scene,re.M)) == 1,
         'Paris scene owner differs')
    host = paris(inputs['region_map'],inputs['regions'])

    aliases, collisions = [], []
    for owner, offset, block in sections:
        for actor in re.finditer(ACTORS,block,re.M):
            first = actor[1].split()[0].lower()
            if first == b'alain':
                collisions.append(located(scene,owner,offset,actor))
            if first in (b'louis',b'philippe',b'philip',b'phillip',b'ludovic'):
                aliases.append(located(scene,owner,offset,actor))
    need([(c['faction'],c['scene_line']) for c in collisions] ==
         [('jerusalem',2367),('france',3401),('brittany',30649),('toulouse',30704),('tripoli',31037)]
         and not aliases, 'Actor alias inventory differs')

    _, declaration = only(partition(inputs['factions'],rb'^faction[ \t]+([a-z0-9_]+)\b'),b'france')
    need(re.search(rb'^has_family_tree[ \t]+yes\b',declaration,re.M), 'French family capability differs')
    _, named = only(partition(inputs['characters'],rb'^type[ \t]+([^\r\n]+)'),b'named character')
    _, models = only(partition(named,rb'^faction[ \t]+([a-z0-9_]+)\b'),b'france')
    need(re.findall(rb'^strat_model[ \t]+(\w+)[ \t]*;[ \t]*(heir|leader)\b',models,re.M)
         == [(b'northern_general',b'heir'),(b'france_king',b'leader')], 'French role models differ')
    trigger_rows = []
    for name,offset,body in partition(inputs['traits'],rb'^Trigger[ \t]+(\w+)'):
        if name.startswith(b'Seat_of_Power_france_'):
            need(b'FactionType france' in body and b'IsFactionLeader' in body, 'Paris trait role predicate differs')
            trigger_rows.append({'id':name.decode(),'line':inputs['traits'].count(b'\n',0,offset)+1})
    need([t['line'] for t in trigger_rows] == [18816,18826,18836], 'Paris authority triggers differ')

    _, pool = only(partition(inputs['pool'],rb'^faction:[ \t]+([a-z0-9_]+)'),b'france')
    groups = partition(pool,rb'^[ \t]+(characters|surnames|women)[ \t]*$')
    tokens = ('Alain','Louis','Philippe','Philip','Phillip','Capet')
    counts = {key:only(groups,b'surnames' if key=='Capet' else b'characters')[1].split().count(key.encode())
              for key in tokens}
    need(list(counts.values()) == [1,5,1,5,0,1], 'French pool counts differ')
    dictionary = inputs['retained_names'].decode('utf-16')
    captions = {key:[m for m in re.findall(r'^\{'+re.escape(key)+r'\}([^\r\n]*)',dictionary,re.M)]
                for key in (*tokens,'Louis VII','Philippe II','Auguste')}
    need(all(rows == [key]*count for (key,rows),count in zip(captions.items(),(1,7,2,7,2,1,0,0,0))),
         'Retained name captions differ')

    writing = inputs['writing']
    _, copy = only(partition(writing,rb'^### ([^\r\n]+)'),b'France - Kingdom of France')
    _, chronicle = only(partition(writing,rb'^### ([^\r\n]+)'),b'Chronicle: The French Crown')
    need(all(token in copy for token in (b'Louis VII',b'Philip Augustus',b'already crowned'))
         and b'as sole king' in chronicle and b'1180-09-01 to 1180-09-30 (month)' in chronicle,
         'Published Campaigns France link differs')

    bindings = [
        {'person_id':CAPETIANS[0][0],'historical_role':CAPETIANS[0][1],'display_name':'Louis VII',
         'candidate_given_name_token':'Louis','possible_carrier':slot,'source_binding':None,'runtime_actor_id':None},
        {'person_id':CAPETIANS[1][0],'historical_role':CAPETIANS[1][1],'display_name':'Philippe II (Philip Augustus)',
         'candidate_given_name_token':'Philippe','historical_age_at_april_opening':14,'possible_carrier':None,
         'source_binding':None,'runtime_actor_id':None},
    ]
    check_bindings(bindings,slot)
    return {
        'schema':'dlva-france-opening-carrier-audit/1','base':BASE,
        'readset':{role:{'path':PATHS.get(role),**pin(raw)} for role,raw in inputs.items()},
        'map_lfs_pointer_blob':LFS_POINTER,'historical_opening':'1180-04-14 Julian',
        'source_opening':'Summer 1180 / timescale 0.50','scene_paris':host,
        'france':{'actors':len(actors),'leaders':len(leaders),'heirs':len(heirs),'family_rows':len(household),
                  'role_models':{'leader':'france_king','heir':'northern_general'},'seat_of_power_source_triggers':trigger_rows},
        'bindings':bindings,'alain_occurrences':collisions,'opening_historical_name_actor_matches':aliases,
        'given_and_surname_pool_counts':counts,'retained_caption_counts':{key:len(rows) for key,rows in captions.items()},
        'campaigns_join':{'path':PATHS['writing'],'historical_roles_only':True,
                          'death_date_precision':'September 1180 month','same_cycle_receiver_review':None},
        'held':{'effective_name_or_title_rendering':None,'junior_crown_slot':None,'succession_trigger':None},
        'active_edits':0,
    }


def self_test(inputs, result):
    from copy import deepcopy
    def rejects(call, reason):
        try:
            call()
        except ValueError as error:
            need(reason in str(error), 'Unexpected rejection: '+str(error))
        else:
            raise ValueError('Accepted negative case: '+reason)

    for role, raw in inputs.items():
        variant = bytes([raw[0]^1])+raw[1:]
        rejects(lambda:verify({**inputs,role:variant}),'Input fingerprint differs: '+role)
    start = result['bindings']
    candidate = start[0]['possible_carrier']
    for i,field,value,reason in (
        (0,'historical_role','crowned_junior_king','roles collapsed'),
        (1,'possible_carrier',candidate,'Carrier shared'),
        (0,'possible_carrier',result['alain_occurrences'][0],'Carrier shared'),
        (1,'runtime_actor_id','Philippe','Historical identity promoted'),
        (0,'source_binding',candidate,'Historical identity promoted'),
    ):
        rows = deepcopy(start)
        rows[i][field] = value
        rejects(lambda:check_bindings(rows,candidate),reason)
    return len(inputs)+5


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path.cwd())
    p.add_argument('--retained-names',type=Path,required=True)
    p.add_argument('--compare',type=Path)
    p.add_argument('--self-test',action='store_true')
    args = p.parse_args()
    try:
        inputs = {key:(args.root/path).read_bytes() for key,path in PATHS.items()}
        inputs['retained_names'] = args.retained_names.read_bytes()
        result = verify(inputs)
        raw = (json.dumps(result,indent=2,ensure_ascii=True)+'\n').encode()
        if args.compare:
            need(raw == args.compare.read_bytes(),'Stored receipt differs')
        if args.self_test:
            print(f'{self_test(inputs,result)} rejection checks passed.',file=sys.stderr)
        sys.stdout.buffer.write(raw)
    except (OSError,ValueError,KeyError) as error:
        p.exit(1,str(error)+'\n')


if __name__ == '__main__':
    main()
