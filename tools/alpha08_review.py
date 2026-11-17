"""Explicit Alpha08 source-review successor; no runtime or publication authority."""
import hashlib
import json

BASE = '72db2b1d42fb2113d8364f89bd89389d7325e8aa'
TREE = '4a6d801637bd3961323cbef44b5e2d145d9fe51c'
DISPATCH = {'schema': 'dlva-source-review-iteration/2', 'label': 'Alpha 0.8',
            'base': BASE, 'base_tree': TREE, 'index': 'CURRENT-REVIEW-ITERATION.json',
            'source_only': True, 'selected_native_epoch': 'Alpha 0.6'}
NATIVE = '8e36d82b3a4da3d71e6ad51aafe259e51468e6246e4cae46eb71773b7af0ece5'
PROVIDER = {'bytes': 20526, 'sha256': '7e4933e052833719f7b592e96914d3ced32e4acdfdd3f553f4abc81932baacc7'}
SCOPES = {'Campaigns': 'validation/alpha08-jerusalem-prose-preview-v1/',
          'Assets': 'validation/assets-prebattle-provider-intake-v1/',
          'Factions': 'validation/alpha08-england-household-v1/',
          'Systems': 'preview/systems/fixed-quarter-calendar-v1/'}
MAP_PATHS = {'tests/test_preview_duplicate_port_receipt.py',
             'tools/preview_duplicate_port_receipt.py',
             'validation/alpha08-port-receipt-preview-v1/ROUTES.json',
             'validation/alpha08-port-receipt-preview-v1/SYNTHETIC-APPROVAL.json',
             'validation/alpha08-port-receipt-preview-v1/SYNTHETIC-RECEIPT.json'}
COUNTS = {'Campaigns': 3, 'Assets': 2, 'Factions': 4, 'Systems': 3, 'Map': 5}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def review(metadata, payload):
    need(metadata.get('review_iteration') == DISPATCH, 'Wrong Alpha08 review dispatch')
    index = json.loads(payload['CURRENT-REVIEW-ITERATION.json'])
    need(index['schema'] == 'dlva-alpha08-combined-source-review/1' and
         index['iteration'] == 'Alpha 0.8' and
         (index['base_commit'], index['base_tree']) == (BASE, TREE), 'Wrong Alpha08 index context')
    need(index['source_only'] is True and index['selected_native_epoch'] == 'Alpha 0.6' and
         index['runtime_change_selected'] is False and index['publication_authorized'] is False and
         index['next_cycle_open'] is False and index['native_tests'] == 'NOT_RUN_FOR_ALPHA08' and
         index['outcome'] == 'RECEIVING_HANDOFF_AND_FIVE_INACTIVE_PREVIEWS', 'Alpha08 authority broadened')
    native = hashlib.sha256(json.dumps(metadata['active_authoring_data'], sort_keys=True,
                                      separators=(',', ':')).encode()).hexdigest()
    need(index['native_binding'] == native == NATIVE and
         index['provider_map_pin'] == pin(payload['reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json']) == PROVIDER,
         'Alpha08 native/provider binding changed')
    need(set(index['lane_receipts']) == set(COUNTS), 'Alpha08 requires the five exact lane receipts')
    seen = set()
    for lane, entry in index['lane_receipts'].items():
        need(entry['path'] == 'reports/alpha08/receipts/' + lane.lower() + '-v1.json', 'Alpha08 receipt route differs')
        raw = payload[entry['path']]
        need(pin(raw) == entry['pin'], 'Alpha08 receipt pin differs')
        receipt = json.loads(raw)
        need(receipt['lane'] == lane and (receipt['base_commit'], receipt['base_tree']) == (BASE, TREE) and
             receipt['selected_outcome'] == 'INACTIVE_OFFLINE_PREVIEW_HOLDS_RETAINED' and
             receipt['runtime_change_selected'] is False and receipt['native_tests'] == 'NOT_RUN_BY_THIS_ITEM',
             'Alpha08 lane authority/context differs')
        files = receipt['files']
        need(len(files) == COUNTS[lane], 'Alpha08 lane file count differs')
        if lane == 'Map':
            need(set(files) == MAP_PATHS, 'Alpha08 Map paths differ')
        else:
            need(all(name.startswith(SCOPES[lane]) for name in files), 'Alpha08 lane namespace differs')
        for name, expected in files.items():
            need(name not in seen and pin(payload[name]) == expected, 'Alpha08 duplicate or changed contribution')
            seen.add(name)
    integration = index['integration_files']
    need(set(integration) == {'integration/alpha08-receiving-handoff-v1/' + name for name in
                            ('handoff_v1.py', 'test_handoff_v1.py', 'RUNBOOK.md', 'PROVENANCE.json', 'ISOLATION-PROBE.json')},
         'Alpha08 Integration scope differs')
    for name, expected in integration.items():
        need(pin(payload[name]) == expected, 'Alpha08 Integration contribution pin differs')
    return {'status': 'ALPHA08_INACTIVE_SOURCE_REVIEW_ONLY', 'lanes': 5,
            'lane_files': len(seen), 'native_changes': 0, 'publication_authorized': False}
