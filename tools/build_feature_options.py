"""Compose selected DLVA feature candidates from verified, unchanged inputs.

Rebuild from a clean pinned baseline for every option change. Never install,
activate a loader, mutate source, execute donor scripts or patch a prior build.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sys
import types

FEATURES = ('dlv_royal_references', 'dlv_player_ai_context', 'bb_player_bonus_cleanup', 'gr_inflation_core')
PINS = {
    'absorb_campaign_features': '84bea183f811bf3a6b37ba1b92f5ce4dd9d47580ce640005bef28c43d96a0138',
    'audit_native_trait_closure': '28ca75bbf917a5a3670aa1010c446a65a28027f8525aaa8a31c803294cebd179',
    'restore_dlv_native_features': 'ad9beae2eae6d542bfec71fd537d30813afd7159399ab3c51d61ef03f633ee0a',
    'stage_other_mod_features': '754c124703f69aac11a9c122342a472dca7f1774d73c0605b646fa9540f8692e',
    'dlva_treasury_inflation': '4728b957158ad4fab54505e8ab070969d836bf18a6b7313edecbfc911b60f953',
}
BASE_PINS = {
    'data/export_descr_character_traits.txt': '58a062babf2c567ed4bf165b2366d3f7aaf32fb4a739fb11012bc6fcc69f4b15',
    'data/export_descr_buildings.txt': 'a8323b5f27316d4e77bd7806ac2c5acf0221c5f91053fac0d7bd940a56d25758',
    'data/text/export_VnVs.txt': '78ad5abdbe8f4bfbdfecda17b1cb9aeaca9c2a09c39f713ddf17a9ab3d112700',
}
RESOURCES = {
    'dlv_royal_references': ['trait-references:royal-relations'],
    'dlv_player_ai_context': ['event-counter:is_the_ai'],
    'bb_player_bonus_cleanup': ['trait-writer:AI_General_Command:local-decrease',
                                'trait-writer:AI_General_Authority:local-decrease'],
    'gr_inflation_core': [],
}
HELD = {
    'gr_inflation_runtime': 'M2EX cost-write, turn-boundary restore and save/reload bindings unqualified',
    'wotn_really_bad_ai': 'Full battle controller and unit-group/counter lifecycle not adapted',
    'crpfr_hanseatic_events': 'Legacy faction/region bindings, dialog localization and conversion state not adapted',
    'dlv_seasonal_core': 'Original alternating callback producer conflicts with the selected quarterly calendar',
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def options(profile):
    if type(profile) is not dict or set(profile) != {'schema', 'features'} or profile['schema'] != 'dlva-feature-options/1':
        raise ValueError('Unknown feature-options schema')
    features = profile['features']
    if type(features) is not dict:
        raise ValueError('Explicit feature selection object required')
    unknown = set(features) - set(FEATURES)
    if unknown:
        key = sorted(unknown)[0]
        raise ValueError(HELD.get(key, 'Unknown feature: ' + key))
    if any(type(value) is not bool for value in features.values()):
        raise ValueError('Every feature selection must be boolean')
    return {key: features.get(key, False) for key in FEATURES}


def check_inventory(selected, inventory):
    resources = {resource: feature for feature, enabled in selected.items() if enabled
                 for resource in RESOURCES[feature]}
    if not resources:
        return
    if (type(inventory) is not dict or set(inventory) != {'schema', 'base_trait_sha256', 'writers'} or
            inventory['schema'] != 'dlva-feature-writers/1' or
            inventory['base_trait_sha256'] != BASE_PINS['data/export_descr_character_traits.txt'] or
            type(inventory['writers']) is not list):
        raise ValueError('Reviewed writer inventory bound to the clean baseline is required')
    seen = set()
    for record in inventory['writers']:
        if (type(record) is not dict or set(record) != {'resource', 'owner'} or
                any(type(record[key]) is not str or not record[key] for key in record)):
            raise ValueError('Malformed writer inventory')
        if record['resource'] in seen:
            raise ValueError('Duplicate writer-inventory resource')
        seen.add(record['resource'])
        if record['resource'] in resources:
            raise ValueError('Competing producer: ' + record['resource'] + ' owned by ' + record['owner'])


@contextmanager
def verified_tools(root, selected):
    required = ['absorb_campaign_features', 'audit_native_trait_closure']
    if selected['dlv_royal_references'] or selected['dlv_player_ai_context']:
        required.append('restore_dlv_native_features')
    if selected['bb_player_bonus_cleanup'] or selected['gr_inflation_core']:
        required.append('stage_other_mod_features')
    if selected['gr_inflation_core']:
        required.append('dlva_treasury_inflation')
    buffers = {}
    for name in required:
        path = root / (name + '.py')
        raw = path.read_bytes()
        if digest(raw) != PINS[name]:
            raise ValueError('Feature component changed or missing: ' + name)
        buffers[name] = (path, raw)
    previous = {name: sys.modules.get(name) for name in required}
    modules = {}
    try:
        for name, (path, raw) in buffers.items():
            module = types.ModuleType(name)
            module.__file__ = str(path)
            sys.modules[name] = module
            exec(compile(raw, str(path), 'exec'), module.__dict__)
            modules[name] = module
        yield modules
    finally:
        for name, old in previous.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old


def compose(profile, source_root, tool_root, bundle_root, inventory=None):
    selected = options(profile)
    check_inventory(selected, inventory)
    info = {'schema': 'dlva-feature-composition/1', 'features': selected, 'inputs': {},
            'native_activation': False, 'native_loader_binding_created': False,
            'requires_clean_baseline': True, 'runtime_receipts': [],
            'writer_inventory_assurance': 'caller assertions; not authenticated runtime closure'}
    payload = {}
    if (source_root / 'FEATURE-RECEIPT.json').exists():
        raise ValueError('A previous feature output is not a clean baseline')
    if not any(selected.values()):
        info['status'] = 'no_features_selected'
        return payload, info
    with verified_tools(tool_root, selected) as tools:
        source = tools['absorb_campaign_features']
        native_needed = any(selected[key] for key in FEATURES[:3])
        raw = {}
        if native_needed:
            for relative, expected in BASE_PINS.items():
                value = (source_root / relative).read_bytes()
                if digest(value) != expected:
                    raise ValueError('Clean baseline differs: ' + relative)
                raw[relative] = value
                info['inputs'][str(source_root / relative)] = digest(value)
        if selected['dlv_royal_references']:
            tool = tools['restore_dlv_native_features']
            raw['data/export_descr_character_traits.txt'], changes = tool.repair_references(
                raw['data/export_descr_character_traits.txt'], tool.PAIRS, tool.TRIGGER_REFERENCES)
            info['royal_reference_changes'] = changes
        if selected['bb_player_bonus_cleanup']:
            path = bundle_root / 'character-dependencies.json'
            donor = source.read_bundle(path)['bb436-export-descr-character-traits']
            info['inputs'][str(path)] = digest(path.read_bytes())
            raw['data/export_descr_character_traits.txt'], held = tools['stage_other_mod_features'].add_bb_cleanup(
                raw['data/export_descr_character_traits.txt'], donor)
            info['unselected_BB_duplicate_identities'] = len(held)
        if selected['dlv_royal_references'] or selected['bb_player_bonus_cleanup']:
            relative = 'data/export_descr_character_traits.txt'
            candidate = raw[relative]
            parsed = tools['audit_native_trait_closure'].blocks(source.decode(candidate)[0])
            selector = []
            if selected['dlv_royal_references']:
                selector += list(tools['restore_dlv_native_features'].TRIGGER_REFERENCES)
            if selected['bb_player_bonus_cleanup']:
                selector += list(tools['stage_other_mod_features'].CLEANUP)
            closure = tools['audit_native_trait_closure'].audit(source.decode(candidate)[0],
                source.decode(raw['data/text/export_VnVs.txt'])[0], source.decode(raw['data/export_descr_buildings.txt'])[0],
                {'triggers': selector, 'traits': []})
            if not closure['source_reference_closure_verified']:
                raise ValueError('Selected feature reference closure failed')
            info['trait_audit'] = closure
            info['native_counts'] = {key: len(value) for key, value in parsed.items()}
            payload['native-candidate/' + relative] = candidate
        if selected['dlv_player_ai_context']:
            path = bundle_root / 'campaign-donors.json'
            donor = source.read_bundle(path)['dlv62']
            info['inputs'][str(path)] = digest(path.read_bytes())
            fragment, evidence = tools['restore_dlv_native_features'].ai_context_script(donor)
            payload['native-fragments/player-ai-context.native-candidate.txt'] = fragment
            info['ai_context_programs'] = evidence
        if selected['gr_inflation_core']:
            path = bundle_root / 'gr-script-sources.json'
            donor = source.read_bundle(path)['gr-source-017']
            info['inputs'][str(path)] = digest(path.read_bytes())
            payload['calculation/gr-inflation-core.native-fragment.nut.txt'] = tools['stage_other_mod_features'].gr_calculation_fragment(donor)
            policy = {'scope': 'calculation core only', 'bands': tools['dlva_treasury_inflation'].BANDS,
                      'captured_at': 'supplied local-turn-start observation', 'rounding': 'positive half up',
                      'native_price_writes': False, 'host_adapter': None, 'save_support': None}
            payload['calculation/gr-inflation-policy.json'] = (json.dumps(policy, indent=2) + '\n').encode()
        info['component_pins'] = {name: PINS[name] for name in tools}
    info['status'] = 'isolated_feature_candidate'
    return payload, info


def build(profile, source_root, tool_root, bundle_root, inventory, output):
    source_root, tool_root, bundle_root, output = [Path(p).resolve() for p in (source_root, tool_root, bundle_root, output)]
    if output.exists() or any(output == root or root in output.parents for root in (source_root, tool_root, bundle_root)):
        raise ValueError('Output must be new and outside all input trees')
    payload, info = compose(profile, source_root, tool_root, bundle_root, inventory)
    for name, expected in info['inputs'].items():
        if digest(Path(name).read_bytes()) != expected:
            raise ValueError('Input changed during composition: ' + name)
    info['outputs'] = {relative: {'bytes': len(raw), 'sha256': digest(raw)} for relative, raw in payload.items()}
    # Validate/compose before creating anything. Reject all incomplete/conflicting
    # choices without leaving a misleading partial candidate.
    output.mkdir(parents=True)
    for relative, raw in payload.items():
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    (output / 'FEATURE-RECEIPT.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('profile', 'source-root', 'tool-root', 'bundle-root', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--writer-inventory', type=Path)
    args = parser.parse_args()
    try:
        profile = json.loads(args.profile.read_text(encoding='utf-8-sig'))
        inventory = json.loads(args.writer_inventory.read_text(encoding='utf-8-sig')) if args.writer_inventory else None
        result = build(profile, args.source_root, args.tool_root, args.bundle_root, inventory, args.output)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'status': result['status'], 'features': result['features'],
                      'output_files': len(result['outputs']), 'native_activation': False}))


if __name__ == '__main__':
    main()
