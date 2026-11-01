"""Offline, synthetic acceptance/adversarial fixtures; no native execution."""
import copy
import csv
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from prototypes.political_allegiance import apply_event, assess_war, dumps, loads, validate_state
from prototypes.political_allegiance.native_adapter import NativeAdapterBlocked, apply_native_effects

FIXTURES = ROOT / 'prototypes/political_allegiance/fixtures'


class PoliticalAllegiance(unittest.TestCase):
    def setUp(self):
        self.state = loads((FIXTURES / 'state.json').read_bytes())
        self.sequence = 0

    def event(self, kind, **fields):
        self.sequence += 1
        if kind == 'peace_demand':
            fields.setdefault('notice_confirmed', True)
        if kind in {'peace_observed', 'conduct_observed'}:
            fields.setdefault('observation_id', 'OBS_' + str(self.sequence))
        return {'id': 'test_' + str(self.sequence), 'type': kind, **fields}

    def authority(self, state, office='imperial_office'):
        current = state['offices'][office]
        return dict(office=office, issuer=current['holder'], reign=current['reign'], epoch=current['epoch'])

    def war(self, state=None, attacker='bohemia', defender='florence', war_id='W1'):
        return apply_event(state or self.state, self.event('war_declared', war_id=war_id,
                                                         attacker=attacker, defender=defender))

    def demanded(self, deadline=3):
        state = self.war()
        return apply_event(state, self.event('peace_demand', demand_id='D1', war_id='W1',
            deadline=deadline, **self.authority(state)))

    def response(self, state, actor, response):
        return apply_event(state, self.event('demand_response', demand_id='D1', actor=actor, response=response))

    def refused(self):
        return self.response(self.demanded(), 'florence', 'refuse')

    def replace(self, state, holder='hre', reign='fixture_hre_reign_2', reason='succession'):
        return apply_event(state, self.event('replace_sovereign', **self.authority(state),
            new_holder=holder, new_reign=reign, new_authority=60, reason=reason))

    def assert_atomic_rejection(self, state, event, message):
        before = dumps(state)
        with self.assertRaisesRegex(ValueError, message):
            apply_event(state, event)
        self.assertEqual(dumps(state), before)

    def test_internal_member_wars_are_allowed_without_automatic_alliance(self):
        advice = assess_war(self.state, 'bohemia', 'florence')
        self.assertTrue(advice['declaration_permitted'])
        self.assertEqual(advice['political_deterrence_score'], 0)
        state = self.war()
        self.assertEqual(state['wars']['W1']['status'], 'active')
        self.assertNotIn('alliances', state)
        self.assertEqual(state['bonds'], self.state['bonds'])

    def test_strong_AI_reluctance_does_not_veto_explicit_war(self):
        advice = assess_war(self.state, 'bohemia', 'hre')
        self.assertEqual(advice['AI_advice'], 'strong_reluctance')
        self.assertTrue(advice['declaration_permitted'])
        state = self.war(attacker='bohemia', defender='hre')
        self.assertEqual(state['wars']['W1']['attacker'], 'bohemia')
        self.assertEqual(state['wars']['W1']['status'], 'active')

    def test_human_choice_is_not_blocked_by_deterrence(self):
        advice = assess_war(self.state, 'florence', 'hre')
        self.assertEqual(advice['AI_advice'], 'human_choice_unrestricted')
        self.assertEqual(self.war(attacker='florence', defender='hre')['wars']['W1']['status'], 'active')

    def test_deterrence_is_directional_and_target_specific(self):
        self.assertGreater(assess_war(self.state, 'bohemia', 'hre')['political_deterrence_score'], 0)
        for a, b in [('hre', 'bohemia'), ('bohemia', 'france'), ('france', 'hre')]:
            with self.subTest(actor=a, target=b):
                self.assertEqual(assess_war(self.state, a, b)['political_deterrence_score'], 0)

    def test_defense_against_sovereign_is_not_suppressed(self):
        state = self.war(attacker='hre', defender='bohemia')
        self.assertEqual(assess_war(state, 'bohemia', 'hre')['political_deterrence_score'], 0)

    def test_high_authority_does_not_automatically_create_rebellion(self):
        self.assert_atomic_rejection(self.state, self.event('declare_rebellion',
            bond='bohemia_imperial', actor='bohemia'), 'eligibility')

    def test_low_authority_permits_explicit_rebellion_without_automatic_war(self):
        state = copy.deepcopy(self.state)
        state['offices']['imperial_office']['authority'] = 20
        self.assertEqual(assess_war(state, 'bohemia', 'hre')['AI_advice'], 'reluctance')
        state = apply_event(state, self.event('declare_rebellion', bond='bohemia_imperial', actor='bohemia'))
        self.assertEqual(state['bonds']['bohemia_imperial']['status'], 'rebelling')
        self.assertFalse(state['wars'])
        self.assertEqual(assess_war(state, 'bohemia', 'hre')['political_deterrence_score'], 0)

    def test_human_refusal_is_possible_and_war_continues(self):
        state = self.refused()
        self.assertEqual(state['demands']['D1']['status'], 'refused')
        self.assertEqual(state['wars']['W1']['status'], 'active')
        self.assertEqual(state['bonds']['florence_imperial']['standing'], 0)
        self.assertEqual(state['bonds']['bohemia_imperial']['standing'], 0)
        self.assertEqual(state['offices']['imperial_office']['authority'], 80)
        self.assertEqual(state['polities'], self.state['polities'])

    def test_one_acceptance_does_not_end_bilateral_war(self):
        state = self.response(self.demanded(), 'bohemia', 'accept')
        self.assertEqual(state['wars']['W1']['status'], 'active')
        self.assertEqual(state['demands']['D1']['status'], 'pending')

    def test_both_promises_need_observed_peace_and_exact_deadline_seal(self):
        state = self.response(self.demanded(), 'bohemia', 'accept')
        state = self.war(state, 'brittany', 'toulouse', 'W2')
        event = self.event('demand_response', demand_id='D1', actor='florence', response='accept')
        result = apply_event(state, event)
        self.assertEqual(result['wars']['W1']['status'], 'active')
        self.assertEqual(result['demands']['D1']['status'], 'accepted')
        self.assertEqual(result['bonds']['bohemia_imperial']['standing'], 0)
        result = apply_event(result, self.event('advance_turn', turn=3))
        result = apply_event(result, self.event('peace_observed', war_id='W1', observed_turn=2))
        self.assertEqual(result['demands']['D1']['status'], 'observing')
        result = apply_event(result, self.event('seal_demand', demand_id='D1', deadline=3, complete_through_turn=3))
        self.assertEqual(result['wars']['W1']['status'], 'ended')
        self.assertEqual(result['wars']['W2']['status'], 'active')
        self.assertEqual(result['bonds']['bohemia_imperial']['standing'], 5)
        self.assertEqual(dumps(apply_event(result, event)), dumps(result))

    def test_crown_allegiance_keeps_duchy_and_county_obligations_distinct(self):
        duchy = self.state['bonds']['brittany_french']
        county = self.state['bonds']['toulouse_french']
        self.assertEqual(duchy['kind'], county['kind'])
        self.assertEqual(duchy['kind'], 'crown_allegiance')
        self.assertNotEqual(duchy['constituent_rank'], county['constituent_rank'])
        self.assertNotEqual(duchy['obligations'], county['obligations'])
        state = self.war(attacker='brittany', defender='toulouse')
        state = apply_event(state, self.event('peace_demand', demand_id='D2', war_id='W1',
            deadline=2, **self.authority(state, 'french_office')))
        self.assertEqual(state['demands']['D2']['office'], 'french_office')
        self.assertEqual(state['offices']['imperial_office'], self.state['offices']['imperial_office'])

    def test_undeclared_peace_obligation_is_not_inferred_from_relationship_kind(self):
        state = copy.deepcopy(self.state)
        state['bonds']['toulouse_french']['obligations']['peace_demands'] = False
        state = self.war(state, 'brittany', 'toulouse')
        self.assert_atomic_rejection(state, self.event('peace_demand', demand_id='D2', war_id='W1',
            deadline=2, **self.authority(state, 'french_office')), 'obligation not established')

    def test_Catholic_nonmember_is_not_automatically_an_imperial_member(self):
        state = self.war(attacker='bohemia', defender='france')
        self.assertEqual(state['polities']['france']['religion'], 'catholic')
        self.assert_atomic_rejection(state, self.event('peace_demand', demand_id='D2', war_id='W1',
            deadline=2, **self.authority(state)), 'Missing or ambiguous')

    def test_religion_change_preserves_secular_membership(self):
        before = copy.deepcopy(self.state['bonds'])
        state = apply_event(self.state, self.event('religion_changed', actor='bohemia', religion='protestant'))
        self.assertEqual(state['bonds'], before)
        self.assertEqual(assess_war(state, 'bohemia', 'hre')['AI_advice'], 'strong_reluctance')
        self.assertNotIn('excommunication', dumps(state))

    def test_deadline_is_inclusive(self):
        state = self.demanded(deadline=2)
        state = apply_event(state, self.event('advance_turn', turn=2))
        state = self.response(state, 'bohemia', 'accept')
        state = self.response(state, 'florence', 'accept')
        state = apply_event(state, self.event('peace_observed', war_id='W1', observed_turn=2))
        state = apply_event(state, self.event('seal_demand', demand_id='D1', deadline=2, complete_through_turn=2))
        self.assertEqual(state['demands']['D1']['status'], 'complied')

    def test_turn_jump_does_not_seal_or_penalize_without_explicit_deadline_evidence(self):
        state = self.response(self.demanded(deadline=2), 'bohemia', 'accept')
        state = apply_event(state, self.event('advance_turn', turn=20))
        self.assertEqual(state['demands']['D1']['status'], 'pending')
        state = apply_event(state, self.event('seal_demand', demand_id='D1', deadline=2, complete_through_turn=2))
        self.assertEqual(state['demands']['D1']['status'], 'expired')
        self.assertEqual(state['demands']['D1']['responses']['florence'], 'missed')
        self.assertEqual(state['bonds']['bohemia_imperial']['standing'], 0)
        self.assertEqual(state['bonds']['florence_imperial']['standing'], 0)
        after = apply_event(state, self.event('advance_turn', turn=30))
        self.assertEqual(after['bonds'], state['bonds'])
        self.assertEqual(after['offices'], state['offices'])

    def test_overdue_or_closed_response_is_rejected_atomically(self):
        state = apply_event(self.demanded(deadline=2), self.event('advance_turn', turn=3))
        self.assert_atomic_rejection(state, self.event('demand_response', demand_id='D1',
            actor='florence', response='accept'), 'closed or overdue')

    def test_backward_turn_and_nonfuture_demand_deadline_reject(self):
        state = apply_event(self.war(), self.event('advance_turn', turn=2))
        self.assert_atomic_rejection(state, self.event('advance_turn', turn=1), 'nondecreasing')
        self.assert_atomic_rejection(state, self.event('peace_demand', demand_id='D1', war_id='W1',
            deadline=2, **self.authority(state)), 'future deadline')

    def test_identical_event_replay_is_noop_after_persisted_roundtrip(self):
        state = self.demanded()
        event = self.event('demand_response', demand_id='D1', actor='florence', response='refuse')
        state = apply_event(state, event)
        self.assertEqual(dumps(apply_event(loads(dumps(state)), event)), dumps(state))

    def test_conflicting_event_id_rejects_after_reload(self):
        event = self.event('war_declared', war_id='W1', attacker='bohemia', defender='florence')
        state = loads(dumps(apply_event(self.state, event)))
        changed = dict(event, defender='hre')
        self.assert_atomic_rejection(state, changed, 'Conflicting replay')

    def test_same_faction_succession_invalidates_predecessor_demands_without_penalty(self):
        state = self.demanded()
        before = copy.deepcopy(state['bonds'])
        state = self.replace(state)
        self.assertEqual(state['offices']['imperial_office']['epoch'], 2)
        self.assertEqual(state['demands']['D1']['status'], 'invalidated')
        self.assertEqual(state['bonds'], before)
        state = apply_event(state, self.event('advance_turn', turn=20))
        self.assertEqual(state['bonds'], before)

    def test_deposed_holder_cannot_issue_demand_ban_or_enforcement(self):
        state = self.replace(self.war(), holder='bohemia', reason='deposition')
        old = dict(office='imperial_office', issuer='hre', reign='fixture_hre_reign_1', epoch=1)
        events = [('peace_demand', dict(demand_id='D2', war_id='W1', deadline=3)),
                  ('ban', dict(bond='florence_imperial')),
                  ('authorize_enforcement', dict(bond='florence_imperial'))]
        for kind, extra in events:
            self.assert_atomic_rejection(state, self.event(kind, **old, **extra), 'Stale/deposed')

    def test_restored_old_holder_name_does_not_restore_old_epoch_authority(self):
        state = self.replace(self.war())
        state = self.replace(state, reign='fixture_hre_reign_1', reason='deposition')
        self.assertEqual(state['offices']['imperial_office']['epoch'], 3)
        old = dict(office='imperial_office', issuer='hre', reign='fixture_hre_reign_1', epoch=1)
        self.assert_atomic_rejection(state, self.event('peace_demand', demand_id='D2',
            war_id='W1', deadline=3, **old), 'Stale/deposed')
        state = apply_event(state, self.event('peace_demand', demand_id='D3', war_id='W1',
            deadline=3, **self.authority(state)))
        self.assertEqual(state['demands']['D3']['epoch'], 3)

    def test_ban_is_secular_and_requires_a_refusal_or_rebellion(self):
        self.assert_atomic_rejection(self.state, self.event('ban', bond='florence_imperial',
            **self.authority(self.state)), 'ban eligibility')
        state = self.refused()
        before_religions = copy.deepcopy(state['polities'])
        before_wars = copy.deepcopy(state['wars'])
        state = apply_event(state, self.event('ban', bond='florence_imperial', **self.authority(state)))
        self.assertEqual(state['bans']['florence_imperial']['status'], 'active')
        self.assertEqual(state['polities'], before_religions)
        self.assertEqual(state['wars'], before_wars)

    def test_refusal_can_enable_explicit_rebellion(self):
        state = apply_event(self.refused(), self.event('declare_rebellion', bond='florence_imperial', actor='florence'))
        self.assertEqual(state['bonds']['florence_imperial']['status'], 'rebelling')

    def test_enforcement_is_only_offline_permission_without_automatic_war(self):
        state = self.refused()
        self.assert_atomic_rejection(state, self.event('authorize_enforcement', bond='florence_imperial',
            **self.authority(state)), 'secular ban required')
        state = apply_event(state, self.event('ban', bond='florence_imperial', **self.authority(state)))
        event = self.event('authorize_enforcement', bond='florence_imperial', **self.authority(state))
        before_wars = copy.deepcopy(state['wars'])
        state = apply_event(state, event)
        self.assertEqual(state['wars'], before_wars)
        self.assertEqual(state['enforcements'][event['id']]['status'], 'authorized')
        self.assertEqual(dumps(apply_event(state, event)), dumps(state))
        self.assert_atomic_rejection(state, self.event('authorize_enforcement', bond='florence_imperial',
            **self.authority(state)), 'already authorized')

    def test_successor_marks_old_bans_for_review_and_old_enforcement_superseded(self):
        state = self.refused()
        state = apply_event(state, self.event('ban', bond='florence_imperial', **self.authority(state)))
        authorization = self.event('authorize_enforcement', bond='florence_imperial', **self.authority(state))
        state = apply_event(state, authorization)
        state = self.replace(state)
        self.assertEqual(state['bans']['florence_imperial']['status'], 'needs_review')
        self.assertEqual(state['enforcements'][authorization['id']]['status'], 'superseded')
        self.assert_atomic_rejection(state, self.event('authorize_enforcement', bond='florence_imperial',
            **self.authority(state)), 'secular ban required')

    def test_foreign_wars_do_not_resolve_null_policy_or_force_alliances(self):
        state = self.war(attacker='bohemia', defender='france')
        self.assertIsNone(state['context']['foreign_war_policy'])
        self.assertEqual(state['bonds'], self.state['bonds'])
        self.assertEqual(state['offices'], self.state['offices'])
        self.assertNotIn('alliances', state)
        self.assertIsNone(loads(dumps(state))['context']['foreign_war_policy'])

    def test_every_demo_transition_keeps_foreign_policy_null_and_adapter_blocked(self):
        state = self.state
        for event in json.loads((FIXTURES / 'events.json').read_bytes()):
            state = loads(dumps(apply_event(state, event)))
            self.assertIsNone(state['context']['foreign_war_policy'])
            self.assertEqual(state['native_adapter'], 'blocked')

    def test_foreign_policy_false_or_blocking_policy_is_not_null(self):
        for value in [False, True, 'forbidden', 'automatic_alliance', {}]:
            with self.subTest(value=value):
                state = copy.deepcopy(self.state)
                state['context']['foreign_war_policy'] = value
                with self.assertRaisesRegex(ValueError, 'explicit null'):
                    loads(json.dumps(state))

    def test_context_accepts1428_or_unknown_and_rejects_stale1415_or_exact_starts(self):
        state = copy.deepcopy(self.state)
        state['context']['campaign_year'] = 1428
        self.assertEqual(loads(dumps(state))['context']['campaign_year'], 1428)
        state['context']['campaign_year'] = 1415
        with self.assertRaisesRegex(ValueError, 'authorized years'):
            validate_state(state)
        state['context']['campaign_year'] = None
        state['context']['exact_start_date'] = '1428-01-01'
        with self.assertRaisesRegex(ValueError, 'unresolved'):
            validate_state(state)

    def test_roundtrip_and_replay_are_deterministic_and_do_not_mutate_inputs(self):
        events = json.loads((FIXTURES / 'events.json').read_bytes())
        before = dumps(self.state)
        first, second = copy.deepcopy(self.state), loads(before)
        for event in events:
            first = apply_event(first, event)
            second = apply_event(second, dict(reversed(list(event.items()))))
        self.assertEqual(dumps(first), dumps(second))
        self.assertEqual(dumps(self.state), before)

    def test_duplicate_JSON_keys_and_nonfinite_numbers_reject(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate persisted'):
            loads(dumps(self.state).replace('"turn":0', '"turn":0,"turn":0', 1))
        with self.assertRaisesRegex(ValueError, 'Nonfinite'):
            loads(dumps(self.state).replace('"turn":0', '"turn":NaN', 1))

    def test_unknown_state_or_nested_fields_reject(self):
        for mutate in [lambda s: s.update(native_command='set_diplomacy'),
                       lambda s: s['bonds']['bohemia_imperial']['obligations'].update(always_loyal=True)]:
            state = copy.deepcopy(self.state)
            mutate(state)
            with self.assertRaisesRegex(ValueError, 'Unknown/missing'):
                loads(json.dumps(state))

    def test_numeric_booleans_and_implicit_obligations_reject(self):
        mutations = [lambda s: s.update(turn=True),
                     lambda s: s['offices']['imperial_office'].update(epoch=True),
                     lambda s: s['bonds']['bohemia_imperial']['obligations'].update(refusal_penalty=True),
                     lambda s: s['bonds']['bohemia_imperial']['obligations'].update(peace_demands=1)]
        for mutate in mutations:
            state = copy.deepcopy(self.state)
            mutate(state)
            with self.assertRaises(ValueError):
                validate_state(state)

    def test_unknown_or_malformed_event_rejects_atomically(self):
        for event in [{'id': 'bad', 'type': 'unknown'},
                      {'id': 'bad', 'type': []},
                      {'id': 'bad', 'type': 'advance_turn', 'turn': True},
                      {'id': 'bad', 'type': 'advance_turn', 'turn': 1, 'native_command': 'anything'}]:
            self.assert_atomic_rejection(self.state, event, 'Unknown|Invalid')

    def test_missing_duplicate_war_or_demand_ID_rejects_atomically(self):
        state = self.demanded()
        self.assert_atomic_rejection(state, self.event('war_declared', war_id='W2',
            attacker='florence', defender='bohemia'), 'already active')
        self.assert_atomic_rejection(state, self.event('peace_demand', demand_id='D2', war_id='W1',
            deadline=4, **self.authority(state)), 'already exists')

    def test_multiple_overlord_ambiguity_is_rejected_not_silently_selected(self):
        state = copy.deepcopy(self.state)
        state['bonds']['ambiguous'] = copy.deepcopy(state['bonds']['bohemia_imperial'])
        state['bonds']['ambiguous']['office'] = 'french_office'
        state['bonds']['ambiguous']['kind'] = 'crown_allegiance'
        with self.assertRaisesRegex(ValueError, 'Multiple-overlord ambiguity'):
            loads(json.dumps(state))

    def test_persisted_stale_pending_epoch_is_rejected(self):
        state = self.demanded()
        state['offices']['imperial_office']['epoch'] = 2
        with self.assertRaisesRegex(ValueError, 'Stale pending'):
            loads(json.dumps(state))

    def test_native_adapter_cannot_be_enabled_by_serialized_state(self):
        state = copy.deepcopy(self.state)
        state['native_adapter'] = 'enabled'
        with self.assertRaisesRegex(ValueError, 'must remain blocked'):
            loads(json.dumps(state))
        before = dumps(self.state)
        with self.assertRaises(NativeAdapterBlocked):
            apply_native_effects(self.state)
        self.assertEqual(dumps(self.state), before)

    def test_fixture_native_IDs_exist_without_assigning_scenario_state(self):
        with (ROOT / 'FACTION-ROSTER.csv').open(encoding='utf-8-sig', newline='') as stream:
            known = {r['canonical_id'] for r in csv.DictReader(stream)}
        self.assertLessEqual(set(self.state['polities']), known)
        self.assertEqual(self.state['scope'], 'synthetic_offline_prototype')
        self.assertIsNone(self.state['context']['exact_start_date'])

    def test_schema_includes_epoch_and_explicit_null_policy(self):
        schema = json.loads((ROOT / 'prototypes/political_allegiance/STATE-SCHEMA.json').read_bytes())
        self.assertEqual(set(schema['required']), set(self.state))
        self.assertFalse(schema['additionalProperties'])
        self.assertIn('epoch', schema['$defs']['office']['required'])
        self.assertEqual(schema['properties']['context']['properties']['foreign_war_policy'], {'type': 'null'})

    def test_CLI_replay_outputs_only_offline_state_without_touching_inputs(self):
        before = {p.name: p.read_bytes() for p in FIXTURES.iterdir()}
        result = subprocess.run([sys.executable, '-B', '-m', 'prototypes.political_allegiance',
            '--state', str(FIXTURES / 'state.json'), '--events', str(FIXTURES / 'events.json')],
            cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        final = loads(result.stdout)
        self.assertEqual(final['native_adapter'], 'blocked')
        self.assertEqual(final['wars']['foreign_war']['status'], 'active')
        self.assertEqual({p.name: p.read_bytes() for p in FIXTURES.iterdir()}, before)

    def tick(self, state, turn):
        return apply_event(state, self.event('advance_turn', turn=turn))

    def observe(self, state, turn, war_id='W1'):
        return apply_event(state, self.event('peace_observed', war_id=war_id, observed_turn=turn))

    def seal(self, state, deadline=3):
        return apply_event(state, self.event('seal_demand', demand_id='D1', deadline=deadline,
                                             complete_through_turn=deadline))

    def sanction(self, state, actor='florence', key='S1'):
        return self.event('authorize_sanction', demand_id='D1', actor=actor, sanction_key=key,
                          **self.authority(state))

    def test_late_peace_cannot_repair_an_earlier_deadline(self):
        state = self.observe(self.tick(self.demanded(), 9), 4)
        self.assertEqual(state['wars']['W1']['status'], 'ended')
        state = self.seal(state)
        self.assertEqual(state['demands']['D1']['status'], 'expired')
        self.assertEqual(state['bonds']['florence_imperial']['standing'], 0)

    def test_delayed_seal_uses_deadline_history_despite_later_war(self):
        state = self.observe(self.tick(self.demanded(), 9), 2)
        state = apply_event(state, self.event('conduct_observed', war_id='W1', actor='bohemia', observed_turn=5))
        state = self.seal(state)
        self.assertEqual(state['wars']['W1']['status'], 'active')
        self.assertEqual(state['demands']['D1']['status'], 'complied')
        self.assertEqual(state['bonds']['florence_imperial']['standing'], 5)

    def test_unrelated_peace_cannot_satisfy_the_demand(self):
        state = self.war(self.demanded(), 'brittany', 'toulouse', 'W2')
        state = self.observe(self.tick(state, 3), 2, 'W2')
        state = self.seal(state)
        self.assertEqual(state['demands']['D1']['status'], 'expired')
        self.assert_atomic_rejection(state, self.event('peace_observed', war_id='absent', observed_turn=2), 'Unknown observed')

    def test_acceptance_after_peace_keeps_observing_without_early_reward(self):
        state = self.observe(self.tick(self.demanded(), 1), 1)
        for actor in ('bohemia', 'florence'):
            state = self.response(state, actor, 'accept')
            self.assertEqual(state['demands']['D1']['status'], 'observing')
            self.assertEqual(state['bonds'][actor + '_imperial']['standing'], 0)
        state = self.seal(self.tick(state, 3))
        self.assertEqual(state['demands']['D1']['status'], 'complied')

    def test_same_turn_new_conduct_after_notice_is_not_deduplicated(self):
        state = self.demanded()
        state = apply_event(state, self.event('conduct_observed', war_id='W1', actor='bohemia', observed_turn=0))
        self.assertEqual(state['demands']['D1']['status'], 'suspended')
        self.assertEqual(state['demands']['D1']['findings'], {'bohemia': 'violated', 'florence': 'suspended'})

    def test_reopened_war_does_not_blame_or_penalize_victim(self):
        state = self.observe(self.tick(self.demanded(), 2), 1)
        state = apply_event(state, self.event('conduct_observed', war_id='W1', actor='bohemia', observed_turn=2))
        self.assertEqual(state['demands']['D1']['status'], 'suspended')
        self.assertEqual(state['bonds'], self.state['bonds'])
        self.assert_atomic_rejection(state, self.sanction(state, 'florence'), 'No attributable')
        result = apply_event(state, self.sanction(state, 'bohemia'))
        self.assertEqual(result['bonds']['florence_imperial'], self.state['bonds']['florence_imperial'])
        self.assertLess(result['bonds']['bohemia_imperial']['standing'], 0)
        self.assert_atomic_rejection(state, self.event('seal_demand', demand_id='D1', deadline=3,
            complete_through_turn=3), 'exact inclusive')

    def test_suspended_demand_requires_review_not_later_peace_override(self):
        state = apply_event(self.demanded(), self.event('conduct_observed', war_id='W1', actor='bohemia', observed_turn=0))
        state = self.observe(self.tick(state, 3), 2)
        self.assertEqual(state['demands']['D1']['status'], 'suspended')
        self.assert_atomic_rejection(state, self.event('seal_demand', demand_id='D1', deadline=3,
            complete_through_turn=3), 'review-suspended')

    def test_observation_identity_replay_under_new_event_id_has_no_domain_effect(self):
        state = self.tick(self.demanded(), 3)
        event = self.event('peace_observed', war_id='W1', observed_turn=2, observation_id='peace_fact')
        state = apply_event(state, event)
        repeated = apply_event(loads(dumps(state)), dict(event, id='redelivery'))
        repeated['processed_events'] = state['processed_events']
        self.assertEqual(dumps(repeated), dumps(state))
        self.assert_atomic_rejection(state, dict(event, id='conflicting_fact', observed_turn=1), 'Conflicting observation')

    def test_observation_identity_cannot_be_rebound_to_another_war(self):
        state = self.war(self.demanded(), 'brittany', 'toulouse', 'W2')
        state = self.tick(state, 3)
        state = apply_event(state, self.event('peace_observed', war_id='W1', observed_turn=2, observation_id='peace_fact'))
        self.assert_atomic_rejection(state, self.event('peace_observed', war_id='W2', observed_turn=2,
            observation_id='peace_fact'), 'Conflicting observation')

    def test_seal_is_exact_inclusive_attestation_not_clock_or_later_snapshot(self):
        state = self.tick(self.demanded(), 9)
        for deadline, through in [(3, 9), (2, 2), (3, 2)]:
            with self.subTest(deadline=deadline, through=through):
                self.assert_atomic_rejection(state, self.event('seal_demand', demand_id='D1', deadline=deadline,
                    complete_through_turn=through), 'exact inclusive')

    def test_repeated_seal_does_not_repeat_rewards_and_past_facts_cannot_be_rewritten(self):
        state = self.seal(self.observe(self.tick(self.demanded(), 3), 2))
        repeated = self.seal(loads(dumps(state)))
        self.assertEqual(repeated['bonds'], state['bonds'])
        self.assertEqual(repeated['offices'], state['offices'])
        self.assert_atomic_rejection(state, self.event('conduct_observed', war_id='W1', actor='bohemia',
            observed_turn=3), 'sealed historical')

    def test_refusal_and_expiry_do_not_automatically_issue_a_sanction(self):
        for state in (self.refused(), self.seal(self.tick(self.demanded(), 3))):
            self.assertFalse(state['sanctions'])
            self.assertFalse(state['bans'])
            self.assertFalse(state['enforcements'])
            self.assertEqual(state['bonds']['florence_imperial']['standing'], 0)

    def test_semantic_sanction_replay_does_not_repeat_penalties_after_roundtrip(self):
        state = self.refused()
        event = self.sanction(state)
        result = apply_event(state, event)
        repeated = apply_event(loads(dumps(result)), dict(event, id='new_delivery'))
        self.assertEqual(repeated['bonds'], result['bonds'])
        self.assertEqual(repeated['offices'], result['offices'])
        self.assertEqual(len(repeated['sanctions']), 1)
        self.assertEqual(state['bonds']['florence_imperial']['standing'], 0)

    def test_semantic_sanction_key_cannot_change_its_subject(self):
        state = self.seal(self.tick(self.demanded(), 3))
        state = apply_event(state, self.sanction(state, 'florence'))
        self.assert_atomic_rejection(state, self.sanction(state, 'bohemia'), 'Conflicting semantic')

    def test_successor_cannot_sanction_a_predecessor_finding(self):
        state = self.replace(self.refused())
        self.assert_atomic_rejection(state, self.sanction(state), 'stale sanction')
        self.assert_atomic_rejection(state, self.event('ban', bond='florence_imperial', **self.authority(state)),
            'ban eligibility')
        self.assert_atomic_rejection(state, self.event('declare_rebellion', bond='florence_imperial', actor='florence'),
            'eligibility')

    def test_membership_and_member_ruler_epochs_block_old_sanction_findings(self):
        for key in ('membership_epoch', 'ruler_epoch'):
            with self.subTest(epoch=key):
                state = self.refused()
                state['bonds']['florence_imperial'][key] += 1
                state = loads(dumps(state))  # Closed history remains readable.
                self.assert_atomic_rejection(state, self.sanction(state), 'Stale member/ruler')
                self.assert_atomic_rejection(state, self.event('declare_rebellion', bond='florence_imperial',
                    actor='florence'), 'eligibility')

    def test_open_demand_cannot_be_loaded_with_changed_membership_or_ruler_epoch(self):
        for key in ('membership_epoch', 'ruler_epoch'):
            state = self.demanded()
            state['bonds']['florence_imperial'][key] += 1
            with self.assertRaisesRegex(ValueError, 'Stale member/ruler'):
                loads(json.dumps(state))

    def test_unconfirmed_notice_does_not_replace_an_existing_demand(self):
        state = self.demanded()
        self.assert_atomic_rejection(state, self.event('peace_demand', demand_id='D2', war_id='W1',
            deadline=4, notice_confirmed=False, **self.authority(state)), 'Confirmed notice')
        self.assertEqual(state['demands']['D1']['status'], 'pending')
        self.assert_atomic_rejection(state, {'id': 'unsupported', 'type': 'atomic_reissue'}, 'Unknown event')

    def test_payment_and_service_cannot_be_inferred_from_relationship_kind(self):
        for field in ('payments', 'military_service'):
            state = copy.deepcopy(self.state)
            state['bonds']['bohemia_imperial']['obligations'][field] = 0
            with self.assertRaisesRegex(ValueError, 'uncommitted null'):
                loads(json.dumps(state))

    def test_CLI_rejects_duplicate_event_keys_before_emitting_state(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            events = Path(temp) / 'events.json'
            events.write_text('[{"id":"A","type":"advance_turn","turn":1,"turn":2}]', encoding='utf-8')
            result = subprocess.run([sys.executable, '-B', '-m', 'prototypes.political_allegiance',
                '--state', str(FIXTURES / 'state.json'), '--events', str(events)], cwd=ROOT,
                text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)
            self.assertIn('Duplicate persisted JSON key', result.stderr)

    def test_new_conflict_id_cannot_hide_subject_war_renewal_within_notice(self):
        state = self.observe(self.demanded(), 0)
        state = self.tick(state, 1)
        state = self.war(state, 'bohemia', 'florence', 'new_conflict')
        self.assertEqual(state['demands']['D1']['status'], 'suspended')
        self.assertEqual(state['demands']['D1']['findings'], {'bohemia': 'violated', 'florence': 'suspended'})
        state = self.tick(state, 3)
        self.assert_atomic_rejection(state, self.event('seal_demand', demand_id='D1', deadline=3,
            complete_through_turn=3), 'review-suspended')
        self.assertEqual(state['bonds']['bohemia_imperial']['standing'], 0)

    def test_new_conflict_after_deadline_does_not_rewrite_prior_compliance(self):
        state = self.observe(self.tick(self.demanded(), 4), 2)
        state = self.war(state, 'bohemia', 'florence', 'new_conflict')
        state = self.seal(state)
        self.assertEqual(state['demands']['D1']['status'], 'complied')
        self.assertEqual(state['wars']['new_conflict']['status'], 'active')

    def test_new_sanction_key_cannot_repeat_a_subject_finding_penalty(self):
        state = self.refused()
        state = apply_event(state, self.sanction(state, key='original_key'))
        self.assert_atomic_rejection(state, self.sanction(state, key='rekeyed'), 'already sanctioned')

    def test_persisted_compliance_requires_deadline_and_observed_peace(self):
        state = self.demanded()
        demand = state['demands']['D1']
        demand.update(status='complied', sealed=True, findings={'bohemia': 'complied', 'florence': 'complied'})
        with self.assertRaisesRegex(ValueError, 'precede its deadline'):
            loads(json.dumps(state))
        state['turn'] = 3
        with self.assertRaisesRegex(ValueError, 'lacks qualifying deadline peace'):
            loads(json.dumps(state))

    def test_orphan_and_wrong_subject_refusal_contexts_reject_before_authorization(self):
        state = copy.deepcopy(self.state)
        bond = state['bonds']['florence_imperial']
        bond.update(refused=True, refusal_context={'office_epoch': 1, 'membership_epoch': 1,
            'ruler_epoch': 1, 'demand_id': 'MISSING'})
        with self.assertRaisesRegex(ValueError, 'Orphan refusal'):
            loads(json.dumps(state))
        state = self.refused()
        state['bonds']['bohemia_imperial'].update(refused=True,
            refusal_context=copy.deepcopy(state['bonds']['florence_imperial']['refusal_context']))
        with self.assertRaisesRegex(ValueError, 'attributable notice finding'):
            loads(json.dumps(state))

    def test_active_ban_cannot_survive_changed_member_or_ruler_binding(self):
        for key in ('membership_epoch', 'ruler_epoch'):
            state = self.refused()
            state = apply_event(state, self.event('ban', bond='florence_imperial', **self.authority(state)))
            state['bonds']['florence_imperial'][key] += 1
            with self.assertRaisesRegex(ValueError, 'Stale member/ruler ban'):
                loads(json.dumps(state))

    def test_actual_owner_inputs_run_only_explicit_subject_projection_subset(self):
        from prototypes.political_allegiance.compare_owner_oracles import run
        report = run()
        self.assertEqual(report['status'], 'PROJECTED_SUBSET_PASS')
        self.assertEqual(report['projected_cases_passed'], 14)
        self.assertEqual(report['not_implemented_cases'], 53)
        self.assertEqual(len(report['results']), 67)
        self.assertEqual(report['full_owner_protocol_cases_passed'], 0)
        self.assertEqual(report['recovery_scenarios_executed'], 0)
        self.assertEqual(sum(r['status'] == 'NOT_IMPLEMENTED' for r in report['results']), 53)

    def test_owner_fixture_materialization_clones_patches_and_freezes_watermark(self):
        from prototypes.political_allegiance.compare_owner_oracles import INPUTS, materialize
        packet = json.loads((INPUTS / 'FIXTURES.json').read_bytes())
        before = copy.deepcopy(packet)
        case = next(c for c in packet['cases'] if c['id'] == 'human_can_refuse')
        seed, _ = materialize(packet, case)
        self.assertEqual(seed['actors']['f_a']['controller'], 'human')
        case = next(c for c in packet['cases'] if c['id'] == 'inclusive_deadline_compliance')
        seed, events = materialize(packet, case)
        self.assertEqual(events[-1]['payload']['watermark'], 3)
        seed['last_seq'] = 99
        self.assertEqual(events[-1]['payload']['watermark'], 3)
        self.assertEqual(packet, before)

    def test_tampered_authored_input_is_rejected_before_projection(self):
        import tempfile
        from unittest.mock import patch
        from prototypes.political_allegiance import compare_owner_oracles as adapter
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for name in adapter.IDENTITIES:
                (folder / name).write_bytes((adapter.INPUTS / name).read_bytes())
            (folder / 'FIXTURES.json').write_bytes((folder / 'FIXTURES.json').read_bytes() + b'\n')
            with patch.object(adapter, 'INPUTS', folder):
                with self.assertRaisesRegex(ValueError, 'Authored input identity mismatch'):
                    adapter.run()
