import copy
import json
from pathlib import Path
import tempfile
import unittest

import household_preview as p

ROOT = Path(__file__).parent


class HouseholdPreviewTests(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / "contract.json").read_bytes()
        self.base_raw = (ROOT / "base-evidence.json").read_bytes()
        self.contract = json.loads(self.raw)
        self.base = json.loads(self.base_raw)

    def test_exact_two_person_preview_retains_all_holds(self):
        r = p.preview(self.raw, self.base_raw)
        self.assertEqual([x["claim_id"] for x in r["people"]], ["ENG-01", "ENG-02"])
        self.assertEqual([x["design_age"] for x in r["people"]], [47, 25])
        self.assertEqual(r["people"][0]["existing_native_name"], "Henry of_Normandy")
        self.assertIsNone(r["people"][1]["source_actor_binding"])
        self.assertTrue(all(x["approved_new_native_name"] is None and x["new_native_heir_flag"] is None for x in r["people"]))
        self.assertIsNone(r["provider_disposition"]["effective_current_localization_provider"])
        self.assertIsNone(r["historical_father_son_context"]["native_relative_line"])
        self.assertEqual(r["placeholder_generals_repurposed"], [])
        self.assertFalse(r["witness_bodies_replayed"])

    def test_contract_cannot_be_silently_repinned(self):
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            p.preview(self.raw.replace(b"HELD_NO_NATIVE_CHANGE", b"ACCEPTED"), self.base_raw)

    def test_wrong_native_epoch_or_source_base_refused(self):
        for key, value in [("selected_native_epoch", "Alpha 0.7"), ("base_commit", "old")]:
            altered = copy.deepcopy(self.base)
            altered[key] = value
            with self.assertRaisesRegex(ValueError, "Mixed source"):
                p.validate_policy(self.contract, altered)

    def test_placeholder_cannot_become_the_young_king(self):
        c = copy.deepcopy(self.contract)
        c["people"][1]["source_actor_binding"] = c["prior_unbound_henrys"][0]
        with self.assertRaisesRegex(ValueError, "No native actor"):
            p.validate_policy(c, self.base)

    def test_historical_junior_kingship_does_not_admit_heir_or_name(self):
        for field, value in [("new_native_heir_flag", True), ("approved_new_native_name", "Henry Plantagenet")]:
            c = copy.deepcopy(self.contract)
            c["people"][1][field] = value
            with self.assertRaisesRegex(ValueError, "Historical kingship"):
                p.validate_policy(c, self.base)

    def test_third_person_or_serialized_family_is_outside_scope(self):
        c = copy.deepcopy(self.contract)
        c["people"].append({"claim_id": "third-person"})
        with self.assertRaisesRegex(ValueError, "Only the two"):
            p.validate_policy(c, self.base)
        c = copy.deepcopy(self.contract)
        c["historical_father_son_context"]["native_relative_line"] = "relative ..."
        with self.assertRaisesRegex(ValueError, "No family graph"):
            p.validate_policy(c, self.base)

    def test_dictionary_identical_duplicates_are_witnessed_not_unique(self):
        raw = ("{Henry}Henry\n{Henry}Henry\n{of_Normandy}of Normandy\n{Plantagenet}Plantagenet\n").encode("utf-16")
        rows = p.dictionary_rows(raw)
        self.assertEqual(rows["Henry"]["occurrences"], 2)
        self.assertEqual(rows["Henry"]["distinct_values"], ["Henry"])

    def test_conflicting_or_case_mismatched_dictionary_key_refused(self):
        for text in ["{Henry}Henry\n{Henry}Other\n{of_Normandy}of Normandy\n{Plantagenet}Plantagenet\n",
                     "{HENRY}Henry\n{of_Normandy}of Normandy\n{Plantagenet}Plantagenet\n"]:
            with self.assertRaises(ValueError):
                p.dictionary_rows(text.encode("utf-16"))

    def test_new_provider_context_requires_successor_not_automatic_admission(self):
        b = copy.deepcopy(self.base)
        b["dictionary_after_routes"] = [{"runtime_target_path": "data/text/names.txt"}]
        with self.assertRaisesRegex(ValueError, "separately reviewed successor"):
            p.validate_policy(self.contract, b)

    def test_wrong_local_native_body_is_refused_without_transfer_or_fallback(self):
        with tempfile.TemporaryDirectory(prefix="household-wrong-witness-") as folder:
            wrong = Path(folder) / "wrong.txt"
            wrong.write_bytes(b"unrelated source")
            locators = {"paths": {role: str(wrong) for role in self.contract["input_pins"]}}
            with self.assertRaisesRegex(ValueError, "Wrong exact read-only witness body"):
                p.verify_local_witnesses(p.preview(self.raw, self.base_raw), self.contract, locators)


if __name__ == "__main__":
    unittest.main()
