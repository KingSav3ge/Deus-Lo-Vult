"""Required DLV titles/education on top of the existing mandatory core layer.

Retain accepted native data exactly; do not add optional switches or duplicate
assignment/progression programs. Native observation and asset/map binding stay
explicit release gates.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import types

CORE_BUILDER_SHA = '4884c3371834659ca645a7b5cf08b04aa97c71292119f247aed7be071c89a9c2'
EDA_SHA = '20669b5898383ca3fa78c6da8669311a93898c111e9f90e967c60dc849a6179d'
ANCILLARY_TEXT_SHA = 'a88ffd2e6c7df9cd90160dd2b2331f6c5c8f9c1a673e232c0871925afbdb508f'
REQUIRED = ('dlv_title_ancillaries', 'dlv_education')
TITLE_TYPES = {'dearmad_her', 'idearmad_her', 'royal_regalia', 'royal_banner_regalia',
               'office', 'magistratus', 'magistratus_nobile', 'magistratus_excellentis', 'protector'}
EDUCATION = ('Graduation_Day', 'Become_Student', 'Student_Trigger_m', 'Student_Trigger_g',
             'Student_Trigger1', 'Student_Trigger2', 'No_Education_1', 'No_Education_2',
             'No_Education_2a', 'No_Education_3', 'No_Education_3a', 'No_Education_Penalties_1',
             'No_Education_Penalties_2', 'No_Education_Penalties_3', 'No_Education_Penalties_4')


def digest(raw): return hashlib.sha256(raw).hexdigest()


def load_core(path):
    raw = path.read_bytes()
    if digest(raw) != CORE_BUILDER_SHA:
        raise ValueError('Required core builder changed; review/re-pin')
    module = types.ModuleType('dlva_required_core')
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def normalize(config, core):
    if type(config) is dict and type(config.get('optional_features')) is dict:
        for key in REQUIRED:
            if key in config['optional_features']:
                raise ValueError('DLV base system is required, not a player choice: ' + key)
    return core.normalize(config)


def ancillary_records(text, source):
    lines = text.splitlines(True); starts = []
    for index, line in enumerate(lines):
        match = re.fullmatch(r'(Ancillary|Trigger)\s+(\S+)', source.active_code(line))
        if match: starts.append((index, match[1], match[2]))
    groups = {'Ancillary': {}, 'Trigger': {}}
    for n, (index, kind, name) in enumerate(starts):
        end = starts[n+1][0] if n+1 < len(starts) else len(lines)
        groups[kind].setdefault(name, []).append(''.join(lines[index:end]))
    if any(len(parts) != 1 for parts in groups['Ancillary'].values()):
        raise ValueError('Ambiguous native ancillary definitions')
    return groups


def audit_retained_systems(edct, eda, trait_text, ancillary_text, buildings, tools):
    source, auditor = tools['absorb_campaign_features'], tools['audit_native_trait_closure']
    education = auditor.audit(source.decode(edct)[0], source.decode(trait_text)[0],
                              source.decode(buildings)[0], {'triggers': list(EDUCATION), 'traits': []})
    if not education['source_reference_closure_verified']:
        raise ValueError('Required DLV education references are incomplete')
    records = ancillary_records(source.decode(eda)[0], source)
    titles = {}
    for name, parts in records['Ancillary'].items():
        code = '\n'.join(source.active_code(line) for line in parts[0].splitlines())
        kind = re.search(r'^Type\s+(\S+)', code, re.M)
        if kind and kind[1] in TITLE_TYPES: titles[name] = code
    if not titles:
        raise ValueError('Required DLV title definitions are absent')
    title_code = '\n'.join(titles.values())
    keys = set(re.findall(r'\{([^}\r\n]+)\}', source.decode(ancillary_text)[0]))
    required_keys = set(titles) | set(re.findall(r'^(?:Description|EffectsDescription)\s+(\S+)', title_code, re.M))
    if required_keys - keys:
        raise ValueError('Required title display/description/effect text is missing')
    assignments = []
    for name, programs in records['Trigger'].items():
        for ordinal, program in enumerate(programs, 1):
            code = '\n'.join(source.active_code(line) for line in program.splitlines())
            acquired = set(re.findall(r'\bAcquireAncillary\s+(\S+)', code)) & set(titles)
            if acquired:
                assignments.append({'trigger': name, 'occurrence': ordinal,
                                    'grants': sorted(acquired), 'sha256': digest(program.encode())})
    if not assignments:
        raise ValueError('Required native title-assignment triggers are absent')
    images = sorted(set(re.findall(r'^Image\s+(\S+)', title_code, re.M)))
    return {'education': education, 'ancillary_definitions': len(records['Ancillary']),
            'ancillary_trigger_occurrences': sum(len(parts) for parts in records['Trigger'].values()),
            'ancillary_trigger_identities': len(records['Trigger']), 'title_related_definitions': len(titles),
            'title_assignment_occurrences': len(assignments), 'title_localization_keys_verified': len(required_keys),
            'title_assignment_programs': assignments, 'title_image_names': images,
            'duplicate_trigger_identities_preserved': {name: len(parts) for name, parts in records['Trigger'].items() if len(parts) > 1},
            'asset_and_campaign_binding': 'must be qualified against the selected final stage',
            'native_assignment_inheritance_and_effects_observed': False}


def compose(config, inputs, core_path):
    core = load_core(core_path); normalize(config, core)
    payload, receipt = core.compose(config, inputs)
    root = Path(inputs['source_root']).resolve()
    eda_path, text_path = root / 'data/export_descr_ancillaries.txt', root / 'data/text/export_ancillaries.txt'
    eda, text = eda_path.read_bytes(), text_path.read_bytes()
    if digest(eda) != EDA_SHA or digest(text) != ANCILLARY_TEXT_SHA:
        raise ValueError('Accepted DLV ancillary/text preimages changed; no silent omission or overwrite')
    prior = core.load_component(Path(inputs['ku_builder']), 'ku_builder').load_prior(Path(inputs['prior_builder']))
    with prior.verified_tools(Path(inputs['component_tools']), {key: False for key in prior.FEATURES}) as tools:
        trait_path = root / 'data/text/export_VnVs.txt'; building_path = root / 'data/export_descr_buildings.txt'
        trait_text, buildings = trait_path.read_bytes(), building_path.read_bytes()
        audit = audit_retained_systems(payload['native-candidate/data/export_descr_character_traits.txt'],
                                      eda, trait_text, text, buildings, tools)
    payload['native-candidate/data/export_descr_ancillaries.txt'] = eda
    receipt['schema'] = 'dlva-base-mod-systems/1'
    receipt['core_features'] += list(REQUIRED)
    receipt['base_system_audit'] = audit
    receipt['source_inputs'].update({str(eda_path): EDA_SHA, str(text_path): ANCILLARY_TEXT_SHA,
        str(core_path): CORE_BUILDER_SHA, str(trait_path): digest(trait_text), str(building_path): digest(buildings)})
    receipt['required_retained_base_files'] = {'data/text/export_ancillaries.txt': ANCILLARY_TEXT_SHA,
        'data/text/export_VnVs.txt': digest(trait_text), 'data/export_descr_buildings.txt': digest(buildings)}
    receipt['core_has_player_toggles'] = False
    return payload, receipt


def build(config, inputs, core_path, output):
    core_path, output = Path(core_path).resolve(), Path(output).resolve()
    core = load_core(core_path); normalize(config, core)
    if type(inputs) is not dict or set(inputs) != set(core.INPUT_PATHS) | {'writer_inventory'}:
        raise ValueError('Invalid required-base input contract')
    if any(type(inputs[key]) is not str or not inputs[key] for key in core.INPUT_PATHS):
        raise ValueError('Explicit input paths are required')
    protected = [core_path.parent] + [Path(inputs[key]).resolve() for key in core.INPUT_PATHS if not key.endswith('builder')]
    protected += [Path(inputs[key]).resolve().parent for key in ('prior_builder', 'ku_builder', 'roc_builder')]
    if output.exists() or any(output == root or root in output.parents for root in protected):
        raise ValueError('Output must be new and outside all source/component trees')
    payload, receipt = compose(config, inputs, core_path)
    for name, expected in receipt['source_inputs'].items():
        if digest(Path(name).read_bytes()) != expected: raise ValueError('Base-system input changed')
    receipt['outputs'] = {name: {'bytes': len(raw), 'sha256': digest(raw)} for name, raw in payload.items()}
    output.mkdir(parents=True)
    receipt_path = output / 'BASE-MOD-SYSTEMS-RECEIPT.json'

    def verify_written_inputs_and_payloads():
        for name, expected in receipt['source_inputs'].items():
            if digest(Path(name).read_bytes()) != expected:
                raise ValueError('Base-system input changed during publication: ' + name)
        for name, expected in receipt['outputs'].items():
            raw = (output / name).read_bytes()
            if len(raw) != expected['bytes'] or digest(raw) != expected['sha256']:
                raise ValueError('Required base-system payload readback differs: ' + name)

    try:
        for name, raw in payload.items():
            target = output / name; target.parent.mkdir(parents=True, exist_ok=True)
            if target.write_bytes(raw) != len(raw):
                raise ValueError('Short required base-system payload write: ' + name)
        verify_written_inputs_and_payloads()
        # Match the original write_text newline policy on the current platform.
        serialized = (json.dumps(receipt, indent=2) + '\n').replace('\n', os.linesep).encode('utf-8')
        if receipt_path.write_bytes(serialized) != len(serialized):
            raise ValueError('Short required base-system receipt write')
        verify_written_inputs_and_payloads()
        if receipt_path.read_bytes() != serialized:
            raise ValueError('Required base-system receipt readback differs')
    except (OSError, ValueError):
        # Preserve partial evidence, but never leave a failed success receipt.
        # Existing output is refused above; this only renames our fresh output.
        if receipt_path.exists():
            receipt_path.rename(output / 'FAILED-BASE-MOD-SYSTEMS-RECEIPT.json')
        raise
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('config', 'inputs', 'core-builder', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = build(json.loads(args.config.read_text(encoding='utf-8-sig')),
                        json.loads(args.inputs.read_text(encoding='utf-8-sig')), args.core_builder, args.output)
    except (OSError, ValueError, KeyError) as error: parser.exit(2, str(error) + '\n')
    print(json.dumps({'core_features': receipt['core_features'], 'core_has_player_toggles': False,
                      'ancillaries': receipt['base_system_audit']['ancillary_definitions'],
                      'education_triggers': len(receipt['base_system_audit']['education']['selected_triggers']),
                      'native_activation': False}))
