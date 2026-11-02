"""Calendar-dependent starting-state reports retain every selected input hash."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "campaign_start_calendar_readset", ROOT / "tools/review_campaign_start.py")
b = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(b)
CALENDAR_INPUTS = {"config/campaign-calendar.json", "tools/campaign_calendar.py"}


class CalendarReadsetTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "source"
        self.root.mkdir()
        for relative in ["campaigns/scenarios", "campaigns/events", "campaigns/research"]:
            shutil.copytree(ROOT / relative, self.root / relative)
        for relative in ["config/campaign-bookmarks.json",
                         "historical-registry/faction-registry.json",
                         "CURRENT-REGION-CROSSWALK.json",
                         "tools/build_campaign_candidates.py", b.NATIVE, b.OVERLAY,
                         "runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_events.txt",
                         *sorted(CALENDAR_INPUTS)]:
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
        self.plan = ROOT / "campaigns/start-plans/1066-english-pilot-02.json"

    def tearDown(self):
        self.temporary.cleanup()

    def review(self):
        return b.review(self.root, self.plan)[0]

    def test_selected_calendar_inputs_are_recorded_without_native_promotion(self):
        report = self.review()
        self.assertEqual(len(report["input_sha256"]), 45)
        for relative in CALENDAR_INPUTS:
            self.assertEqual(report["input_sha256"][relative], b.sha(self.root / relative))
        self.assertEqual(report["calendar_audit"]["selected_calendar"]["turns_per_year"], 4)
        self.assertEqual(report["calendar_audit"]["observed_timescale"], "0.50")
        self.assertTrue(report["calendar_audit"]["native_adapter_blocked"])
        self.assertEqual(report["coverage"]["official_starting_fields_null"], 54)
        self.assertFalse(report["native_ready"])
        self.assertEqual(report["native_files_generated"], 0)

    def test_absent_policy_keeps_legacy_readset_even_if_unused_module_remains(self):
        (self.root / "config/campaign-calendar.json").unlink()
        report = self.review()
        self.assertEqual(len(report["input_sha256"]), 43)
        self.assertTrue(CALENDAR_INPUTS.isdisjoint(report["input_sha256"]))
        self.assertNotIn("calendar_contract", report["calendar_audit"])
        self.assertEqual(report["calendar_audit"]["observed_timescale"], "0.50")

    def test_changed_policy_and_model_bytes_get_fresh_fingerprints(self):
        before = self.review()
        policy_path = self.root / "config/campaign-calendar.json"
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
        policy["id"] += "-REVIEW"
        policy_path.write_text(json.dumps(policy) + "\n", encoding="utf-8")
        policy_changed = self.review()
        self.assertNotEqual(before["input_sha256"]["config/campaign-calendar.json"],
                            policy_changed["input_sha256"]["config/campaign-calendar.json"])
        self.assertEqual(policy_changed["input_sha256"]["config/campaign-calendar.json"],
                         b.sha(policy_path))
        model_path = self.root / "tools/campaign_calendar.py"
        with model_path.open("a", encoding="utf-8") as stream:
            stream.write("\n# Readset regression: distinct source bytes, unchanged behavior.\n")
        model_changed = self.review()
        self.assertNotEqual(policy_changed["input_sha256"]["tools/campaign_calendar.py"],
                            model_changed["input_sha256"]["tools/campaign_calendar.py"])
        self.assertEqual(model_changed["input_sha256"]["tools/campaign_calendar.py"],
                         b.sha(model_path))
        self.assertEqual(len(model_changed["input_sha256"]), 45)


if __name__ == "__main__":
    unittest.main()
