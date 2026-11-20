"""Synthetic controls and exact source joins for the Stuttgart discriminator."""

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import discriminator as solver


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EXAMPLE = HERE / "SYNTHETIC-EXAMPLE.json"
TARGET_A = F("522.1875")
TARGET_C = F("484.88836669921875")
TARGETS = {
    "direct_node": (TARGET_A, TARGET_C),
    "equal_nine_mean": ((TARGET_A + 8 * TARGET_C) / 9, TARGET_C),
    "four_corners_mean": (TARGET_C, TARGET_C),
}


def fixed(value):
    return [str(value), str(value)]


def example():
    return json.loads(EXAMPLE.read_bytes())


def broad_rough(doc):
    for row in doc["phases"]:
        for site in solver.ROUGH:
            row["intervals"][site] = ["-1000", "2000"]


class DiscriminatorTests(unittest.TestCase):
    def test_exact_stuttgart_stencils_and_raw_deltas(self):
        witness_path = ROOT / "validation/alpha14-cycle5-interior-height-v1/interior-witness.json"
        witness_bytes = witness_path.read_bytes()
        self.assertEqual(sha256(witness_bytes).hexdigest(),
                         "9c216afe31b3f4e7b542c8211f034418803d2a5a271bfa820d8c93303b95060a")
        witness = json.loads(witness_bytes)
        a_words = [word for row in witness["a_heights_hex"] for word in row]
        contract = json.loads(
            (ROOT / "integration/cycle7-height-runtime-evidence-v1/CONTRACT.json").read_bytes())
        operation = contract["operation"]
        self.assertEqual(operation, {"before_hex": "008c0244", "after_hex": "b671f243", "offset": 59079896})
        self.assertEqual(a_words[4], operation["before_hex"])
        c_words = a_words[:4] + [operation["after_hex"]] + a_words[5:]
        for words, expected in ((a_words, solver.A_STENCIL), (c_words, solver.C_STENCIL)):
            self.assertEqual(tuple(F(struct.unpack("<f", bytes.fromhex(word))[0]) for word in words),
                             expected)
        self.assertEqual({name: F(delta) for name, delta in solver.result(example())["raw_deltas"].items()},
                         {"direct_node": F("-37.29913330078125"),
                          "equal_nine_mean": F("-4.14434814453125"), "four_corners_mean": F(0)})

    def test_quantized_example_admits_known_affine_map_and_only_mean_nine(self):
        doc = example()
        result = solver.result(doc)
        self.assertEqual(result["status"], "DISCRIMINATED")
        self.assertEqual(list(result["compatible"]), ["equal_nine_mean"])
        fit = result["compatible"]["equal_nine_mean"]
        low, high = map(F, fit["gain_interval"])
        self.assertLessEqual(low, F(3, 2))
        self.assertGreaterEqual(high, F(3, 2))
        a, c = TARGETS["equal_nine_mean"]
        gain = F(fit["example_fit"]["gain"])
        bias = F(fit["example_fit"]["bias"])
        raw_controls = {"flat_1": F(100), "flat_2": F(900), "rough_1": F(40), "rough_2": F(530, 9)}
        for row in doc["phases"]:
            raw = raw_controls | {"stuttgart": c if row["phase"] == "C" else a}
            for site, expected in raw.items():
                with self.subTest(site=site, phase=row["phase"]):
                    lower, upper = map(F, row["intervals"][site])
                    self.assertLessEqual(lower, gain * expected + bias)
                    self.assertGreaterEqual(upper, gain * expected + bias)
        self.assertFalse(result["execution_authorized"])
        self.assertEqual(result["native"], "NOT_RUN")

    def test_positive_affine_transform_and_target_discriminate_each_model(self):
        for model, (a, c) in TARGETS.items():
            with self.subTest(model=model):
                doc = example()
                broad_rough(doc)
                for row in doc["phases"]:
                    row["intervals"]["stuttgart"] = fixed(F(3, 2) * (c if row["phase"] == "C" else a) + 8)
                result = solver.result(doc)
                self.assertEqual(result["rough_compatible"], list(TARGETS))
                self.assertEqual(result["status"], "DISCRIMINATED")
                self.assertEqual(list(result["compatible"]), [model])

    def test_wide_bins_keep_multiple_models_ambiguous(self):
        doc = example()
        broad_rough(doc)
        for row in doc["phases"]:
            row["intervals"]["stuttgart"] = ["700", "900"]
        result = solver.result(doc)
        self.assertEqual(result["status"], "AMBIGUOUS")
        self.assertEqual(list(result["compatible"]), sorted(TARGETS, key=solver.NAMES.index))
        self.assertFalse(result["execution_authorized"])

    def test_each_rough_site_fitting_separately_does_not_make_shared_fit(self):
        doc = example()
        doc["flat_anchors"] = {"flat_1": "0", "flat_2": "10"}
        doc["rough_controls"]["rough_1"][1][1] = "2"
        doc["rough_controls"]["rough_2"][1][1] = "4"
        for row in doc["phases"]:
            row["intervals"].update(flat_1=fixed(0), flat_2=["10", "20"],
                                    rough_1=fixed(2), rough_2=fixed(8))
        # The first direct-node rough value needs gain 1 and the second needs gain 2.
        result = solver.result(doc)
        self.assertEqual(result["status"], "INCONSISTENT")
        self.assertNotIn("direct_node", result["rough_compatible"])

    def test_each_phase_fitting_separately_does_not_make_shared_fit(self):
        doc = example()
        doc["flat_anchors"] = {"flat_1": "0", "flat_2": "10"}
        broad_rough(doc)
        for row in doc["phases"]:
            row["intervals"].update(flat_1=fixed(0), flat_2=["10", "20"])
            row["intervals"]["stuttgart"] = fixed(2 * TARGET_C if row["phase"] == "C" else TARGET_A)
        result = solver.result(doc)
        self.assertEqual(result["rough_compatible"], list(TARGETS))
        self.assertEqual(result["status"], "INCONSISTENT")
        self.assertFalse(result["compatible"])

    def test_disjoint_recovery_and_control_windows_are_insufficient(self):
        for site in ("stuttgart", "flat_1", "rough_2"):
            with self.subTest(site=site):
                doc = example()
                doc["phases"][2]["intervals"][site] = ["0", "0"]
                output = solver.result(doc)
                self.assertEqual(output["status"], "INSUFFICIENT")
                self.assertEqual(output["reason"], f"UNCHANGED_SAMPLE_INTERVALS_DISJOINT:{site}")

    def test_intersecting_quantized_windows_can_touch_at_endpoint(self):
        doc = example()
        for row in doc["phases"]:
            row["intervals"]["flat_1"] = ["157", "159"]
        doc["phases"][2]["intervals"]["flat_1"] = ["159", "160"]
        self.assertNotEqual(solver.result(doc)["status"], "INSUFFICIENT")
        self.assertEqual(solver.overlap([(F(157), F(159)), (F(159), F(160))], "flat_1"),
                         (F(159), F(159)))

    def test_non_distinct_or_unresolved_calibration_is_insufficient(self):
        for kind in ("same_height", "overlapping_bins", "reversed_bins", "missing_anchor"):
            with self.subTest(kind=kind):
                doc = example()
                if kind == "same_height":
                    doc["flat_anchors"]["flat_2"] = doc["flat_anchors"]["flat_1"]
                elif kind == "missing_anchor":
                    del doc["flat_anchors"]["flat_2"]
                else:
                    for row in doc["phases"]:
                        row["intervals"]["flat_2"] = ["0", "200"] if kind == "overlapping_bins" else ["0", "1"]
                self.assertEqual(solver.result(doc)["status"], "INSUFFICIENT")

    def test_missing_reordered_wrong_shape_and_native_inputs_are_refused(self):
        for kind in ("missing_phase", "reordered", "missing_interval", "float_input", "native", "flat_rough"):
            with self.subTest(kind=kind):
                doc = example()
                if kind == "missing_phase":
                    doc["phases"].pop()
                elif kind == "reordered":
                    doc["phases"].reverse()
                elif kind == "missing_interval":
                    del doc["phases"][1]["intervals"]["rough_1"]
                elif kind == "float_input":
                    doc["phases"][1]["intervals"]["stuttgart"][0] = 1.2
                elif kind == "native":
                    doc["evidence"] = "INDEPENDENT_NATIVE_CAPTURE"
                else:
                    doc["rough_controls"]["rough_1"] = [["0"] * 3 for _ in range(3)]
                output = solver.result(doc)
                self.assertEqual(output["status"], "INSUFFICIENT")
                self.assertFalse(output["execution_authorized"])

    def test_cli_limits_and_native_gate(self):
        command = [sys.executable, "-I", "-S", "-B", HERE / "discriminator.py"]
        passed = subprocess.run([*command, EXAMPLE], capture_output=True, check=False)
        self.assertEqual(passed.returncode, 0, passed.stderr)
        self.assertEqual(json.loads(passed.stdout), solver.result(example()))
        with TemporaryDirectory() as tmp:
            invalid = Path(tmp) / "invalid.json"
            for body, reason in ((b'{"x":1,"x":2}', "DUPLICATE_JSON_KEY"),
                                 (b'\xff', "UNREADABLE_FIXTURE"),
                                 (b' ' * (solver.MAX_INPUT_BYTES + 1), "INPUT_TOO_LARGE")):
                with self.subTest(reason=reason):
                    invalid.write_bytes(body)
                    held = subprocess.run([*command, invalid], capture_output=True, check=False)
                    self.assertEqual(held.returncode, 2, held.stderr)
                    output = json.loads(held.stdout)
                    self.assertEqual(output["reason"], reason)
                    self.assertEqual(output["native"], "NOT_RUN")


if __name__ == "__main__":
    unittest.main()
