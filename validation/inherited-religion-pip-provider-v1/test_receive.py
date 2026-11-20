"""Synthetic receiver controls using the pinned historical JSON, never icon bytes."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from receive import BASE, KEYS, Refusal, receive


REFERENCE_PATH = "reports/dlva-cycle1/DLVA-FIVE-INHERITED-RELIGION-PIPS-EVIDENCE.json"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class ReceiverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2]
        cls.reference = Path(os.environ.get("DLVA_PIP_REFERENCE", root / REFERENCE_PATH)).read_bytes()
        cls.historical = {
            key: (path, {"bytes": count, "sha256": sha})
            for key, _, path, count, sha in json.loads(cls.reference)["pips"]
        }

    def setUp(self):
        self.receipt = {
            "schema": "dlva.assets.inherited-pip-provider-receipt/1",
            "review_base": dict(BASE),
            "kind": "synthetic",
            "context": {"receiver_sha256": "a" * 64, "config_sha256": "b" * 64},
            "rows": {},
        }
        for key, (path, _) in self.historical.items():
            self.receipt["rows"][key] = {
                "lookup_path": path,
                "game_loose": {"state": "absent", "body": None},
                "mod_loose": {"state": "unobserved", "body": None},
                "packed_candidates": [],
            }

    def candidate(self, key, layer="game", pack_path="packs/data_0.pack"):
        path, body_pin = self.historical[key]
        return {
            "layer": layer,
            "pack_path": pack_path,
            "pack_pin": {"bytes": 8000, "sha256": "c" * 64},
            "index_record_pin": {"bytes": 96, "sha256": "d" * 64},
            "member_path": path,
            "member_pin": dict(body_pin),
        }

    def accept(self):
        raw = json.dumps(self.receipt).encode()
        return receive(self.reference, raw, digest(raw))

    def test_empty_records_prove_neither_absence_nor_priority(self):
        result = self.accept()
        self.assertEqual(set(result["rows"]), set(KEYS))
        self.assertEqual(result["status"], "SYNTHETIC_ONLY")
        self.assertEqual(result["rendering"], "UNOBSERVED")
        self.assertEqual(result["preview"], "HELD")
        for row in result["rows"].values():
            self.assertEqual(row["packed_comparison"], "NO_PACK_MEMBER_EVIDENCE")
            self.assertEqual(row["effective_provider"], "UNPROVEN")
            self.assertEqual(row["loose_readback"]["game"]["state"], "absent")
            self.assertEqual(row["loose_readback"]["mod"]["state"], "unobserved")

    def test_all_five_exact_member_metadata_joins(self):
        for key in KEYS:
            self.receipt["rows"][key]["packed_candidates"].append(self.candidate(key))
        result = self.accept()
        for row in result["rows"].values():
            self.assertEqual(row["packed_comparison"], "PACK_MEMBER_METADATA_MATCHES_HISTORICAL_PIN")
        self.assertEqual(result["native_lookup"], "UNPROVEN")

    def test_different_member_metadata_and_present_loose_are_reported(self):
        row = self.receipt["rows"]["heretic"]
        candidate = self.candidate("heretic")
        candidate["member_pin"]["bytes"] += 1
        row["packed_candidates"].append(candidate)
        row["mod_loose"] = {"state": "present", "body": self.historical["heretic"][1]}
        self.receipt["kind"] = "supplied_metadata"
        result = self.accept()
        self.assertEqual(result["status"], "SUPPLIED_METADATA_JOIN_ONLY")
        result_row = result["rows"]["heretic"]
        self.assertEqual(result_row["packed_comparison"], "PACK_MEMBER_METADATA_DIFFERS_FROM_HISTORICAL_PIN")
        self.assertTrue(result_row["loose_readback"]["mod"]["matches_historical_body_pin"])
        self.assertEqual(result_row["effective_provider"], "UNPROVEN")

    def test_competing_layers_do_not_select_precedence(self):
        choices = self.receipt["rows"]["catholic"]["packed_candidates"]
        choices.extend([self.candidate("catholic"), self.candidate("catholic", layer="mod")])
        row = self.accept()["rows"]["catholic"]
        self.assertEqual(row["packed_comparison"], "MULTIPLE_PACK_MEMBER_CANDIDATES")
        self.assertEqual(row["effective_provider"], "UNPROVEN")
        self.assertEqual(len(row["packed_candidates"]), 2)

    def test_stale_base_or_partial_rows_refused(self):
        self.receipt["review_base"]["tree"] = "0" * 40
        with self.assertRaises(Refusal):
            self.accept()
        self.receipt["review_base"] = BASE
        del self.receipt["rows"]["orthodox"]
        with self.assertRaises(Refusal):
            self.accept()

    def test_file_case_wrong_religion_and_traversal_refused(self):
        row = self.receipt["rows"]["catholic"]
        bad_cases = [
            ("member_path", self.historical["catholic"][0].upper()),
            ("member_path", self.historical["orthodox"][0]),
            ("pack_path", "packs/../data_0.pack"),
            ("pack_path", "/packs/data_0.pack"),
        ]
        for field, value in bad_cases:
            with self.subTest(field=field, value=value):
                candidate = self.candidate("catholic")
                candidate[field] = value
                row["packed_candidates"] = [candidate]
                with self.assertRaises(Refusal):
                    self.accept()
        row["packed_candidates"] = []
        row["lookup_path"] = self.historical["catholic"][0].upper()
        with self.assertRaises(Refusal):
            self.accept()

    def test_duplicate_candidates_and_container_drift_refused(self):
        row = self.receipt["rows"]["islam"]
        first = self.candidate("islam")
        row["packed_candidates"] = [first, copy.deepcopy(first)]
        with self.assertRaises(Refusal):
            self.accept()
        row["packed_candidates"] = [first]
        other = self.receipt["rows"]["pagan"]
        other["packed_candidates"] = [self.candidate("pagan", pack_path="packs/DATA_0.pack")]
        with self.assertRaises(Refusal):
            self.accept()
        other["packed_candidates"] = [self.candidate("pagan")]
        other["packed_candidates"][0]["pack_pin"]["bytes"] += 1
        with self.assertRaises(Refusal):
            self.accept()

    def test_missing_index_invalid_size_and_false_absence_refused(self):
        row = self.receipt["rows"]["pagan"]
        candidate = self.candidate("pagan")
        row["packed_candidates"] = [candidate]
        del candidate["index_record_pin"]
        with self.assertRaises(Refusal):
            self.accept()
        candidate["index_record_pin"] = {"bytes": True, "sha256": "d" * 64}
        with self.assertRaises(Refusal):
            self.accept()
        row["packed_candidates"] = []
        row["mod_loose"]["body"] = self.historical["pagan"][1]
        with self.assertRaises(Refusal):
            self.accept()

    def test_reference_and_receipt_hash_drift_refused(self):
        raw = json.dumps(self.receipt).encode()
        with self.assertRaises(Refusal):
            receive(self.reference + b"\n", raw, digest(raw))
        with self.assertRaises(Refusal):
            receive(self.reference, raw + b"\n", digest(raw))

    def test_duplicate_json_refused_even_when_hash_matches(self):
        raw = b'{"rows":{},"rows":{}}'
        with self.assertRaisesRegex(Refusal, "duplicate JSON key"):
            receive(self.reference, raw, digest(raw))

    def test_cli_stdout_and_refusal_leave_supplied_files_unchanged(self):
        raw = json.dumps(self.receipt).encode()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            reference = root / "reference.json"
            receipt = root / "receipt.json"
            reference.write_bytes(self.reference)
            receipt.write_bytes(raw)
            argv = [
                sys.executable, "-I", "-B", str(Path(__file__).with_name("receive.py")),
                "--reference", str(reference), "--receipt", str(receipt),
                "--receipt-sha256",
            ]
            passed = subprocess.run([*argv, digest(raw)], cwd=root, capture_output=True)
            refused = subprocess.run([*argv, "0" * 64], cwd=root, capture_output=True)
            self.assertEqual(passed.returncode, 0, passed.stderr)
            self.assertEqual(json.loads(passed.stdout)["status"], "SYNTHETIC_ONLY")
            self.assertEqual(refused.returncode, 2)
            self.assertEqual(json.loads(refused.stdout)["status"], "REFUSED")
            self.assertEqual(reference.read_bytes(), self.reference)
            self.assertEqual(receipt.read_bytes(), raw)
            self.assertEqual(set(root.iterdir()), {reference, receipt})
