"""Build an isolated five-levy repair-only experiment; never install or launch it."""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
import types

TARGET = 'data/export_descr_buildings.txt'
SCENE = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
EDU = 'data/export_descr_unit.txt'
PARENT_SHA = '29a6f898969ec61e25579da0722ec6465564dfcc183f932ac11e3e866a0b3156'
CORE_LEVELS = ['wooden_pallisade', 'wooden_wall', 'stone_wall', 'large_stone_wall', 'huge_stone_wall']
EXPECTED_TYPES = ['Native Levy Archers', 'Nile Bow Levy', 'Sudanese Levy Javelinmen',
                  'Innu Levy Archers', 'Nubian Levy Spearmen']
COMPONENT_ID = '1180-basic650-towns2-levy-repair-experiment'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def meta(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def encoded(doc):
    return (json.dumps(doc, indent=2) + '\n').encode()


def read(pin, held):
    path = Path(pin['path'])
    raw = path.read_bytes()
    need(meta(raw) == {k: pin[k] for k in ('bytes', 'sha256')}, 'Input drift: ' + str(path))
    need(path not in held or held[path] == raw, 'Conflicting input pin')
    held[path] = raw
    return raw


def module(raw, path, name):
    result = types.ModuleType(name)
    result.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), result.__dict__)
    return result


def comments_removed(raw):
    return re.sub(rb';[^\r\n]*', lambda m: b' ' * len(m[0]), raw)


def brace_mask(raw):
    return re.sub(rb'"[^"\r\n]*"|;[^\r\n]*', lambda m: b' ' * len(m[0]), raw)


def block(raw, opening):
    masked = brace_mask(raw)
    need(masked[opening:opening + 1] == b'{', 'Block opening absent')
    depth = 0
    for i in range(opening, len(masked)):
        depth += (masked[i] == 123) - (masked[i] == 125)
        if depth == 0:
            return opening, i + 1
    raise ValueError('Unclosed EDB block')


def active_pools(raw):
    return [m[0].strip() for m in re.finditer(
        rb'(?m)^[ \t]*(?:recruit_pool|retrain_pool)[ \t]+"[^"\r\n]+"[^\r\n]*', comments_removed(raw))]


def selected_pool_rows(raw, units):
    rows = []
    for row in active_pools(raw):
        m = re.match(rb'(recruit_pool|retrain_pool)[ \t]+"([^"]+)"', row)
        if m[2].decode() in units:
            rows.append(row)
    return rows


def validate_policy(policy, definitions):
    need(policy['schema'] == 'dlva-five-levy-repair-policy/1', 'Unknown recovery policy')
    need(policy['source_status'] == 'EXPERIMENT_SOURCE_ONLY_NATIVE_UNQUALIFIED', 'Activation status changed')
    need(policy['selected_unit_types'] == EXPECTED_TYPES, 'Unreviewed unit selection')
    need(policy['building'] == 'core_building' and policy['city_levels'] == CORE_LEVELS, 'Building scope changed')
    need(policy['pool'] == {'keyword': 'retrain_pool', 'initial': '1', 'refill_per_turn': '0.25',
                            'cap': '1', 'experience': '0'}, 'Unreviewed pool parameters')
    need(policy['native_activation'] is False and policy['new_recruitment_allowed'] is False,
         'Unexpected activation or new recruitment')
    need(policy['EE_Peasants_included'] is False, 'Existing recruitment route widened')
    for name in EXPECTED_TYPES:
        unit = definitions[name]
        expected = policy['units'][name]
        need(unit['sha256'] == expected['definition_sha256'], 'Selected unit definition differs: ' + name)
        need(unit['category'] == 'infantry' and unit['ownership'] == expected['factions'], 'Unit/owner eligibility differs')
        need((unit['recruit_cost'], unit['nominal_upkeep']) == (expected['recruitment_value'], expected['upkeep']),
             'Unit costs differ')
        need(unit['nominal_men'] == expected['nominal_men'] and unit['stat_cost_fields'] == expected['stat_cost_fields'],
             'Source size or complete cost vector differs')


def full_definitions(parser, raw):
    result = parser.unit_definitions(raw)
    hits = list(re.finditer(rb'(?m)^type[ \t]+([^\r\n]+)', raw))
    for i, hit in enumerate(hits):
        body = raw[hit.start():hits[i + 1].start() if i + 1 < len(hits) else len(raw)]
        name = hit[1].decode().strip()
        soldier = re.search(rb'(?m)^soldier[ \t]+[^,\r\n]+,[ \t]*(\d+)', body)
        cost = re.search(rb'(?m)^stat_cost[ \t]+([^;\r\n]+)', body)
        result[name]['nominal_men'] = int(soldier[1]) if soldier else None
        result[name]['stat_cost_fields'] = [v.strip() for v in cost[1].decode().split(',')] if cost else []
    return result


def repair_edb(raw, policy, definitions):
    validate_policy(policy, definitions)
    need(not selected_pool_rows(raw, EXPECTED_TYPES), 'Selected unit already has an active pool; review route collision')
    masked = brace_mask(raw)
    hits = list(re.finditer(rb'(?m)^building[ \t]+core_building[ \t\r]*\n[ \t]*\{', masked))
    need(len(hits) == 1, 'Expected exactly one city core building')
    root_start, root_end = block(raw, hits[0].end() - 1)
    edits = []
    locations = []
    for level in CORE_LEVELS:
        pattern = rb'(?m)^[ \t]*' + level.encode() + rb'[ \t]+city\b[^\n]*\n[ \t]*\{'
        hs = list(re.finditer(pattern, masked[root_start:root_end]))
        need(len(hs) == 1, 'Missing or duplicate city core level: ' + level)
        opening = root_start + hs[0].end() - 1
        start, end = block(raw, opening)
        cap_pattern = rb'(?m)^([ \t]*)capability[ \t\r]*\n[ \t]*\{(?P<eol>\r*\n)'
        caps = list(re.finditer(cap_pattern, masked[start:end]))
        need(len(caps) == 1, 'Expected exactly one capability block: ' + level)
        cap = caps[0]
        # EOL length and byte positions are preserved, including inherited CRCRLF.
        at = start + cap.end()
        eol = raw[at - len(cap['eol']):at]
        indent = cap[1] + b'    '
        lines = [b'; DLVA source-only five-levy repair experiment; no fresh recruitment.']
        for name in EXPECTED_TYPES:
            owners = ', '.join(policy['units'][name]['factions']) + ', '
            lines.append(('retrain_pool "' + name + '" 1 0.25 1 0 requires factions { ' + owners + '}').encode())
        addition = b''.join(indent + line + eol for line in lines)
        edits.append({'offset': at, 'old_hex': '', 'new_hex': addition.hex()})
        locations.append({'building': 'core_building', 'level': level, 'offset': at,
                          'added_retrain_entries': len(EXPECTED_TYPES), 'line_ending_hex': eol.hex()})
    out = raw
    for edit in sorted(edits, key=lambda x: x['offset'], reverse=True):
        at = edit['offset']
        out = out[:at] + bytes.fromhex(edit['new_hex']) + out[at:]
    added = selected_pool_rows(out, EXPECTED_TYPES)
    need(len(added) == 25 and all(r.startswith(b'retrain_pool ') for r in added), 'Wrong repair-only pool count')
    before = Counter(active_pools(raw))
    after = Counter(active_pools(out))
    need(after - Counter(added) == before and before <= after, 'Original active pool changed')
    # Independently remove inserted spans at postimage offsets and restore the entire file.
    delta = 0
    inverse = []
    for edit in sorted(edits, key=lambda x: x['offset']):
        addition = bytes.fromhex(edit['new_hex'])
        inverse.append({'offset': edit['offset'] + delta, 'old_hex': addition.hex(), 'new_hex': ''})
        delta += len(addition)
    restored = out
    for edit in reversed(inverse):
        at = edit['offset']; old = bytes.fromhex(edit['old_hex'])
        need(restored[at:at + len(old)] == old, 'Inverse preimage mismatch')
        restored = restored[:at] + restored[at + len(old):]
    need(restored == raw, 'Full EDB inverse differs')
    return out, edits, inverse, locations


def route_ledger(parser, scene, ledger, policy):
    index = {r['region']: r for r in ledger}
    need(len(index) == len(ledger), 'Duplicate source site')
    rows = []
    seen = set()
    for owner, faction in parser.faction_blocks(scene).items():
        characters = parser.character_records(faction['raw'], faction['start'])
        for site in parser.settlements(faction['raw']):
            region = site['region']
            need(region not in seen and region in index and index[region]['owner'] == owner, 'Site join differs')
            seen.add(region)
            xy = index[region]['xy']
            for character in characters:
                if character['xy'] != xy:
                    continue
                for unit_line in character['unit_records']:
                    name = re.split(r'\s+exp\s', unit_line, 1)[0].strip()
                    if name not in EXPECTED_TYPES:
                        continue
                    definition = policy['units'][name]
                    need(owner in definition['factions'], 'Actual force has wrong owner')
                    need(site['kind'] == 'city', 'Castle route requires separate review')
                    cores = [b for b in site['buildings'] if b.startswith('core_building ')]
                    need(len(cores) == 1 and cores[0].split()[1] in CORE_LEVELS, 'No supported held city core')
                    rows.append({'region': region, 'owner': owner, 'xy': xy, 'kind': site['kind'],
                                 'native_level': site['level'], 'held_core': cores[0],
                                 'unit_type': name, 'unit_definition_sha256': definition['definition_sha256'],
                                 'original_unit_line': unit_line, 'nominal_men': definition['nominal_men'],
                                 'recruitment_value': definition['recruitment_value'], 'nominal_upkeep': definition['upkeep'],
                                 'route_before': 'NO_ACTIVE_RECRUIT_OR_RETRAIN_ENTRY_FOR_TYPE_IN_BOUND_EDB',
                                 'route_after': 'SOURCE_RETRAIN_ONLY_ENTRY_AT_HELD_CORE_NATIVE_AVAILABILITY_UNQUALIFIED',
                                 'new_recruitment': False, 'governor_or_other_predicates_bypassed': False,
                                 'native_repair_cost_or_strength_charge': 'UNMEASURED'})
    need(seen == set(index), 'Extra ledger sites')
    return sorted(rows, key=lambda r: (r['region'], r['unit_type']))


def write_new(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        need(stream.write(raw) == len(raw), 'Short output write')
    need(path.read_bytes() == raw, 'Output readback differs')


def build(inputs, output):
    inputs = Path(inputs)
    held = {inputs: inputs.read_bytes()}
    cfg = json.loads(held[inputs])
    need(cfg['schema'] == 'dlva-five-levy-recovery-inputs/1', 'Unknown input contract')
    docs = {name: read(pin, held) for name, pin in cfg['inputs'].items()}
    policy = json.loads(docs['policy'])
    parser = module(docs['parser'], cfg['inputs']['parser']['path'], 'pinned_scene_parser')
    merger = module(docs['merger'], cfg['inputs']['merger']['path'], 'frozen_byte_merger')
    parent = json.loads(docs['parent_component'])
    need(meta(docs['parent_component'])['sha256'] == PARENT_SHA and len(parent['targets']) == 6, 'Exact all-site parent required')
    plan = json.loads(docs['source_plan'])
    need(plan['component']['sha256'] == PARENT_SHA, 'Plan/component identity differs')
    need(plan['expected_manifest'][TARGET] == meta(docs['edb']), 'EDB not bound to sealed source plan')
    need(plan['controlled_files'][SCENE]['after'] == meta(docs['scene']) and
         plan['controlled_files'][EDU]['after'] == meta(docs['units']), 'Scene/EDU not bound to plan')
    parent_manifest = json.loads(docs['parent_manifest'])
    parent_root = Path(cfg['inputs']['parent_manifest']['path']).parent
    for name, pin in parent_manifest['files'].items():
        read({'path': str(parent_root / name), **pin}, held)
    base = Path(cfg['captured_base'])
    before = {}
    for target in parent['targets']:
        pin = {'path': str(base / target['path']), **target['before']}
        before[target['path']] = read(pin, held)
    before[TARGET] = docs['edb']
    definitions = full_definitions(parser, docs['units'])
    edb, spans, inverse, locations = repair_edb(docs['edb'], policy, definitions)
    rows = route_ledger(parser, docs['scene'], json.loads(docs['ledger']), policy)
    counts = Counter(row['unit_type'] for row in rows)
    need(dict(counts) == policy['expected_current_companies'], 'Real affected force count differs')
    need(len(rows) == 633 and len({r['region'] for r in rows}) == 633, 'Expected exact 633 companies/sites')
    target = {'path': TARGET, 'before': meta(docs['edb']), 'after': meta(edb), 'spans': spans}
    component = {'schema': 'dlva-byte-component/1', 'id': COMPONENT_ID,
                 'targets': copy.deepcopy(parent['targets']) + [target]}
    component_raw = encoded(component)
    output = Path(output)
    output.mkdir()  # New isolated directory only.
    captured = output / 'captured-base'
    for path, raw in before.items():
        write_new(captured / path, raw)
    payload, proof = merger.compose(captured, [(component, {'id': COMPONENT_ID, **meta(component_raw)})])
    need(len(payload) == 7 and payload[TARGET] == edb, 'Actual frozen merger postimage differs')
    for path in payload:
        if path != TARGET:
            expected = (parent_root / 'final' / 'payload' / path).read_bytes()
            need(payload[path] == expected, 'Prior cumulative native target differs: ' + path)
    evidence = {
        'schema': 'dlva-five-levy-recovery-evidence/1',
        'status': 'SOURCE_EXPERIMENT_NATIVE_UNQUALIFIED',
        'source_plan': meta(docs['source_plan']), 'parent_component': meta(docs['parent_component']),
        'selected_types': EXPECTED_TYPES, 'starting_companies_at_affected_sites': len(rows),
        'affected_sites': len({r['region'] for r in rows}), 'companies_by_type': dict(sorted(counts.items())),
        'nominal_men_already_present': sum(r['nominal_men'] for r in rows),
        'nominal_existing_upkeep_unchanged': sum(r['nominal_upkeep'] for r in rows),
        'new_companies_or_actors': 0, 'new_assets_or_unit_definitions': 0,
        'pool_entries_added': 25, 'building_levels': locations,
        'original_active_pools_preserved': True, 'complete_EDB_inverse': inverse,
        'unchanged_prior_native_payloads': {p: meta(raw) for p, raw in payload.items() if p != TARGET},
        'declared_engine_from_plan_only': plan['engine'],
        'engine_support_for_new_keyword_observed': False,
        'source_cadence': '0.25 nominal pool per campaign turn; four unmodified turns to one pool. Not a qualified annual rate or measured repair charge.',
        'calendar_unchanged': True, 'native_repair_new_recruitment_AI_capture_save_tests': 'UNRUN',
        'native_activation': False, 'installed_or_saves_accessed': False,
    }
    files = {'COMPONENT.json': component_raw, 'RECOVERY-EVIDENCE.json': encoded(evidence),
             'ROUTES-633.json': encoded(rows), 'POLICY.json': docs['policy'],
             'FROZEN-MERGER-API-PROOF.json': encoded(proof)}
    files.update({'payload/' + name: raw for name, raw in payload.items()})
    proofs = {}
    for path, raw in files.items():
        write_new(output / path, raw)
        proofs[path] = meta(raw)
    for path, raw in held.items():
        need(path.read_bytes() == raw, 'Final source drift: ' + str(path))
    for path, pin in proofs.items():
        need(meta((output / path).read_bytes()) == pin, 'Final output drift')
    receipt = {'schema': 'dlva-five-levy-recovery-receipt/1',
               'status': 'EXPERIMENT_SOURCE_READY_NATIVE_UNQUALIFIED',
               'producer': meta(Path(__file__).read_bytes()),
               'inputs': [{'path': str(p), **meta(raw)} for p, raw in sorted(held.items(), key=lambda x: str(x[0]))],
               'outputs': proofs, 'native_tests': 0, 'native_activation': False,
               'existing_save_compatibility': 'UNQUALIFIED', 'new_assets': 0,
               'no_source_library_canonical_installed_or_save_writes': True}
    pending = output / 'SOURCE-RECEIPT.pending.json'
    write_new(pending, encoded(receipt))
    for path, raw in held.items():
        need(path.read_bytes() == raw, 'Source drift before receipt publication')
    pending.rename(output / 'SOURCE-RECEIPT.json')
    return meta(component_raw)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--inputs', required=True)
    ap.add_argument('--output-new', required=True)
    args = ap.parse_args()
    try:
        print(json.dumps(build(args.inputs, args.output_new), indent=2))
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)
