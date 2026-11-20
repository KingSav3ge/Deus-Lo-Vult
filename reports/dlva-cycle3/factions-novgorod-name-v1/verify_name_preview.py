"""Reproduce the Mstislav name evidence. Native candidate bytes stay in memory."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


COMMIT = '3db56112a1b73793b1227be3d54a77dff6c9a70d'
TREE = '2c992f72a8ad748f32cfd91737cb082cb290bd42'
SCENE = 'authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
POOL = 'authoring/current-source36/data/descr_names.txt'
PREVIEW = 'reports/dlva-cycle2/factions-novgorod-actor-binding-v1/PREVIEW.json'
PINS = {
    SCENE: (536290, 'afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22'),
    POOL: (336945, 'aaa206f0b33063e330add9310e57f66097238ea8ba2dbf42f35ec64301852c0e'),
    PREVIEW: (2225, '501526453f533b9ba73a419a858d2a7f7df89be5de9dbc8ab8d8ab27e72c0448'),
}
RETAINED = (618554, '8448a077609696c80354882476df4665de43098d6fa4fe8d82ecf4c196dbd83d')
PERSON = 'novgorod.mstislav_rostislavich'
GIVEN = 'Mstislav'
PATRONYMIC = 'Rostislavich'
NAME = GIVEN + ' ' + PATRONYMIC


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def check(raw, expected, role):
    need(pin(raw) == {'bytes': expected[0], 'sha256': expected[1]}, 'Exact input mismatch: ' + role)


def entries(raw, pattern):
    return list(re.finditer(pattern, raw, re.M))


def novgorod_groups(raw):
    headings = entries(raw, rb'^faction:[ \t]+([a-z0-9_]+)')
    which = [i for i, m in enumerate(headings) if m[1] == b'novgorod']
    need(len(which) == 1, 'Novgorod pool does not resolve uniquely')
    index = which[0]
    start = headings[index].start()
    end = headings[index+1].start() if index+1 < len(headings) else len(raw)
    block = raw[start:end]
    groups = entries(block, rb'^[ \t]+(characters|surnames|women)[ \t]*\n')
    need([m[1] for m in groups] == [b'characters', b'surnames', b'women'], 'Novgorod pool grammar differs')
    given = [x.split(b';', 1)[0].strip() for x in block[groups[0].end():groups[1].start()].splitlines()]
    surname = [x.split(b';', 1)[0].strip() for x in block[groups[1].end():groups[2].start()].splitlines()]
    anchor = groups[2].start()
    need(block[anchor-2:anchor] == b'\n\n', 'Missing surname boundary')
    return start + anchor - 1, [name for name in given if name], [name for name in surname if name]


def apply_insertion(raw, op, inverse=False):
    old, new = ('after', 'before') if inverse else ('before', 'after')
    need(pin(raw) == op[old], 'Insertion preimage fingerprint differs')
    offset = op['offset']
    added = bytes.fromhex(op['insert_hex'])
    need(0 <= offset <= len(raw), 'Insertion offset out of bounds')
    if inverse:
        need(raw[offset:offset+len(added)] == added, 'Inverse suffix does not match')
        result = raw[:offset] + raw[offset+len(added):]
    else:
        result = raw[:offset] + added + raw[offset:]
    need(pin(result) == op[new], 'Insertion postimage fingerprint differs')
    return result


def insertion(raw, offset, added):
    output = raw[:offset] + added + raw[offset:]
    op = {'before': pin(raw), 'after': pin(output), 'offset': offset, 'insert_hex': added.hex()}
    need(apply_insertion(raw, op) == output and apply_insertion(output, op, inverse=True) == raw,
         'Preview does not reverse exactly')
    return op, output


def localization_rows(raw):
    need(raw[:2] == b'\xff\xfe', 'Caption reference lacks UTF-16LE BOM')
    string = raw[2:].decode('utf-16-le')
    need(string.startswith('¬\r\n') and '\r' not in string.replace('\r\n', '')
         and '\n' not in string.replace('\r\n', ''), 'Caption format differs')
    return string, dict_from_rows(string)


def dict_from_rows(string):
    rows = {}
    for line in string.split('\r\n'):
        match = re.fullmatch(r'\{([^{}]+)\}(.*)', line)
        if match:
            rows.setdefault(match[1].casefold(), []).append((match[1], match[2]))
    return rows


def verify(pool, scene, historical, english, root_reference):
    for role, raw in ((POOL, pool), (SCENE, scene), (PREVIEW, historical)):
        check(raw, PINS[role], role)
    check(english, RETAINED, 'retained English names reference')
    check(root_reference, RETAINED, 'retained root names reference')
    need(english == root_reference, 'Retained roots are not matching copies')
    preview = json.loads(historical)
    person = [row for row in preview['people'] if row['design_person_id'] == PERSON]
    need(len(person) == 1 and person[0]['identity'] == NAME and person[0]['native_actor_handle'] is None
         and person[0]['campaigns_event_id'] == 'mstislav_death'
         and preview['preview_opening'] == '1180-04-14 Julian', 'Historical spelling or held actor binding differs')
    carrier = preview['frozen_carrier']
    offset = carrier['byte_offset']
    size = carrier['actor_span']['bytes']
    need(pin(scene[offset:offset+size]) == carrier['actor_span'] and carrier['historical_identity'] is None,
         'Protected Aleksandr actor differs')
    actor_lines = [line for line in scene.splitlines() if re.match(rb'^character[ \t]+', line)]
    need(len(actor_lines) == 1616 and all(NAME.encode('ascii').lower() not in line.lower() for line in actor_lines),
         'Proposed full name already appears on an actor')

    blank_offset, given, surname = novgorod_groups(pool)
    need(b'\r' not in pool and pool.decode('cp1252').encode('cp1252') == pool, 'Selected pool encoding differs')
    first = GIVEN.encode('ascii')
    last = PATRONYMIC.encode('ascii')
    need(given.count(first) == 1 and not re.search(rb'\b'+last+rb'\b', pool, re.I),
         'Pool token missing or proposed surname already present')
    body, old_rows = localization_rows(english)
    need(old_rows.get(GIVEN.casefold()) == [(GIVEN,GIVEN)]*3, 'Retained given name captions differ')
    need(PATRONYMIC.casefold() not in old_rows and NAME.casefold() not in old_rows,
         'Proposed caption is already present')
    glyph_witness_keys = ('mstislav', 'rostislav', 'ivanovich')
    glyphs = set(' ' + ''.join(value for k in glyph_witness_keys for _, value in old_rows[k]))
    need(set(NAME) <= glyphs and NAME.isascii(), 'Proposed name requires a new character')
    header_anchor = '{Rostislav}Rostislav\r\n'
    text_offset = body.index(header_anchor) + len(header_anchor)
    english_offset = 2 + len(body[:text_offset].encode('utf-16-le'))
    pool_op, new_pool = insertion(pool, blank_offset, b'\t\t' + last + b'\n')
    english_op, new_english = insertion(english, english_offset,
        ('{' + PATRONYMIC + '}' + PATRONYMIC + '\r\n').encode('utf-16-le'))
    _, names_after, surnames_after = novgorod_groups(new_pool)
    _, english_after = localization_rows(new_english)
    need(names_after == given and surnames_after == surname + [last], 'Unexpected pool changes')
    need(english_after == old_rows | {PATRONYMIC.casefold(): [(PATRONYMIC,PATRONYMIC)]},
         'Unexpected caption changes')
    return {
        'schema': 'dlva-novgorod-one-name-preview/1',
        'base': {'commit': COMMIT, 'tree': TREE},
        'historical_binding': {'design_person_id': PERSON, 'preview_opening': preview['preview_opening'],
                               'display': NAME, 'native_tokens_candidate': [GIVEN,PATRONYMIC],
                               'retained_campaigns_event_id': person[0]['campaigns_event_id'],
                               'native_actor_handle': None, 'native_event_binding': None},
        'input_pins': {SCENE:pin(scene), POOL:pin(pool), PREVIEW:pin(historical),
                       'retained_data/text/names.txt':pin(root_reference),
                       'retained_data/text/english/names.txt':pin(english)},
        'source_conventions': {'pool': 'BOM-free LF, strict CP1252-compatible round trip, ASCII insertion',
                               'english': 'UTF-16LE BOM, U+00AC header, CRLF',
                               'glyph_witness_keys': glyph_witness_keys, 'new_display_codepoints': [],
                               'given_count_in_novgorod': 1, 'given_reference_captions': 3,
                               'proposed_surname_global_pool_before': 0,
                               'proposed_caption_reference_before': 0,
                               'proposed_full_name_scene_character_headers_before': 0,
                               'surname_count_in_novgorod_after': 1, 'caption_count_reference_after': 1},
        'frozen_aleksandr_actor': carrier['actor_span'],
        'in_memory_operations': {'selected_pool_preview': pool_op, 'retained_english_reference_preview': english_op},
        'gates': {'effective_english_provider': None, 'native_glyph_render': None,
                  'safe_exclusive_actor_binding': None, 'random_pool_admission': False,
                  'primary_source_or_native_changes': 0, 'native_preview_authorized': False},
    }


def serialized(value):
    return (json.dumps(value, indent=2, ensure_ascii=True) + '\n').encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    for name in ('pool', 'scene', 'actor_preview', 'retained_english', 'retained_root', 'compare'):
        parser.add_argument('--'+name.replace('_','-'), type=Path, required=name.startswith('retained_'))
    args = parser.parse_args()
    try:
        generated = serialized(verify((args.pool or args.root/POOL).read_bytes(),
            (args.scene or args.root/SCENE).read_bytes(), (args.actor_preview or args.root/PREVIEW).read_bytes(),
            args.retained_english.read_bytes(), args.retained_root.read_bytes()))
        if args.compare:
            need(generated == args.compare.read_bytes(), 'Stored name receipt differs')
        sys.stdout.buffer.write(generated)
    except (KeyError, ValueError, OSError) as exc:
        parser.exit(1, str(exc)+'\n')


if __name__ == '__main__':
    main()
