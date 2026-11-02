"""The reporting status follows fixture/audit observations, not a fixed conflict label."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


q = module("quarter_report", ROOT / "tools/review_campaign_quarters.py")
b = module("start_review", ROOT / "tools/review_campaign_start.py")


class QuarterReportingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "source"
        self.root.mkdir()
        for relative in [b.NATIVE, b.OVERLAY, "runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_events.txt",
                         "tools/build_campaign_candidates.py", "campaigns/scenarios/campaign_1066.json", "campaigns/events/catalogue.json"]:
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            text = json.dumps({"event_ids": []}) if "campaign_1066.json" in relative else "[]" if "catalogue.json" in relative else "; fixture\n"
            path.write_text(text, encoding="utf-8")
        self.plan = Path(self.tmp.name) / "plan.json"
        self.plan.write_text(json.dumps({"calendar_design": {"turns_per_year": 4, "months_per_turn": 3},
            "bookmark_date_proposal": {"date": "1066-01-07"}, "proposed_review_date": "1066-01-07",
            "source_baseline": "8dc1c13dfac785e01655b0983553aa0408410081"}), encoding="utf-8")
        self.overlay = Path(self.tmp.name) / "corrected-overlay.txt"

    def tearDown(self):
        self.tmp.cleanup()

    def fixtures(self, scale):
        text = f"start_date 1180 summer\nend_date 9999 winter\ntimescale {scale}\nfaction england, balanced smith\n"
        for path in [self.root / b.NATIVE, self.root / b.OVERLAY, self.overlay]:
            path.write_text(text, encoding="utf-8")

    def report(self, accept_quarter_audit=True):
        # Explicit supplier stub: this test qualifies the report consumer, not an engine.
        def audit(root, fixture_mode=None):
            self.assertEqual(fixture_mode, "quarterly_4tpy")
            for relative in [b.NATIVE, b.OVERLAY]:
                self.assertEqual(b.native_inventory(Path(root) / relative)["calendar"]["timescale"], "0.25")
            if not accept_quarter_audit:
                raise ValueError("calendar fixture changed or duplicated")
            return {"native_runtime": "not_run"}

        supplier = mock.Mock()
        supplier.audit = audit
        with mock.patch.object(q, "load_planner", return_value=b), mock.patch.object(b, "load_builder", return_value=supplier):
            return q.review(ROOT / "tools/review_campaign_start.py", self.root, self.plan, self.overlay)

    def test_real_current_scale_remains_conflicting(self):
        self.fixtures("0.50")
        report = self.report()
        self.assertEqual(report["status"], "four_turn_design_review")
        self.assertEqual(report["compatibility"], "conflicts_observed")
        self.assertEqual(len(report["conflicts"]), 3)
        self.assertFalse(report["runtime_tested"])

    def test_all_compatible_quarter_fixtures_have_no_false_conflict(self):
        self.fixtures("0.25")
        report = self.report()
        self.assertEqual(report["status"], "four_turn_design_review")
        self.assertEqual(report["compatibility"], "no_conflicts_observed")
        self.assertEqual(report["conflicts"], [])
        self.assertEqual(report["source_builder_calendar_compatibility"]["status"], "accepted_by_source_calendar_audit")
        self.assertFalse(report["runtime_tested"])
        self.assertIsNone(report["native_epoch_mapping"])

    def test_audit_conflict_is_retained_even_when_scales_match(self):
        self.fixtures("0.25")
        report = self.report(False)
        self.assertEqual(report["compatibility"], "conflicts_observed")
        self.assertEqual([item["kind"] for item in report["conflicts"]], ["source_builder_calendar_audit"])


if __name__ == "__main__":
    unittest.main()
