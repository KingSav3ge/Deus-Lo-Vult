import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import compose


class SparseCompositionTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.work = Path(temp).resolve()

    def test_disjoint_mod_routes(self):
        self.assertEqual(
            compose.disjoint([{"data/text/strat.txt"}, {"data/menu/shield.tga"}]),
            {"data/text/strat.txt", "data/menu/shield.tga"},
        )

    def test_refuses_exact_casefold_and_prefix_overlap(self):
        for first, second in (
            ("data/text/strat.txt", "data/text/strat.txt"),
            ("data/text/strat.txt", "data/TEXT/strat.txt"),
            ("data/text", "data/text/strat.txt"),
            ("data/text/strat.txt", "data/text"),
        ):
            with self.subTest(first=first, second=second):
                with self.assertRaisesRegex(ValueError, "Overlapping runtime target"):
                    compose.disjoint([{first}, {second}])

    def test_refuses_noncanonical_routes(self):
        for name in ("data/../file", "data//file", "data/text\\strat.txt", "/data/menu/file",
                     "runtime-delta/data/text/file"):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "Invalid mod-relative path"):
                    compose.disjoint([{name}])

    def test_exact_package_readback_refuses_drift_and_unexpected_entries(self):
        folder = self.work / "projection"
        expected = {"runtime-delta/data/text/strat.txt": b"exact",
                    compose.MANIFEST: b"receipt"}
        compose.write_output(folder, expected)
        compose.verify_package(folder, expected)
        (folder / "runtime-delta/data/text/strat.txt").write_bytes(b"drift")
        with self.assertRaisesRegex(ValueError, "Sparse package differs"):
            compose.verify_package(folder, expected)
        (folder / "runtime-delta/data/text/strat.txt").write_bytes(b"exact")
        (folder / "runtime-delta/data/extra").mkdir()
        with self.assertRaisesRegex(ValueError, "file set differs"):
            compose.verify_package(folder, expected)

    def test_inverse_refuses_changed_sparse_package_before_writing(self):
        root = self.work / "source"
        root.mkdir()
        target = "data/text/strat.txt"
        before, after = b"before", b"after"
        canon = {target: {"before": compose.pin(before), "after": compose.pin(after)}}
        generated = ({target: after}, {target: before}, canon, compose.pin(b"inventory"))
        package, inverse = self.work / "package", self.work / "inverse"
        with patch.object(compose, "git_head", return_value="pinned"), \
                patch.object(compose, "runtime_projection", return_value=generated), \
                patch.object(compose, "observed_a13", return_value={}):
            compose.build(root, package)
            file = package / "runtime-delta" / target
            file.write_bytes(b"drift")
            with self.assertRaisesRegex(ValueError, "Sparse package differs"):
                compose.build(root, inverse, reverse=package)
        self.assertFalse(inverse.exists())
        self.assertEqual(file.read_bytes(), b"drift")

    def test_optional_msi_receipt_cannot_change_canonical_pins(self):
        target = "data/text/campaign_descriptions.txt"
        canon = {target: {"before": compose.pin(b"source"), "after": compose.pin(b"source v2")}}
        receipt = {
            "schema": "dlva-quarterly-ayyubids-installed-readback/1", "source_commit": "exact",
            "files": {target: {"before": compose.pin(b"msi"), "after": compose.pin(b"msi v2")}},
        }
        selection = {"definitive_main": "exact"}
        path = self.work / "receipt.json"
        data = compose.encode(receipt)
        path.write_bytes(data)
        result = compose.supplied_installed(path, compose.pin(data)["sha256"], selection, canon)
        self.assertEqual(result["differs_from_canonical"], [target])
        self.assertEqual(canon[target]["after"], compose.pin(b"source v2"))
        with self.assertRaisesRegex(ValueError, "digest differs"):
            compose.supplied_installed(path, "a" * 64, selection, canon)
        receipt["files"].clear()
        data = compose.encode(receipt)
        path.write_bytes(data)
        with self.assertRaisesRegex(ValueError, "receipt scope"):
            compose.supplied_installed(path, compose.pin(data)["sha256"], selection, canon)

    def a13_inputs(self):
        selection = compose.read_json((compose.HERE / compose.SELECTION).read_bytes())
        canonical = dict(selection["quarterly"]["mod_relative_files"])
        for name, row in selection["ayyubid_paths"].items():
            canonical[name] = {"after": {key: row[key] for key in ("bytes", "sha256")}}
        return selection, canonical

    def test_a13_observation_binds_nine_installed_postimages_separately(self):
        selection, canonical = self.a13_inputs()
        original = compose.encode(canonical)
        actual = compose.observed_a13(selection, canonical)
        scene = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
        self.assertEqual(actual["run"], "A13_COLD_PRODUCTION")
        self.assertEqual(actual["native_log_sha256"],
                         "47820da5f63b6d2e0cc012028fb2a88a4b9fb059c625453ca860117846abf4a8")
        self.assertEqual(len(actual["files"]), 9)
        self.assertEqual(actual["files"][scene]["before"], {
            "bytes": 536899, "sha256": "bfe8732a8e0a46e3d3404abba702a95d6c0686643dfc3403f328f4fa4f3071bb",
        })
        self.assertEqual(actual["files"][scene]["after"], {
            "bytes": 536952, "sha256": "ed2737edf932710e35401e9a7f13b01ed0492ec87106d3500ca6b3a751179d80",
        })
        self.assertEqual(actual["installed_postimages_differ_from_canonical"], [
            "data/text/campaign_descriptions.txt", "data/text/english/campaign_descriptions.txt", scene,
        ])
        self.assertEqual(compose.encode(canonical), original)

    def test_a13_refuses_incomplete_readback_or_wrong_run(self):
        scene = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
        selection, canonical = self.a13_inputs()
        del selection["msi_a13_observation"]["files"][scene]["before"]
        with self.assertRaisesRegex(ValueError, "Imperial predecessor"):
            compose.observed_a13(selection, canonical)
        selection, canonical = self.a13_inputs()
        selection["msi_a13_observation"]["files"].pop(scene)
        with self.assertRaisesRegex(ValueError, "readback scope"):
            compose.observed_a13(selection, canonical)
        selection, canonical = self.a13_inputs()
        selection["msi_a13_observation"]["run"] = "TEMPORARY_FIXTURE"
        with self.assertRaisesRegex(ValueError, "production identity"):
            compose.observed_a13(selection, canonical)

    def test_a13_refuses_a_canonical_pin_in_place_of_msi_picker(self):
        selection, canonical = self.a13_inputs()
        mirror = "data/text/english/campaign_descriptions.txt"
        selection["msi_a13_observation"]["files"][mirror]["after"] = canonical[mirror]["after"]
        with self.assertRaisesRegex(ValueError, "supplied MSI pin"):
            compose.observed_a13(selection, canonical)

    def test_duplicate_receipt_keys_are_refused(self):
        with self.assertRaisesRegex(ValueError, "Duplicate JSON keys"):
            compose.read_json(b'{"files":{},"files":{}}')


if __name__ == "__main__":
    unittest.main()
