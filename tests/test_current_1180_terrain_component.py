"""Guarded terrain composition and failure-path regressions; no native execution."""
from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import struct
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("current1180_terrain_test", ROOT / "tools/build_current_1180_terrain_component.py")
terrain = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(terrain)


class TerrainContractTests(unittest.TestCase):
    def setUp(self):
        self.recipe = terrain.load_recipe()

    def test_pinned_recipe_and_counts(self):
        self.assertEqual(self.recipe["components"]["etna"]["height_nodes"], 42)
        self.assertEqual(self.recipe["components"]["eryri"]["roughness_samples"], 198)
        self.assertEqual(set(self.recipe["postimages"]), {"etna", "eryri", "etna+eryri"})

    def test_both_component_argument_orders_use_same_key(self):
        self.assertEqual(terrain.selected_names(["etna", "eryri"]), ("etna", "eryri"))
        self.assertEqual(terrain.selected_names(["eryri", "etna"]), ("etna", "eryri"))

    def test_missing_duplicate_and_unknown_selections_rejected(self):
        for value in ([], ["etna", "etna"], ["Sicily"], ["etna", "eryri", "etna"]):
            with self.subTest(value=value), self.assertRaises(terrain.Refusal):
                terrain.selected_names(value)

    def test_repeated_or_stale_byte_edits_rejected(self):
        edits = [{"offset":1,"before_hex":"62","after_hex":"78"}]
        out = terrain.patch_bytes(b"abc", edits)
        self.assertEqual(out, b"axc")
        for raw, rows in ((out, edits), (b"abc", edits+edits), (b"adc", edits)):
            with self.assertRaises(terrain.Refusal):
                terrain.patch_bytes(raw, rows)

    def test_out_of_bounds_and_size_changing_edits_rejected(self):
        for row in ({"offset":3,"before_hex":"62","after_hex":"78"},
                    {"offset":1,"before_hex":"62","after_hex":"7878"}):
            with self.assertRaises(terrain.Refusal):
                terrain.patch_bytes(b"abc", [row])

    def test_duplicate_json_keys_and_nonfinite_values_rejected(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}'):
            with self.assertRaises(terrain.Refusal):
                terrain.decode(raw)

    def test_native_pair_encoding_rejects_unpaired_float(self):
        header = bytes([0, 0, 2]) + bytes(9) + struct.pack("<HHBB", 1, 1, 24, 0)
        height = header + bytes([5, 5, 5])
        hgt = struct.pack("<IIf", 1, 1, 5*9511.272/255)
        with patch.object(terrain, "W", 1), patch.object(terrain, "H", 1):
            self.assertEqual(terrain.full_pair_check(hgt, height), 1)
            with self.assertRaises(terrain.Refusal):
                terrain.full_pair_check(struct.pack("<IIf", 1, 1, 6*9511.272/255), height)

    def test_missing_or_overlapping_ledger_rejected(self):
        for mode in ("missing", "overlap"):
            recipe = copy.deepcopy(self.recipe)
            edits = recipe["components"]["etna"]["edits"][terrain.HGT]
            if mode == "missing":
                edits.pop()
            else:
                edits[1] = edits[0].copy()
            with self.subTest(mode=mode), self.assertRaises(terrain.Refusal):
                terrain.validate_recipe(recipe)

    def test_unpaired_height_coordinate_and_origin_rejected(self):
        for key in ("image_xy", "offset"):
            recipe = copy.deepcopy(self.recipe)
            row = recipe["components"]["etna"]["edits"][terrain.HEIGHT][0]
            if key == "image_xy": row[key][0] += 1
            else: row[key] += 3
            with self.subTest(key=key), self.assertRaises(terrain.Refusal):
                terrain.validate_recipe(recipe)

    def test_wrong_water_roughness_policy_rejected(self):
        recipe = copy.deepcopy(self.recipe)
        recipe["components"]["eryri"]["water_roughness_policy"] = "zero_within_relief_support"
        with self.assertRaises(terrain.Refusal):
            terrain.validate_recipe(recipe)

    def test_wrong_recipe_pin_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"altered.json"
            path.write_text(json.dumps(self.recipe) + " ", encoding="utf-8")
            with patch.object(terrain, "RECIPE", path), self.assertRaises(terrain.Refusal):
                terrain.load_recipe()

    def test_source_output_child_ancestor_and_dot_aliases_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/"source"
            source.mkdir()
            sibling = root/"sibling"
            sibling.mkdir()
            choices = (source/"new", source, root, sibling/".."/"source"/"new")
            for target in choices:
                with self.subTest(target=target), self.assertRaises(terrain.Refusal):
                    terrain.prepare_output(source, target)
            with self.assertRaises(terrain.Refusal):
                terrain.prepare_output(sibling/".."/"source", source/"new")

    def test_existing_output_and_missing_parent_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/"source"
            source.mkdir()
            (root/"existing").mkdir()
            for target in (root/"existing", root/"missing"/"new"):
                with self.assertRaises(terrain.Refusal):
                    terrain.prepare_output(source, target)
            self.assertEqual(terrain.prepare_output(source, root/"new"), root/"new")

    def test_unsafe_relative_names_rejected(self):
        for name in ("../outside", "/absolute", "data//file", "data/./file", "C:/escape", "data\\file"):
            with self.subTest(name=name), self.assertRaises(terrain.Refusal):
                terrain.safe_child(Path.cwd(), name)

    def test_reparse_attribute_rejected_without_privilege_changes(self):
        info = SimpleNamespace(st_file_attributes=terrain.REPARSE)
        with patch.object(Path, "lstat", return_value=info), patch.object(Path, "is_symlink", return_value=False):
            with self.assertRaises(terrain.Refusal):
                terrain.plain(Path.cwd()/"example")

    def test_campaign_local_height_provider_refused_before_sampling(self):
        for leaf in ("map_heights.tga", "MAP_HEIGHTS.HGT"):
            with self.subTest(leaf=leaf), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                campaign = root/"data/world/maps/campaign/imperial_campaign"
                campaign.mkdir(parents=True)
                # Existing header shape and an alternate provider name are
                # enough to make the base-only readset ambiguous.
                (campaign/leaf).write_bytes(b"alternate campaign height provider")
                with patch.object(terrain, "read_exact", side_effect=AssertionError("read ambiguous base pair")):
                    with self.assertRaisesRegex(terrain.Refusal, "Campaign-local terrain provider"):
                        terrain.verify(root, ["eryri"])

    def test_campaign_files_outside_terrain_readset_remain_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for scene in ("imperial_campaign", "Ascendance_Editing"):
                campaign = root/"data/world/maps/campaign"/scene
                campaign.mkdir(parents=True)
                (campaign/"radar_map1.tga").write_bytes(b"ordinary campaign artwork")
            with patch.object(terrain, "read_exact", return_value=b"read"), \
                 patch.object(terrain, "read_guard", return_value=b"guard"), \
                 patch.object(terrain, "transform", return_value=({"status": "STATIC_PASS_NATIVE_UNRUN"}, {})):
                _, report, _ = terrain.verify(root, ["eryri"])
            self.assertEqual(report["status"], "STATIC_PASS_NATIVE_UNRUN")

    def test_campaign_provider_appearing_during_verification_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            campaign = root/"data/world/maps/campaign/Ascendance_Editing"
            campaign.mkdir(parents=True)

            def materialize_provider(*args):
                (campaign/"map_roughness.tga").write_bytes(b"competing roughness provider")
                return {"status": "STATIC_PASS_NATIVE_UNRUN"}, {}

            with patch.object(terrain, "read_exact", return_value=b"read"), \
                 patch.object(terrain, "read_guard", return_value=b"guard"), \
                 patch.object(terrain, "transform", side_effect=materialize_provider):
                with self.assertRaisesRegex(terrain.Refusal, "Campaign-local terrain provider"):
                    terrain.verify(root, ["eryri"])

    def test_new_component_emission_is_exact_three_files_plus_receipt(self):
        # Small synthetic payloads exercise only destination handling/readback.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/"source"
            source.mkdir()
            output = root/"new"
            payloads = {name:bytes([n]) for n,name in enumerate(terrain.OUTPUTS)}
            report = {"outputs":{name:{"bytes":len(raw),"sha256":terrain.sha(raw)} for name,raw in payloads.items()}}
            result = terrain.emit(source, output, report, payloads)
            self.assertEqual(result["payload_files_written"], 3)
            self.assertEqual({p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()},
                             set(terrain.OUTPUTS)|{"TERRAIN-COMPONENT-RECEIPT.json"})
            with self.assertRaises(terrain.Refusal):
                terrain.emit(source, output, report, payloads)

    def test_failed_emission_retains_partial_output_and_no_success_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/"source"
            source.mkdir()
            payloads = {name:b"x" for name in terrain.OUTPUTS}
            report = {"outputs":{name:{"bytes":1,"sha256":"0"*64} for name in terrain.OUTPUTS}}
            with self.assertRaises(terrain.Refusal):
                terrain.emit(source, root/"new", report, payloads)
            self.assertTrue((root/"new").exists())
            self.assertFalse((root/"new/TERRAIN-COMPONENT-RECEIPT.json").exists())

    def test_default_main_never_emits(self):
        fake = ({"status":"STATIC_PASS_NATIVE_UNRUN"}, {})
        with patch.object(terrain, "verify", return_value=(Path.cwd(), *fake)), patch.object(terrain, "emit") as emitter:
            with patch("sys.argv", ["tool", "--source-root", ".", "--component", "etna"]), contextlib.redirect_stdout(io.StringIO()) as out:
                terrain.main()
            self.assertEqual(json.loads(out.getvalue())["payload_files_written"], 0)
            emitter.assert_not_called()


class RealObservedTerrainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipe = terrain.load_recipe()
        root = Path(os.environ.get("DLVA_TERRAIN_TEST_SOURCE", ROOT/"profiles/1180-observed/payload"))
        if not (root/terrain.HGT).exists():
            raise unittest.SkipTest("Observed1180 profile payload is not present")
        cls.source_root = root
        cls.inputs = {name:terrain.read_exact(root, name, expected) for name,expected in cls.recipe["inputs"].items()}
        cls.inputs[terrain.REGIONS] = (root/terrain.REGIONS).read_bytes()
        cls.inputs[terrain.CROSSWALK] = (root/terrain.CROSSWALK).read_bytes()

    def test_actual_etna_only(self):
        report, out = terrain.transform(self.inputs, self.recipe, ["etna"])
        self.assertEqual((report["height_nodes"], report["roughness_samples"]), (42, 122))
        self.assertEqual(report["water_roughness_samples_changed"], 10)
        self.assertEqual(report["current_marker_pads_preserved"], 2247)
        self.assertEqual(report["native_test"], "UNRUN")
        repeated = dict(self.inputs)
        repeated.update(out)
        with self.assertRaises(terrain.Refusal):
            terrain.transform(repeated, self.recipe, ["etna"])

    def test_actual_eryri_only(self):
        report, out = terrain.transform(self.inputs, self.recipe, ["eryri"])
        self.assertEqual((report["height_nodes"], report["roughness_samples"]), (65, 198))
        self.assertEqual(report["water_roughness_samples_changed"], 0)
        self.assertEqual(report["outputs"], self.recipe["postimages"]["eryri"])

    def test_actual_combination_reverse_order_and_host5_guards(self):
        # Host5's actual guarded outputs come from the public recipe, in memory.
        host_path = Path(os.environ.get("DLVA_TERRAIN_HOST5_RECIPE", ROOT/"profiles/1180-observed/components/host5-v1.json"))
        host = json.loads(host_path.read_bytes())
        inputs = dict(self.inputs)
        map_edits = [{"offset":r["offset"],"before_hex":r["before"],"after_hex":r["after"]} for r in host["map"]["edits"]]
        inputs[terrain.REGIONS] = terrain.patch_bytes(inputs[terrain.REGIONS], map_edits)
        # Reuse the pinned producer's field-only patch; never reserialize a
        # newer whole crosswalk or fabricate equivalent-looking JSON bytes.
        tool_path = self.source_root.parents[2]/"tools/build_host5_component.py"
        spec = importlib.util.spec_from_file_location("host5_terrain_compose", tool_path)
        host_tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(host_tool)
        text, _, _, _ = host_tool._crosswalk(inputs[terrain.CROSSWALK], host["crosswalk"])
        self.assertEqual(terrain.sha(text), host["crosswalk"]["postimage_sha256"])
        inputs[terrain.CROSSWALK] = text
        report, out = terrain.transform(inputs, self.recipe, ["eryri", "etna"])
        self.assertEqual(report["selected"], ["etna", "eryri"])
        self.assertEqual(report["guard_pair"], "host5")
        self.assertEqual((report["height_nodes"], report["roughness_samples"]), (107, 320))
        self.assertEqual(report["water_roughness_samples_changed"], 10)
        self.assertEqual(report["outputs"], self.recipe["postimages"]["etna+eryri"])

    def test_corrupt_source_and_missing_input_rejected(self):
        bad = dict(self.inputs)
        raw = bytearray(bad[terrain.HGT])
        raw[100] ^= 1
        bad[terrain.HGT] = bytes(raw)
        with self.assertRaises(terrain.Refusal):
            terrain.transform(bad, self.recipe, ["etna"])
        bad.pop(terrain.HGT)
        with self.assertRaises(KeyError):
            terrain.transform(bad, self.recipe, ["etna"])

    def test_mixed_host5_map_with_old_crosswalk_rejected(self):
        host_path = Path(os.environ.get("DLVA_TERRAIN_HOST5_RECIPE", ROOT/"profiles/1180-observed/components/host5-v1.json"))
        host = json.loads(host_path.read_bytes())
        mixed = dict(self.inputs)
        edits = [{"offset":e["offset"],"before_hex":e["before"],"after_hex":e["after"]} for e in host["map"]["edits"]]
        mixed[terrain.REGIONS] = terrain.patch_bytes(mixed[terrain.REGIONS], edits)
        with self.assertRaisesRegex(terrain.Refusal, "guard pair"):
            terrain.transform(mixed, self.recipe, ["eryri"])

    def test_all_current_marker_pads_are_disjoint_from_both_ledgers(self):
        guard, count = terrain.marker_guard(terrain.decode(self.inputs[terrain.CROSSWALK]))
        self.assertEqual(count, 2247)
        for component in self.recipe["components"].values():
            for name in terrain.OUTPUTS:
                self.assertFalse({tuple(e["image_xy"]) for e in component["edits"][name]} & guard)


if __name__ == "__main__":
    unittest.main()
