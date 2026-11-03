"""Build required Vanilla++ core; expose only implemented optional subsystems.

The player's config cannot disable core repairs/refinements. This remains an
isolated source builder: admission, runtime transforms and native QA are external.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import types

CORE = ('dlv_royal_references', 'dlv_player_ai_context', 'bb_player_bonus_cleanup',
        'ku_diplomat_language_practice', 'roc_fortification_loyalty')
COMPONENT_PINS = {
    'ku_builder': 'a25db196ec38ec81f852023f62daffe8c00a4cc2384ba008013768d208387031',
    'roc_builder': '0e700ec3dd2620d5ec39fbeb14ff47ad009d60cbaa2aadfa9426f912e711c987',
}
HELD_OPTIONAL = {
    'treasury_inflation': 'Calculation core exists; native price-write/restore/save adapter is not qualified',
    'logistics_manpower': 'Native geography, resource ownership and persistence adapters are incomplete',
    'wotn_battle_ai': 'Complete battle/unit-group/counter lifecycle and selected-engine tests are missing',
    'realm_transformations': 'Dated faction/geography/state/transition adapters are incomplete',
}
INPUT_PATHS = ('source_root', 'component_tools', 'bundle_root', 'prior_builder',
               'ku_builder', 'roc_builder', 'ku_root', 'roc_root')


def digest(raw): return hashlib.sha256(raw).hexdigest()


def normalize(config):
    if (type(config) is not dict or set(config) != {'schema', 'optional_features'} or
            config['schema'] != 'dlva-mod-features/1' or type(config['optional_features']) is not dict):
        raise ValueError('Mod config accepts optional_features only; core is mandatory')
    selected = config['optional_features']
    for key, enabled in selected.items():
        if key in CORE:
            raise ValueError('Core feature is not a player choice: ' + key)
        if key == 'gr_inflation_core':
            raise ValueError('The GR calculator is an internal capability, not a gameplay option')
        if key not in HELD_OPTIONAL or type(enabled) is not bool:
            raise ValueError('Unknown or invalid optional feature: ' + key)
        if enabled:
            raise ValueError('Optional feature unavailable: ' + HELD_OPTIONAL[key])
    return dict(selected)


def load_component(path, name):
    raw = path.read_bytes()
    if digest(raw) != COMPONENT_PINS[name]:
        raise ValueError('Core component changed: ' + name)
    module = types.ModuleType('dlva_' + name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def compose(config, inputs):
    optional = normalize(config)
    if type(inputs) is not dict or set(inputs) != set(INPUT_PATHS) | {'writer_inventory'}:
        raise ValueError('Exact source/component paths and writer inventory are required')
    if any(type(inputs[key]) is not str or not inputs[key] for key in INPUT_PATHS):
        raise ValueError('Input paths must be explicit strings')
    paths = {key: Path(inputs[key]).resolve() for key in INPUT_PATHS}
    ku = load_component(paths['ku_builder'], 'ku_builder')
    roc = load_component(paths['roc_builder'], 'roc_builder')
    prior = ku.load_prior(paths['prior_builder'])
    inventory = inputs['writer_inventory']
    # KU/legacy composition validates the entire inventory format and base pin.
    ku.check_ku_inventory(inventory, prior)
    for record in inventory['writers']:
        if record['resource'] == roc.RESOURCE:
            raise ValueError('Competing mandatory fortification policy: ' + record['owner'])
    forced = {'schema': 'dlva-feature-options-ku/1', 'features': {
        'dlv_royal_references': True, 'dlv_player_ai_context': True,
        'bb_player_bonus_cleanup': True, 'ku_diplomat_language_practice': True,
        'gr_inflation_core': False}}
    payload, detail = ku.compose(forced, paths['source_root'], paths['prior_builder'], paths['component_tools'],
                                 paths['bundle_root'], paths['ku_root'], inventory)
    native_key = 'native-candidate/data/export_descr_character_traits.txt'
    native = payload[native_key]
    donor_path = paths['roc_root'] / 'data/export_descr_character_traits.txt'
    donor = donor_path.read_bytes()
    with prior.verified_tools(paths['component_tools'], {key: False for key in prior.FEATURES}) as tools:
        inspector, auditor = tools['absorb_campaign_features'], tools['audit_native_trait_closure']
        candidate = roc.apply_variant(native, donor, tools)
        loc_path = paths['source_root'] / 'data/text/export_VnVs.txt'
        edb_path = paths['source_root'] / 'data/export_descr_buildings.txt'
        loc, edb = loc_path.read_bytes(), edb_path.read_bytes()
        selectors = list(detail['trait_audit']['selected_triggers']) + list(roc.RULES)
        closure = auditor.audit(inspector.decode(candidate)[0], inspector.decode(loc)[0], inspector.decode(edb)[0],
                                {'triggers': selectors, 'traits': []})
        levels = set()
        for line in inspector.decode(edb)[0].splitlines():
            match = re.fullmatch(r'levels\s+(.+)', inspector.active_code(line))
            if match: levels.update(match[1].split())
        required = {'stone_wall', 'castle', 'large_stone_wall', 'fortress'}
        if not closure['source_reference_closure_verified'] or required - levels:
            raise ValueError('Mandatory core dependencies are incomplete; no partial core may ship')
        counts = {key: len(value) for key, value in auditor.blocks(inspector.decode(candidate)[0]).items()}
        payload[native_key] = candidate
    source_inputs = dict(detail['inputs'])
    source_inputs.update({str(donor_path): digest(donor), str(loc_path): digest(loc), str(edb_path): digest(edb),
                         str(paths['prior_builder']): ku.PRIOR_SHA,
                         str(paths['ku_builder']): COMPONENT_PINS['ku_builder'],
                         str(paths['roc_builder']): COMPONENT_PINS['roc_builder']})
    receipt = {'schema': 'dlva-mod-core-candidate/1', 'core_features': list(CORE),
               'core_has_player_toggles': False, 'optional_features': optional,
               'available_optional_features': [], 'unavailable_optional_features': HELD_OPTIONAL,
               'internal_capabilities': {'gr_inflation_calculation': 'not exposed as native inflation'},
               'source_inputs': source_inputs, 'selected_reference_audit': closure,
               'native_counts': counts, 'native_activation': False,
               'native_loader_binding_created': False, 'runtime_receipts': [],
               'requires_clean_baseline': True, 'component_pins': COMPONENT_PINS,
               'writer_inventory': json.loads(json.dumps(inventory)),
               'inventory_assurance': 'caller assertion, not authenticated runtime closure',
               'scope_basis': 'native repairs/light character refinements are core; new subsystems are optional'}
    return payload, receipt


def build(config, inputs, output):
    output = Path(output).resolve()
    normalize(config)
    if type(inputs) is not dict or set(inputs) != set(INPUT_PATHS) | {'writer_inventory'}:
        raise ValueError('Invalid core input contract')
    if any(type(inputs[key]) is not str or not inputs[key] for key in INPUT_PATHS):
        raise ValueError('Input paths must be explicit strings')
    roots = [Path(inputs[key]).resolve() for key in INPUT_PATHS if not key.endswith('builder')]
    roots += [Path(inputs[key]).resolve().parent for key in ('prior_builder', 'ku_builder', 'roc_builder')]
    if output.exists() or any(output == root or root in output.parents for root in roots):
        raise ValueError('Output must be new and outside all input trees')
    payload, receipt = compose(config, inputs)
    for name, expected in receipt['source_inputs'].items():
        if digest(Path(name).read_bytes()) != expected:
            raise ValueError('Core input changed during composition: ' + name)
    receipt['outputs'] = {name: {'bytes': len(raw), 'sha256': digest(raw)} for name, raw in payload.items()}
    output.mkdir(parents=True)
    for name, raw in payload.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    (output / 'CORE-POLICY-RECEIPT.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding='utf-8-sig'))
        inputs = json.loads(args.inputs.read_text(encoding='utf-8-sig'))
        receipt = build(config, inputs, args.output)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'core_features': receipt['core_features'], 'core_has_player_toggles': False,
                      'optional_features': receipt['optional_features'], 'native_activation': False}))
