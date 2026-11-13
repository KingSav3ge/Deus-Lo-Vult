"""Run from the repository root: python -I -B campaigns/research/1180-playable-descriptions-20261113/tools/test_build_v3.py"""
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKET = HERE.parent
spec = importlib.util.spec_from_file_location("build_v3", HERE / "build_v3.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class BuildV3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v3, cls.changes, cls.problems = mod.build(PACKET)
        cls.rows = {d["actor_id"]: d for d in cls.v3["descriptions"]}

    def test_sixty_five_rows_and_no_problems(self):
        self.assertEqual(len(self.rows), 65)
        self.assertEqual(self.problems, [])

    def test_every_ruling_holds_for_every_body(self):
        for a, d in self.rows.items():
            c = d["checks"]
            self.assertTrue(c["ascii_only"], a)
            self.assertTrue(c["third_person_only"], a)
            self.assertNotRegex(d["body"], r"(?i)\\b(you|your|yours|yourself)\\b", a)
            self.assertTrue(c["names_year_1180"], a)
            self.assertEqual(c["us_spelling_markers"], [], a)
            self.assertEqual(c["paragraphs"], 3, a)
            self.assertTrue(d["claims"], a)

    def test_three_amendments_applied(self):
        self.assertIn("escaping his brother's captivity in 1175", self.rows["wales"]["body"])
        self.assertIn("ambition to strike money of its own", self.rows["siena"]["body"])
        self.assertIn("at the end of the 1160s", self.rows["denmark"]["body"])
        self.assertNotIn("in 1169", self.rows["denmark"]["body"])

    def test_instruction_detector_catches_an_imperative(self):
        self.assertTrue(mod.opens_with_instruction("A fact. Keep the routes open."))
        self.assertFalse(mod.opens_with_instruction("The crown must keep the routes open."))

    def test_version_two_is_untouched(self):
        v = json.loads((PACKET / "v2/VALIDATION-V2.json").read_text("utf-8"))
        for o in v["outputs"]:
            self.assertEqual(hashlib.sha256((PACKET / "v2" / o["path"]).read_bytes()).hexdigest(), o["sha256"], o["path"])

    def test_no_opening_day_and_no_destination_key(self):
        for a, d in self.rows.items():
            self.assertNotRegex(d["body"], r"\b1 July\b|\bJuly 1\b", a)
            self.assertNotIn("destination_description_key", d)
        self.assertFalse(self.v3["destination_keys_bound"])

    def test_version_one_and_inputs_are_untouched(self):
        v1 = json.loads((PACKET / "MECHANICAL-VALIDATION.json").read_text("utf-8"))
        for o in v1["outputs"]:
            self.assertEqual(hashlib.sha256((PACKET / o["path"]).read_bytes()).hexdigest(), o["sha256"], o["path"])

    def test_committed_v3_matches_a_fresh_run(self):
        text = json.dumps(self.v3, indent=1, ensure_ascii=False) + "\n"
        self.assertEqual((PACKET / "v3/DESCRIPTIONS-V3.json").read_bytes(), text.encode("utf-8"))

    def test_unchanged_bodies_are_only_those_needing_no_edit(self):
        same = sorted(c["actor_id"] for c in self.changes if not c["changed"])
        self.assertEqual(same, ["aragon", "bosnia", "dlva_innu", "dlva_ojibwe", "kingdom_of_navarre", "lit", "norway", "sweden", "timurids"])

    def test_edit_that_no_longer_matches_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "packet"
            p.mkdir()
            shutil.copy(PACKET / "ASSEMBLED-DESCRIPTIONS.json", p)
            e = json.loads((PACKET / "EDITS-V3.json").read_text("utf-8"))
            e["voice"]["england"][0]["before"] = "text that is not in the body"
            (p / "EDITS-V3.json").write_text(json.dumps(e, ensure_ascii=False), "utf-8")
            with self.assertRaises(SystemExit):
                mod.build(p)


    def changed_packet(self, root, *, duplicate=False, change_body=False, whitespace=False):
        raw = (PACKET / "ASSEMBLED-DESCRIPTIONS.json").read_bytes()
        data = json.loads(raw)
        if duplicate:
            data["descriptions"].append(data["descriptions"][0])
        if change_body:
            next(d for d in data["descriptions"] if d["actor_id"] == "aragon")["body"] += " 1180."
        if duplicate or change_body:
            raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        (root / "ASSEMBLED-DESCRIPTIONS.json").write_bytes(raw)
        edits = (PACKET / "EDITS-V3.json").read_bytes()
        (root / "EDITS-V3.json").write_bytes(edits + (b"\n" if whitespace else b""))

    def test_duplicate_actor_cannot_become_a_passing_sixty_sixth_description(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t); self.changed_packet(p, duplicate=True)
            with self.assertRaisesRegex(SystemExit, "Pinned V3 replay input differs: ASSEMBLED"):
                mod.build(p)

    def test_structurally_valid_changed_prose_cannot_self_admit(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t); self.changed_packet(p, change_body=True)
            with self.assertRaisesRegex(SystemExit, "Pinned V3 replay input differs: ASSEMBLED"):
                mod.build(p)

    def test_semantically_identical_changed_edit_bytes_are_not_the_pinned_recipe(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t); self.changed_packet(p, whitespace=True)
            with self.assertRaisesRegex(SystemExit, "Pinned V3 replay input differs: EDITS"):
                mod.build(p)

    def test_changed_source_metadata_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t); self.changed_packet(p)
            raw = (p / "ASSEMBLED-DESCRIPTIONS.json").read_bytes()
            (p / "ASSEMBLED-DESCRIPTIONS.json").write_bytes(raw + b"\n")
            with self.assertRaisesRegex(SystemExit, "Pinned V3 replay input differs: ASSEMBLED"):
                mod.build(p)

    def test_cli_refusal_does_not_create_output_or_change_inputs(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t); self.changed_packet(p, duplicate=True)
            before = {name: (p / name).read_bytes() for name in mod.PINNED_INPUTS}
            output = p / "output-must-not-exist"
            result = subprocess.run([sys.executable, "-I", "-B", str(HERE / "build_v3.py"),
                                     "--packet", str(p), "--output-new", str(output)], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"Pinned V3 replay input differs", result.stderr)
            self.assertFalse(output.exists())
            self.assertEqual(before, {name: (p / name).read_bytes() for name in before})


    def test_explicit_actor_guard_refuses_duplicate_and_missing_records(self):
        for rows in [self.v3["descriptions"] + [self.v3["descriptions"][0]],
                     self.v3["descriptions"][:-1],
                     self.v3["descriptions"][:-1] + [self.v3["descriptions"][0]]]:
            with self.assertRaisesRegex(SystemExit, "exactly 65 unique"):
                mod.checked_actor_ids(rows)

    def test_equal_count_actor_replacement_cannot_change_pinned_coverage(self):
        rows = [dict(row) for row in self.v3["descriptions"]]
        rows[0]["actor_id"] = "unadmitted_test_actor"
        expected = mod.checked_actor_ids(self.v3["descriptions"])
        with self.assertRaisesRegex(SystemExit, "coverage differs"):
            mod.checked_actor_ids(rows, expected)


if __name__ == "__main__":
    unittest.main()
