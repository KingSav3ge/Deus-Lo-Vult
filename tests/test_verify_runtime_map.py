"""Exercise the sealed V3 pixel receipt through the CLI in both Python modes."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
VERIFIER = ROOT / "tools/verify_runtime_map.py"
RECEIPT = "validation/runtime-map-compatibility/changes.json"
REGIONS = "map_regions.tga"
FEATURES = "map_features.tga"


class RuntimeMapReceiptTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        original = self.root / "reference-only/runtime-map-baseline"
        native = self.root / "data/world/maps/base"
        native.mkdir(parents=True)
        original.mkdir(parents=True)
        self.proof = {"maps": {}, "port_selections": [],
                      "town_anchor": {"region": "Fixture", "runtime_city_game_xy": [1, 0]}}
        old_build, current_build = {"native_data": {}}, {"native_data": {}}
        for name in (REGIONS, FEATURES):
            # Non-square raster and last-column pixel distinguish x/y from row/column.
            image = Image.new("RGB", (3, 2), (0, 0, 0))
            image.save(native / name, format="TGA", compression=None)
            current = self.digest(native / name)
            if name == REGIONS:
                image.save(self.root / "map_regions.native.png")
            image.putpixel((2, 1), (0, 0, 255))
            baseline_path = self.root / "baseline.tga"
            image.save(baseline_path, format="TGA", compression=None)
            baseline = self.digest(baseline_path)
            self.proof["maps"][name] = {
                "baseline_sha256": baseline, "current_sha256": current,
                "pixel_changes": [{"image_xy": [2, 1], "before_RGB": [0, 0, 255], "after_RGB": [0, 0, 0]}],
            }
            key = "world/maps/base/" + name
            old_build["native_data"][key] = {"sha256": baseline}
            current_build["native_data"][key] = {"sha256": current}
        self.write_json(original / "CURRENT-BUILD.json", old_build)
        self.write_json(self.root / "CURRENT-BUILD.json", current_build)
        crosswalk = [{"region": "Fixture", "ports_game_xy": [], "city_game_xy": [1, 0]}]
        self.write_json(original / "CURRENT-REGION-CROSSWALK.json", crosswalk)
        self.write_json(self.root / "CURRENT-REGION-CROSSWALK.json", crosswalk)
        scenario = self.root / "data/world/maps/campaign/Ascendance_Editing/descr_strat.txt"
        scenario.parent.mkdir(parents=True)
        scenario.write_bytes(b"synthetic editor fixture\n")
        contract = {"scenario_sha256": self.digest(scenario), "baseline_marker_pins": [],
                    "expected_counts": {}}
        self.write_json(original / "REGION-COUNT-CONTRACT.json", contract)
        current_contract = dict(contract, schema_version=4,
                                expected_counts={"port_markers": 625, "existing_port_markers": 610},
                                runtime_marker_amendments=RECEIPT,
                                original_sealed_contract="reference-only/runtime-map-baseline/REGION-COUNT-CONTRACT.json")
        self.write_json(self.root / "REGION-COUNT-CONTRACT.json", current_contract)

    @staticmethod
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    @staticmethod
    def write_json(path, body):
        path.write_text(json.dumps(body), encoding="utf-8")

    def run_verifier(self, rows, mode):
        proof = copy.deepcopy(self.proof)
        proof["maps"][REGIONS]["pixel_changes"] = rows
        receipt = self.root / RECEIPT
        receipt.parent.mkdir(parents=True, exist_ok=True)
        self.write_json(receipt, proof)
        return subprocess.run([sys.executable, "-B", *mode, str(VERIFIER), "--root", str(self.root)],
                              capture_output=True, text=True, check=False)

    def test_valid_rows_reconstruct_exact_sealed_bytes(self):
        rows = self.proof["maps"][REGIONS]["pixel_changes"]
        for mode in ((), ("-O",)):
            with self.subTest(mode=mode):
                run = self.run_verifier(rows, mode)
                # The tiny fixture satisfies the exact inverses, not the historical canvas/counts.
                self.assertEqual(run.returncode, 1, run.stderr)
                report = json.loads(run.stdout)
                self.assertTrue(report["checks"][REGIONS + "_reconstructs_exact_sealed_source"])
                self.assertTrue(report["checks"][FEATURES + "_reconstructs_exact_sealed_source"])
                self.assertNotIn("diagnostic", report)

    def test_malformed_rows_fail_before_reconstruction_in_both_modes(self):
        row = self.proof["maps"][REGIONS]["pixel_changes"][0]
        cases = (
            ("non-list ledger", {"row": row}, "V3_PIXEL_LEDGER_SHAPE", None, "pixel_changes"),
            ("non-object row", [[]], "V3_PIXEL_ROW_SHAPE", 0, None),
            ("missing coordinate", [{"before_RGB": [0, 0, 255]}], "V3_PIXEL_COORDINATE_SHAPE", 0, "image_xy"),
            ("short coordinate", [dict(row, image_xy=[2])], "V3_PIXEL_COORDINATE_SHAPE", 0, "image_xy"),
            ("boolean coordinate", [dict(row, image_xy=[True, 0])], "V3_PIXEL_COORDINATE_SHAPE", 0, "image_xy"),
            ("negative x", [dict(row, image_xy=[-1, 1])], "V3_PIXEL_COORDINATE_OUT_OF_BOUNDS", 0, "image_xy"),
            ("upper x bound", [dict(row, image_xy=[3, 1])], "V3_PIXEL_COORDINATE_OUT_OF_BOUNDS", 0, "image_xy"),
            ("upper y bound", [dict(row, image_xy=[2, 2])], "V3_PIXEL_COORDINATE_OUT_OF_BOUNDS", 0, "image_xy"),
            ("duplicate", [row, row], "V3_PIXEL_DUPLICATE_COORDINATE", 1, "image_xy"),
            ("invalid before", [dict(row, before_RGB=[0, 0, 256])], "V3_PIXEL_RGB_SHAPE", 0, "before_RGB"),
            ("invalid after", [dict(row, after_RGB=[0, 0, False])], "V3_PIXEL_RGB_SHAPE", 0, "after_RGB"),
            ("wrong postimage", [dict(row, after_RGB=[1, 0, 0])], "V3_PIXEL_POSTIMAGE_MISMATCH", 0, "after_RGB"),
        )
        for label, rows, code, index, field in cases:
            for mode in ((), ("-O",)):
                with self.subTest(label=label, mode=mode):
                    run = self.run_verifier(rows, mode)
                    self.assertEqual(run.returncode, 1, run.stderr)
                    self.assertEqual(run.stderr, "")
                    report = json.loads(run.stdout)
                    self.assertEqual(report["status"], "FAIL")
                    self.assertFalse(report["runtime_playability_verified"])
                    self.assertNotIn(REGIONS + "_reconstructs_exact_sealed_source", report["checks"])
                    actual = report["diagnostic"]
                    self.assertEqual(actual["code"], code)
                    self.assertEqual(actual["map"], REGIONS)
                    self.assertEqual(actual["receipt"], RECEIPT)
                    self.assertEqual(actual.get("row_index"), index)
                    self.assertEqual(actual.get("field"), field)


if __name__ == "__main__":
    unittest.main()
