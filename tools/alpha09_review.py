"""Exact Alpha09 source review, preserving the Alpha06 native/provider epoch."""
import hashlib
import json

BASE = 'e96e82b0108e099df3657edbe6884262c062cf0a'
TREE = 'a49255f28b92663b9fbf606d27cf36aa2b9becbb'
DISPATCH = {'schema': 'dlva-source-review-iteration/3', 'label': 'Alpha 0.9',
            'base': BASE, 'base_tree': TREE, 'index': 'CURRENT-REVIEW-ITERATION.json',
            'source_only': True, 'selected_native_epoch': 'Alpha 0.6'}
NATIVE = '8e36d82b3a4da3d71e6ad51aafe259e51468e6246e4cae46eb71773b7af0ece5'
PROVIDER = {'bytes': 20526, 'sha256': '7e4933e052833719f7b592e96914d3ced32e4acdfdd3f553f4abc81932baacc7'}
SCOPES = {'Campaigns': 'validation/alpha09-novgorod-chronology-v1/',
          'Assets': 'validation/assets-audio-smoke-v1/',
          'Factions': 'validation/alpha09-mosul-succession-v1/',
          'Systems': 'validation/systems-alpha10-milestone-qa-v1/',
          'Map': 'reports/alpha09-port-warning-triage-v1/'}
COUNTS = {'Campaigns': 4, 'Assets': 1, 'Factions': 3, 'Systems': 3, 'Map': 2}
INTEGRATION = {'integration/alpha09-alpha10-candidate-v1/' + n for n in
               ('CONTRACT.json', 'OFFLINE-RECEIPT.json', 'PLAN.md', 'proof.py', 'test_proof.py')}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def review(metadata, payload):
    need(metadata.get('review_iteration') == DISPATCH, 'Wrong Alpha09 review dispatch')
    index = json.loads(payload['CURRENT-REVIEW-ITERATION.json'])
    need(index['schema'] == 'dlva-alpha09-combined-source-review/1' and
         index['iteration'] == 'Alpha 0.9' and
         (index['base_commit'], index['base_tree']) == (BASE, TREE), 'Wrong Alpha09 index context')
    need(index['source_only'] is True and index['selected_native_epoch'] == 'Alpha 0.6' and
         index['runtime_change_selected'] is False and index['publication_authorized'] is False and
         index['next_cycle_open'] is False and index['native_tests'] == 'NOT_RUN_FOR_ALPHA09' and
         index['outcome'] == 'ASSEMBLY_ROLLBACK_CONTRACT_AND_FIVE_HELD_RECEIPTS', 'Alpha09 authority broadened')
    need(index['native_milestones'] == ['launch', 'fresh_campaign', 'save', 'end_turn', 'reload_identified_save'] and
         index['additional_post_turn_save_is_user_requirement'] is False, 'Native milestone scope differs')
    native = hashlib.sha256(json.dumps(metadata['active_authoring_data'], sort_keys=True,
                                      separators=(',', ':')).encode()).hexdigest()
    need(index['native_binding'] == native == NATIVE and
         index['provider_map_pin'] == pin(payload['reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json']) == PROVIDER,
         'Alpha09 native/provider binding changed')
    need(set(index['lane_receipts']) == set(COUNTS), 'Alpha09 requires the five exact lane receipts')
    seen = set()
    for lane, entry in index['lane_receipts'].items():
        need(entry['path'] == 'reports/alpha09/receipts/' + lane.lower() + '-v1.json', 'Alpha09 receipt route differs')
        raw = payload[entry['path']]
        need(pin(raw) == entry['pin'], 'Alpha09 receipt pin differs')
        receipt = json.loads(raw)
        need(receipt['lane'] == lane and (receipt['base_commit'], receipt['base_tree']) == (BASE, TREE) and
             receipt['selected_outcome'] == 'HELD_REFERENCE_OR_INACTIVE_PREVIEW_ONLY' and
             receipt['runtime_change_selected'] is False and receipt['native_tests'] == 'NOT_RUN_BY_THIS_ITEM',
             'Alpha09 lane authority/context differs')
        need(len(receipt['files']) == COUNTS[lane] and
             all(n.startswith(SCOPES[lane]) for n in receipt['files']), 'Alpha09 lane scope differs')
        for name, expected in receipt['files'].items():
            need(name not in seen and pin(payload[name]) == expected, 'Alpha09 duplicate or changed contribution')
            seen.add(name)
    need(set(index['integration_files']) == INTEGRATION, 'Alpha09 Integration scope differs')
    for name, expected in index['integration_files'].items():
        need(pin(payload[name]) == expected, 'Alpha09 Integration contribution pin differs')
    return {'status': 'ALPHA09_SOURCE_REVIEW_ONLY_RUNTIME_HELD', 'lanes': 5,
            'lane_files': len(seen), 'native_changes': 0, 'publication_authorized': False}
