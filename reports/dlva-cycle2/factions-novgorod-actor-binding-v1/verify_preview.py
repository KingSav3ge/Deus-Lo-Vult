"""Verify the detached Novgorod actor preview against the pinned Alpha 1.1 sources."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


CAMPAIGNS = 'reports/dlva-cycle1/DLVA-Novgorod-1180-Offline-Evidence-and-Checker-v1.txt'
SCENE = 'authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
POOL = 'authoring/current-source36/data/descr_names.txt'
FACTIONS = 'authoring/current-source36/data/descr_sm_factions.txt'
BRANCH = 'codex/alpha11-source-sync-20261120'
COMMIT = '4522aa5dcb246e6738b55109c4238a490b39de03'
TREE = 'aadef2775273d36ee90d0e54d8688d2301b09685'
PINS = {
    CAMPAIGNS: (32243, '0349361b12934cd18e6a973cbc868ee5b8ec27305ac24aad35356e14a66069c1'),
    SCENE: (536290, 'afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22'),
    POOL: (336945, 'aaa206f0b33063e330add9310e57f66097238ea8ba2dbf42f35ec64301852c0e'),
    FACTIONS: (82470, '438c9523b3b3d6d3cb3a5a9eb27188bdb85db8bafdd8b6d815ccb69f5c3c1fa4'),
}
WITNESS = (9783, 'd930511b9d9bd5dbce947622b2bd4b09118ef39cdc18723be76c468643b0be34')
CAPTIONS = (618554, '8448a077609696c80354882476df4665de43098d6fa4fe8d82ecf4c196dbd83d')
DESIGN_DATES = {'mstislav_death': '1180-06-14', 'vladimir_seating': '1180-08-17'}
PEOPLE = (
    ('novgorod.mstislav_rostislavich', 'Mstislav Rostislavich', 'Mstislav', 'Rostislavich',
     'mstislav_death', 'opening_incumbent'),
    ('novgorod.vladimir_sviatoslavich', 'Vladimir Sviatoslavich', 'Vladimir', 'Sviatoslavich',
     'vladimir_seating', 'invited_later_outside_hereditary_succession'),
)


def need(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return len(raw), hashlib.sha256(raw).hexdigest()


def pin(raw):
    size, sha256 = digest(raw)
    return {'bytes': size, 'sha256': sha256}


def check(raw, expected, label):
    need(digest(raw) == expected, 'Exact input mismatch: ' + label)
    return raw


def sections(raw, pattern, only=None):
    matches = list(re.finditer(pattern, raw, re.M))
    names = [m[1].decode('ascii') for m in matches]
    selected = names if only is None else [name for name in names if name == only]
    need(len(selected) == len(set(selected)), 'Duplicate typed section')
    return {name: (m.start(), raw[m.start():(matches[i+1].start() if i+1 < len(matches) else len(raw))])
            for i, (name, m) in enumerate(zip(names, matches)) if only is None or name == only}


def campaigns_witness(raw):
    start = raw.index(b'\n>>> ') + 1
    manifest = json.loads(raw[raw.index(b'\n[\n')+1:start])
    items = {}
    for row in manifest:
        name = row['file']
        marker = f'>>> {name}\n'.encode('ascii')
        need(name not in items and raw[start:start+len(marker)] == marker, 'Invalid Campaigns member marker')
        start += len(marker)
        member = raw[start:start+row['bytes']]
        items[name] = check(member, (row['bytes'], row['sha256']), name)
        start += row['bytes']
    need(len(items) == 5 and start == len(raw), 'Campaigns member set differs')
    return json.loads(check(items['WITNESS.json'], WITNESS, 'Campaigns WITNESS.json'))


def verify(bodies, captions=None):
    for path, expected in PINS.items():
        check(bodies[path], expected, path)
    history = campaigns_witness(bodies[CAMPAIGNS])
    people = {row['identity']: row for row in history['historical_people']}
    events = {row['id']: row['day'] for row in history['date_rows']}
    need(history['april_preview'] == '1180-04-14' and history['native_effects'] is False
         and events == DESIGN_DATES, 'Campaigns timeline or inactive status differs')
    need(history['invitation']['inherited_heir'] is False
         and all(people[p[1]]['native_actor_binding'] is None for p in PEOPLE),
         'Campaigns actor or inheritance hold differs')
    scene = bodies[SCENE]
    need(b'\nstart_date 1180 summer\n' in scene and b'\ntimescale 0.50\n' in scene, 'Native date or timescale differs')
    split = sections(scene, rb'^faction[ \t]+([a-z0-9_]+),')
    start, novgorod = split['novgorod']
    at = history['main_scene']['section_offset']
    need(start == at and pin(novgorod) == history['main_scene']['section_pin'], 'Novgorod section pin differs')
    actor_headers = list(re.finditer(rb'^character[ \t]+[^\r\n]+', novgorod, re.M))
    leaders = [i for i, m in enumerate(actor_headers) if b', leader,' in m[0]]
    need(len(actor_headers) == 6 and len(leaders) == 1, 'Novgorod incumbent record is ambiguous')
    i = leaders[0]
    actor = actor_headers[i]
    span = novgorod[actor.start():actor_headers[i+1].start()]
    witness = next(row for row in history['main_scene']['actors'] if b', leader,' in row['header'].encode('ascii'))
    need(pin(span) == witness['span'] and start+actor.start() == witness['byte_offset']
         and actor[0].decode('ascii') == witness['header'] and witness['name_token'] == 'Aleksandr'
         and witness['historical_binding'] is None, 'Aleksandr carrier differs')
    need(history['site']['index'] == 232 and history['site']['owner'] == 'novgorod'
         and history['site']['city_game_xy'] == witness['xy'], 'Campaigns geographic join differs')
    require_roles = re.findall(rb'^[ \t]*(?:relative|character_record)[ \t]+[^\r\n]*|^character[^\r\n]*, heir,', novgorod, re.M)
    need(not require_roles, 'Unexpected existing hereditary record')
    all_headers = re.findall(rb'^character[ \t]+[^\r\n]+', scene, re.M)
    need(len(all_headers) == 1616 and not any(
        re.search(rb'(?<![A-Za-z0-9_])(?:Mstislav|Vladimir)(?![A-Za-z0-9_])', line, re.I)
        for line in all_headers), 'Existing possible historical actor requires a new review')
    decl = sections(bodies[FACTIONS], rb'^faction[ \t]+([a-z0-9_]+)')
    need('novgorod' in decl and 'vladimir' in decl and 'vladimir' in split
         and not {'chernigov','chernihiv'} & decl.keys(), 'Native faction declaration evidence differs')
    _, pool = sections(bodies[POOL], rb'^faction:[ \t]+([a-z0-9_]+)', only='novgorod')['novgorod']
    groups = sections(pool, rb'^[ \t]+(characters|surnames|women)[ \t]*\r?$')
    given = groups['characters'][1].splitlines()[1:]
    surnames = groups['surnames'][1].splitlines()[1:]
    caption_text = None if captions is None else check(captions, CAPTIONS, 'retained caption reference').decode('utf-16').splitlines()
    result = []
    for identifier, name, first, last, event, role in PEOPLE:
        count = sum(line.split(b';', 1)[0].strip().lower() == first.lower().encode() for line in given)
        forms = {last.lower().encode()}
        if last == 'Sviatoslavich':
            forms.add(b'svyatoslavich')
        last_count = sum(line.split(b';', 1)[0].strip().lower() in forms for line in surnames)
        need(count == 1 and not last_count, 'Name-pool evidence changed for ' + identifier)
        caption_rows = (None if caption_text is None else
                        [line.split('}', 1)[1].strip() for line in caption_text if line.startswith('{'+first+'}')])
        if caption_rows is not None:
            need(caption_rows == [first]*(3 if first == 'Mstislav' else 4), 'Retained caption evidence changed')
            need(not any(line.split('}', 1)[0].lower().encode() in {b'{'+tag for tag in forms}
                         for line in caption_text if '}' in line), 'Retained patronymic evidence changed')
        result.append({
            'design_person_id': identifier, 'identity': name, 'role_at_opening': role,
            'campaigns_event_id': event, 'campaigns_design_day': events[event],
            'given_pool_token': first, 'given_pool_count': count, 'patronymic_pool_count': last_count,
            'native_actor_handle': None, 'native_slot_or_location': None, 'native_integer_age': None,
            'native_heir': None, 'retained_given_captions': caption_rows,
        })
    return {
        'schema': 'dlva-novgorod-spring-actor-preview/1',
        'source': {'branch': BRANCH, 'commit': COMMIT, 'tree': TREE},
        'preview_opening': '1180-04-14 Julian', 'live_engine_opening': 'Summer 1180 / 0.50',
        'site_reference_only': {'index': 232, 'region': 'Novgorod_Province', 'owner': 'novgorod'},
        'frozen_carrier': {'name': 'Aleksandr', 'line': witness['line'], 'byte_offset': witness['byte_offset'],
                           'actor_span': witness['span'], 'city_xy': witness['xy'], 'historical_identity': None},
        'people': result,
        'holds': ['No live person assignment or host/age choice', 'No name token promotion or runtime caption evidence',
                  'No opening placement for Vladimir, inherited heir, adoption or native event',
                  'Stable design IDs do not denote actor handles, faction slots, names or ownership'],
        'scene_projection': 'NONE', 'native_changes': 0, 'runtime_qualified': False,
    }


def serialized(value):
    return (json.dumps(value, indent=2, ensure_ascii=True) + '\n').encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd(), help='Exact source checkout with hydrated inputs')
    for name in ('scene', 'pool', 'factions', 'campaigns', 'names_reference', 'compare'):
        parser.add_argument('--'+name.replace('_','-'), type=Path)
    args = parser.parse_args()
    paths = {key: path or args.root/key for key, path in
             ((SCENE,args.scene),(POOL,args.pool),(FACTIONS,args.factions),(CAMPAIGNS,args.campaigns))}
    try:
        bodies = {key: path.read_bytes() for key, path in paths.items()}
        generated = serialized(verify(bodies))
        if args.compare:
            need(generated == args.compare.read_bytes(), 'Stored preview differs')
        if args.names_reference:
            sys.stdout.buffer.write(serialized(verify(bodies, args.names_reference.read_bytes())))
        else:
            sys.stdout.buffer.write(generated)
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, str(error)+'\n')


if __name__ == '__main__':
    main()
