"""Replay the Alpha 1.3 join and refuse mutations before publishing any matrix."""
import copy
import os
from pathlib import Path
import unittest

from coverage import ART, CAPTURE, DESCRIPTOR, INHERITED, MOD_PREFIX, PACK, PROJECTION, PINS
from coverage import Refused, build, coverage, load_json, pin, read_pinned_input, read_source


class CoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Path(os.environ.get("DLVA_PIP_REPO", "."))
        cls.projection = read_pinned_input(Path(os.environ["DLVA_PIP_PROJECTION"]), PROJECTION)
        cls.capture = read_pinned_input(Path(os.environ["DLVA_PIP_CAPTURE"]), CAPTURE)
        selected, loose = read_source(cls.repo)
        selected[PROJECTION] = cls.projection
        selected[CAPTURE] = cls.capture
        for label, raw in selected.items():
            if pin(raw) != PINS[label]:
                raise AssertionError(f"input pin mismatch for {label}")
        docs = {name: load_json(raw) for name, raw in selected.items() if name != DESCRIPTOR}
        cls.arguments = {
            "descriptor": selected[DESCRIPTOR], "inherited": docs[INHERITED],
            "pack": docs[PACK], "art": docs[ART], "loose": loose,
            "projection": docs[PROJECTION], "capture": docs[CAPTURE],
        }

    def test_real_inputs_reproduce_matrix(self):
        actual = build(self.repo, self.projection, self.capture)
        self.assertEqual(actual, load_json(Path(__file__).with_name("COVERAGE.json").read_bytes()))
        self.assertEqual(len(actual["rows"]), 12)
        self.assertEqual(sum(row["provider"]["layer"] == "game_pack" for row in actual["rows"]), 5)
        self.assertEqual(sum(row["provider"]["layer"] == "authored_mod_loose" for row in actual["rows"]), 7)
        for row in actual["rows"]:
            self.assertEqual(row["effective_runtime_provider"], "UNVERIFIED")
        self.assertIsNone(actual["live_context"]["receiver_sha256"])
        self.assertIsNone(actual["live_context"]["config_sha256"])

    def test_casefold_duplicate_descriptor_path_refused(self):
        raw = self.arguments["descriptor"].replace(b"pip_shia.tga", b"pip_CATHOLIC.tga")
        with self.assertRaisesRegex(Refused, "duplicate descriptor path"):
            coverage(**{**self.arguments, "descriptor": raw})

    def test_duplicate_provider_json_key_refused(self):
        with self.assertRaisesRegex(Refused, "duplicate JSON key"):
            load_json(b'{"data/ui/pips/pip_sun.tga":{},"data/ui/pips/pip_sun.tga":{}}')

    def test_duplicate_packed_provider_path_refused(self):
        pack = copy.deepcopy(self.arguments["pack"])
        pack["members"][1]["path"] = pack["members"][0]["path"]
        with self.assertRaisesRegex(Refused, "duplicate packed member path"):
            coverage(**{**self.arguments, "pack": pack})

    def test_missing_packed_member_refused(self):
        pack = copy.deepcopy(self.arguments["pack"])
        pack["members"].pop()
        with self.assertRaisesRegex(Refused, "missing, duplicated or wrong-layer packed member"):
            coverage(**{**self.arguments, "pack": pack})

    def test_missing_authored_pointer_refused(self):
        loose = dict(self.arguments["loose"])
        loose.pop("data/ui/pips/pip_sun.tga")
        with self.assertRaisesRegex(Refused, "missing authored LFS pointer"):
            coverage(**{**self.arguments, "loose": loose})

    def test_inherited_mod_loose_override_refused(self):
        source = self.arguments["projection"]
        projection = {**source, "files": {**source["files"]}}
        projection["files"]["data/ui/pips/pip_catholic.tga"] = {"bytes": 1, "sha256": "1"*64}
        with self.assertRaisesRegex(Refused, "unexpected mod-loose override"):
            coverage(**{**self.arguments, "projection": projection})

    def test_authored_pin_moved_from_mod_to_game_refused(self):
        source = self.arguments["capture"]
        capture = {**source, "files": {**source["files"]}}
        path = "data/ui/pips/pip_sun.tga"
        capture["files"][path] = capture["files"].pop(MOD_PREFIX + path)
        with self.assertRaisesRegex(Refused, "missing authored mod-loose asset"):
            coverage(**{**self.arguments, "capture": capture})

    def test_packed_provider_wrong_container_refused(self):
        pack = copy.deepcopy(self.arguments["pack"])
        pack["game_pack"]["path"] = "packs/data_0.pack"
        with self.assertRaisesRegex(Refused, "unexpected inherited archive"):
            coverage(**{**self.arguments, "pack": pack})

    def test_wrong_folder_exact_basename_refused(self):
        pack = copy.deepcopy(self.arguments["pack"])
        pack["members"][0]["path"] = "data/ui/other/pip_catholic.tga"
        with self.assertRaisesRegex(Refused, "inherited member identity mismatch"):
            coverage(**{**self.arguments, "pack": pack})

    def test_pointer_body_hash_drift_refused(self):
        loose = dict(self.arguments["loose"])
        path = "data/ui/pips/pip_sun.tga"
        loose[path] = loose[path].replace(b"oid sha256:c", b"oid sha256:d")
        self.assertNotEqual(loose[path], self.arguments["loose"][path])
        with self.assertRaisesRegex(Refused, "authored mod-loose identity or layer mismatch"):
            coverage(**{**self.arguments, "loose": loose})

    def test_case_variant_mod_override_refused(self):
        source = self.arguments["capture"]
        capture = {**source, "files": {**source["files"]}}
        capture["files"][MOD_PREFIX + "data/ui/pips/PIP_SUN.tga"] = (
            capture["files"][MOD_PREFIX + "data/ui/pips/pip_sun.tga"]
        )
        with self.assertRaisesRegex(Refused, "case alias"):
            coverage(**{**self.arguments, "capture": capture})

    def test_unpinned_manifest_refused(self):
        with self.assertRaisesRegex(Refused, "input pin mismatch"):
            build(self.repo, self.projection + b"\n", self.capture)


if __name__ == "__main__":
    unittest.main()
