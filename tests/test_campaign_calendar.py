"""Quarterly calendar math, legacy modes and non-installing builder integration."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

import test_campaign_candidates as base

ROOT = Path(__file__).resolve().parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


c = module("calendar_math", ROOT / "tools/campaign_calendar.py")
a = module("calendar_auditor", ROOT / "tools/audit_campaign_build.py")
POLICY = json.loads((ROOT / "config/campaign-calendar.json").read_text(encoding="utf-8"))


def event(lo, hi=None, precision="day"):
    return {"id": "CE-CALENDAR-TEST", "date": {"earliest": lo, "latest": hi or lo,
            "precision": precision, "calendar": c.CALENDAR}}


class CalendarMathTests(unittest.TestCase):
    def test_quarter_year_rollover(self):
        self.assertEqual([c.turn_date("1066-01-07", n) for n in range(5)],
                         ["1066-01-07", "1066-04-07", "1066-07-07", "1066-10-07", "1067-01-07"])

    def test_arbitrary_bookmark_month_rollover(self):
        self.assertEqual(c.turn_date("1415-11-25", 1), "1416-02-25")
        self.assertEqual(c.turn_date("1415-11-25", 4), "1416-11-25")

    def test_month_end_anchor_recovers_original_day(self):
        self.assertEqual([c.turn_date("1066-01-31", n) for n in range(5)],
                         ["1066-01-31", "1066-04-30", "1066-07-31", "1066-10-31", "1067-01-31"])

    def test_julian_century_leap_and_next_year(self):
        self.assertEqual(c.date_label("1100-02-29"), "1100-02-29")
        self.assertEqual(c.turn_date("1100-02-29", 4), "1101-02-28")
        self.assertEqual(c.turn_date("1100-02-29", 16), "1104-02-29")
        with self.assertRaises(ValueError):
            c.date_label("1101-02-29")

    def test_negative_and_boolean_indices_rejected(self):
        for value in [-1, True, 1.0]:
            with self.assertRaises(ValueError):
                c.turn_date("1066-01-07", value)

    def test_no_unsupported_calendar_overflow(self):
        with self.assertRaisesRegex(ValueError, "exceeds"):
            c.turn_date("9999-01-07", 4)

    def test_legacy_and_annual_modes(self):
        self.assertEqual(c.turn_date("1066-01-07", 1, "legacy_2tpy"), "1066-07-07")
        self.assertEqual(c.turn_date("1066-01-07", 1, "annual_1tpy"), "1067-01-07")

    def test_turn_boundary_is_end_exclusive(self):
        self.assertEqual(c.turn_index("1066-01-07", "1066-04-06"), 0)
        self.assertEqual(c.turn_index("1066-01-07", "1066-04-07"), 1)
        self.assertEqual(c.turn_index("1066-01-07", "1067-01-07"), 4)
        self.assertIsNone(c.turn_index("1066-01-07", "1066-01-06"))

    def test_month_end_inverse_index(self):
        self.assertEqual(c.turn_index("1066-01-31", "1066-04-29"), 0)
        self.assertEqual(c.turn_index("1066-01-31", "1066-04-30"), 1)

    def test_source_event_precision_not_rounded(self):
        row = c.event_review(event("1066-04-01", "1066-04-30", "month"), "1066-01-07")
        self.assertEqual((row["source_earliest"], row["source_latest"], row["source_precision"]),
                         ("1066-04-01", "1066-04-30", "month"))
        self.assertEqual((row["possible_first_turn"], row["possible_last_turn"]), (0, 1))
        self.assertEqual(row["status"], "spans_turn_windows_review")
        self.assertFalse(row["execute"])

    def test_hastings_fourth_turn_context_only(self):
        row = c.event_review(event("1066-10-14"), "1066-01-07")
        self.assertEqual((row["possible_first_turn"], row["possible_last_turn"]), (3, 3))
        self.assertFalse(row["execute"])

    def test_prestart_and_onstart_are_not_queued(self):
        before = c.event_review(event("1066-01-06"), "1066-01-07")
        same = c.event_review(event("1066-01-07"), "1066-01-07")
        self.assertEqual(before["status"], "pre_start_context_only")
        self.assertIsNone(before["possible_first_turn"])
        self.assertEqual(same["status"], "at_start_review_only")
        self.assertFalse(same["execute"])

    def test_source_interval_overlapping_start_stays_uncertain(self):
        row = c.event_review(event("1066-01-01", "1066-04-10", "range"), "1066-01-07")
        self.assertEqual(row["status"], "overlaps_start_uncertain")
        self.assertEqual((row["possible_first_turn"], row["possible_last_turn"]), (0, 1))

    def test_unresolved_bookmark_has_no_epoch_or_windows(self):
        row = c.plan("campaign_1415", None, [event("1415-10-25")], POLICY)
        self.assertEqual(row["date_status"], "start_unresolved")
        self.assertEqual(row["first_year_windows"], [])
        self.assertEqual(row["event_windows"][0]["status"], "start_unresolved")

    def test_two_phase_adapter_does_not_toggle_each_quarter(self):
        rows = [c.phase_snapshot("1066-01-07", n) for n in range(5)]
        self.assertEqual([r["desired_dlv_values"]["season_counter"] for r in rows], [0, 1, 1, 0, 0])
        self.assertEqual([r["transition_from_previous"] for r in rows], [False, True, False, True, False])
        self.assertTrue(rows[0]["initial_phase_is_context"])

    def test_native_binary_codes_are_not_dlv_counter_codes(self):
        rows = [c.phase_snapshot("1066-01-07", n) for n in range(4)]
        self.assertEqual([r["native_season_reference_code"] for r in rows], [1, 0, 0, 1])
        self.assertTrue(all(not r["native_season_written"] for r in rows))

    def test_features_contract_matches_the_clock_without_installing_writers(self):
        contract = json.loads((ROOT / "config/campaign-calendar-features-contract.json").read_text(encoding="utf-8"))
        self.assertEqual(contract["phase_policy"]["id"], POLICY["phase_policy"])
        for n, expected in enumerate(contract["phase_policy"]["rows"]):
            actual = c.phase_snapshot("1066-01-07", n)
            self.assertEqual(actual["desired_dlv_values"]["season_counter"], expected["season_counter"])
            self.assertEqual(actual["desired_dlv_values"]["kivals_summer"], expected["kivals_summer"])
            self.assertEqual(actual["desired_dlv_values"]["kivals_winter"], expected["kivals_winter"])
            self.assertEqual(actual["native_season_reference_code"], expected["native_season_reference_code"])
        self.assertEqual(contract["writer_contract"]["native_writers_installed"], [])
        self.assertFalse(contract["native_gate"]["activation_allowed"])

    def test_measured_global_origin_and_repeated_observation(self):
        first = c.snapshot_from_global_turn("1066-01-07", 21, 17)
        self.assertEqual(first["historical_start"], "1067-01-07")
        self.assertEqual(first, c.snapshot_from_global_turn("1066-01-07", 21, 17))
        with self.assertRaises(ValueError):
            c.snapshot_from_global_turn("1066-01-07", 16, 17)

    def test_policy_cannot_certify_native_runtime(self):
        changed = dict(POLICY, runtime_verified=True)
        with self.assertRaisesRegex(ValueError, "runtime claim"):
            c.validate_policy(changed)

    def test_policy_bool_is_not_schema_version(self):
        changed = dict(POLICY, schema_version=True)
        with self.assertRaises(ValueError):
            c.validate_policy(changed)


class CalendarBuilderTests(unittest.TestCase):
    def setUp(self):
        base.CampaignTests.setUp(self)
        for relative in ["config/campaign-calendar.json", "tools/campaign_calendar.py"]:
            shutil.copyfile(ROOT / relative, self.root / relative)

    tearDown = base.CampaignTests.tearDown

    def change_policy(self, **values):
        path = self.root / "config/campaign-calendar.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data.update(values)
        path.write_text(json.dumps(data), encoding="utf-8")

    def change_scale(self, value, both=True):
        for relative in [base.b.NATIVE, base.b.OVERLAY + "descr_strat.txt"][:2 if both else 1]:
            path = self.root / relative
            path.write_text(path.read_text(encoding="utf-8").replace("timescale 0.50", "timescale " + value), encoding="utf-8")

    def test_new_policy_selects_four_turns_without_changing_fixture(self):
        _, _, engine = base.b.load_validate(self.root)
        self.assertEqual(engine["observed_timescale"], "0.50")
        self.assertEqual(engine["selected_calendar"]["turns_per_year"], 4)
        self.assertFalse(engine["fixture_matches_selected_calendar"])
        self.assertTrue(engine["native_adapter_blocked"])

    def test_explicit_quarter_fixture_is_accepted(self):
        self.change_policy(fixture_mode="quarterly_4tpy")
        self.change_scale("0.25")
        _, _, engine = base.b.load_validate(self.root)
        self.assertTrue(engine["fixture_matches_selected_calendar"])
        self.assertEqual(engine["observed_timescale"], "0.25")
        self.assertEqual(engine["native_runtime"], "not_run")

    def test_changed_fixture_without_declared_mode_rejected(self):
        self.change_scale("0.25")
        with self.assertRaisesRegex(ValueError, "calendar fixture"):
            base.b.load_validate(self.root)

    def test_mixed_fixture_modes_rejected(self):
        self.change_policy(fixture_mode="quarterly_4tpy")
        self.change_scale("0.25", both=False)
        with self.assertRaisesRegex(ValueError, "calendar fixture"):
            base.b.load_validate(self.root)

    def test_annual_and_legacy_modes_are_explicit(self):
        self.change_policy(selected_mode="annual_1tpy", fixture_mode="annual_1tpy")
        self.change_scale("1.00")
        preview = base.b.calendar_preview(self.root, "campaign_1066", "1066-01-07")
        self.assertEqual(len(preview["calendar"]["first_year_windows"]), 1)

    def test_absent_policy_preserves_old_workflow_and36inputs(self):
        (self.root / "config/campaign-calendar.json").unlink()
        (self.root / "tools/campaign_calendar.py").unlink()
        output = Path(self.tmp.name) / "legacy"
        base.b.build(self.root, output)
        self.assertEqual(a.verify(self.root, output), {"inputs": 36, "outputs": 9})
        self.assertNotIn("calendar_contract", base.b.read(output, "BUILD.json"))

    def test_quarter_build_and_independent38input_receipt(self):
        output = Path(self.tmp.name) / "quarter"
        self.assertEqual(base.b.build(self.root, output), (9, 22))
        self.assertEqual(a.verify(self.root, output), {"inputs": 38, "outputs": 9})
        for path in output.glob("campaign_*/scenario-inputs.json"):
            row = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(row["review_calendar"]["turns_per_year"], 4)
            self.assertIsNone(row["scenario"]["exact_start_date"])
            self.assertTrue(all(v is None for v in row["scenario"]["starting_state"].values()))
            self.assertFalse(row["scenario"]["native_ready"])

    def test_exact_review_proposal_does_not_select_bookmark_date(self):
        path = self.root / "config/campaign-bookmarks.json"
        before = path.read_bytes()
        preview = base.b.calendar_preview(self.root, "campaign_1066", "1066-01-07")
        self.assertIsNone(preview["official_start_date"])
        self.assertEqual(preview["calendar"]["event_windows"][0]["possible_first_turn"], 3)
        self.assertEqual(path.read_bytes(), before)

    def test_wrong_year_and_superseded1428_rejected(self):
        for bookmark, date in [("campaign_1066", "1096-01-07"), ("campaign_1415", "1428-01-07"), ("campaign_1428", "1428-01-07")]:
            with self.assertRaises(ValueError):
                base.b.calendar_preview(self.root, bookmark, date)

    def test_invalid_bookmark_day_rejected(self):
        with self.assertRaises(ValueError):
            base.b.calendar_preview(self.root, "campaign_1066", "1066-02-29")

    def test_configured_bookmark_date_used_without_proposal(self):
        for relative in ["config/campaign-bookmarks.json", "campaigns/scenarios/campaign_1066.json"]:
            path = self.root / relative
            data = json.loads(path.read_text(encoding="utf-8"))
            (data["selected_bookmarks"][0] if "selected_bookmarks" in data else data)["exact_start_date"] = "1066-01-07"
            path.write_text(json.dumps(data), encoding="utf-8")
        preview = base.b.calendar_preview(self.root, "campaign_1066")
        self.assertEqual(preview["calendar"]["date_origin"], "official_start")
        self.assertEqual(preview["calendar"]["historical_start"], "1066-01-07")

    def test_missing_calendar_module_is_not_silent_fallback(self):
        (self.root / "tools/campaign_calendar.py").unlink()
        with self.assertRaisesRegex(ValueError, "requires"):
            base.b.load_validate(self.root)

    def test_missing_policy_input_in_receipt_rejected(self):
        output = Path(self.tmp.name) / "out"
        base.b.build(self.root, output)
        record = base.b.read(output, "BUILD.json")
        del record["inputs"]["tools/campaign_calendar.py"]
        (output / "BUILD.json").write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "input inventory"):
            a.verify(self.root, output)

    def test_calendar_receipt_policy_cannot_disagree(self):
        output = Path(self.tmp.name) / "out"
        base.b.build(self.root, output)
        record = base.b.read(output, "BUILD.json")
        record["calendar_contract"]["selected_mode"] = "legacy_2tpy"
        (output / "BUILD.json").write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "calendar contract"):
            a.verify(self.root, output)

    def test_cli_preview_keeps_calendar_inert(self):
        result = subprocess.run([sys.executable, "-B", str(self.root / "tools/build_campaign_candidates.py"),
            "--root", str(self.root), "--review-bookmark", "campaign_1066", "--review-date", "1066-01-07"],
            capture_output=True, text=True, encoding="utf-8", timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        row = json.loads(result.stdout)
        self.assertIsNone(row["calendar"]["native_adapter"])
        self.assertFalse(row["calendar"]["event_windows"][0]["execute"])

    def test_integrated_reporting_all_quarter_fixtures_compatible(self):
        if not (ROOT / "tools/review_campaign_quarters.py").is_file():
            self.skipTest("cross-patch reporting test requires the separately supplied reporting successor")
        q = module("integrated_quarter_report", ROOT / "tools/review_campaign_quarters.py")
        self.change_policy(fixture_mode="quarterly_4tpy")
        self.change_scale("0.25")
        plan = Path(self.tmp.name) / "plan.json"
        plan.write_text(json.dumps({"calendar_design": {"turns_per_year": 4, "months_per_turn": 3},
            "bookmark_date_proposal": {"date": "1066-01-07"}, "proposed_review_date": "1066-01-07",
            "source_baseline": "8dc1c13dfac785e01655b0983553aa0408410081"}), encoding="utf-8")
        result = q.review(ROOT / "tools/review_campaign_start.py", self.root, plan, self.root / (base.b.OVERLAY + "descr_strat.txt"))
        self.assertEqual(result["compatibility"], "no_conflicts_observed")
        self.assertEqual(result["conflicts"], [])
        self.assertFalse(result["runtime_tested"])


if __name__ == "__main__":
    unittest.main()
