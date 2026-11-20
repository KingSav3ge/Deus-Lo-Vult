"""Real authoring pins with synthetic provider cases and fail-closed controls."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from probe import BASE, COVERAGE, TARGET, Refused, evaluate, json_doc


class ProviderProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Path(os.environ.get("DLVA_PIP_REPO", ".")).resolve()
        cls.coverage = cls.blob(COVERAGE)
        cls.config = cls.blob("dlva.cfg")
        cls.fixture_path = Path(__file__).with_name("FIXTURE.json")
        cls.fixture_raw = cls.fixture_path.read_bytes()

    @classmethod
    def blob(cls, path):
        return subprocess.check_output(["git", "-C", str(cls.repo), "show", f"{BASE}:{path}"])

    def setUp(self):
        self.fixture = json_doc(self.fixture_raw)
        self.mod_case = self.fixture["cases"][1]["mod_loose"]

    def evaluate_fixture(self):
        return evaluate(self.coverage, self.config, json.dumps(self.fixture).encode())

    def test_exact_static_inputs_distinguish_targeted_candidates(self):
        result = evaluate(self.coverage, self.config, self.fixture_raw)
        self.assertEqual(result["lookup_path"], TARGET)
        self.assertEqual(result["declared_coverage"], {"descriptor_paths": 12, "game_pack": 5, "authored_mod_loose": 7})
        self.assertTrue(result["file_first_configured"])
        self.assertEqual(result["game_pack"]["path"], "packs/data_2.pack")
        self.assertEqual(result["cases"][0]["prospective_provider"], "game_pack")
        self.assertEqual(result["cases"][1]["prospective_provider"], "mod_loose")
        self.assertTrue(all(row["effective_provider"] == "UNOBSERVED" for row in result["cases"]))
        self.assertEqual((result["engine_lookup"], result["rendering"], result["activation"]),
                         ("NOT_RUN", "UNOBSERVED", "HELD"))

    def test_source_config_and_coverage_drift_refused(self):
        with self.assertRaisesRegex(Refused, "coverage matrix pin"):
            evaluate(self.coverage + b"\n", self.config, self.fixture_raw)
        with self.assertRaisesRegex(Refused, "configuration pin"):
            evaluate(self.coverage, self.config.replace(b"file_first = true", b"file_first = false"), self.fixture_raw)

    def test_m2ex_receiver_and_status_drift_refused(self):
        for field in ("m2ex_sha256", "five_member_receiver_output_sha256", "five_member_receiver_status"):
            with self.subTest(field=field):
                self.fixture["context"] = json_doc(self.fixture_raw)["context"]
                self.fixture["context"][field] = "0" * 64
                with self.assertRaisesRegex(Refused, "wrong static MSI candidate"):
                    self.evaluate_fixture()

    def test_wrong_layer_case_and_folder_refused(self):
        for field, value in (("layer", "game_loose"), ("path", TARGET.upper()),
                             ("path", "data/ui/other/pip_catholic.tga")):
            with self.subTest(field=field, value=value):
                self.fixture = json_doc(self.fixture_raw)
                self.fixture["cases"][1]["mod_loose"][field] = value
                with self.assertRaisesRegex(Refused, "wrong mod-loose layer or exact path"):
                    self.evaluate_fixture()

    def test_identical_body_cannot_distinguish_provider(self):
        self.mod_case["body"] = json_doc(self.coverage)["rows"][0]["provider"]["body"]
        with self.assertRaisesRegex(Refused, "does not distinguish"):
            self.evaluate_fixture()

    def test_unobserved_loose_is_not_absence(self):
        self.fixture["cases"][0]["game_loose_state"] = "unobserved"
        with self.assertRaisesRegex(Refused, "does not distinguish"):
            self.evaluate_fixture()

    def test_present_game_loose_refused(self):
        self.fixture["cases"][0]["game_loose_state"] = "present"
        with self.assertRaisesRegex(Refused, "outside the targeted"):
            self.evaluate_fixture()

    def test_missing_or_mislabeled_case_refused(self):
        self.fixture["cases"][1]["name"] = "packed_baseline"
        with self.assertRaisesRegex(Refused, "missing or duplicate targeted case"):
            self.evaluate_fixture()
        self.fixture["cases"].pop()
        with self.assertRaisesRegex(Refused, "expected two targeted"):
            self.evaluate_fixture()

    def test_invalid_body_pin_refused(self):
        self.mod_case["body"]["bytes"] = True
        with self.assertRaisesRegex(Refused, "invalid mod-loose body pin"):
            self.evaluate_fixture()

    def test_synthetic_cannot_be_declared_observed(self):
        self.fixture["evidence"] = "native_observed"
        with self.assertRaisesRegex(Refused, "synthetic prospective"):
            self.evaluate_fixture()

    def test_duplicate_json_key_refused(self):
        duplicated = self.fixture_raw.replace(b'"evidence":', b'"evidence": "synthetic_prospective", "evidence":')
        with self.assertRaisesRegex(Refused, "duplicate JSON key"):
            evaluate(self.coverage, self.config, duplicated)

    def test_cli_returns_no_partial_output_on_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "wrong-target.json"
            self.fixture["lookup_path"] = "data/ui/pips/pip_orthodox.tga"
            fixture.write_text(json.dumps(self.fixture))
            argv = [sys.executable, "-I", "-S", "-B", str(Path(__file__).with_name("probe.py")),
                    "--repo", str(self.repo), "--fixture", str(fixture)]
            result = subprocess.run(argv, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"wrong exact Catholic lookup path", result.stderr)


if __name__ == "__main__":
    unittest.main()
