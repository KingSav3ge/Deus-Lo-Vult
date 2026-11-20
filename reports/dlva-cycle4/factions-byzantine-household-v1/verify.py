"""Verify the held three-person Byzantine proposal against exact Alpha 1.3 inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


BASE = {
    'commit': '15c717beca42acafc4f2a7b1f1126d73d89587dd',
    'tree': '7b040f183e1e13959ffb4ef2cbceb5252ef4d768',
}
OWNER = 'byzantine_empire'
CAMPAIGN = 'data/world/maps/campaign/imperial_campaign/'
NATIVE = {
    'scene': CAMPAIGN + 'descr_strat.txt',
    'script': CAMPAIGN + 'campaign_script.txt',
    'pool': 'data/descr_names.txt',
    'factions': 'data/descr_sm_factions.txt',
}
AUTHORED = {'manifest': 'CURRENT-SOURCE-BASELINE.json',
            'providers': 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json',
            **{k: 'authoring/current-source36/' + v for k, v in NATIVE.items()}}
# GitHub blob identities at BASE. These also pin the manifest and route map.
BLOBS = {
    'manifest': '88b7515b8c3d589a8d3f2e10f7957158c8246196',
    'providers': 'c15396c0bde1de2beca6301948fccb854860f5f0',
    'pool': '8f89ceffdc780ec10d27505c57ccbbbd223dfe06',
    'factions': 'c23d8d86b085ef05a9e48e23b25927ee6877e1fb',
    'scene': '112d93a4e9d010575aa5fb8ea86380fcedf7b1cc',
    'script': '34fb40758f9ebdf4158d499b70f96d162d452699',
}
REFERENCE = {
    'retained_names': (618554, '8448a077609696c80354882476df4665de43098d6fa4fe8d82ecf4c196dbd83d'),
    'donor': (69639, '04225f58efc01d04b77f3f35975b79517188f781ed711737bfbdd5cfa5b343bc'),
}
SCENE_FACTION = rb'^faction[ \t]+([a-z0-9_]+),'
ACTOR = rb'^character[ \t]+([^,\r\n]+),([^\r\n]*)'
ROLES = ('incumbent', 'historical_heir', 'later_regent')
PEOPLE = ('manuel_i_komnenos', 'alexios_ii_komnenos', 'maria_of_antioch')


def need(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def git_blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def sections(raw, pattern, focus=None):
    rows = list(re.finditer(pattern, raw, re.M))
    offsets = [m.start() for m in rows] + [len(raw)]
    selected = [(i, m[1]) for i, m in enumerate(rows) if focus is None or m[1] == focus]
    need(len({key for _, key in selected}) == len(selected), 'Duplicate section')
    return {key: (offsets[i], raw[offsets[i]:offsets[i+1]]) for i, key in selected}


def actors(raw):
    result = []
    for owner, (offset, block) in sections(raw, SCENE_FACTION).items():
        for m in re.finditer(ACTOR, block, re.M):
            start = offset + m.start()
            parts = [p.strip() for p in m[2].split(b',')]
            result.append({
                'owner': owner.decode(), 'name': m[1].decode('cp1252'),
                'leader': b'leader' in parts, 'heir': b'heir' in parts,
                'line': raw.count(b'\n', 0, start) + 1, 'byte_offset': start,
                'header': pin(m[0]),
            })
    return result


def validate_mapping(rows, carrier):
    """Enforce exactly one historical person per role and no promoted handles."""
    need(len(rows) == 3 and {r['role']: r['person_id'] for r in rows} == dict(zip(ROLES, PEOPLE)),
         'Historical role map drift or shared person')
    need(all(r['native_actor_id'] is None for r in rows), 'Live actor claims are outside the fixture')
    for row in rows:
        expected = carrier if row['role'] == 'incumbent' else None
        need(row['source_carrier'] == expected, 'Unreviewed or reused source carrier')


def verify(inputs):
    for role, identity in BLOBS.items():
        need(git_blob(inputs[role]) == identity, 'Exact Alpha 1.3 blob mismatch: ' + role)
    for role, (size, sha) in REFERENCE.items():
        need(pin(inputs[role]) == {'bytes': size, 'sha256': sha}, 'Reference mismatch: ' + role)

    manifest = json.loads(inputs['manifest'])
    selected = manifest['active_authoring_data']
    route_map = json.loads(inputs['providers'])['targets']
    routes = {r['runtime_target_path']: r for r in route_map}
    need(len(selected) == 414 and len(routes) == len(route_map) == 40, 'Selected input set differs')
    for role, path in NATIVE.items():
        route = routes[path]
        need(route['canonical_authoring_path'] == AUTHORED[role]
             and route['after'] == selected[path] == pin(inputs[role]), 'Selected provider mismatch: ' + role)
    caption_routes = ('data/text/names.txt', 'data/text/english/names.txt')
    need(all(p not in routes and p not in selected for p in caption_routes), 'Caption provider inventory changed')

    raw = inputs['scene']
    need(b'\nstart_date 1180 summer\n' in raw and b'\ntimescale 0.50\n' in raw, 'Native opening drift')
    _, byz = sections(raw, SCENE_FACTION)[OWNER.encode()]
    all_actors = actors(raw)
    _, declaration = sections(inputs['factions'], rb'^faction[ \t]+([a-z0-9_]+)\b')[OWNER.encode()]
    for setting in (rb'culture[ \t]+greek', rb'religion[ \t]+orthodox', rb'has_family_tree[ \t]+yes'):
        need(re.search(rb'^' + setting + rb'\b', declaration, re.M), 'Faction declaration drift')
    local_actors = [a for a in all_actors if a['owner'] == OWNER]
    carrier, = [a for a in local_actors if a['leader']]
    byz_heirs = [a for a in local_actors if a['heir']]
    family_lines = re.findall(rb'^[ \t]*(character_record|relative)[ \t]', byz, re.M)
    same_name = [a for a in all_actors if a['name'].casefold() == 'adrianos']
    adult, = [a for a in local_actors if a['name'] == 'Aleksios']
    for candidate in ('Manouil Komnenos', 'Aleksios Komnenos', 'Maria'):
        need(not any(a['name'].casefold() == candidate.casefold() for a in local_actors),
             'Proposed Byzantine full name already exists: ' + candidate)
    need(len(local_actors) == 73 and not byz_heirs and not family_lines, 'Byzantine household baseline drift')
    need(carrier['name'] == 'Adrianos' and carrier['line'] == 1581 and carrier['byte_offset'] == 18930
         and [(a['owner'], a['line']) for a in same_name] == [(OWNER, 1581), ('serbia', 30515)]
         and adult['line'] == 1593 and not (adult['leader'] or adult['heir']), 'Actor collision inventory drift')
    adult_text = raw[adult['byte_offset']:raw.index(b'\n', adult['byte_offset'])]
    need(b', age 20, x 2689, y 944' in adult_text, 'Adult Aleksios locator differs')

    # Recheck the prior carrier-only candidate, in memory. No family text is emitted.
    start = carrier['byte_offset']
    stop = raw.index(b'\n', start)
    old = raw[start:stop]
    need(pin(old) == carrier['header'] and old.count(b'Adrianos,') == old.count(b'age 35,') == 1,
         'Exact old leader header differs')
    new = old.replace(b'Adrianos,', b'Manouil Komnenos,', 1).replace(b'age 35,', b'age 61,', 1)
    projected = raw[:start] + new + raw[stop:]
    need(pin(projected) == {'bytes': 536298,
         'sha256': '05923d70db2c455d5b973ba5fc5a87b7862d032773112f26aacfaeb6f1287f22'},
         'Prior carrier postimage differs')
    need(projected[:start] + old + projected[start+len(new):] == raw, 'Carrier inverse differs')

    owner = OWNER.encode()
    greek = sections(inputs['pool'], rb'^faction:[ \t]+([a-z0-9_]+)', focus=owner)[owner][1]
    groups = sections(greek, rb'^[ \t]+(characters|surnames|women)[ \t]*$')
    requested = {'Manouil': b'characters', 'Komnenos': b'surnames', 'Aleksios': b'characters',
                 'Alexios': b'characters', 'Maria': b'women', 'of_Antioch': b'surnames'}
    counts = {name: groups[group][1].split().count(name.encode()) for name, group in requested.items()}
    need(counts == {'Manouil': 1, 'Komnenos': 1, 'Aleksios': 5, 'Alexios': 0, 'Maria': 1, 'of_Antioch': 0},
         'Greek pool token inventory drift')
    names = inputs['retained_names']
    need(names.startswith(b'\xff\xfe'), 'Reference caption BOM differs')
    lines = names.decode('utf-16').splitlines()
    captions = {}
    for token in counts:
        values = [line.split('}', 1)[1].strip() for line in lines if line.startswith('{' + token + '}')]
        captions[token] = {'count': len(values), 'values': sorted(set(values))}
    need(captions['Maria'] == {'count': 15, 'values': ['Maria', 'María', 'Mária']},
         'Maria reference caption inventory drift')

    hits = re.findall(rb'^[^;\r\n]*\b(?:byzantine_empire|Adrianos|Manouil|Aleksios|Alexios|Maria|Komnenos|regency|succession)\b[^\r\n]*',
                      inputs['script'], re.M | re.I)
    need(not hits, 'Selected script needs explicit transition-reference review')

    _, norway = sections(inputs['donor'], SCENE_FACTION)[b'norway']
    normalized = [b' '.join(line.split()) for line in norway.splitlines()]
    need(b'character_record Margret, female, age 35, alive, never_a_leader' in normalized
         and b'character_record Magnus Haakonsson, male, age 12, alive, never_a_leader' in normalized
         and b'relative Haakon Haakonsson, Margret, Magnus Haakonsson, end' in normalized
         and not re.search(rb'^character[ \t][^\r\n]*, heir,', norway, re.M),
         'Donor syntax witness no longer matches')

    rows = [
        {'role': ROLES[0], 'person_id': PEOPLE[0], 'historical_name': 'Manuel I Komnenos',
         'spring_role': 'Senior emperor', 'candidate_tokens': ['Manouil', 'Komnenos'],
         'preview_age': 61, 'source_carrier': carrier, 'native_actor_id': None},
        {'role': ROLES[1], 'person_id': PEOPLE[1], 'historical_name': 'Alexios II Komnenos',
         'spring_role': 'Minor junior co-emperor and designated successor',
         'candidate_tokens': ['Aleksios', 'Komnenos'], 'preview_age': 10, 'alternative_age': 11,
         'source_carrier': None, 'native_actor_id': None},
        {'role': ROLES[2], 'person_id': PEOPLE[2], 'historical_name': 'Maria of Antioch',
         'spring_role': 'Empress consort and mother. Regency follows Manuel’s death.',
         'candidate_tokens': ['Maria'], 'preview_age_convention': 35,
         'source_carrier': None, 'native_actor_id': None},
    ]
    validate_mapping(rows, carrier)
    return {
        'schema': 'dlva-byzantine-three-person-feasibility/1', 'base': BASE,
        'readset': {k: {'path': AUTHORED.get(k), **pin(blob)} for k, blob in inputs.items()},
        'design_opening': '1180-04-14 Julian', 'source_opening': 'Summer 1180 / timescale 0.50',
        'historical_transition': {'death_of_manuel': '1180-09-24', 'afterward': 'Alexios II under minority government'},
        'mapping': rows,
        'household_edges': [[PEOPLE[0], 'spouse', PEOPLE[2]], [PEOPLE[0], 'father', PEOPLE[1]],
                            [PEOPLE[2], 'mother', PEOPLE[1]]],
        'preimage_actors': {'byzantine': 73, 'leaders': 1, 'heirs': 0, 'family_records': 0, 'relative_records': 0},
        'rejected_name_only_matches': [same_name[1], adult],
        'carrier_only_replay': {'scene_after': pin(projected), 'header_after': pin(new), 'inverse_exact': True},
        'tokens': {'greek_pool_counts': counts, 'retained_caption_rows': captions, 'effective_caption_route': None},
        'selected_script_direct_token_hits': len(hits),
        'reference_norway': {'block': pin(norway), 'living_unflagged_as_heir_minor': True,
                             'native_successor_support': None},
        'held': {
            'incumbent': 'Integration must select and bind the exact carrier postimage before it can target a native actor.',
            'historical_heir': 'Need distinct child record plus native evidence for minor eligibility and persistence. The existing adult is a separate actor.',
            'later_regent': 'Need effective caption resolution, separate spouse record, and an engine-qualified regency contract.',
            'transition': 'Need event-target and native succession proof after household display and persistence are qualified.',
        },
        'family_component': None, 'native_succession': None, 'event_component': None, 'active_edits': 0,
    }


def self_test(inputs, result):
    from copy import deepcopy

    def rejects(function, reason):
        try:
            function()
        except ValueError as error:
            need(reason in str(error), 'Unexpected negative-test result: ' + str(error))
        else:
            raise ValueError('Accepted negative test: ' + reason)

    for role, raw in inputs.items():
        drift = dict(inputs, **{role: bytes([raw[0] ^ 1]) + raw[1:]})
        rejects(lambda: verify(drift), 'mismatch: ' + role)
    original = result['mapping']
    carrier = original[0]['source_carrier']
    conflicts = [
        (0, 'source_carrier', result['rejected_name_only_matches'][0], 'Unreviewed'),
        (1, 'source_carrier', result['rejected_name_only_matches'][1], 'Unreviewed'),
        (1, 'source_carrier', carrier, 'Unreviewed'),
        (2, 'person_id', PEOPLE[1], 'Historical role map'),
        (2, 'native_actor_id', 'Maria', 'Live actor claims'),
    ]
    for index, field, value, reason in conflicts:
        rows = deepcopy(original)
        rows[index][field] = value
        rejects(lambda: validate_mapping(rows, carrier), reason)
    return len(inputs) + len(conflicts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--retained-names', type=Path, required=True)
    parser.add_argument('--donor', type=Path, required=True)
    parser.add_argument('--compare', type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    try:
        inputs = {r: (args.root / p).read_bytes() for r, p in AUTHORED.items()}
        inputs.update(retained_names=args.retained_names.read_bytes(), donor=args.donor.read_bytes())
        result = verify(inputs)
        raw = (json.dumps(result, indent=2, ensure_ascii=True) + '\n').encode()
        if args.compare:
            need(raw == args.compare.read_bytes(), 'Stored feasibility receipt differs')
        if args.self_test:
            print(f'{self_test(inputs, result)} negative checks passed.', file=sys.stderr)
        sys.stdout.buffer.write(raw)
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    main()
