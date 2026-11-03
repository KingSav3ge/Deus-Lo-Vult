"""Select RoCSS fortification-loyalty rules as an alternative, never a stack.

Only three reviewed trigger bodies change. No native run or source mutation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import types

PRIOR_SHA = '0cf54c37a4f3986fa92d9b56a31e5abd0820ac6af97270da591abfe6c1d60ab9'
ROCSS_SHA = 'f4d8f725890400ec14c99e78b23b96c0a4f80cca75dced9d1253016c84f30afa'
RULES = {
    'loyalty_check5': ('Loyalty_Check_Buildings1', '5f14730f783d0153e0ecd33d0acbfc0da9ce14176feef76a8914dde7db7a3418', 'c2b223d20e8f41552f9c87b99a59781d909757b2ab75ccba5317f72a61befc2b'),
    'loyalty_check6': ('Loyalty_Check_Buildings2', 'f595750e5d94d9c1821a687954a281fa9cd28ad6289ee3424c4a9c104767f0e2', 'f253ad24836e3bdf7237526f6b2438d35bbc9510dcfcaadc0990658bc7e63780'),
    'loyalty_check7': ('Loyalty_Check_Buildings3', 'b652f08a22ee72935c5b44802c5a4712017df416379138f7f87c61ead00a3192', 'aa682926915e75a55bc3a2d405314011a150ff623aeddd7a342374f4827538ff'),
}
RESOURCE = 'trait-policy:fortification-loyalty'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load_prior(path):
    raw = path.read_bytes()
    if digest(raw) != PRIOR_SHA:
        raise ValueError('Prior feature builder differs')
    module = types.ModuleType('dlva_prior_feature_builder')
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def normalize(code, source):
    return '\n'.join(filter(None, (source.active_code(line) for line in code.splitlines())))


def apply_variant(native_raw, donor_raw, tools):
    source, auditor = tools['absorb_campaign_features'], tools['audit_native_trait_closure']
    if digest(donor_raw) != ROCSS_SHA:
        raise ValueError('RoCSS donor changed')
    text, encoding = source.decode(native_raw)
    if source.encode(text, encoding) != native_raw:
        raise ValueError('Native encoding cannot round-trip')
    before = auditor.blocks(text)
    donor = auditor.blocks(source.decode(donor_raw)[0])
    replacements = []
    for target, (origin, expected_before, expected_source) in RULES.items():
        if target not in before['Trigger'] or origin not in donor['Trigger']:
            raise ValueError('Fortification rule missing')
        old = before['Trigger'][target]['text']; selected = donor['Trigger'][origin]['text']
        if digest(normalize(old, source).encode()) != expected_before:
            raise ValueError('Native rule changed or variant already applied: ' + target)
        if digest(normalize(selected, source).encode()) != expected_source:
            raise ValueError('Selected RoCSS rule changed: ' + origin)
        if text.count(old) != 1:
            raise ValueError('Ambiguous native rule block')
        renamed, count = re.subn(r'^(\s*Trigger\s+)' + re.escape(origin) + r'(?=\s)',
                                 lambda m: m[1] + target, selected, count=1)
        if count != 1:
            raise ValueError('Cannot preserve native trigger identity')
        offset = text.index(old)
        replacements.append((offset, offset + len(old), renamed))
    result = text
    for start, end, selected in sorted(replacements, reverse=True):
        result = result[:start] + selected + result[end:]
    candidate = source.encode(result, encoding)
    after = auditor.blocks(result)
    if after['Trait'] != before['Trait'] or set(after['Trigger']) != set(before['Trigger']):
        raise ValueError('Existing trait definitions or trigger identities changed')
    changed = {name for name in before['Trigger'] if normalize(before['Trigger'][name]['text'], source) != normalize(after['Trigger'][name]['text'], source)}
    if changed != set(RULES):
        raise ValueError('Unexpected native behavior changes')
    return candidate


def stage(profile, trait_base, localization, buildings, roc_root, prior_path, tool_root, inventory, output):
    paths = [Path(p).resolve() for p in (trait_base, localization, buildings, roc_root, prior_path, tool_root, output)]
    trait_base, localization, buildings, roc_root, prior_path, tool_root, output = paths
    if type(profile) is not dict or set(profile) != {'schema', 'enabled'} or profile['schema'] != 'dlva-roc-fortification-loyalty/1' or type(profile['enabled']) is not bool:
        raise ValueError('Invalid RoCSS loyalty option')
    protected = [trait_base.parent, localization.parent, buildings.parent, roc_root, prior_path.parent, tool_root]
    for parent in trait_base.parents:
        if (parent / 'CURRENT-BUILD.json').is_file() or (parent / 'FEATURE-RECEIPT.json').is_file():
            protected.append(parent)
            break
    if output.exists() or any(output == root or root in output.parents for root in protected):
        raise ValueError('Output must be new and outside every input tree')
    receipt = {'schema': 'dlva-roc-loyalty-candidate/1', 'enabled': profile['enabled'],
               'native_activation': False, 'native_runtime_observed': False, 'inputs': {}, 'outputs': {}}
    payload = None
    if profile['enabled']:
        native = trait_base.read_bytes()
        if (type(inventory) is not dict or set(inventory) != {'schema', 'base_sha256', 'writers'} or
                inventory['schema'] != 'dlva-roc-loyalty-writers/1' or inventory['base_sha256'] != digest(native) or
                type(inventory['writers']) is not list):
            raise ValueError('Reviewed writer inventory bound to this exact trait base is required')
        for record in inventory['writers']:
            if type(record) is not dict or set(record) != {'resource', 'owner'} or any(type(v) is not str or not v for v in record.values()):
                raise ValueError('Malformed fortification-policy inventory')
            if record['resource'] == RESOURCE:
                raise ValueError('Competing fortification-loyalty policy: ' + record['owner'])
        prior = load_prior(prior_path)
        selected = {name: False for name in prior.FEATURES}
        with prior.verified_tools(tool_root, selected) as tools:
            source, auditor = tools['absorb_campaign_features'], tools['audit_native_trait_closure']
            donor_path = roc_root / 'data/export_descr_character_traits.txt'
            donor = donor_path.read_bytes()
            loc, edb = localization.read_bytes(), buildings.read_bytes()
            payload = apply_variant(native, donor, tools)
            closure = auditor.audit(source.decode(payload)[0], source.decode(loc)[0], source.decode(edb)[0],
                                    {'triggers': list(RULES), 'traits': []})
            levels = set()
            for line in source.decode(edb)[0].splitlines():
                match = re.fullmatch(r'levels\s+(.+)', source.active_code(line))
                if match: levels.update(match[1].split())
            references = set(re.findall(r'\bGovernorBuildingExists\s+(?:[<>=]+\s+)?([\w+\'-]+)',
                '\n'.join(auditor.blocks(source.decode(payload)[0])['Trigger'][name]['code'] for name in RULES)))
            if not closure['source_reference_closure_verified'] or references - levels:
                raise ValueError('RoCSS loyalty trait/text/building dependencies incomplete')
            receipt.update(source_programs={key: value[0] for key, value in RULES.items()},
                changed_trigger_count=3, trigger_identities_preserved=True, trait_definitions_preserved=True,
                literal_reference_audit=closure, governor_building_levels=sorted(references),
                native_counts={key: len(value) for key, value in auditor.blocks(source.decode(payload)[0]).items()})
            receipt['inputs'] = {str(path): digest(raw) for path, raw in ((trait_base, native), (localization, loc),
                (buildings, edb), (donor_path, donor))}
            receipt['inputs'][str(prior_path)] = PRIOR_SHA
        for name, expected in receipt['inputs'].items():
            if digest(Path(name).read_bytes()) != expected:
                raise ValueError('Input changed during composition')
    output.mkdir(parents=True)
    if payload is not None:
        target = output / 'native-candidate/data/export_descr_character_traits.txt'
        target.parent.mkdir(parents=True)
        target.write_bytes(payload)
        receipt['outputs']['native-candidate/data/export_descr_character_traits.txt'] = {'bytes': len(payload), 'sha256': digest(payload)}
    (output / 'FEATURE-RECEIPT.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('profile', 'trait-base', 'localization', 'buildings', 'roc-root', 'prior-builder', 'tool-root', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--writer-inventory', type=Path)
    args = parser.parse_args()
    try:
        selected = json.loads(args.profile.read_text(encoding='utf-8-sig'))
        inventory = json.loads(args.writer_inventory.read_text(encoding='utf-8-sig')) if args.writer_inventory else None
        result = stage(selected, args.trait_base, args.localization, args.buildings, args.roc_root,
                       args.prior_builder, args.tool_root, inventory, args.output)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'enabled': result['enabled'], 'output_files': len(result['outputs']), 'native_activation': False}))
