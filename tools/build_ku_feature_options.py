"""Extend the existing feature builder with one source-closed KU native option.

Read the supplied local KU folder without editing or executing its contents.
All native admission, loader integration and engine observation remain external.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import types

PRIOR_SHA = '0cf54c37a4f3986fa92d9b56a31e5abd0820ac6af97270da591abfe6c1d60ab9'
KU_TRAITS_SHA = '5dc40fbc69622549e8dc4ff3e9e448f82bedfe9282cec977efa3d8727bf37800'
KU_SELECTOR = 'e8b8101d54d65949926cd1a9be975571daa378871e930649e10cac0ff8d4c526'
KU_FEATURE = 'ku_diplomat_language_practice'
KU_RESOURCES = ('native-trigger:agent63', 'trait-writer:Multilingual:turn-end')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load_prior(path):
    raw = path.read_bytes()
    if digest(raw) != PRIOR_SHA:
        raise ValueError('Prior feature builder differs; review/re-pin its integration contract')
    module = types.ModuleType('dlva_prior_feature_builder')
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def normalize(profile, prior):
    if type(profile) is not dict:
        raise ValueError('Feature profile must be an object')
    if profile.get('schema') == 'dlva-feature-options/1':
        return prior.options(profile), False
    if (type(profile) is not dict or set(profile) != {'schema', 'features'} or
            profile['schema'] != 'dlva-feature-options-ku/1' or type(profile['features']) is not dict):
        raise ValueError('Unknown KU feature-options schema')
    selected = profile['features']
    if set(selected) - set(prior.FEATURES) - {KU_FEATURE}:
        raise ValueError('Unknown or unavailable KU feature option')
    if any(type(value) is not bool for value in selected.values()):
        raise ValueError('Feature options must be explicit booleans')
    legacy = {'schema': 'dlva-feature-options/1',
              'features': {key: value for key, value in selected.items() if key != KU_FEATURE}}
    return prior.options(legacy), selected.get(KU_FEATURE, False)


def check_ku_inventory(inventory, prior):
    if (type(inventory) is not dict or set(inventory) != {'schema', 'base_trait_sha256', 'writers'} or
            inventory['schema'] != 'dlva-feature-writers/1' or
            inventory['base_trait_sha256'] != prior.BASE_PINS['data/export_descr_character_traits.txt'] or
            type(inventory['writers']) is not list):
        raise ValueError('KU option requires reviewed writer inventory bound to the clean trait baseline')
    seen = set()
    for record in inventory['writers']:
        if (type(record) is not dict or set(record) != {'resource', 'owner'} or
                any(type(record[key]) is not str or not record[key] for key in record)):
            raise ValueError('Malformed KU writer inventory')
        if record['resource'] in seen:
            raise ValueError('Duplicate writer resource')
        seen.add(record['resource'])
        if record['resource'] in KU_RESOURCES:
            raise ValueError('Competing KU language-practice producer: ' + record['owner'])


def add_ku_language(native_raw, ku_raw, tools):
    source = tools['absorb_campaign_features']
    auditor = tools['audit_native_trait_closure']
    if digest(ku_raw) != KU_TRAITS_SHA:
        raise ValueError('Supplied KU trait source changed')
    current_text, encoding = source.decode(native_raw)
    if source.encode(current_text, encoding) != native_raw:
        raise ValueError('Native trait encoding cannot round-trip')
    current = auditor.blocks(current_text)
    if 'agent63' in current['Trigger'] or 'Multilingual' not in current['Trait']:
        raise ValueError('KU trigger already exists or native Multilingual trait is missing')
    for name, program in current['Trigger'].items():
        if (re.search(r'^WhenToTest\s+CharacterTurnEnd\s*$', program['code'], re.M) and
                re.search(r'\bAffects\s+Multilingual\s+', program['code'])):
            raise ValueError('Existing turn-end Multilingual writer: ' + name)
    groups = tools['stage_other_mod_features'].donor_blocks(ku_raw)
    candidates = groups['Trigger'].get('agent63', [])
    if len(candidates) != 1:
        raise ValueError('KU language trigger missing or ambiguous')
    block = candidates[0]
    code = '\n'.join(filter(None, (source.active_code(line) for line in block.splitlines())))
    if digest(code.encode()) != KU_SELECTOR:
        raise ValueError('KU language-practice program semantics changed')
    candidate = source.encode(current_text + '\r\n; DLVA selected KU diplomat language practice\r\n' + block, encoding)
    after = auditor.blocks(source.decode(candidate)[0])
    if after['Trait'] != current['Trait']:
        raise ValueError('KU option changed existing trait definitions')
    if set(after['Trigger']) - set(current['Trigger']) != {'agent63'}:
        raise ValueError('Unexpected KU trigger additions')
    for name, before in current['Trigger'].items():
        if before['code'].strip() != after['Trigger'][name]['code'].strip():
            raise ValueError('Existing trigger behavior changed: ' + name)
    duplicates = {name: len(parts) for name, parts in groups['Trait'].items() if len(parts) > 1}
    return candidate, duplicates


def compose(profile, source_root, prior_path, tool_root, bundle_root, ku_root, inventory=None):
    prior = load_prior(prior_path)
    legacy, ku_selected = normalize(profile, prior)
    if ku_selected:
        check_ku_inventory(inventory, prior)
    payload, info = prior.compose({'schema': 'dlva-feature-options/1', 'features': legacy},
                                 source_root, tool_root, bundle_root, inventory)
    info['prior_composition_schema'] = info['schema']
    info['schema'] = 'dlva-feature-composition-ku/1'
    info['features'][KU_FEATURE] = ku_selected
    info['prior_builder_sha256'] = PRIOR_SHA
    if not ku_selected:
        return payload, info
    # Load the existing generic donor-block reader without selecting/activating
    # the BB mechanic; the existing verified loader enforces all component pins.
    loader_features = {key: False for key in prior.FEATURES}
    loader_features['bb_player_bonus_cleanup'] = True
    with prior.verified_tools(tool_root, loader_features) as tools:
        raw = {}
        for relative, expected in prior.BASE_PINS.items():
            value = (source_root / relative).read_bytes()
            if digest(value) != expected:
                raise ValueError('Clean KU source baseline differs: ' + relative)
            raw[relative] = value
            info['inputs'][str(source_root / relative)] = digest(value)
        native_key = 'native-candidate/data/export_descr_character_traits.txt'
        native = payload.get(native_key, raw['data/export_descr_character_traits.txt'])
        ku_path = ku_root / 'data/export_descr_character_traits.txt'
        ku_raw = ku_path.read_bytes()
        candidate, duplicates = add_ku_language(native, ku_raw, tools)
        info['inputs'][str(ku_path)] = digest(ku_raw)
        inspector = tools['absorb_campaign_features']
        auditor = tools['audit_native_trait_closure']
        selectors = list(info.get('trait_audit', {}).get('selected_triggers', {})) + ['agent63']
        closure = auditor.audit(inspector.decode(candidate)[0],
            inspector.decode(raw['data/text/export_VnVs.txt'])[0],
            inspector.decode(raw['data/export_descr_buildings.txt'])[0],
            {'triggers': selectors, 'traits': []})
        if not closure['source_reference_closure_verified']:
            raise ValueError('KU literal reference closure incomplete')
        payload[native_key] = candidate
        info['trait_audit'] = closure
        info['native_counts'] = {key: len(value) for key, value in auditor.blocks(inspector.decode(candidate)[0]).items()}
        info['KU'] = {'source_sha256': KU_TRAITS_SHA, 'program_selector': KU_SELECTOR,
                      'trigger': 'agent63', 'trait': 'Multilingual',
                      'unselected_duplicate_trait_identities': duplicates,
                      'trait_definitions_or_effects_changed': False,
                      'native_runtime_observed': False}
        info.setdefault('component_pins', {}).update({name: prior.PINS[name] for name in tools})
    info['status'] = 'isolated_feature_candidate'
    return payload, info


def build(profile, source_root, prior_path, tool_root, bundle_root, ku_root, inventory, output):
    source_root, prior_path, tool_root, bundle_root, ku_root, output = [Path(p).resolve() for p in
        (source_root, prior_path, tool_root, bundle_root, ku_root, output)]
    inputs = (source_root, tool_root, bundle_root, ku_root, prior_path.parent)
    if output.exists() or any(output == root or root in output.parents for root in inputs):
        raise ValueError('KU output must be new and outside every input tree')
    payload, info = compose(profile, source_root, prior_path, tool_root, bundle_root, ku_root, inventory)
    if digest(prior_path.read_bytes()) != PRIOR_SHA:
        raise ValueError('Prior builder changed during composition')
    for name, expected in info['inputs'].items():
        if digest(Path(name).read_bytes()) != expected:
            raise ValueError('Input changed during composition: ' + name)
    info['outputs'] = {name: {'bytes': len(raw), 'sha256': digest(raw)} for name, raw in payload.items()}
    output.mkdir(parents=True)
    for name, raw in payload.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    (output / 'FEATURE-RECEIPT.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('profile', 'source-root', 'prior-builder', 'tool-root', 'bundle-root', 'ku-root', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--writer-inventory', type=Path)
    args = parser.parse_args()
    try:
        profile = json.loads(args.profile.read_text(encoding='utf-8-sig'))
        inventory = json.loads(args.writer_inventory.read_text(encoding='utf-8-sig')) if args.writer_inventory else None
        result = build(profile, args.source_root, args.prior_builder, args.tool_root, args.bundle_root,
                       args.ku_root, inventory, args.output)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'features': result['features'], 'output_files': len(result['outputs']), 'native_activation': False}))


if __name__ == '__main__':
    main()
