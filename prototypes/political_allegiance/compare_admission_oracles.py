"""Execute exactly13 authored admission cases with the existing subject projection."""
import copy
import hashlib
import json
from . import admission
from .compare_owner_oracles import IDENTITIES, INPUTS, pointer, seed_projection
from .model import decode_json

SELECTED = frozenset('sequence_gap boolean_deadline negative_turn wrong_campaign unknown_kind replay_after_seal same_id_changed_payload property_order_replay incomplete_seal_rejected new_late_action_rejected future_seal_horizon_rejected notice_unconfirmed deadline_not_future'.split())


def materialize(packet, case):
    seed = copy.deepcopy(packet['seeds'][case['seed']])
    for path, value in case['initial_patch'].items():
        parent, leaf = path.rsplit('/', 1)
        pointer(seed, parent)[leaf.replace('~1', '/').replace('~0', '~')] = copy.deepcopy(value)
    events = copy.deepcopy(case['events'])
    # These allowlisted fixtures have placeholders ONLY after one valid ISSUE.
    # Resolve at initial materialization, never against later/replayed state.
    frozen = {}
    for event in events:
        if event['payload'].get('watermark') == 'PREVIOUS_ACCEPTED_SEQ':
            if event['event_id'] not in frozen:
                first = events[0]
                assert event['seq'] == 2 and first['seq'] == 1 and first['kind'] == 'ISSUE_DEMAND'
                assert first['payload']['notice_evidence']['confirmed'] is True
                assert first['payload']['deadline_turn'] > first['turn']
                frozen[event['event_id']] = first['seq']
            event['payload']['watermark'] = frozen[event['event_id']]
    return seed, events


def projection(stream):
    domain = stream['domain'];core = domain['core']
    return {'demands': {key: {'status': row['findings'][domain['subjects'][key]]}
                        for key, row in core['demands'].items()},
            'demand_count': len(core['demands']), 'last_seq': stream['last_seq'],
            'sanction_count': len(core['sanctions'])}


def compare_case(packet, case):
    seed, events = materialize(packet, case)
    state = admission.new_stream(seed['campaign_id'], seed_projection(seed), seed['sealed_through_turn'])
    errors = [];rejections = [];exact_replays = 0
    original_polities = copy.deepcopy(state['domain']['core']['polities'])
    for event in events:
        before = admission.dumps(state)
        prior_id = event['event_id'] in state['event_digests']
        try:
            candidate = admission.transact(state, event)
        except admission.AdmissionError as error:
            assert admission.dumps(state) == before
            errors.append(error.code)
            rejections.append({'event_id': event['event_id'], 'error': error.code,
                               'domain_clock_sequence_seal_digests_unchanged': True})
        else:
            if prior_id:
                assert admission.dumps(candidate) == before
                exact_replays += 1
            state = admission.loads(admission.dumps(candidate), seed['campaign_id'])
    actual = {path: pointer(projection(state), path) for path in case['expected']['assertions']}
    assert actual == case['expected']['assertions'] and errors == case['expected']['error_codes'], (case['id'], actual, errors, case['expected'])
    core = state['domain']['core']
    assert core['native_adapter'] == 'blocked' and core['context']['foreign_war_policy'] is None
    assert core['polities'] == original_polities and not core['bans'] and not core['enforcements']
    return {'id': case['id'], 'status': 'PASS_ADMISSION_WITH_SUBJECT_FINDING_PROJECTION',
            'assertions': actual, 'actual_error_codes': errors, 'rejected_events': rejections,
            'exact_replays': exact_replays, 'accepted_sequence': state['last_seq'],
            'native_adapter_calls': 0, 'native_commands': 0}


def run():
    for name, (size, sha) in IDENTITIES.items():
        raw = (INPUTS/name).read_bytes()
        if len(raw) != size or hashlib.sha256(raw).hexdigest() != sha:
            raise ValueError('Authored input identity mismatch: '+name)
    # Authored negative fixtures and unresolved watermark placeholders are DATA;
    # semantic envelope validation occurs after per-case materialization.
    packet = decode_json((INPUTS/'FIXTURES.json').read_bytes())
    assert len(packet['cases']) == packet['declared_case_count'] == 67
    assert SELECTED <= {c['id'] for c in packet['cases']}
    results = []
    for case in packet['cases']:
        if case['id'] in SELECTED:
            results.append(compare_case(packet, case))
        else:
            results.append({'id': case['id'], 'status': 'NOT_IMPLEMENTED_IN_ADMISSION_BATCH',
                'reason': 'Outside explicit13case admission/replay batch; prior14projections remain separate.'})
    return {'status': 'PASS_BOUNDED_ADMISSION_BATCH','admission_cases_passed': 13,
            'outside_this_batch': 54, 'prior_projection_cases': 14,
            'distinct_cases_across_two_bounded_batches': 27,
            'full_owner_protocol_cases_claimed': 0, 'recovery_scenarios_executed': 0,
            'results': results, 'limits': ['Single bilateral domain envelope projected to its subject finding',
                'Only ISSUE/ACCEPT/SEAL domain transitions supported by this layer',
                'No escalation, recovery, general incarnation/terms transition or native persistence',
                'Envelope integer range2^53-1; existing core clock/epoch range2^31-1 remains narrower',
                'In-memory transactions/JSON serialization, not durable crash recovery or M2EX save/load']}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
