"""Offline date arithmetic tests; no engine, fixture campaign or hooks."""

import copy
import json
from pathlib import Path
import unittest

import fixed_quarter_calendar as adapter


class FixedQuarterTests(unittest.TestCase):
    def test_review_contract_matches_preview_and_keeps_all_native_effects_off(self):
        contract = json.loads(Path(__file__).with_name("CONTRACT.json").read_text())
        self.assertEqual(contract["opening"], adapter.OPENING)
        self.assertEqual(contract["calendar"], adapter.CALENDAR)
        self.assertEqual(contract["supported_labels"]["last_boundary_index"], adapter.MAX_BOUNDARY_INDEX)
        self.assertEqual(contract["base_commit"], "72db2b1d42fb2113d8364f89bd89389d7325e8aa")
        self.assertEqual(contract["active_source_changes"], [])
        self.assertTrue(all(value is False for value in contract["native_effects"].values()))
        for index, label in contract["boundaries"].items():
            self.assertEqual(adapter.date_for_index(int(index)), label)

    def test_opening_and_first_eight_boundaries(self):
        self.assertEqual([adapter.date_for_index(n) for n in range(8)], [
            "1180-04-14", "1180-07-01", "1180-10-01", "1181-01-01",
            "1181-04-01", "1181-07-01", "1181-10-01", "1182-01-01"])

    def test_short_initial_interval_is_78_julian_days(self):
        self.assertEqual(adapter.window_for_index(0), {
            "adapted_turn_index": 0, "start_inclusive": "1180-04-14",
            "end_exclusive": "1180-07-01", "julian_calendar_days": 78,
            "civil_quarter": 2, "legacy_phase_reference": "summer"})

    def test_july14_is_never_a_fallback_boundary(self):
        self.assertEqual(adapter.index_containing_date("1180-07-14"), 1)
        with self.assertRaisesRegex(ValueError, "inside an interval"):
            adapter.index_at_boundary("1180-07-14")
        self.assertNotEqual(adapter.date_for_index(1), "1180-07-14")

    def test_half_open_boundary_and_adjacent_days(self):
        cases = {"1180-04-14": 0, "1180-06-30": 0, "1180-07-01": 1,
                 "1180-09-30": 1, "1180-10-01": 2, "1180-12-31": 2,
                 "1181-01-01": 3, "1181-03-31": 3, "1181-04-01": 4}
        for label, expected in cases.items():
            with self.subTest(label=label):
                self.assertEqual(adapter.index_containing_date(label), expected)

    def test_every_supported_boundary_roundtrips(self):
        for index in range(adapter.MAX_BOUNDARY_INDEX + 1):
            label = adapter.date_for_index(index)
            self.assertEqual(adapter.index_at_boundary(label), index)
            self.assertEqual(adapter.index_containing_date(label), index)

    def test_all_boundary_dates_match_independent_quarter_sequence(self):
        index = 0
        for year in range(1180, 10000):
            for month in (1, 4, 7, 10):
                if year == 1180 and month < 4:
                    continue
                expected = "1180-04-14" if index == 0 else f"{year:04d}-{month:02d}-01"
                self.assertEqual(adapter.date_for_index(index), expected)
                index += 1
        self.assertEqual(index, adapter.MAX_BOUNDARY_INDEX + 1)

    def test_every_complete_window_has_independent_expected_day_count(self):
        for index in range(adapter.MAX_BOUNDARY_INDEX):
            window = adapter.window_for_index(index)
            year = int(window["start_inclusive"][:4])
            quarter = window["civil_quarter"]
            expected = 78 if index == 0 else {1: 91 if year % 4 == 0 else 90,
                                            2: 91, 3: 92, 4: 92}[quarter]
            self.assertEqual(window["julian_calendar_days"], expected)
            self.assertEqual(window["end_exclusive"], adapter.date_for_index(index + 1))

    def test_leap_day_is_in_january_to_april_window(self):
        expected = adapter.index_at_boundary("1184-01-01")
        for label in ("1184-02-28", "1184-02-29", "1184-03-01", "1184-03-31"):
            self.assertEqual(adapter.index_containing_date(label), expected)
        self.assertEqual(adapter.index_containing_date("1184-04-01"), expected + 1)
        self.assertEqual(adapter.window_for_index(expected)["julian_calendar_days"], 91)

    def test_julian_centuries_remain_leap_years(self):
        for year in (1200, 1700, 1800, 1900, 2100):
            with self.subTest(year=year):
                jan = adapter.index_at_boundary(f"{year}-01-01")
                self.assertEqual(adapter.index_containing_date(f"{year}-02-29"), jan)
                self.assertEqual(adapter.window_for_index(jan)["julian_calendar_days"], 91)

    def test_nonleap_february29_and_month_overflows_refuse(self):
        for label in ("1181-02-29", "1701-02-29", "1180-02-30", "1180-04-31",
                      "1180-06-31", "1180-09-31", "1180-11-31", "1180-01-00"):
            with self.subTest(label=label), self.assertRaises(ValueError):
                adapter.index_containing_date(label)

    def test_year_rollover_without_changing_april_opening(self):
        self.assertEqual(adapter.window_for_index(2)["end_exclusive"], "1181-01-01")
        self.assertEqual(adapter.window_for_index(3)["end_exclusive"], "1181-04-01")
        self.assertEqual(adapter.window_for_index(4)["end_exclusive"], "1181-07-01")
        self.assertEqual(adapter.date_for_index(0), "1180-04-14")

    def test_legacy_phase_reference_does_not_distinguish_q2_and_q3(self):
        self.assertEqual([adapter.window_for_index(n)["legacy_phase_reference"] for n in range(5)],
                         ["summer", "summer", "winter", "winter", "summer"])

    def test_date_before_opening_refuses(self):
        for label in ("0001-01-01", "1179-12-31", "1180-01-01", "1180-04-01", "1180-04-13"):
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, "precedes"):
                adapter.index_containing_date(label)

    def test_strict_date_shape_types_and_range(self):
        for label in (None, True, 11800414, "", "1180-4-14", "1180-04-14Z",
                      "1180-04-14\n", "1180-04-14T00:00:00", "0000-01-01",
                      "10000-01-01", "1180-00-01", "1180-13-01", "１１８０-04-14"):
            with self.subTest(label=label), self.assertRaises(ValueError):
                adapter.index_containing_date(label)

    def test_strict_adapted_index_types_and_range(self):
        for value in (None, False, True, -1, 1.0, "1", [], adapter.MAX_BOUNDARY_INDEX + 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                adapter.date_for_index(value)

    def test_last_boundary_lookup_and_unrepresentable_next_window(self):
        last = adapter.MAX_BOUNDARY_INDEX
        self.assertEqual(adapter.date_for_index(last), "9999-10-01")
        self.assertEqual(adapter.index_containing_date("9999-12-31"), last)
        self.assertEqual(adapter.window_for_index(last - 1)["end_exclusive"], "9999-10-01")
        with self.assertRaises(ValueError):
            adapter.window_for_index(last)
        with self.assertRaises(ValueError):
            adapter.project_native_turn(last, native_turn_origin=0)

    def test_window_rejects_invalid_index_without_truncation(self):
        for value in (-1, True, "0", 0.0, adapter.MAX_BOUNDARY_INDEX):
            with self.subTest(value=value), self.assertRaises(ValueError):
                adapter.window_for_index(value)

    def test_native_index_and_adapted_index_are_distinct(self):
        for origin in (0, 1, 17, 73, 10**30):
            row = adapter.project_native_turn(origin + 1, native_turn_origin=origin)
            self.assertEqual(row["native_turn_index"], origin + 1)
            self.assertEqual(row["native_turn_origin"], origin)
            self.assertEqual(row["window"]["adapted_turn_index"], 1)
            self.assertEqual(row["window"]["start_inclusive"], "1180-07-01")

    def test_origin_observation_returns_opening_not_an_extra_elapsed_turn(self):
        row = adapter.project_native_turn(73, native_turn_origin=73)
        self.assertEqual(row["window"], adapter.window_for_index(0))

    def test_native_origin_has_no_default(self):
        with self.assertRaises(TypeError):
            adapter.project_native_turn(0)

    def test_native_index_before_origin_refuses(self):
        with self.assertRaisesRegex(ValueError, "precedes"):
            adapter.project_native_turn(72, native_turn_origin=73)

    def test_native_values_reject_bool_float_missing_and_negative(self):
        for value in (None, False, True, -1, "73", 73.0):
            with self.subTest(value=value), self.assertRaises(ValueError):
                adapter.project_native_turn(value, native_turn_origin=0)
            with self.subTest(origin=value), self.assertRaises(ValueError):
                adapter.project_native_turn(73, native_turn_origin=value)

    def test_repeated_projection_has_no_replay_effect_or_mutable_shared_result(self):
        first = adapter.project_native_turn(75, native_turn_origin=73)
        kept = copy.deepcopy(first)
        first["window"]["start_inclusive"] = "tampered caller copy"
        self.assertEqual(adapter.project_native_turn(75, native_turn_origin=73), kept)

    def test_projection_never_claims_native_effects_or_observation_authentication(self):
        for index in range(8):
            row = adapter.project_native_turn(73 + index, native_turn_origin=73)
            self.assertEqual(row["calendar"], "historical_Julian_label_no_conversion")
            self.assertEqual(row["observation_provenance"], "caller_supplied_not_authenticated")
            for field in ("execute", "native_clock_written", "timer_or_age_conversion_applied",
                          "native_save_persistence_verified", "native_season_mapping_verified"):
                self.assertIs(row[field], False)


if __name__ == "__main__":
    unittest.main()
