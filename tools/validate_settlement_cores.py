"""Startup core kind/rank guard. Not a full campaign or renderer validator.

Comments are masked before syntax scanning while original byte offsets and raw
slices are retained. Critical declarations must be unambiguous bare identifiers.
"""
import re
import json


def need(ok, why):
    if not ok:
        raise ValueError(why)


def syntax_view(raw):
    """Mask semicolon comments; preserve CR/LF, quoted literals and offsets."""
    need(isinstance(raw, bytes), 'Native source must be bytes')
    out = bytearray(raw)
    comment = quoted = escaped = False
    for i, value in enumerate(raw):
        if comment:
            if value in (10, 13):
                comment = False
            else:
                out[i] = 32
            continue
        if quoted:
            need(value not in (10, 13), 'Multiline quoted native token unsupported')
            if escaped:
                escaped = False
            elif value == 92 and i + 1 < len(raw) and raw[i + 1] in (34, 92):
                escaped = True
            elif value == 34:
                quoted = False
        elif value == 59:
            comment = True
            out[i] = 32
        elif value == 34:
            quoted = True
    need(not quoted, 'Unterminated quoted native token')
    return bytes(out)


def _balanced(code, opening):
    need(code[opening:opening + 1] == b'{', 'Body opening absent')
    depth = 0
    quoted = escaped = False
    for n in range(opening, len(code)):
        value = code[n]
        if quoted:
            if escaped:
                escaped = False
            elif value == 92 and n + 1 < len(code) and code[n + 1] in (34, 92):
                escaped = True
            elif value == 34:
                quoted = False
            continue
        if value == 34:
            quoted = True
        elif value == 123:
            depth += 1
        elif value == 125:
            depth -= 1
            if depth == 0:
                return n + 1
    raise ValueError('Unterminated body')


def balanced(raw, opening):
    return _balanced(syntax_view(raw), opening)


def _opening_after(code, offset):
    match = re.match(rb'[ \t\r\n]*\{', code[offset:])
    need(match is not None, 'Expected body immediately after native header')
    return offset + match.end() - 1


def _critical_positions(code):
    # Include unsupported quoted and continued core forms: they cannot disappear
    # into the otherwise legitimate Village no-core exception.
    pattern = rb'\btype[ \t\r\n]+["\x27]?core_(?:castle_)?building\b|(?m:^[ \t]*core_(?:castle_)?building\b)'
    return [m.start() for m in re.finditer(pattern, code)]


def parse_settlements(scene):
    code = syntax_view(scene)
    factions = list(re.finditer(rb'(?m)^faction[ \t]+([a-z][a-z0-9_]*)[ \t]*,', code))
    result = []
    previous_end = -1
    for m in re.finditer(rb'(?m)^[ \t]*settlement\b[^\r\n]*', code):
        header = m[0].strip()
        need(re.fullmatch(rb'settlement(?:[ \t]+castle)?', header) is not None,
             'Malformed or unsupported settlement header')
        need(m.start() >= previous_end, 'Nested or overlapping settlements')
        opening = _opening_after(code, m.end())
        end = _balanced(code, opening)
        raw = scene[m.start():end]
        body_code = code[m.start():end]
        owners = [f for f in factions if f.start() < m.start()]
        need(owners, 'Settlement has no owner section')
        fields = {}
        for key in ('region', 'level', 'population'):
            vals = re.findall(rb'(?m)^[ \t]*' + key.encode() + rb'[ \t]+([^\r\n]+)', body_code)
            need(len(vals) == 1, 'Ambiguous settlement field')
            fields[key] = vals[0].strip().decode('ascii')
        need(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', fields['region']) is not None,
             'Malformed settlement region token')
        need(re.fullmatch(r'[a-z_]+', fields['level']) is not None,
             'Malformed settlement level token')
        need(fields['population'].isdigit(), 'Non-numeric population')
        fields['population'] = int(fields['population'])
        result.append({'start': m.start(), 'end': end, 'raw': raw,
                       'kind': 'castle' if b'castle' in header else 'city',
                       'owner': owners[-1][1].decode(), **fields})
        previous_end = end
    for position in _critical_positions(code):
        need(any(row['start'] <= position < row['end'] for row in result),
             'Critical core declaration outside a settlement')
    return result


def buildings(raw):
    code = syntax_view(raw)
    result, covered = [], []
    previous_end = -1
    for m in re.finditer(rb'(?m)^[ \t]*building\b[^\r\n]*', code):
        need(m[0].strip() == b'building', 'Malformed building header')
        need(m.start() >= previous_end, 'Nested or overlapping building bodies')
        opening = _opening_after(code, m.end())
        end = _balanced(code, opening)
        body = code[opening + 1:end - 1]
        type_rows = list(re.finditer(rb'(?m)^[ \t]*type\b[^\r\n]*', body))
        critical = re.search(rb'\bcore_(?:castle_)?building\b', body) is not None
        if critical:
            need(len(type_rows) == 1, 'Malformed or ambiguous critical core declaration')
            parsed = re.fullmatch(rb'[ \t]*type[ \t]+(core_building|core_castle_building)[ \t]+([a-z_]+)[ \t]*', type_rows[0][0])
            need(parsed is not None, 'Malformed critical core declaration')
            declared = list(re.finditer(rb'\bcore_(?:castle_)?building\b', body))
            need(len(declared) == 1, 'Ambiguous live core tokens')
            result.append((parsed[1].decode(), parsed[2].decode()))
        else:
            for row in type_rows:
                parsed = re.fullmatch(rb'[ \t]*type[ \t]+([a-z_]+)[ \t]+([a-z_]+)[ \t]*', row[0])
                if parsed is not None:
                    result.append((parsed[1].decode(), parsed[2].decode()))
        covered.append((opening + 1, end - 1))
        previous_end = end
    for position in _critical_positions(code):
        need(any(start <= position < end for start, end in covered),
             'Critical core declaration outside a building body')
    return result


CORE_ORDERS = {
    'core_building': ['wooden_pallisade', 'wooden_wall', 'stone_wall', 'large_stone_wall', 'huge_stone_wall'],
    'core_castle_building': ['motte_and_bailey', 'wooden_castle', 'castle', 'fortress', 'citadel'],
}
CITY_CORES = {'village': 'wooden_pallisade', 'town': 'wooden_pallisade', 'large_town': 'wooden_wall', 'city': 'stone_wall', 'large_city': 'large_stone_wall', 'huge_city': 'huge_stone_wall'}
CASTLE_CORES = {'village': 'motte_and_bailey', 'town': 'wooden_castle', 'large_town': 'castle', 'city': 'fortress', 'large_city': 'citadel'}


def validate_all_cores(scene, strict=True, edb=None):
    """Startup compatibility only; no population, native-render or history proof."""
    if edb is not None:
        code = syntax_view(edb)
        for chain, expected in CORE_ORDERS.items():
            matches = list(re.finditer(rb'(?m)^building[ \t]+' + chain.encode() + rb'[ \t]*\r?$', code))
            need(len(matches) == 1, 'Missing or ambiguous selected core chain')
            opening = _opening_after(code, matches[0].end())
            body = code[opening:_balanced(code, opening)]
            levels = re.findall(rb'(?m)^[ \t]*levels[ \t]+([^\r\n]+)', body)
            need(len(levels) == 1 and levels[0].decode().split() == expected,
                 'Selected core ordinal order differs')
    records = parse_settlements(scene)
    errors, counts = [], {}
    for row in records:
        kind, level = row['kind'], row['level']
        table = CITY_CORES if kind == 'city' else CASTLE_CORES
        chain = 'core_building' if kind == 'city' else 'core_castle_building'
        expected = table.get(level)
        problem = None
        try:
            core = [entry for entry in buildings(row['raw']) if entry[0] in CORE_ORDERS]
        except ValueError as error:
            core = []
            problem = str(error)
        if problem is None:
            if expected is None:
                problem = 'Unsupported settlement level for kind'
            elif len(core) > 1:
                problem = 'Duplicate core entries/chains'
            elif not core:
                if not (kind == 'city' and level == 'village'):
                    problem = 'Missing required startup core'
            elif core[0][0] != chain:
                problem = 'City/castle core chain mismatch'
            elif core[0][1] != expected:
                problem = 'Startup core rank mismatch'
        key = kind + ':' + level + ':' + str(core)
        counts[key] = counts.get(key, 0) + 1
        if problem:
            code = syntax_view(row['raw'])
            corelines = [scene[:row['start'] + m.start()].count(b'\n') + 1
                         for m in re.finditer(rb'(?m)^[ \t]*type[ \t]+["\x27]?core_(?:castle_)?building\b[^\r\n]*', code)]
            errors.append({'region': row['region'], 'kind': kind, 'settlement_level': level,
                           'actual_cores': core, 'expected_chain': chain, 'expected_core': expected,
                           'problem': problem, 'settlement_line': scene[:row['start']].count(b'\n') + 1,
                           'core_lines': corelines})
    result = {'schema': 'dlva-all-settlement-core-validation/1', 'settlements': len(records),
              'compatible': not errors, 'errors': errors, 'counts': counts,
              'village_special_case': 'City Village accepts no core or wooden_pallisade; observed I uses pallisade',
              'castle_mapping': 'Separate direct-rank chain, not city-minus-one'}
    if strict and errors:
        raise ValueError(json.dumps(errors))
    return result
