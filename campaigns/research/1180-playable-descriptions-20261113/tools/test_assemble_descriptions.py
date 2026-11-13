"""Run from the repository root: python -I -B campaigns/research/1180-playable-descriptions-20261113/tools/test_assemble_descriptions.py"""
import hashlib
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKET = HERE.parent
spec = importlib.util.spec_from_file_location("assemble_descriptions", HERE / "assemble_descriptions.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class AssembleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assembled, cls.bind, cls.preview, cls.problems = mod.assemble(PACKET / "inputs")

    def test_sixty_five_unique_rows_no_problems(self):
        ids = [d["actor_id"] for d in self.assembled["descriptions"]]
        self.assertEqual(len(ids), 65)
        self.assertEqual(len(set(ids)), 65)
        self.assertEqual(self.problems, [])

    def test_bodies_are_byte_identical_to_inputs(self):
        src = {}
        for d in json.loads((PACKET / "inputs/EXISTING-TWELVE.json").read_text("utf-8-sig"))["descriptions"]:
            src[d["actor_id"]] = d["body"]
        for g in mod.GROUPS:
            for d in json.loads((PACKET / f"inputs/research-{g}/DESCRIPTIONS.json").read_text("utf-8-sig")):
                src[d["actor_id"]] = d["body"]
        for d in self.assembled["descriptions"]:
            self.assertEqual(d["body"], src[d["actor_id"]])

    def test_no_destination_key_is_invented(self):
        for r in self.bind["rows"]:
            self.assertIsNone(r["destination_description_key"])
            self.assertIsNone(r["destination_actor_id"])
        self.assertEqual(self.bind["rows_with_one_observed_current_key"], 24)
        self.assertEqual(self.bind["rows_without_observed_key"], 41)

    def test_preview_covers_only_observed_keys(self):
        lines = self.preview.strip().split("\n")
        self.assertEqual(len(lines), 24)
        self.assertTrue(all(l.startswith("{IMPERIAL_CAMPAIGN_") for l in lines))

    def test_committed_outputs_match_a_fresh_run(self):
        for name, text in (
            ("ASSEMBLED-DESCRIPTIONS.json", json.dumps(self.assembled, indent=1, ensure_ascii=False) + "\n"),
            ("KEY-BINDING-REVIEW.json", json.dumps(self.bind, indent=1, ensure_ascii=False) + "\n"),
            ("PREVIEW-current-key-fragment.INACTIVE.txt", self.preview),
        ):
            self.assertEqual(
                hashlib.sha256((PACKET / name).read_bytes()).hexdigest(), hashlib.sha256(text.encode("utf-8")).hexdigest(), name
            )

    def test_changed_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t) / "inputs"
            shutil.copytree(PACKET / "inputs", root)
            p = root / "research-south/DESCRIPTIONS.json"
            p.write_bytes(p.read_bytes() + b" ")
            with self.assertRaises(SystemExit):
                mod.assemble(root)

    def test_amendments_quote_text_present_in_bodies(self):
        bodies = {d["actor_id"]: d["body"] for d in self.assembled["descriptions"]}
        for a in json.loads((PACKET / "PROPOSED-AMENDMENTS.json").read_text("utf-8"))["amendments"]:
            self.assertEqual(bodies[a["actor_id"]].count(a["before"]), 1, a["actor_id"])
            self.assertNotEqual(a["before"], a["after"])


if __name__ == "__main__":
    unittest.main()
