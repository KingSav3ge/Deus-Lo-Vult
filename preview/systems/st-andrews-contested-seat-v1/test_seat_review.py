"""Synthetic observations for the offline St Andrews fixture."""

import json
from pathlib import Path
import unittest

from seat_review import (
    CEREMONY,
    CEREMONY_DATES,
    DIOCESAN_INTERDICT,
    FIRST_REVIEW_BOUNDARY,
    FIRST_REVIEW_ROUND,
    SeatState,
    review,
)


CALENDAR_CONTRACT = Path(__file__).resolve().parent.parent / "fixed-quarter-calendar-v1/CONTRACT.json"
CEREMONY_ROLES = {
    "consecrand": "john_the_scot",
    "legate": "alexius",
    "consecrator": "matthew_of_aberdeen",
}
INTERDICT_ROLES = {"legate_in_account": "alexius"}


class SeatReviewTests(unittest.TestCase):
    def setUp(self):
        self.opening = SeatState()

    def ceremony(self, state=None, **changes):
        observation = {
            "completed_rounds": 1,
            "actors": CEREMONY_ROLES,
            "confirmed": True,
            "scope": "holyrood",
        }
        return review(state or self.opening, CEREMONY, **(observation | changes))

    def interdict(self, state=None, **changes):
        observation = {
            "completed_rounds": 1,
            "actors": INTERDICT_ROLES,
            "confirmed": True,
            "scope": "st_andrews_diocese",
        }
        return review(state or self.opening, DIOCESAN_INTERDICT, **(observation | changes))

    def test_opening_has_contested_possession_and_distinct_standing(self):
        self.assertEqual(self.opening.snapshot(), {
            "john_elected": True,
            "john_consecrated_at_holyrood": False,
            "hugh_already_consecrated": True,
            "hugh_backed_by_king_william": True,
            "possession": "contested",
            "diocesan_interdict_recorded": False,
            "wider_sanctions": "outside_fixture",
        })

    def test_quarter_contract_and_no_opening_credit(self):
        calendar = json.loads(CALENDAR_CONTRACT.read_text(encoding="utf-8"))
        self.assertEqual(calendar["opening"], "1180-04-14")
        self.assertEqual(calendar["boundaries"][str(FIRST_REVIEW_ROUND)], FIRST_REVIEW_BOUNDARY)
        self.assertEqual(FIRST_REVIEW_BOUNDARY, "1180-07-01")
        for observe in (self.ceremony, self.interdict):
            self.assertEqual(observe(completed_rounds=0), (self.opening, "AWAITING_JULY_REVIEW"))

    def test_date_alternatives_form_one_ceremony_in_either_order(self):
        self.assertEqual(CEREMONY_DATES, ("1180-06-08", "1180-06-15"))
        for first, second in (CEREMONY_DATES, CEREMONY_DATES[::-1]):
            with self.subTest(first=first):
                state, result = self.ceremony(source_date=first)
                self.assertEqual(result, "RECORDED")
                self.assertEqual(self.ceremony(state, source_date=second, completed_rounds=2),
                                 (state, "ALREADY_RECORDED"))
                self.assertEqual(self.ceremony(state, source_date=first), (state, "ALREADY_RECORDED"))
                self.assertEqual(state.snapshot(), {
                    **self.opening.snapshot(), "john_consecrated_at_holyrood": True,
                })

    def test_no_exact_date_selection_required_and_late_confirmation_accepted(self):
        state, result = self.ceremony(completed_rounds=2)
        self.assertTrue(state.john_consecrated_at_holyrood)
        self.assertEqual(result, "RECORDED")

    def test_interdict_and_ceremony_are_independent_observations(self):
        local, local_status = self.interdict()
        self.assertEqual(local_status, "RECORDED")
        self.assertEqual(self.interdict(local), (local, "ALREADY_RECORDED"))
        ceremony, _ = self.ceremony()
        self.assertFalse(ceremony.diocesan_interdict_recorded)
        self.assertFalse(local.john_consecrated_at_holyrood)
        joined, _ = self.ceremony(local)
        self.assertEqual(self.interdict(ceremony), (joined, "RECORDED"))
        self.assertEqual(joined.possession, "contested")
        self.assertEqual(joined.snapshot()["wider_sanctions"], "outside_fixture")

    def test_missing_swapped_or_unrelated_actors_refused(self):
        for actors in ({}, {"consecrand": "john_the_scot"},
                       CEREMONY_ROLES | {"consecrator": "hugh_of_st_andrews"},
                       CEREMONY_ROLES | {"legate": "matthew_of_aberdeen"}):
            with self.subTest(actors=actors), self.assertRaisesRegex(ValueError, "actor roles"):
                self.ceremony(actors=actors)
        with self.assertRaisesRegex(ValueError, "actor roles"):
            self.interdict(actors={})

    def test_confirmation_required_even_after_a_previous_observation(self):
        state, _ = self.ceremony()
        for confirmed in (False, None, 1, "true"):
            with self.subTest(confirmed=confirmed), self.assertRaisesRegex(ValueError, "confirmation"):
                self.ceremony(state, confirmed=confirmed)
        with self.assertRaisesRegex(ValueError, "confirmation"):
            self.interdict(confirmed=False)

    def test_wrong_venue_or_widened_interdict_is_refused(self):
        with self.assertRaisesRegex(ValueError, "Holyrood"):
            self.ceremony(scope="st_andrews")
        for scope in ("scotland", "king_william"):
            with self.subTest(scope=scope), self.assertRaisesRegex(ValueError, "diocese"):
                self.interdict(scope=scope)
        with self.assertRaisesRegex(ValueError, "no exact date"):
            self.interdict(source_date="1180-06-08")

    def test_april_papal_stage_exact_guesses_and_unrelated_dates_refused(self):
        for date in ("1180-04-14", "1180-04-30", "1180-07-01"):
            with self.subTest(date=date), self.assertRaisesRegex(ValueError, "supported Julian"):
                self.ceremony(source_date=date)
        with self.assertRaisesRegex(ValueError, "Papal-stage dating"):
            review(self.opening, "papal_stage", completed_rounds=1, actors={"pope": "alexander_iii"},
                   confirmed=True, scope="st_andrews", source_date="1180-04-14")

    def test_wider_sanctions_and_possession_awards_are_not_supported(self):
        local, _ = self.interdict()
        for event, reason in (("wider_sanctions", "outside"), ("award_possession", "Unknown")):
            with self.subTest(event=event), self.assertRaisesRegex(ValueError, reason):
                review(local, event, completed_rounds=5, actors=INTERDICT_ROLES,
                       confirmed=True, scope="scotland")

    def test_invalid_completed_round_counts_refused(self):
        for count in (True, -1, 1.0, "1"):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "round count"):
                self.ceremony(completed_rounds=count)


if __name__ == "__main__":
    unittest.main()
