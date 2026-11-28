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

    def test_emission_records_post_close_times_without_adjusting_them(self):
        # Whole-second times two seconds apart also work on coarse filesystems.
        earlier = 1_700_000_000_000_000_000
        later = earlier + 2_000_000_000
        for signed, legacy, relationship in (
            (earlier, later, "legacy_newer"),
            (later, earlier, "signed_newer"),
            (earlier, earlier, "equal"),
        ):
            with self.subTest(relationship=relationship), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                source, output = root / "source", root / "new"
                source.mkdir()
                writes = []
                times = {output / terrain.HGT: signed, output / terrain.HEIGHT: legacy}
                real_open = Path.open

                @contextlib.contextmanager
                def open_with_close_times(path, mode, *args, **kwargs):
                    with real_open(path, mode, *args, **kwargs) as stream:
                        yield stream
                    if mode == "xb":
                        writes.append(path.relative_to(output).as_posix())
                        if path in times:
                            os.utime(path, ns=(times[path], times[path]))

                payloads = {name: name.encode("ascii") for name in terrain.OUTPUTS}
                report = {"outputs": {name: {"bytes": len(raw), "sha256": terrain.sha(raw)}
                                      for name, raw in payloads.items()}}
                with patch.object(Path, "open", open_with_close_times):
                    result = terrain.emit(source, output, report, payloads)

                self.assertEqual(writes, list(terrain.OUTPUTS))
                self.assertEqual(result["height_provider_timestamps"], {
                    "signed_hgt_mtime_ns": signed,
                    "legacy_tga_mtime_ns": legacy,
                    "relationship": relationship,
                    "recheck_after_copy": True,
                })
                for name, raw in payloads.items():
                    self.assertEqual((output / name).read_bytes(), raw)
                for path, mtime in times.items():
                    self.assertEqual(path.stat().st_mtime_ns, mtime)
                receipt = output / "TERRAIN-COMPONENT-RECEIPT.json"
                self.assertEqual(json.loads(receipt.read_bytes()), result)

    def test_post_create_failure_identifies_partial_output_and_no_success_receipt(self):
        for failure in ("second-write", "readback", "receipt-write"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                source, output = root / "source", root / "new"
                source.mkdir()
                payloads = {name: b"x" for name in terrain.OUTPUTS}
                report = {"outputs": {name: {"bytes": 1, "sha256": terrain.sha(raw)}
                                      for name, raw in payloads.items()}}
                real_open = Path.open

                def failing_open(path, mode="r", *args, **kwargs):
                    if failure == "second-write" and path == output / terrain.HEIGHT and mode == "xb":
                        raise OSError("fixture second-write failure")
                    if failure == "readback" and path == output / terrain.HEIGHT and mode == "rb":
                        path.write_bytes(b"z")
                    if failure == "receipt-write" and path.parent == output and mode == "x":
                        path.write_text("{", encoding="utf-8")
                        raise OSError("fixture receipt-write failure")
                    return real_open(path, mode, *args, **kwargs)

                with patch.object(Path, "open", failing_open):
                    with self.assertRaises(terrain.Refusal) as err:
                        terrain.emit(source, output, report, payloads)
                self.assertIn(f"Partial component output retained at {output}", str(err.exception))
                cause = "readback failed" if failure == "readback" else f"fixture {failure} failure"
                self.assertIn(cause, str(err.exception))
                self.assertEqual((output / terrain.HGT).read_bytes(), b"x")
                self.assertFalse((output / "TERRAIN-COMPONENT-RECEIPT.json").exists())

    def test_preexisting_and_racing_targets_are_not_reported_as_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source, target = root / "source", root / "target"
            source.mkdir()

            def create_other_target():
                target.mkdir()
                (target / "other").write_bytes(b"belongs to another writer")

            with patch.object(terrain, "prepare_output", side_effect=lambda *args: (create_other_target(), target)[1]):
                with self.assertRaises(FileExistsError) as err:
                    terrain.emit(source, target, {}, {})
            self.assertNotIn("Partial component output", str(err.exception))
            with self.assertRaisesRegex(terrain.Refusal, "Output must be new"):
                terrain.emit(source, target, {}, {})
            self.assertEqual(list(target.iterdir()), [target / "other"])
            self.assertEqual((target / "other").read_bytes(), b"belongs to another writer")

    def test_receipt_race_preserves_another_writers_final(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source, output = root / "source", root / "new"
            source.mkdir()
            receipt = output / "TERRAIN-COMPONENT-RECEIPT.json"
            competing = b'{"owner": "another writer"}\n'
            payloads = {name: b"x" for name in terrain.OUTPUTS}
            report = {"outputs": {name: {"bytes": 1, "sha256": terrain.sha(raw)}
                                  for name, raw in payloads.items()}}
            real_replace, real_link, real_rename = os.replace, os.link, os.rename

            def race(commit):
                def commit_after_competing_writer(*args, **kwargs):
                    with receipt.open("xb") as stream:
                        stream.write(competing)
                    return commit(*args, **kwargs)
                return commit_after_competing_writer

            with patch.object(os, "replace", race(real_replace)), \
                 patch.object(os, "link", race(real_link)), \
                 patch.object(os, "rename", race(real_rename)):
                with self.assertRaisesRegex(terrain.Refusal, "Partial component output retained"):
                    terrain.emit(source, output, report, payloads)
            self.assertEqual(receipt.read_bytes(), competing)
            self.assertEqual(len(list(output.glob("*.pending"))), 1)

    def test_replaced_output_is_not_reported_as_retained_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source, output, moved = root / "source", root / "new", root / "moved"
            source.mkdir()
            payloads = {name: b"x" for name in terrain.OUTPUTS}
            report = {"outputs": {name: {"bytes": 1, "sha256": terrain.sha(raw)}
                                  for name, raw in payloads.items()}}
            real_open = Path.open

            def replace_before_failure(path, mode="r", *args, **kwargs):
                if path == output / terrain.HEIGHT and mode == "xb":
                    output.rename(moved)
                    output.mkdir()
                    (output / "owner").write_bytes(b"replacement")
                    raise OSError("fixture failure after replacement")
                return real_open(path, mode, *args, **kwargs)

            with patch.object(Path, "open", replace_before_failure):
                with self.assertRaisesRegex(terrain.Refusal, "identity could not be confirmed") as err:
                    terrain.emit(source, output, report, payloads)
            self.assertNotIn("Partial component output retained", str(err.exception))
            self.assertIn("fixture failure after replacement", str(err.exception))
            self.assertEqual(list(output.iterdir()), [output / "owner"])
            self.assertEqual((output / "owner").read_bytes(), b"replacement")
            self.assertEqual((moved / terrain.HGT).read_bytes(), b"x")

    def test_publication_unavailable_retains_pending_without_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source, output = root / "source", root / "new"
            source.mkdir()
            payloads = {name: b"x" for name in terrain.OUTPUTS}
            report = {"outputs": {name: {"bytes": 1, "sha256": terrain.sha(raw)}
                                  for name, raw in payloads.items()}}
            with patch.object(os, "rename" if os.name == "nt" else "link",
                              side_effect=NotImplementedError("fixture unsupported publication")):
                with self.assertRaisesRegex(terrain.Refusal, "fixture unsupported publication"):
                    terrain.emit(source, output, report, payloads)
            self.assertFalse((output / "TERRAIN-COMPONENT-RECEIPT.json").exists())
            pending, = output.glob("*.pending")
            self.assertEqual(json.loads(pending.read_bytes())["outputs"], report["outputs"])

    def test_windows_publication_uses_no_replace_rename(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pending, receipt = root / "stage.pending", root / "receipt.json"
            pending.write_bytes(b"staged receipt")
            receipt.write_bytes(b"another receipt")
            identity = terrain.output_identity(root)
            with patch.object(os, "rename", side_effect=FileExistsError("occupied")) as rename:
                with patch.object(terrain, "os", SimpleNamespace(name="nt", path=os.path, rename=rename)):
                    with self.assertRaises(FileExistsError):
                        terrain.publish_receipt(root, identity, pending, receipt, pending.lstat())
                rename.assert_called_once_with(pending, receipt)
            self.assertEqual(pending.read_bytes(), b"staged receipt")
            self.assertEqual(receipt.read_bytes(), b"another receipt")

    @unittest.skipUnless(os.name == "posix", "POSIX directory-relative hard link")
    def test_publish_during_directory_swap_never_mutates_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source, output, moved = root / "source", root / "new", root / "moved"
            source.mkdir()
            receipt = output / "TERRAIN-COMPONENT-RECEIPT.json"
            payloads = {name: b"x" for name in terrain.OUTPUTS}
            report = {"outputs": {name: {"bytes": 1, "sha256": terrain.sha(raw)}
                                  for name, raw in payloads.items()}}
            real_link = os.link

            def link_after_swap(src, dst, **kwargs):
                output.rename(moved)
                output.mkdir()
                receipt.write_bytes(b"replacement receipt")
                return real_link(src, dst, **kwargs)

            with patch.object(os, "link", link_after_swap):
                with self.assertRaisesRegex(terrain.Refusal, "identity could not be confirmed"):
                    terrain.emit(source, output, report, payloads)
            self.assertEqual(list(output.iterdir()), [receipt])
            self.assertEqual(receipt.read_bytes(), b"replacement receipt")
            self.assertEqual(json.loads((moved / receipt.name).read_bytes())["outputs"], report["outputs"])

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
