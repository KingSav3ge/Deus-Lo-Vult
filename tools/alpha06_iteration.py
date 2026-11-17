"""Exact Alpha 0.6 extension of the unchanged Source70 native core. Source only."""
import hashlib
import json
import re

SPEC_PIN = {'bytes': 5524, 'sha256': 'de0fca74fb2bd590b89f9fa8b67b1b06a2a842e65ec2fa130703bbb59a784b9b'}
DISPATCH = {'baseline': '7a50fc21cf8b380b25a79ffa12e784ce2d4e4ad1', 'contract': 'CURRENT-ITERATION.json', 'label': 'Alpha 0.6', 'schema': 'dlva-alpha06-source-dispatch/1'}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(body):
    return {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


def checked(payload, name, expected):
    raw = payload[name]
    need(pin(raw) == expected, 'Alpha06 input pin differs: ' + name)
    return raw


def review(metadata, manifest, payload, target_map):
    spec = json.loads(checked(payload, 'CURRENT-ITERATION.json', SPEC_PIN))
    need(metadata.get('alpha06_integration') == DISPATCH and metadata.get('iteration_label') == 'Alpha 0.6', 'Alpha06 dispatch differs')
    need(spec['schema'] == 'dlva-alpha06-source-integration/1' and spec['base_commit'] == DISPATCH['baseline'], 'Alpha06 source epoch differs')
    need(spec['iteration'] == 'Alpha 0.6' and spec['active_native_files'] == 414 and spec['provider_targets'] == 40, 'Alpha06 scope differs')
    need(metadata['native_qualified'] is False and spec['native_qualification'] == 'NOT_RUN_FOR_ALPHA06', 'Native acceptance broadened')
    base_ref = spec['base_native_reference']
    base = json.loads(checked(payload, base_ref['path'], base_ref['pin']))
    need(base['commit'] == DISPATCH['baseline'] and len(base['files']) == 412, 'Wrong Source70 native base')
    provider_ref = spec['base_provider_reference']
    original_routes = json.loads(checked(payload, provider_ref['path'], provider_ref['pin']))
    need(len(original_routes['targets']) == 38, 'Wrong Source70 provider scope')
    component_ref = spec['map_component']
    component = json.loads(checked(payload, component_ref['path'], component_ref['pin']))
    need(component['base_commit'] == DISPATCH['baseline'] and len(component['targets']) == 2, 'Wrong two-table component')
    atom = bytes.fromhex(component['append']['hex'])
    need(atom == '{Wasteland}Wasteland\n'.encode('utf-16-le') and pin(atom) == {'bytes': 42, 'sha256': '00229ce3144ff97cc14548185aaaf6d87ba528ec94e0987c8914583c4c61f9b0'}, 'Wrong append atom')
    wanted = dict(base['files'])
    new_routes = []
    for row in component['targets']:
        name = row['runtime_target']
        need(name in {'data/text/imperial_campaign_regions_and_settlement_names.txt', 'data/text/english/imperial_campaign_regions_and_settlement_names.txt'} and name not in wanted, 'Unexpected or duplicate localization target')
        body = checked(payload, name, row['after'])
        need(body.endswith(atom) and pin(body[:-len(atom)]) == row['before'], 'Exact map inverse differs')
        before = body[:-len(atom)]
        need(before.startswith(b'\xff\xfe'), 'Localization BOM differs')
        text = before[2:].decode('utf-16-le', errors='strict')
        need('\r' not in text and text.endswith('\n'), 'Localization LF grammar differs')
        need(re.findall(r'(?m)^\{wasteland\}([^\r\n]*)', text) == ['wasteland'] and not re.findall(r'(?m)^\{Wasteland\}', text), 'Localization key baseline differs')
        wanted[name] = row['after']
        physical = 'authoring/current-source36/' + name
        need(manifest['files'][name]['repository_path'] == physical, 'Mixed map source path')
        new_routes.append({'runtime_target_path': name, 'canonical_authoring_path': physical, 'operation': 'replace', 'before_minimum': row['before'], 'after': row['after']})
    need(metadata['active_authoring_data'] == wanted and metadata['counts']['authoring_data_files'] == 414, 'Source70 native preservation/extension differs')
    need(target_map['targets'] == original_routes['targets'] + new_routes, 'Provider routes reordered or changed outside two targets')
    map_ref = spec['runtime_target_map']
    checked(payload, map_ref['path'], map_ref['pin'])
    for lane, paths in spec['contributions'].items():
        for name, expected in paths.items():
            checked(payload, name, expected)
    template = json.loads(payload['reports/systems-alpha06-halfpoint-qa-20261116/EVIDENCE-TEMPLATE.json'])
    need(template['overall_status'] == 'NOT_RUN' and len(template['stages']) == 7 and all(s['outcome'] == 'NOT_RUN' for s in template['stages']), 'Unrun QA template promoted')
    need(template['candidate']['source_head'] is None and template['candidate']['engine']['file_pin']['sha256'] is None, 'Unrun candidate/engine filled')
    sound = json.loads(payload[spec['assets_disposition']])
    need(sound['runtime_patch_selected'] is False and sound['runtime_postimages'] is None, 'Unreviewed sound patch selected')
    need(spec['delivery'] == 'IN_PLACE_CHANGED_FILES_ONLY_NO_ADDITIONAL_LOCAL_CHECKOUT' and spec['next_cycle_open'] is False, 'Delivery/cadence differs')
    return {'status': 'ALPHA06_EXTENSION_SOURCE_VALID_ONLY', 'base': DISPATCH['baseline'], 'active_data_files': 414, 'provider_routes': 40,
            'native_table_changes': 2, 'appended_bytes': 84, 'source70_native_core_preserved': True,
            'runtime_readback': 'NOT_RUN', 'native_qualification': 'NOT_RUN', 'sound_patch_selected': False,
            'delivery': spec['delivery'], 'next_cycle_open': False}
