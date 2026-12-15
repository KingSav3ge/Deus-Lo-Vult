"""Restore the finite RoCSS ruler-loyalty cleanup group in the reviewed recipe.

No realm/faction personality, civil-war controller, map or native runtime writes.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
from types import ModuleType

HELPER = 'adcd64f528036f54658be8baba2cedc10d36c5ce837452a60a576dbde60e5283'
MERGER = '8a9fcd91a55a0abcde33881f6c813a6e37d679d3cbf367e959c3245149628716'
DONOR = 'f4d8f725890400ec14c99e78b23b96c0a4f80cca75dced9d1253016c84f30afa'
BASE_RECEIPT = 'f68466a898a38039d4e1220da4d51bda02cf48c539fc5b8e79590c99836cb4cb'
RECIPE_RECEIPT = 'b2a6851a780e5bcbb18ef30e51adc9fff22fc826b1a7ced6c55c08c258f76887'
OLD_TRAITS = '5eb688661c6d13fc5734bdf6a74c44bff1940e870a608e1e681d1bfceccfec28'
RULES = {'cleanup_the_king6': 'Near_Loyalty', 'cleanup_the_king7': 'Far_Loyalty',
         'Cleanup_King_ContentGeneral': 'ContentGeneral', 'Cleanup_King_DiscontentGeneral': 'DiscontentGeneral'}
TEXTS = ('data/text/export_VnVs.txt', 'data/text/english/export_VnVs.txt')


def require(ok, message):
    if not ok: raise ValueError(message)


def sha(raw): return hashlib.sha256(raw).hexdigest()


def pin(raw): return {'bytes': len(raw), 'sha256': sha(raw)}


def unique(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, 'Duplicate JSON key: ' + key); out[key] = value
    return out


def packed(value): return (json.dumps(value, indent=2) + '\n').encode()


def load(path, expected):
    raw = path.read_bytes(); require(sha(raw) == expected, 'Changed reviewed helper')
    m = ModuleType('dlva_' + path.stem); m.__file__ = str(path); exec(compile(raw, str(path), 'exec'), m.__dict__)
    return m


def amend(native, donor, root_text, english_text, h):
    require(sha(donor) == DONOR, 'Changed RoCSS source')
    require(native.endswith(b'\n'), 'Native final line boundary missing')
    before, source = h.parse(native), h.parse(donor)
    for name in h.PROTECTED_CORE: h.one(before, 'Trigger', name)
    for name in ('GoodSaboteur', 'BadSaboteur'): h.one(before, 'Trait', name)
    for name in ('battle_been_building_siege_equipment', 'battle_not_been_building_siege_equipment'):
        h.one(before, 'Trigger', name)
    conflicts = []
    for name, rows in before['Trigger'].items():
        require(not any(name.casefold() == key.casefold() for key in RULES), 'Cleanup already exists/aliases: ' + name)
        for row in rows:
            if any(re.match(r'Affects (?:' + '|'.join(map(re.escape, RULES.values())) + r') -\d+\b', line)
                   for line in row['code']): conflicts.append(name)
    require(not conflicts, 'Existing negative loyalty writer needs reconciliation: ' + ', '.join(conflicts))
    blocks = []; evidence = []
    for name, trait in RULES.items():
        block = h.one(source, 'Trigger', name)
        expected = ['Trigger ' + name, 'WhenToTest CharacterTurnEnd', 'Condition IsFactionLeader',
                    'and Trait ' + trait + ' > 0', 'Affects ' + trait + ' -1 Chance 100']
        require(block['code'] == expected, 'Selected RoCSS cleanup semantics changed')
        lines = block['raw'].splitlines(keepends=True)
        last = max(i for i, line in enumerate(lines) if h.active(line.decode('ascii')))
        # Exclude unrelated trailing commented-out authority-system proposals.
        raw = b''.join(lines[:last + 1]) + b'\r\n\r\n'; blocks.append(raw)
        evidence.append({'trigger': name, 'trait': trait, 'source_line': block['line'],
                         'source_code_sha256': sha('\n'.join(expected).encode()), 'emitted_bytes': len(raw),
                         'source_scope': 'Faction leader only, positive level only, -1 at 100% per callback'})
    addition = b''.join(blocks); after = native + addition; parsed = h.parse(after)
    require(parsed['Trait'].keys() == before['Trait'].keys() and set(parsed['Trigger']) - set(before['Trigger']) == set(RULES),
            'Unexpected native identities')
    for kind in before:
        for name, rows in before[kind].items():
            require([row['raw'] for row in rows] == [row['raw'] for row in parsed[kind][name]], 'Existing native block changed: ' + name)
    keys = set()
    for name in RULES.values():
        block = h.one(parsed, 'Trait', name)
        require('Characters family' in block['code'], 'Target is not a family trait')
        for line in block['code']:
            if line.startswith('AntiTraits '):
                for other in re.split(r'[\s,]+', line.partition(' ')[2]):
                    if other: h.one(parsed, 'Trait', other)
            match = re.fullmatch(r'(?:Level|Description|EffectsDescription|Epithet|GainMessage|LoseMessage)\s+(\S+)', line)
            if match: keys.add(match[1])
    for label, text in [('root', root_text), ('English', english_text)]:
        present = set(re.findall(r'\{([^}\r\n]+)\}', h.decode(text)))
        require(keys <= present, 'Missing loyalty localization in ' + label)
    return after, {'schema': 'dlva-rocss-ruler-loyalty-cleanup/1', 'rules': evidence, 'append_bytes': len(addition),
        'before': pin(native), 'after': pin(after), 'trait_definitions_unchanged': len(before['Trait']),
        'trigger_identities_before': len(before['Trigger']), 'trigger_identities_after': len(parsed['Trigger']),
        'all_prior_blocks_byte_exact': True, 'localization_keys': sorted(keys), 'prior_negative_writers': conflicts,
        'player_choice': False, 'classification': 'Required base role cleanup of existing subject-loyalty traits',
        'cadence': 'One point per eligible CharacterTurnEnd, not instant trait removal or annual normalization',
        'native_tests': 'not_run', 'new_trait_stats_assets_text_or_api': False,
        'limits': ['Existing acquisitions remain unchanged and can still occur between turn-end cleanups',
                   'Bounded EDCT writer check, not global script/native producer closure',
                   'Trait removal may change existing morale/security effects; native impact unobserved',
                   'No Stripped/Locked/civil-war/authority or heir rules copied']}


def build(inputs, inputs_sha256, output):
    inputs = Path(inputs).resolve(strict=True); raw_plan = inputs.read_bytes()
    require(sha(raw_plan) == inputs_sha256, 'Changed explicit input plan')
    plan = json.loads(raw_plan, object_pairs_hook=unique)
    require(set(plan) == {'schema', 'foundation', 'recipe_root', 'rocss_traits', 'trait_helper', 'merger'}
            and plan['schema'] == 'dlva-rocss-ruler-cleanup-inputs/1', 'Wrong plan fields/schema; no feature toggle')
    paths = {k: Path(plan[k]).resolve(strict=True) for k in ('foundation', 'recipe_root', 'rocss_traits', 'trait_helper', 'merger')}
    output = Path(output).resolve(); protected = [paths['foundation'], paths['recipe_root'], Path(__file__).resolve().parent]
    protected += [paths[k].parent for k in ('rocss_traits', 'trait_helper', 'merger')]
    require(not output.exists() and all(output != p and p not in output.parents for p in protected), 'Output must be new and outside inputs/tools')
    named = {str(inputs): pin(raw_plan)}
    def read(path, expected=None):
        raw = path.read_bytes()
        require(expected is None or (pin(raw) == expected if isinstance(expected, dict) else sha(raw) == expected), 'Changed input: ' + str(path))
        named[str(path)] = pin(raw); return raw
    read(paths['trait_helper'], HELPER); read(paths['merger'], MERGER)
    h, m = load(paths['trait_helper'], HELPER), load(paths['merger'], MERGER)
    base = json.loads(read(paths['foundation'] / 'BUILD-RECEIPT.json', BASE_RECEIPT), object_pairs_hook=unique)
    root = paths['recipe_root']; sealed = json.loads(read(root / 'RECIPE-RECEIPT.json', RECIPE_RECEIPT), object_pairs_hook=unique)
    for name, expected in sealed['files'].items(): read(root / m.relative_path(name), expected)
    native = read(root / 'feature-payload' / h.TARGET, OLD_TRAITS)
    donor = read(paths['rocss_traits'], DONOR)
    texts = {name: read(root / 'feature-payload' / name) for name in TEXTS}
    after, audit = amend(native, donor, texts[TEXTS[0]], texts[TEXTS[1]], h)
    selection_path = root / 'recipe/beta-selection.json'
    _, old_components, manifests = m.load_components(selection_path, sha(read(selection_path)))
    old_payload, old_report = m.compose(paths['foundation'], old_components)
    require(old_payload[h.TARGET] == native, 'Recipe/feature baseline differs')
    components = []; files = {}; replaced = 0
    original = read(paths['foundation'] / h.TARGET, base['final_manifest'][h.TARGET])
    for component, declaration in old_components:
        changed = copy.deepcopy(component)
        for i, target in enumerate(changed['targets']):
            if target['path'] == h.TARGET:
                require(target['before'] == pin(original) and target['after'] == pin(native), 'Net EDCT declaration differs')
                changed['targets'][i] = {'path': h.TARGET, 'before': pin(original), 'after': pin(after), 'spans':
                    [{'offset': 0, 'old_hex': original.hex(), 'new_hex': after.hex()}]}; replaced += 1
        rel = declaration['path']; raw = packed(changed) if changed != component else manifests[selection_path.parent / rel]
        files['recipe/' + rel] = raw; components.append((changed, {'path': rel, **pin(raw)}))
    require(replaced == 1, 'Expected one net EDCT target')
    new_payload, new_report = m.compose(paths['foundation'], components)
    require(new_payload[h.TARGET] == after and new_payload.keys() == old_payload.keys(), 'Unexpected recipe output scope')
    for name, raw in old_payload.items():
        if name != h.TARGET: require(new_payload[name] == raw, 'Nontrait recipe output changed: ' + name)
    for name, row in new_report['targets'].items():
        restored = bytearray(new_payload[name])
        for span in sorted(row['inverse_spans'], key=lambda v: v['offset'], reverse=True):
            at = span['offset']; old = bytes.fromhex(span['old_hex']); new = bytes.fromhex(span['new_hex'])
            require(restored[at:at + len(old)] == old, 'Inverse preimage mismatch'); restored[at:at + len(old)] = new
        require(restored == (read(paths['foundation'] / name, row['before']) if row['before'] else b''), 'Inverse restoration differs')
    m.verify_inputs(paths['foundation'], old_report, manifests); m.verify_inputs(paths['foundation'], new_report, {})
    files['recipe/beta-selection.json'] = packed({'schema': 'dlva-byte-merge-selection/1', 'components':
        [{'path': row['path'], 'sha256': sha(files['recipe/' + row['path']])} for _, row in components]})
    files['recipe/beta-external-additions.json'] = read(root / 'recipe/beta-external-additions.json')
    files['feature-payload/' + h.TARGET] = after
    audit.update(source_inputs=named, foundation_receipt_sha256=BASE_RECEIPT, prior_recipe_receipt_sha256=RECIPE_RECEIPT,
                 components=len(components), recipe_targets=len(new_payload), other_recipe_targets_byte_exact=len(new_payload) - 1,
                 all_inverses_restore_foundation=True, full_build=False, installed_or_canonical_changes=False,
                 controls='Prior lifecycle/London/I-03 control gate retained; recipe alone is not activation-ready')
    for path, expected in named.items(): require(pin(Path(path).read_bytes()) == expected, 'Input changed before output')
    files['ROCSS-RULER-REVIEW.json'] = packed(audit); output.mkdir(parents=True)
    for name, raw in files.items():
        p = output / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(raw)
        require(p.read_bytes() == raw, 'Written output readback failed; partial retained')
    raw_receipt = packed({'schema': 'dlva-rocss-ruler-output/1', 'files': {name: pin(raw) for name, raw in files.items()},
                          'native_tests': 'not_run', 'full_build': False})
    pending = output / 'ROCSS-RECEIPT.pending.json'; final = output / 'ROCSS-RECEIPT.json'
    pending.write_bytes(raw_receipt); require(pending.read_bytes() == raw_receipt, 'Receipt readback failed')
    require(all((output / name).read_bytes() == raw for name, raw in files.items()), 'Output changed during receipt write')
    pending.rename(final)
    try:
        require(final.read_bytes() == raw_receipt and all((output / name).read_bytes() == raw for name, raw in files.items()), 'Final output readback failed')
    except (OSError, ValueError):
        if final.exists(): final.rename(output / 'FAILED-ROCSS-RECEIPT.json')
        raise
    return audit


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--inputs', type=Path, required=True)
    p.add_argument('--inputs-sha256', required=True); p.add_argument('--output', type=Path, required=True); a = p.parse_args()
    try: r = build(a.inputs, a.inputs_sha256, a.output)
    except (OSError, ValueError, KeyError, TypeError) as e: p.exit(2, str(e) + '\n')
    print(json.dumps({'new_rules': len(r['rules']), 'traits': r['trait_definitions_unchanged'],
                      'triggers': r['trigger_identities_after'], 'native_tests': 'not_run', 'full_build': False}))
