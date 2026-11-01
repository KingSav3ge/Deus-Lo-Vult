"""Authored protocol cases plus independent transaction/replay adversarial probes."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from prototypes.political_allegiance import admission as a
from prototypes.political_allegiance import compare_admission_oracles as cases
from prototypes.political_allegiance.compare_owner_oracles import INPUTS, seed_projection


class Admission(unittest.TestCase):
    def setUp(self):
        self.packet = json.loads((INPUTS/'FIXTURES.json').read_bytes())
        self.base_case = next(c for c in self.packet['cases'] if c['id'] == 'accept_not_peace')
        self.seed, self.events = cases.materialize(self.packet, self.base_case)
        self.state = a.new_stream(self.seed['campaign_id'], seed_projection(self.seed), 9)
        self.issue = copy.deepcopy(self.events[0])

    def reject(self, state, event, code):
        before = a.dumps(state)
        with self.assertRaises(a.AdmissionError) as caught:
            a.transact(state, event)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(a.dumps(state), before)
        return caught.exception

    def issued(self):
        return a.transact(self.state, self.issue)

    def seal_event(self, state, turn=12, **payload):
        return {'event_id': 'seal_'+str(state['last_seq']+1), 'campaign_id': state['campaign_id'],
            'seq': state['last_seq']+1, 'turn': turn, 'kind': 'SEAL_TURN',
            'payload': {'through_turn': turn, 'completeness_confirmed': True,
                        'watermark': state['last_seq'], **payload}}

    def test_all13_actual_owner_cases_and_exact_error_codes_pass(self):
        report = cases.run()
        self.assertEqual(report['admission_cases_passed'], 13)
        self.assertEqual(report['outside_this_batch'], 54)
        self.assertEqual(report['full_owner_protocol_cases_claimed'], 0)
        self.assertEqual(report['recovery_scenarios_executed'], 0)
        self.assertEqual(len(report['results']), 67)
        self.assertEqual(sum(x['status'] == 'PASS_ADMISSION_WITH_SUBJECT_FINDING_PROJECTION'
                             for x in report['results']), 13)

    def test_accepted_event_is_one_cloned_clock_domain_ledger_transaction(self):
        before = a.dumps(self.state)
        result = self.issued()
        self.assertEqual(a.dumps(self.state), before)
        self.assertEqual(result['last_seq'], 1)
        self.assertEqual(result['current_turn'], result['domain']['core']['turn'])
        self.assertEqual(len(result['event_digests']), 1)
        self.assertGreater(len(result['domain']['core']['processed_events']), 1)
        self.assertEqual(result['domain']['subjects']['d1'], 'f_a')
        self.assertEqual(result['domain']['core']['native_adapter'], 'blocked')
        self.assertIsNone(result['domain']['core']['context']['foreign_war_policy'])

    def test_gap_stale_and_exact_replay_are_distinct(self):
        self.reject(self.state, dict(self.issue, seq=2), 'sequence_gap')
        state = self.issued()
        self.reject(state, dict(self.issue, event_id='fresh_stale'), 'stale_sequence')
        self.assertEqual(a.dumps(a.transact(state, self.issue)), a.dumps(state))

    def test_rejected_wrong_campaign_does_not_reserve_id_or_sequence(self):
        self.reject(self.state, dict(self.issue, campaign_id='other'), 'campaign_mismatch')
        result = a.transact(self.state, self.issue)
        self.assertEqual(result['last_seq'], 1)
        self.assertIn(self.issue['event_id'], result['event_digests'])

    def test_unknown_kind_can_retry_corrected_with_same_unconsumed_id(self):
        self.reject(self.state, dict(self.issue, kind='INVENTED_ENGINE_HOOK'), 'unknown_event')
        self.assertEqual(a.transact(self.state, self.issue)['last_seq'], 1)

    def test_future_notice_rejection_rolls_back_core_clock_and_both_ledgers(self):
        event = copy.deepcopy(self.issue)
        event['turn'] = 11
        event['payload']['notice_evidence']['confirmed'] = False
        self.reject(self.state, event, 'notice_unconfirmed')
        self.assertEqual(self.state['current_turn'], 10)
        self.assertEqual(self.state['domain']['core']['turn'], 10)
        event['payload']['notice_evidence']['confirmed'] = True
        self.assertEqual(a.transact(self.state, event)['current_turn'], 11)

    def test_nonfuture_deadline_after_staged_clock_rolls_back_everything(self):
        event = copy.deepcopy(self.issue);event['turn'] = 11;event['payload']['deadline_turn'] = 11
        self.reject(self.state, event, 'deadline_not_future')
        self.assertEqual(self.state['last_seq'], 0)
        self.assertFalse(self.state['event_digests'])

    def test_callback_failure_after_provisional_mutation_discards_clone(self):
        before = a.dumps(self.state)
        def failure(domain, event, digest):
            domain['core']['turn'] = 20
            domain['subjects']['invented'] = 'f_a'
            raise RuntimeError('Injected offline callback failure')
        with patch.object(a, '_transition', failure):
            with self.assertRaisesRegex(RuntimeError, 'Injected'):
                a.transact(self.state, self.issue)
        self.assertEqual(a.dumps(self.state), before)
        self.assertEqual(self.issued()['last_seq'], 1)

    def test_invalid_callback_domain_cannot_publish_a_digest(self):
        before = a.dumps(self.state)
        def invalid(domain, event, digest):
            domain['core']['native_adapter'] = 'enabled'
            return domain
        with patch.object(a, '_transition', invalid):
            with self.assertRaises(ValueError):
                a.transact(self.state, self.issue)
        self.assertEqual(a.dumps(self.state), before)

    def test_full_envelope_digest_covers_unused_terms_and_incarnation_fields(self):
        state = self.issued()
        for field in ('terms_version', 'subject_actor_incarnation', 'target_membership_epoch'):
            event = copy.deepcopy(self.issue);event['payload'][field] += 1
            self.reject(state, event, 'event_id_payload_conflict')

    def test_accepted_id_conflict_precedes_new_campaign_sequence_and_turn_guards(self):
        state = self.issued()
        for update in [{'campaign_id': 'other'}, {'seq': 77}, {'turn': 9}]:
            self.reject(state, dict(self.issue, **update), 'event_id_payload_conflict')

    def test_strict_numeric_representation_precedes_replay_digest(self):
        event = copy.deepcopy(self.issue);event['payload']['deadline_turn'] = True
        self.reject(self.issued(), event, 'invalid_integer')

    def test_property_order_and_equivalent_JSON_escapes_replay_identically(self):
        state = self.issued()
        raw = json.dumps(self.issue).replace('fixture-campaign', '\\u0066ixture-campaign')
        event = a.parse_json(raw)
        event = dict(reversed(list(event.items())))
        event['payload'] = dict(reversed(list(event['payload'].items())))
        self.assertEqual(a.dumps(a.transact(state, event)), a.dumps(state))

    def test_array_order_and_Unicode_code_points_are_not_normalized(self):
        self.assertNotEqual(a.canonical({'v': [1, 2]}), a.canonical({'v': [2, 1]}))
        self.assertNotEqual(a.canonical({'v': '\u00e9'}), a.canonical({'v': 'e\u0301'}))
        self.assertEqual(a.canonical({'\U0001f600': 1, '\uffff': 2}), '{"\uffff":2,"\U0001f600":1}')

    def test_transport_outside_authored_envelope_has_no_digest_effect(self):
        state = a.transact(self.state, self.issue, transport={'request': 'one'})
        replay = a.transact(state, self.issue, transport={'request': 'two'})
        self.assertEqual(a.dumps(state), a.dumps(replay))
        self.reject(self.state, dict(self.issue, transport={}), 'unsupported_schema')

    def test_exact_replays_after_seal_clock_advance_and_restore_are_whole_snapshot_noops(self):
        state = self.issued();first_seal = self.seal_event(state)
        state = a.transact(state, first_seal)
        state = a.transact(state, self.seal_event(state, turn=13))
        state = a.loads(a.dumps(state), self.seed['campaign_id'])
        before = a.dumps(state)
        for event in (self.issue, first_seal):
            self.assertEqual(a.dumps(a.transact(state, event)), before)
        self.assertEqual(state['domain']['core']['demands']['d1']['status'], 'expired')

    def test_new_action_at_sealed_turn_rejects_without_domain_attempt(self):
        state = self.issued();state = a.transact(state, self.seal_event(state))
        event = copy.deepcopy(self.events[1]);event.update(seq=3, turn=12)
        self.reject(state, event, 'late_event_for_sealed_turn')

    def test_same_turn_fresh_events_allowed_before_seal_acceptance_is_only_promise(self):
        state = a.transact(self.issued(), self.events[1])
        self.assertEqual(state['last_seq'], 2)
        core = state['domain']['core'];self.assertEqual(core['wars']['c1']['status'], 'active')
        self.assertEqual(core['demands']['d1']['status'], 'pending')
        self.assertEqual(core['demands']['d1']['findings']['f_a'], 'accepted')

    def test_seal_confirmation_horizon_and_pre_event_watermark_are_independent(self):
        state = self.issued()
        self.reject(state, self.seal_event(state, completeness_confirmed=False), 'unconfirmed_completeness')
        self.reject(state, self.seal_event(state, through_turn=13), 'invalid_seal_horizon')
        self.reject(state, self.seal_event(state, watermark=0), 'unconfirmed_completeness')
        self.reject(state, self.seal_event(state, watermark='PREVIOUS_ACCEPTED_SEQ'), 'invalid_integer')
        self.reject(state, self.seal_event(state, through_turn=True), 'invalid_integer')

    def test_sealed_history_replay_uses_initially_frozen_watermark(self):
        case = copy.deepcopy(next(c for c in self.packet['cases'] if c['id'] == 'replay_after_seal'))
        case['events'].append(copy.deepcopy(case['events'][1]))
        before = copy.deepcopy(self.packet)
        seed, events = cases.materialize(self.packet, case)
        self.assertEqual(events[1]['payload']['watermark'], 1)
        self.assertEqual(events[-1]['payload']['watermark'], 1)
        state = a.new_stream(seed['campaign_id'], seed_projection(seed), 9)
        for event in events:
            state = a.transact(state, event)
        self.assertEqual(state['last_seq'], 2)
        self.assertEqual(self.packet, before)

    def test_watermark_cache_does_not_hide_other_changed_replay_fields(self):
        case = copy.deepcopy(next(c for c in self.packet['cases'] if c['id'] == 'replay_after_seal'))
        changed = copy.deepcopy(case['events'][1]);changed['payload']['through_turn'] = 13
        case['events'].append(changed)
        seed, events = cases.materialize(self.packet, case)
        state = a.new_stream(seed['campaign_id'], seed_projection(seed), 9)
        for event in events[:-1]:state = a.transact(state, event)
        self.assertEqual(events[-1]['payload']['watermark'], 1)
        self.assertEqual(events[-1]['payload']['through_turn'], 13)
        self.reject(state, events[-1], 'event_id_payload_conflict')

    def test_strict_JSON_rejects_duplicate_keys_invalid_UTF8_surrogates_and_floats(self):
        for raw, code in [(b'\xff', 'unsupported_schema'), ('{"x":1,"x":1}', 'unsupported_schema'),
                          ('{"x":"\\ud800"}', 'unsupported_schema'), ('{"x":1.0}', 'invalid_integer'),
                          ('{"x":NaN}', 'invalid_integer'), ('{"x":Infinity}', 'invalid_integer')]:
            with self.subTest(raw=raw):
                with self.assertRaises(a.AdmissionError) as error:a.parse_json(raw)
                self.assertEqual(error.exception.code, code)

    def test_safe_integer_bounds_and_boolean_numeric_fields(self):
        self.assertEqual(a.parse_json('{"n":9007199254740991}')['n'], a.MAX_INTEGER)
        with self.assertRaises(a.AdmissionError):a.parse_json('{"n":9007199254740992}')
        for key in ('seq', 'turn'):
            self.reject(self.state, dict(self.issue, **{key: True}), 'invalid_integer')
        for key in ('deadline_turn', 'subject_membership_epoch', 'terms_version'):
            event = copy.deepcopy(self.issue);event['payload'][key] = True
            self.reject(self.state, event, 'invalid_integer')
        self.assertEqual(self.issued()['last_seq'], 1)  # Notice confirmed=true remains a boolean.

    def test_valid_envelope_large_domain_clock_remains_an_explicit_unsupported_range(self):
        event = copy.deepcopy(self.issue);event['turn'] = 2**31;event['payload']['deadline_turn'] = 2**31+1
        self.reject(self.state, event, 'invalid_transition')

    def test_unknown_snapshot_schema_campaign_and_impossible_seals_reject(self):
        state = copy.deepcopy(self.state);state['schema'] = 'unknown'
        with self.assertRaises(a.AdmissionError) as error:a.loads(json.dumps(state), self.seed['campaign_id'])
        self.assertEqual(error.exception.code, 'unsupported_schema')
        with self.assertRaises(a.AdmissionError) as error:a.loads(a.dumps(self.state), 'another-campaign')
        self.assertEqual(error.exception.code, 'campaign_mismatch')
        state = copy.deepcopy(self.state);state['sealed_through_turn'] = 11
        with self.assertRaises(a.AdmissionError):a.loads(json.dumps(state), self.seed['campaign_id'])

    def test_persisted_admission_ledger_is_not_the_core_clock_ledger(self):
        state = self.issued()
        state['last_seq'] = len(state['domain']['core']['processed_events'])
        with self.assertRaises(a.AdmissionError):a.loads(json.dumps(state), self.seed['campaign_id'])
        state = self.issued();state['event_digests'][self.issue['event_id']]['seq'] = 2
        with self.assertRaises(a.AdmissionError):a.loads(json.dumps(state), self.seed['campaign_id'])

    def test_unknown_profile_and_unsupported_known_transition_reject_atomically(self):
        event = copy.deepcopy(self.issue);event['payload']['profile_id'] = 'invented'
        self.reject(self.state, event, 'unknown_profile')
        self.reject(self.state, dict(self.issue, kind='AUTHORIZE_ESCALATION'), 'invalid_transition')

    def test_recognized_kind_inventory_matches_exact_authored_contract(self):
        contract = json.loads((INPUTS/'CONTRACT.json').read_bytes())
        self.assertEqual(set(contract['events']), a.KINDS)

    def test_malformed_payload_identifiers_reject_controlled_before_hashing(self):
        for field in ('demand_id', 'subject_relation_id', 'target_relation_id', 'conflict_id', 'office_id', 'profile_id'):
            for value in ([], {}, None, ''):
                with self.subTest(field=field, value=value):
                    event = copy.deepcopy(self.issue);event['payload'][field] = value
                    self.reject(self.state, event, 'unsupported_schema')
                    self.reject(self.issued(), event, 'unsupported_schema')
        event = copy.deepcopy(self.issue);event['payload']['profile_id'] = 'unknown_but_valid'
        self.reject(self.state, event, 'unknown_profile')

    def test_malformed_persisted_subject_identifier_rejects_controlled(self):
        state = self.issued();state['domain']['subjects']['d1'] = []
        with self.assertRaises(a.AdmissionError) as error:
            a.loads(json.dumps(state), self.seed['campaign_id'])
        self.assertEqual(error.exception.code, 'unsupported_schema')

    def test_explicit_persisted_shape_covers_every_wrapper_field(self):
        schema = json.loads((ROOT/'prototypes/political_allegiance/ADMISSION-STATE-SCHEMA.json').read_bytes())
        self.assertEqual(set(schema['required']), set(self.state))
        self.assertFalse(schema['additionalProperties'])
        self.assertEqual(schema['properties']['schema']['const'], a.SCHEMA)
        self.assertEqual(schema['properties']['last_seq']['maximum'], a.MAX_INTEGER)
