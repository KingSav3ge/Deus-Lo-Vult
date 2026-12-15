"""Rebase reviewed mechanics/FX onto the retained beta foundation recipe.

Only emits a new recipe and feature payloads. Existing campaign/map/control
components are preserved, not redesigned or activated. No full build or install.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from types import ModuleType

PINS = {'merger': '8a9fcd91a55a0abcde33881f6c813a6e37d679d3cbf367e959c3245149628716',
        'beta_builder': 'ada85b5f4bc1a6781feb5d410615c9feb327acf8f00b2b2e2f421a09d2d26a31'}
FOUNDATION = 'f68466a898a38039d4e1220da4d51bda02cf48c539fc5b8e79590c99836cb4cb'
RESTORE = '37ccfaee45ae171483ba7ecb94e39596a4559bce2e5673bd8bf1d57fcd09dffe'
FX = '6ebc972ad46347c18d45064c3b735ba0622c0c18d55f0419ee847a366cbb2d86'
EDCT = 'data/export_descr_character_traits.txt'
TEXTS = ('data/text/export_VnVs.txt', 'data/text/english/export_VnVs.txt')
OLD_AFTER = 'f7fa8a3593470e0c97d864f23d1ea0e2c032e347834b4899849712781a22c96b'
NEW_AFTER = '5eb688661c6d13fc5734bdf6a74c44bff1940e870a608e1e681d1bfceccfec28'


def require(ok, message):
    if not ok: raise ValueError(message)


def sha(raw): return hashlib.sha256(raw).hexdigest()


def pin(raw): return {'bytes': len(raw), 'sha256': sha(raw)}


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key: ' + key); result[key] = value
    return result


def packed(value): return (json.dumps(value, indent=2) + '\n').encode()


def module(path, expected):
    raw = path.read_bytes(); require(sha(raw) == expected, 'Changed reviewed tool: ' + str(path))
    m = ModuleType('dlva_' + path.stem); m.__file__ = str(path); exec(compile(raw, str(path), 'exec'), m.__dict__)
    return m


def replacement(target, before, after):
    require(target['before'] == pin(before), 'Original foundation EDCT preimage differs')
    require(target['after']['sha256'] == OLD_AFTER, 'Existing required-core/Thorn postimage changed')
    require(sha(after) == NEW_AFTER, 'Reviewed restoration postimage changed')
    return {'path': EDCT, 'before': pin(before), 'after': pin(after),
            'spans': [{'offset': 0, 'old_hex': before.hex(), 'new_hex': after.hex()}]}


def build(inputs, inputs_sha256, output):
    inputs = Path(inputs).resolve(strict=True); plan_raw = inputs.read_bytes()
    require(sha(plan_raw) == inputs_sha256, 'Changed input plan')
    plan = json.loads(plan_raw, object_pairs_hook=unique)
    fields = {'schema', 'selection', 'selection_sha256', 'external_additions', 'external_additions_sha256',
              'foundation', 'restoration', 'fx', 'merger', 'beta_builder', 'beta_builder_sha256'}
    require(set(plan) == fields and plan['schema'] == 'dlva-required-feature-recipe-inputs/1', 'Wrong plan fields/schema')
    paths = {k: Path(plan[k]).resolve(strict=True) for k in ('selection', 'external_additions', 'foundation', 'restoration', 'fx', *PINS)}
    output = Path(output).resolve()
    protected = [paths[k] for k in ('foundation', 'restoration', 'fx')] + [paths[k].parent for k in ('selection', 'external_additions', *PINS)]
    protected.append(Path(__file__).resolve().parent)
    require(not output.exists() and all(output != p and p not in output.parents for p in protected), 'New output must be outside input/tool trees')
    named = {str(inputs): pin(plan_raw)}
    def read(path, expected=None):
        raw = path.read_bytes()
        require(expected is None or (pin(raw) == expected if isinstance(expected, dict) else sha(raw) == expected), 'Changed input: ' + str(path))
        named[str(path)] = pin(raw); return raw
    tools = {}
    for key, expected in PINS.items():
        read(paths[key], expected); tools[key] = module(paths[key], expected)
    m, beta = tools['merger'], tools['beta_builder']
    require(plan['beta_builder_sha256'] == PINS['beta_builder'], 'Wrong beta-builder declaration')
    base = json.loads(read(paths['foundation'] / 'BUILD-RECEIPT.json', FOUNDATION), object_pairs_hook=unique)
    _, old_components, old_inputs = m.load_components(paths['selection'], plan['selection_sha256'])
    for path, raw in old_inputs.items(): read(path, pin(raw))
    additions_raw = read(paths['external_additions'], plan['external_additions_sha256'])
    additions = json.loads(additions_raw, object_pairs_hook=unique)
    require(additions['schema'] == 'dlva-beta-external-additions/1', 'Wrong external asset metadata')
    restore_receipt = json.loads(read(paths['restoration'] / 'RESTORATION-RECEIPT.json', RESTORE), object_pairs_hook=unique)
    for name, expected in restore_receipt['files'].items(): read(paths['restoration'] / m.relative_path(name), expected)
    fx_receipt = json.loads(read(paths['fx'] / 'OUTPUT-RECEIPT.json', FX), object_pairs_hook=unique)
    for name, expected in fx_receipt['outputs'].items(): read(paths['fx'] / m.relative_path(name), expected)
    desired = {name: read(paths['restoration'] / 'merged/payload' / name) for name in (EDCT, *TEXTS)}
    fx_component = json.loads(read(paths['fx'] / 'FX-BYTE-COMPONENT.json'), object_pairs_hook=unique)
    require(len(fx_component['targets']) == 22 and not {t['path'] for t in fx_component['targets']} & set(desired), 'Wrong/overlapping FX scope')
    fx_payload, _ = m.compose(paths['foundation'], [(fx_component, {'path': 'required-feature-fx.json'})])
    desired.update(fx_payload)
    old_payload, old_report = m.compose(paths['foundation'], old_components)
    require(sha(old_payload[EDCT]) == OLD_AFTER, 'Old composed required-core/Thorn result changed')
    components = []; recipe_files = {}; count = 0
    before = read(paths['foundation'] / EDCT, base['final_manifest'][EDCT])
    for component, declaration in old_components:
        changed = copy.deepcopy(component)
        for i, target in enumerate(changed['targets']):
            if target['path'] == EDCT:
                changed['targets'][i] = replacement(target, before, desired[EDCT]); count += 1
        relative = declaration['path']
        # Preserve every untouched component's bytes, not just its interpretation.
        raw = packed(changed) if changed != component else old_inputs[paths['selection'].parent / relative]
        recipe_files[relative] = raw
        components.append((changed, {'path': relative, **pin(raw)}))
    require(count == 1, 'Expected one existing net EDCT target')
    loc_targets = []
    for name in TEXTS:
        raw = read(paths['foundation'] / name, base['final_manifest'][name]); after = desired[name]
        require(after.startswith(raw), 'Localization does not preserve original prefix')
        loc_targets.append({'path': name, 'before': pin(raw), 'after': pin(after), 'spans':
                            [{'offset': len(raw), 'old_hex': '', 'new_hex': after[len(raw):].hex()}]})
    for relative, component in [('components/required-feature-localization.json',
                                 {'schema': 'dlva-byte-component/1', 'id': 'required-feature-localization', 'targets': loc_targets}),
                                ('components/required-feature-fx.json', fx_component)]:
        require(relative not in recipe_files, 'New component filename collision')
        raw = packed(component); recipe_files[relative] = raw; components.append((component, {'path': relative, **pin(raw)}))
    new_payload, new_report = m.compose(paths['foundation'], components)
    metadata = beta.component_metadata(components, m)
    beta.validate_target_union(base['final_manifest'], metadata, additions['files'], m)
    require(set(new_payload) == set(old_payload) | set(desired), 'Unexpected full recipe target set')
    for name, raw in old_payload.items():
        if name != EDCT: require(new_payload[name] == raw, 'Existing nonfeature output changed: ' + name)
    for name, raw in desired.items(): require(new_payload[name] == raw, 'Feature composition differs: ' + name)
    for name, row in new_report['targets'].items():
        restored = bytearray(new_payload[name])
        for span in sorted(row['inverse_spans'], key=lambda x: x['offset'], reverse=True):
            at = span['offset']; old = bytes.fromhex(span['old_hex']); new = bytes.fromhex(span['new_hex'])
            require(restored[at:at + len(old)] == old, 'Inverse span mismatch'); restored[at:at + len(old)] = new
        require(restored == (read(paths['foundation'] / name, row['before']) if row['before'] else b''), 'Inverse failed: ' + name)
    m.verify_inputs(paths['foundation'], old_report, old_inputs)
    m.verify_inputs(paths['foundation'], new_report, {})
    for path, expected in named.items(): require(pin(Path(path).read_bytes()) == expected, 'Input changed before output')
    selection = {'schema': 'dlva-byte-merge-selection/1', 'components':
                  [{'path': row['path'], 'sha256': sha(recipe_files[row['path']])} for _, row in components]}
    recipe_files['beta-selection.json'] = packed(selection); recipe_files['beta-external-additions.json'] = additions_raw
    report = {'schema': 'dlva-required-feature-beta-recipe/1', 'foundation_receipt_sha256': FOUNDATION,
        'source_inputs': named, 'prior_components': len(old_components), 'successor_components': len(components),
        'old_targets': len(old_payload), 'successor_targets': len(new_payload), 'feature_targets': len(desired),
        'feature_outputs': {name: pin(raw) for name, raw in desired.items()},
        'prior_nonfeature_outputs_byte_exact': [name for name in old_payload if name != EDCT],
        'source_only_full_recipe_replayed_in_memory': True, 'all_inverses_restore_original': True,
        'upstream_beta_target_union_validation': 'PASS', 'external_asset_metadata_byte_exact': True,
        'external_asset_bytes_verified_here': False, 'full_foundation_tree_verified_here': False,
        'native_tests': 'not_run', 'installed_changes': False, 'full_build': False,
        'base_compatibility': 'Net EDCT replacement rebased to original foundation; prior Thorn/core preserved',
        'holds': ['No native activation or full 6GB build performed',
                  'Retained beta context is preserved verbatim; admitted lifecycle/London/I-03 controls remain separately required',
                  'All selected M2EX trait/audio, cache precedence, save/reload and existing release gates remain',
                  'Shoreline cause remains unresolved; no map/terrain correction proposed']}
    output.mkdir(parents=True)
    files = {'recipe/' + name: raw for name, raw in recipe_files.items()}
    files.update({'feature-payload/' + name: raw for name, raw in desired.items()})
    files['FEATURE-RECIPE-REVIEW.json'] = packed(report)
    for name, raw in files.items():
        path = output / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
        require(path.read_bytes() == raw, 'Output readback failed; partial retained')
    receipt_raw = packed({'schema': 'dlva-feature-beta-recipe-output/1', 'files': {name: pin(raw) for name, raw in files.items()},
                         'native_tests': 'not_run', 'full_build': False})
    pending = output / 'RECIPE-RECEIPT.pending.json'; final = output / 'RECIPE-RECEIPT.json'
    pending.write_bytes(receipt_raw); require(pending.read_bytes() == receipt_raw, 'Receipt readback failed')
    require(all((output / name).read_bytes() == raw for name, raw in files.items()), 'Output changed during receipt write')
    pending.rename(final)
    try:
        require(final.read_bytes() == receipt_raw and all((output / name).read_bytes() == raw for name, raw in files.items()), 'Final output readback failed')
    except (OSError, ValueError):
        if final.exists(): final.rename(output / 'FAILED-RECIPE-RECEIPT.json')
        raise
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', type=Path, required=True); p.add_argument('--inputs-sha256', required=True)
    p.add_argument('--output', type=Path, required=True); args = p.parse_args()
    try: result = build(args.inputs, args.inputs_sha256, args.output)
    except (OSError, ValueError, KeyError, TypeError) as error: p.exit(2, str(error) + '\n')
    print(json.dumps({'components': result['successor_components'], 'targets': result['successor_targets'],
                      'feature_targets': result['feature_targets'], 'native_tests': 'not_run', 'full_build': False}))
