"""Synthetic inventory and annotation regressions for the world-height command."""

from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import review_world_height as world


def digest(label):
    return sha256(label.encode()).hexdigest()


def fixture():
    current = {
        "schema": world.CURRENT_SCHEMA,
        "source_pins": {key: digest(key) for key in world.SOURCE_KEYS},
        "native_pins": {key: digest(key) for key in world.NATIVE_KEYS},
        "run_id": "synthetic-run",
        "seam_ids": ["ridge-central", "ridge-east"],
    }
    census = {
        "schema": world.CENSUS_SCHEMA, "epoch": "current", "frame": world.FRAME,
        "grid": [3400, 1540], "source_pins": dict(current["source_pins"]),
        "rows": [[3, "active", 2], [1, "active", 4], [9, "wasteland", 3], [4, "inactive", 0]],
        "nonregion_pixels": {"sea": 3400 * 1540 - 12, "town": 2, "port": 1,
                             "unregistered_nonreserved": 0, "unregistered_color_count": 0},
        "marker_join": {key: {"missing": 0, "extra": 0} for key in ("town", "port")},
    }
    crosswalk = [
        {"index": 1, "active": True, "wasteland": False},
        {"index": 3, "active": True, "wasteland": False},
        {"index": 9, "active": True, "wasteland": True},
        {"index": 4, "active": False, "wasteland": False},
    ]
    note = {
        "schema": world.ANNOTATION_SCHEMA, "region_id": 1, "claim": "height_qualified",
        "evidence_class": "same_build_native", "build_state": "current_playable",
        "source_pins": dict(current["source_pins"]), "native_pins": dict(current["native_pins"]),
        "census_sha256": digest("census"), "scope": {"kind": "whole", "ordinary_tiles": 4},
        "run_id": current["run_id"], "observation_kind": "ordinary_campaign_movement",
        **{field: digest(field) for field in world.ARTIFACT_FIELDS},
    }
    return current, census, crosswalk, note


class WorldHeightTriageTests(unittest.TestCase):
    def setUp(self):
        self.current, self.census, self.crosswalk, self.note = fixture()

    def triage(self, *notes):
        by_pin = {digest(f"annotation {i}"): n for i, n in enumerate(notes)}
        return world.triage(self.current, self.census, digest("census"),
                            world.expected_states(self.crosswalk), by_pin)

    def test_exact_denominators_and_counts_remain_unverified(self):
        report = self.triage(self.note)
        self.assertEqual(report["ordinary_regions"]["pending_review_ids"], [1, 3])
        self.assertEqual(report["ordinary_regions"]["expected_count"], 2)
        self.assertEqual(report["protected_wasteland"]["expected_count"], 1)
        self.assertEqual(report["inactive_regions"]["expected_count"], 1)
        self.assertEqual(report["inventory"]["per_region_tile_counts_and_extent"], "unverified")
        self.census["rows"][0][2] = 0
        self.census["nonregion_pixels"]["sea"] += 2
        report = self.triage(self.note)
        self.assertEqual(report["ordinary_regions"]["ids_reporting_no_tiles"], [3])
        self.assertEqual(report["ordinary_regions"]["pending_review_ids"], [1, 3])
        self.assertNotIn("qualified_count", report["ordinary_regions"])

    def test_omission_cannot_be_hidden_in_sea(self):
        self.census["rows"].pop(0)
        self.census["nonregion_pixels"]["sea"] += 2
        with self.assertRaisesRegex(ValueError, r"missing=\[3\]"):
            self.triage(self.note)

    def test_protected_and_inactive_ids_and_state_are_independently_checked(self):
        self.census["rows"][2][1] = "active"
        with self.assertRaisesRegex(ValueError, r"state=\[9\]"):
            self.triage()
        self.census["rows"][2][1] = "wasteland"
        self.census["rows"].pop()
        with self.assertRaisesRegex(ValueError, r"missing=\[4\]"):
            self.triage()

    def test_expected_crosswalk_rejects_duplicate_ids(self):
        self.crosswalk.append(dict(self.crosswalk[0]))
        with self.assertRaisesRegex(ValueError, "Duplicate or invalid crosswalk"):
            self.triage()

    def test_seam_hints_never_establish_the_denominator(self):
        for hints in (None, [], ["ridge-east"], ["ridge-central", "ridge-east"]):
            with self.subTest(hints=hints):
                self.current["seam_ids"] = hints
                self.current["seam_inventory_complete"] = True
                seams = self.triage()["seams"]
                self.assertEqual(seams["status"], "inventory_pending")
                self.assertIsNone(seams["required_count"])
        del self.current["seam_ids"]
        self.assertIsNone(self.triage()["seams"]["required_count"])
        self.current["seam_ids"] = ["ridge-east", "ridge-east"]
        with self.assertRaisesRegex(ValueError, "Duplicate seam hints"):
            self.triage()

    def test_empty_unrelated_and_shared_witness_hashes_have_no_effect(self):
        for witness in (digest(""), digest("Unrelated 1180 save/reload note")):
            with self.subTest(witness=witness):
                forged = dict(self.note, **dict.fromkeys(world.ARTIFACT_FIELDS, witness))
                second = dict(forged, region_id=3, scope={"kind": "whole", "ordinary_tiles": 2})
                report = self.triage(forged, second)
                self.assertEqual(report["ordinary_regions"]["pending_review_count"], 2)
                self.assertEqual(report["ordinary_regions"]["pending_review_ids"], [1, 3])
                self.assertEqual(len(report["annotations"]), 2)
                for entry in report["annotations"]:
                    self.assertEqual(entry["status"], "unreviewed_annotation")
                    self.assertEqual(entry["referenced_artifacts"], "unverified")
                    self.assertEqual("references_empty_bytes" in entry["binding_flags"], witness == digest(""))

    def test_runtime_census_and_run_mismatches_are_only_flags(self):
        cases = (
            ({"native_pins": dict(self.note["native_pins"], height_tga=digest("other"))},
             "native_pins_unbound_or_mixed"),
            ({"census_sha256": digest("other census")}, "source_or_census_pin_mismatch"),
            ({"run_id": "other-run"}, "run_id_unbound_or_mixed"),
        )
        for overrides, flag in cases:
            with self.subTest(flag=flag):
                report = self.triage(dict(self.note, **overrides))
                self.assertEqual(report["annotations"][0]["binding_flags"], [flag])
                self.assertEqual(report["ordinary_regions"]["pending_review_count"], 2)

    def test_cli_authenticates_the_fixed_crosswalk_and_refuses_bad_annotations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def write(name, body):
                path = root / name
                path.write_bytes(body)
                return f"{sha256(body).hexdigest()}={path}"

            crosswalk_body = json.dumps(self.crosswalk).encode()
            write("crosswalk.json", crosswalk_body)
            census = write("census.json", json.dumps(self.census).encode())
            note = write("annotation.json", json.dumps(dict(self.note, census_sha256=census.split("=")[0])).encode())
            args = ["--current", write("current.json", json.dumps(self.current).encode()),
                    "--census", census, "--annotation", note]

            def invoke(argv):
                stdout, stderr = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    try:
                        code = world.main(argv)
                    except SystemExit as error:
                        code = error.code
                return code, stdout.getvalue(), stderr.getvalue()

            with patch.multiple(world, CROSSWALK=root / "crosswalk.json",
                                CROSSWALK_SHA256=sha256(crosswalk_body).hexdigest()):
                original = invoke(args)
                self.assertEqual(original[0], 0, original[2])
                self.assertEqual(invoke(args), original)
                for body in (b"", b"ordinary_campaign_movement", b'{"schema":"save-reload","region_id":1}'):
                    refused = invoke(args + ["--annotation", write("bad-note", body)])
                    self.assertEqual(refused[:2], (2, ""))

                write("crosswalk.json", json.dumps(self.crosswalk[1:]).encode())
                refused = invoke(args)
                self.assertEqual(refused[:2], (2, ""))
                self.assertIn("SHA-256 mismatch for crosswalk.json", refused[2])


if __name__ == "__main__":
    unittest.main()
