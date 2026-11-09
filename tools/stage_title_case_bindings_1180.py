"""Stage two literal title bindings; audit remaining current-profile dependencies.

This is a source-only post-step to the required base layer. It does not modify a
profile/build/runtime, infer geographic aliases, or activate native scripts.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

REVIEW_MAIN = '7f7dc875c4df86cda4ca98503b1c45b46491d011'
EDA_SHA = '20669b5898383ca3fa78c6da8669311a93898c111e9f90e967c60dc849a6179d'
RESULT_SHA = '0a55b6dc17284dd1a568e0722ffec3237343d8daaa1302b5e505dd30f7b5b060'
PINS = {
    'profiles/1180-observed/BUILD-INPUTS.json': '74d68ee2e7d3e00872e656e39ecabb254a756e5870d6361e2df7682ab89b1949',
    'profiles/1180-observed/payload/data/world/maps/base/descr_regions.txt': 'aabd166ff943668975ea5555fa823da5bae3498f91edfcb676b1b5b8385a04bc',
    'profiles/1180-observed/payload/data/world/maps/campaign/imperial_campaign/descr_strat.txt': 'f43fc3e27688b0ef1e3d672c127dd76ce092fdb215551ba96a822dd221e48e0d',
    'data/text/export_ancillaries.txt': 'a88ffd2e6c7df9cd90160dd2b2331f6c5c8f9c1a673e232c0871925afbdb508f',
    'config/dlva-mod-features.json': 'd0e8c7a6e0c2f069c0b765b2169b829c489a010fd12f7373375dbe2c39d04d0e'}
TITLE_TYPES = {'dearmad_her', 'idearmad_her', 'royal_regalia', 'royal_banner_regalia',
               'office', 'magistratus', 'magistratus_nobile', 'magistratus_excellentis', 'protector'}
FIXES = (('ren_badajoz', 'badajoz', 'Badajoz', 'Badajoz_Province'),
         ('idearmad_Acre', 'acre', 'Acre', 'Acre_Province'))
TRAIT_TARGET = 'data/export_descr_character_traits.txt'
REBASED_TRAITS_SHA = '30d975e429f7c1d2c60b47df05b9b66bf54dc514a5617984641eaf3b7a774bb5'
OUTPUT = 'native-candidate/data/export_descr_ancillaries.txt'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def decode(raw):
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        return raw.decode('utf-16')
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return raw.decode('cp1252')


def active(line):
    quoted = False
    for i, char in enumerate(line):
        if char == '"':
            quoted = not quoted
        if char == ';' and not quoted:
            return line[:i].strip()
    return line.strip()


def records(raw):
    starts = []; offset = 0
    for line in raw.splitlines(keepends=True):
        match = re.fullmatch(r'(Ancillary|Trigger)\s+(\S+)', active(decode(line)))
        if match:
            starts.append((offset, match[1], match[2]))
        offset += len(line)
    result = []; occurrences = Counter()
    for i, (start, kind, name) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(raw)
        occurrences[kind, name] += 1
        result.append({'kind': kind, 'name': name, 'occurrence': occurrences[kind, name],
                       'start': start, 'end': end, 'raw': raw[start:end],
                       'code': '\n'.join(active(x) for x in decode(raw[start:end]).splitlines())})
    definitions = [x['name'] for x in result if x['kind'] == 'Ancillary']
    require(len(definitions) == len(set(definitions)), 'Ambiguous ancillary definitions')
    return result


def region_names(raw):
    result = {}; row = []
    for line in decode(raw).splitlines():
        code = active(line)
        if not code:
            continue
        row.append(code)
        if code.startswith('religions '):
            body = [x for x in row if not x.startswith('legion:')]
            require(len(body) == 9 and re.fullmatch(r'\d+\s+\d+\s+\d+', body[4]),
                    'Unsupported native region record')
            require(body[0] not in result, 'Duplicate region identity')
            result[body[0]] = body[1]; row = []
    require(not row or (len(row) == 3 and row[:2] == ['Wasteland', 'wasteland']
                       and re.fullmatch(r'\d+\s+\d+\s+\d+', row[2])), 'Unsupported trailing region data')
    return result


def scenario_bindings(raw, regions):
    code = '\n'.join(active(x) for x in decode(raw).splitlines())
    rows = re.findall(r'(?m)^region\s+(\S+)$', code)
    require(len(rows) == len(set(rows)) and set(rows) <= set(regions), 'Scenario region binding differs')
    factions = set(re.findall(r'(?m)^faction\s+([^,\s]+)', code))
    return set(rows), factions


def title_group(raw):
    blocks = records(raw); titles = {}
    for block in blocks:
        kind = re.search(r'(?m)^Type\s+(\S+)', block['code'])
        if block['kind'] == 'Ancillary' and kind and kind[1] in TITLE_TYPES:
            titles[block['name']] = block
    assignments = [b for b in blocks if b['kind'] == 'Trigger' and
                   set(re.findall(r'\bAcquireAncillary\s+(\S+)', b['code'])) & set(titles)]
    return blocks, titles, assignments


def repair(raw, regions, owned):
    require(sha(raw) == EDA_SHA, 'Ancillary preimage changed; review instead of overwriting')
    blocks, _, assignments = title_group(raw); edits = []; evidence = []
    by_fold = defaultdict(list)
    for region, name in regions.items():
        by_fold[name.casefold()].append((region, name))
    for trigger, old, new, region in FIXES:
        require(by_fold[old.casefold()] == [(region, new)] and region in owned,
                'Case binding is absent, ambiguous or inactive: ' + old)
        hits = [b for b in assignments if b['name'] == trigger]
        require(len(hits) == 1, 'Ambiguous title assignment: ' + trigger)
        block = hits[0]
        pattern = re.compile(rb'(?m)^([ \t]*(?:Condition|and)[ \t]+SettlementName[ \t]+)'
                             + old.encode() + rb'(?=[ \t\r\n;]|$)')
        changed, count = pattern.subn(lambda m: m[1] + new.encode(), block['raw'])
        require(count == 1, 'Expected one literal settlement binding: ' + trigger)
        edits.append((block['start'], block['end'], changed))
        evidence.append({'trigger': trigger, 'old': old, 'new': new, 'region': region,
                         'preimage_sha256': sha(block['raw']), 'postimage_sha256': sha(changed)})
    result = raw
    for start, end, changed in sorted(edits, reverse=True):
        result = result[:start] + changed + result[end:]
    require(sha(result) == RESULT_SHA, 'Title repair postimage differs')
    after = records(result)
    require([(b['kind'], b['name'], b['occurrence']) for b in blocks] ==
            [(b['kind'], b['name'], b['occurrence']) for b in after], 'Native identities changed')
    changed_names = {x[0] for x in FIXES}
    require(all(a['raw'] == b['raw'] for a, b in zip(blocks, after)
                if a['kind'] == 'Ancillary' or a['name'] not in changed_names), 'Unrelated native bytes changed')
    return result, evidence


def tracked_read(path, readset):
    raw = path.read_bytes(); readset[str(path)] = {'bytes': len(raw), 'sha256': sha(raw)}
    return raw


def title_asset_declarations(titles, files):
    by_fold = defaultdict(list)
    for name, entry in files.items():
        by_fold[name.casefold()].append((name, entry))
    images = sorted({x for b in titles.values() for x in re.findall(r'(?m)^Image\s+(\S+)', b['code'])})
    result = []
    for image in images:
        matches = by_fold[('data/ui/ancillaries/' + image).casefold()]
        require(len(matches) == 1, 'Missing/ambiguous title image target: ' + image)
        target, entry = matches[0]; src = entry['source']
        require(entry.get('operation') == 'copy' and entry['sha256'] == src['sha256']
                and entry['bytes'] == src['bytes'], 'Unsupported title asset recipe')
        require(src['provider'] in ('repository', 'original_donor_backup'), 'Unknown title asset provider')
        result.append({'image': image, 'target': target, 'source': src,
                       'bytes': entry['bytes'], 'sha256': entry['sha256'],
                       'physical_source_bytes_verified': False})
    return result


def build(repository, ancillaries, output):
    repository, ancillaries = [Path(x).resolve(strict=True) for x in (repository, ancillaries)]
    output = Path(output).resolve(); roots = [repository, ancillaries.parent, Path(__file__).resolve().parent]
    require(not output.exists() and not any(output == p or p in output.parents for p in roots),
            'Output must be new and outside all input/tool roots')
    readset = {}; inputs = {}
    for name, expected in PINS.items():
        raw = tracked_read(repository / name, readset); require(sha(raw) == expected, 'Changed reviewed input: ' + name)
        inputs[name] = raw
    raw = tracked_read(ancillaries, readset)
    plan = json.loads(inputs[next(n for n in PINS if n.endswith('BUILD-INPUTS.json'))], object_pairs_hook=unique)
    require(plan['schema'] == 'dlva-observed-build-input-plan/1', 'Unexpected profile schema')
    require(json.loads(inputs['config/dlva-mod-features.json']) ==
            {'schema': 'dlva-mod-features/1', 'optional_features': {}}, 'Mandatory product policy differs')
    regions = region_names(inputs[next(n for n in PINS if n.endswith('descr_regions.txt'))])
    owned, factions = scenario_bindings(inputs[next(n for n in PINS if n.endswith('descr_strat.txt'))], regions)
    result, fixes = repair(raw, regions, owned)
    blocks, titles, assignments = title_group(result)
    keys = set(re.findall(r'(?m)^\{([^}\r\n]+)\}', decode(inputs['data/text/export_ancillaries.txt'])))
    required_keys = set(titles) | {x for b in titles.values() for x in
                                 re.findall(r'(?m)^(?:Description|EffectsDescription)\s+(\S+)', b['code'])}
    require(required_keys <= keys, 'Missing required title localization')
    assets = title_asset_declarations(titles, plan['files'])
    references = []
    for b in assignments:
        for name in re.findall(r'\bSettlementName\s+(\S+)', b['code']):
            region_ids = [r for r, town in regions.items() if town == name]
            references.append({'trigger': b['name'], 'occurrence': b['occurrence'], 'settlement': name,
                               'regions': region_ids, 'owned_regions': sorted(set(region_ids) & owned)})
    missing = sorted({x['settlement'] for x in references if not x['regions']})
    inactive = sorted({x['settlement'] for x in references if x['regions'] and not x['owned_regions']})
    faction_refs = {x for b in assignments for x in re.findall(r'\bFactionType\s+(\S+)', b['code'])}
    require(faction_refs <= factions, 'Unbound title faction condition')
    native_scripts = sorted(n for n in plan['files'] if n.casefold().endswith('campaign_script.txt'))
    report = {'schema': 'dlva-title-bindings-1180-stage/1', 'review_main': REVIEW_MAIN,
              'scope': 'two literal repairs and selected dependency audit; not full mechanics activation',
              'fixes': fixes, 'source_inputs': readset, 'title_definitions': len(titles),
              'ancillary_definitions_preserved': sum(b['kind'] == 'Ancillary' for b in blocks),
              'trigger_occurrences_preserved': sum(b['kind'] == 'Trigger' for b in blocks),
              'title_assignment_occurrences': len(assignments), 'localization_keys_verified': len(required_keys),
              'title_assets': assets, 'settlement_references': references,
              'title_asset_declarations_resolve': True, 'physical_title_assets_verified': False,
              'physical_asset_check': 'not attempted by this text-only stager; independent qualification required',
              'unresolved_settlement_names': missing, 'defined_but_inactive_settlement_names': inactive,
              'geographic_aliases_inferred': False, 'faction_literal_references_resolve': True,
              'profile_trait_sha256': plan['files'][TRAIT_TARGET]['sha256'],
              'profile_contains_rebased_required_traits': plan['files'][TRAIT_TARGET]['sha256'] == REBASED_TRAITS_SHA,
              'profile_native_campaign_scripts': native_scripts,
              'mandatory_titles': True, 'mandatory_education': True, 'player_core_toggles': False,
              'beta_mechanics_ready': False, 'native_activation': False, 'native_tests': 'not_run',
              'output': {OUTPUT: {'bytes': len(result), 'sha256': sha(result)}}}
    for path, meta in readset.items():
        current = Path(path).read_bytes()
        require(len(current) == meta['bytes'] and sha(current) == meta['sha256'], 'Input changed during title audit')
    output.mkdir(parents=True); target = output / OUTPUT; target.parent.mkdir(parents=True); target.write_bytes(result)
    require(target.read_bytes() == result, 'Emitted title payload differs; partial retained')
    report['payload_readback_verified'] = True
    serialized = (json.dumps(report, indent=2) + '\n').encode()
    pending = output / 'TITLE-BINDINGS-RECEIPT.pending.json'; receipt = output / 'TITLE-BINDINGS-RECEIPT.json'
    pending.write_bytes(serialized); require(pending.read_bytes() == serialized, 'Receipt readback differs; partial retained')
    require(target.read_bytes() == result, 'Title payload changed before receipt publication')
    pending.rename(receipt)
    try:
        require(receipt.read_bytes() == serialized and target.read_bytes() == result, 'Final title readback differs')
    except (OSError, ValueError):
        if receipt.exists():
            receipt.rename(output / 'FAILED-TITLE-BINDINGS-RECEIPT.json')
        raise
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['repository', 'ancillaries', 'output']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        report = build(args.repository, args.ancillaries, args.output)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'literal_repairs': len(report['fixes']), 'title_asset_declarations': len(report['title_assets']),
                      'physical_title_assets_verified': False,
                      'unresolved_settlement_names': len(report['unresolved_settlement_names']),
                      'beta_mechanics_ready': False, 'native_activation': False}))


if __name__ == '__main__':
    main()
