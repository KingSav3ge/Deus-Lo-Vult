"""Offline checks for round observations, delayed gates and checkpoint replay."""

from dataclasses import replace
from hashlib import sha256
import importlib.util
from itertools import product
import json
from pathlib import Path
import unittest

from ledger import CALENDAR, CIVIC, RULES, CompletedRound, Gates, observe, restore, save, start


ROOT = Path(__file__).resolve().parents[3]
CAMPAIGN = "novgorod-preview-a"
ALL_READY = Gates(True, True, True)


def round_at(number, gates=ALL_READY):
    return CompletedRound(CAMPAIGN, number, True, True, gates)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.opening = start(CAMPAIGN)

    def test_opening_has_no_completed_round_or_events(self):
        self.assertEqual((self.opening.completed_round, self.opening.events), (0, ()))
        self.assertEqual(restore(save(self.opening), expected_campaign_id=CAMPAIGN), self.opening)

    def test_first_two_rounds_have_causal_order_and_distinct_delivery_keys(self):
        first, events = observe(self.opening, round_at(1))
        self.assertEqual([e.event_id for e in events], ["mstislav_death", "novgorod_invitation_to_svyatoslav_for_son"])
        self.assertEqual([e.historical_day for e in events], ["1180-06-14", None])
        second, events = observe(first, round_at(2))
        self.assertEqual([(e.event_id, e.observed_round, e.historical_day) for e in events],
                         [("vladimir_seating", 2, "1180-08-17")])
        self.assertEqual({e.delivery_key for e in second.events},
                         {(CAMPAIGN, r.event_id) for r in RULES})

    def test_incomplete_round_or_missing_control_refuses_without_mutation(self):
        before = save(self.opening)
        for change in ({"whole_round_complete": False}, {"free_control_returned": False},
                       {"whole_round_complete": 1}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Whole-round completion"):
                observe(self.opening, replace(round_at(1), **change))
        self.assertEqual(save(self.opening), before)
        self.assertEqual(observe(self.opening, round_at(1))[0].completed_round, 1)

    def test_faction_callback_shape_is_refused(self):
        with self.assertRaisesRegex(ValueError, "explicit completed-round"):
            observe(self.opening, {"faction_index": 11, "turn_number": 1, "event": "FactionTurnEnd"})

    def test_invalid_round_ordinal_refuses(self):
        for wrong in (0, -1, True, "1", 1.0):
            with self.subTest(number=wrong), self.assertRaisesRegex(ValueError, "positive integer"):
                observe(self.opening, round_at(wrong))

    def test_invalid_gate_value_refuses(self):
        with self.assertRaisesRegex(ValueError, "boolean"):
            Gates(True, 0, False)

    def test_gap_can_be_filled_but_never_implied(self):
        with self.assertRaisesRegex(ValueError, "Missing intervening"):
            observe(self.opening, round_at(2))
        first, _ = observe(self.opening, round_at(1))
        self.assertEqual(observe(first, round_at(2))[0].completed_round, 2)

    def test_repeated_latest_and_older_callbacks_return_no_events(self):
        first, _ = observe(self.opening, round_at(1))
        second, _ = observe(first, round_at(2))
        for callback in (round_at(1), round_at(2)):
            result, events = observe(second, callback)
            self.assertIs(result, second)
            self.assertEqual(events, ())

    def test_conflicting_replay_cannot_unlock_a_delayed_gate(self):
        blocked = round_at(1, Gates(True, False, True))
        first, _ = observe(self.opening, blocked)
        with self.assertRaisesRegex(ValueError, "Replay conflicts"):
            observe(first, round_at(1))
        self.assertEqual(observe(first, blocked)[1], ())
        _, events = observe(first, round_at(2))
        self.assertEqual([(e.event_id, e.observed_round) for e in events],
                         [("novgorod_invitation_to_svyatoslav_for_son", 2), ("vladimir_seating", 2)])

    def test_successors_wait_for_a_late_predecessor(self):
        blocked = Gates(False, True, True)
        first, _ = observe(self.opening, round_at(1, blocked))
        second, events = observe(first, round_at(2, blocked))
        self.assertEqual(events, ())
        result, events = observe(second, round_at(3))
        self.assertEqual([e.event_id for e in events], [r.event_id for r in RULES])
        self.assertEqual([e.observed_round for e in result.events], [3, 3, 3])
        self.assertEqual(events[0].historical_day, "1180-06-14")
        self.assertIsNone(events[1].historical_day)

    def test_a_closed_predecessor_gate_cannot_retract_a_recorded_event(self):
        first, _ = observe(self.opening, round_at(1, Gates(True, True, False)))
        second, events = observe(first, round_at(2, Gates(False, False, True)))
        self.assertEqual([e.event_id for e in events], ["vladimir_seating"])
        self.assertEqual(second.events[:2], first.events)

    def test_civic_transfer_can_precede_the_entire_princely_chain(self):
        callback = round_at(1, Gates(False, False, False, True))
        first, events = observe(self.opening, callback)
        self.assertEqual([(e.event_id, e.historical_day) for e in events],
                         [("novgorod_posadnik_zavid_to_mikhalko", None)])
        restored = restore(save(first), expected_campaign_id=CAMPAIGN)
        self.assertEqual(observe(restored, callback)[1], ())
        second, events = observe(restored, round_at(2, Gates(True, True, True, True)))
        self.assertEqual([e.event_id for e in events], [rule.event_id for rule in RULES])
        self.assertEqual(second.events[0].event_id, CIVIC.event_id)

    def test_civic_transfer_can_remain_held_after_the_princely_chain(self):
        first, _ = observe(self.opening, round_at(1))
        second, _ = observe(first, round_at(2))
        self.assertNotIn(CIVIC.event_id, [e.event_id for e in second.events])
        third, events = observe(second, round_at(3, Gates(False, False, False, True)))
        self.assertEqual([e.event_id for e in events], [CIVIC.event_id])
        self.assertEqual(observe(third, round_at(4, Gates(False, False, False, True)))[1], ())

    def test_reload_pending_gates_and_prevent_duplicate_event_delivery(self):
        pending, _ = observe(self.opening, round_at(1, Gates(True, False, True)))
        saved = save(pending)
        restored = restore(saved, expected_campaign_id=CAMPAIGN)
        self.assertEqual(save(restored), saved)
        self.assertEqual(observe(restored, round_at(1, Gates(True, False, True)))[1], ())
        completed, events = observe(restored, round_at(2))
        self.assertEqual(len(events), 2)
        restored_completed = restore(save(completed), expected_campaign_id=CAMPAIGN)
        after, delivered = observe(restored_completed, round_at(3))
        self.assertEqual(delivered, ())
        self.assertEqual(after.events, completed.events)

    def test_older_checkpoint_rewinds_preview_with_the_same_delivery_keys(self):
        opening = save(self.opening)
        _, initial = observe(self.opening, round_at(1))
        _, replayed = observe(restore(opening, expected_campaign_id=CAMPAIGN), round_at(1))
        self.assertEqual([e.delivery_key for e in initial], [e.delivery_key for e in replayed])

    def test_cross_campaign_observation_and_restore_refuse(self):
        with self.assertRaisesRegex(ValueError, "different campaign"):
            observe(self.opening, replace(round_at(1), campaign_id="other-run"))
        with self.assertRaisesRegex(ValueError, "different campaign"):
            restore(save(self.opening), expected_campaign_id="other-run")

    def test_checkpoint_schema_and_gate_tampering_refuse(self):
        current, _ = observe(self.opening, round_at(1))
        for change in ({"calendar": "summer-live"}, {"schema": "future"},
                       {"completed_round": 2}, {"completed_round": True},
                       {"round_gates": [[1, True, True, False]]},
                       {"round_gates": [[True, True]]}, {"events": []}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                mutated = dict(json.loads(save(current)), **change)
                restore(json.dumps(mutated).encode(), expected_campaign_id=CAMPAIGN)

    def test_checkpoint_event_order_duplicates_and_boolean_ordinals_refuse(self):
        current, _ = observe(self.opening, round_at(1))
        records = json.loads(save(current))["events"]
        for events in (records[::-1], records + [records[0]],
                       [dict(records[0], observed_round=True), records[1]]):
            with self.subTest(events=events), self.assertRaisesRegex(ValueError, "events differ"):
                altered = dict(json.loads(save(current)), events=events)
                restore(json.dumps(altered).encode(), expected_campaign_id=CAMPAIGN)

    def test_duplicate_json_fields_and_broken_bytes_refuse(self):
        for raw in (b'{"schema":"other","schema":"same"}', b'{"t":', b'\xff'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                restore(raw, expected_campaign_id=CAMPAIGN)

    def test_all_three_round_gate_sequences_preserve_order_and_reload_identity(self):
        gate_values = [Gates(*values) for values in product((False, True), repeat=4)]
        prefix = [r.event_id for r in RULES]
        for snapshots in product(gate_values, repeat=3):
            current = self.opening
            seen = set()
            for number, gates in enumerate(snapshots, 1):
                callback = round_at(number, gates)
                current, events = observe(current, callback)
                for event in events:
                    self.assertNotIn(event.delivery_key, seen)
                    seen.add(event.delivery_key)
                princely = [e.event_id for e in current.events if e.event_id != CIVIC.event_id]
                self.assertEqual(princely, prefix[:len(princely)])
                current = restore(save(current), expected_campaign_id=CAMPAIGN)
                self.assertEqual(observe(current, callback), (current, ()))


class SourceBindingTests(unittest.TestCase):
    def test_retained_campaigns_witness_and_april_adapter_agree(self):
        name = "reports/dlva-cycle1/DLVA-Novgorod-1180-Offline-Evidence-and-Checker-v1.txt"
        envelope = (ROOT / name).read_bytes()
        self.assertEqual(sha256(envelope).hexdigest(),
                         "0349361b12934cd18e6a973cbc868ee5b8ec27305ac24aad35356e14a66069c1")
        raw = envelope.split(b">>> WITNESS.json\n", 1)[1][:9783]
        witness = json.loads(raw)
        self.assertEqual(witness["april_preview"], "1180-04-14")
        self.assertEqual(CALENDAR, "april-14-1180-julian-preview")
        self.assertIsNone(witness["invitation"]["historical_day"])
        self.assertIsNone(witness["invitation"]["campaign_round"])
        self.assertIsNone(witness["trigger_evidence"]["global_round_completion_hook"])
        self.assertFalse(witness["trigger_evidence"]["post_turn_reload_verified"])
        path = ROOT / "preview/systems/fixed-quarter-calendar-v1/fixed_quarter_calendar.py"
        self.assertEqual(sha256(path.read_bytes()).hexdigest(),
                         "68f5ff89f148aa505567e374817283e01fa0fd8a93865044c8fbdf5192c7930a")
        spec = importlib.util.spec_from_file_location("ledger_calendar_control", path)
        calendar = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(calendar)
        dated = [(rule.event_id, rule.historical_day, rule.earliest_round,
                  calendar.date_for_index(rule.earliest_round))
                 for rule in RULES if rule.historical_day is not None]
        self.assertEqual(dated, [
            (row["id"], row["day"], row["review_after_complete_round"], row["review_boundary"])
            for row in witness["date_rows"]
        ])
