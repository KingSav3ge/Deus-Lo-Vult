"""Small baseline-anchored geography union integration; all native gates UNRUN.

Real frozen CW/header functions and the real geography byte-union/inverse code
run over tiny inputs. Only _union_checks is explicitly replaced by a labelled
composition fixture: it is not physical, island-access, campaign or historical
qualification. No actual payload/runtime/UI/PowerShell/CMD files are accessed.
"""
from __future__ import annotations

from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
import copy
import importlib.util
import io
import itertools
import json
import marshal
from pathlib import Path
import struct
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prior = load_module("_geo_integration_terrain_fixtures", ROOT / "tests/test_current_1180_terrain_integration.py")
fixtures, builder, adapter, host = prior.fixtures, prior.builder, prior.helper, prior.host
producer = prior.producer
geo = load_module("_geo_integration_union", ROOT / "tools/current_1180_geography.py")
om = load_module("_geo_integration_ometepe", ROOT / "tools/build_ometepe_rincon_component.py")
metadata = fixtures.metadata
MAP_SETS = ((), ("ometepe-rincon",))
TERRAIN_SETS, REPAIR_SETS = prior.TERRAIN_SETS, prior.REPAIR_SETS
ORIGINAL_MAP_COMPONENTS = builder.map_components


def tga(width, height, byte):
    header = bytearray(18)
    header[2], header[16] = 2, 24
    struct.pack_into("<HH", header, 12, width, height)
    return bytes(header) + bytes([byte]) * (3 * width * height)


class MapComponentIntegrationTests(unittest.TestCase):
    copy_spec = prior.TerrainIntegrationTests.copy_spec
    make_host_fixture = prior.TerrainIntegrationTests.make_host_fixture
    make_ireland_fixture = prior.TerrainIntegrationTests.make_ireland_fixture
    fixture_components = prior.TerrainIntegrationTests.fixture_components
    fixture_terrain = prior.TerrainIntegrationTests.fixture_terrain
    expected_terrain_bytes = prior.TerrainIntegrationTests.expected_terrain_bytes
    small_transform = prior.TerrainIntegrationTests.small_transform
    new_output = prior.TerrainIntegrationTests.new_output

    def setUp(self):
        prior.TerrainIntegrationTests.setUp(self)
        self.physical.update({producer.HGT: struct.pack("<IIffff", 2, 2, 1.0, 1.0, 1.0, 1.0),
                              producer.HEIGHT: tga(2, 2, 10), producer.ROUGH: tga(2, 2, 20)})
        self.ground, self.climate = tga(2, 2, 30), tga(2, 2, 40)
        self.originals.update(self.physical)
        self.originals.update({geo.GROUND: self.ground, geo.CLIMATE: self.climate})
        # A distinct technical carrier lets the real JSON span patcher prove
        # that the1254 count field remains disjoint from the tiny host rows.
        rows = om._json(self.cw_before)
        rows.append({"index": 1254, "region": "Tepan_Milli_province", "rgb": [77, 88, 99],
                     "candidate_tiles": 156, "active": False, "city_game_xy": None,
                     "ports_game_xy": [], "owner": "unchanged", "nested": {"candidate_tiles": 156}})
        self.cw_before = b"\xef\xbb\xbf" + json.dumps(rows, ensure_ascii=False, indent=3).replace("\n", "\r\n").encode() + b"\r\n"
        self.cw_after = self.cw_before.replace(b'"candidate_tiles": 19', b'"candidate_tiles": 20').replace(b'"candidate_tiles": 21', b'"candidate_tiles": 20')
        self.originals[host.CW] = self.cw_before
        for name in (host.CW, *self.physical, geo.GROUND, geo.CLIMATE):
            self.files[name] = self.copy_spec("payload/" + name, self.originals[name])
        # Retain a real observed reconstruction recipe on a geography input.
        height_source = bytearray(self.physical[producer.HEIGHT])
        height_source[18] = 99
        entry = self.copy_spec("payload/" + producer.HEIGHT, bytes(height_source))
        entry.pop("operation")
        entry.update(metadata(self.physical[producer.HEIGHT]))
        entry["recipe"] = {"kind": "byte_edits", "edits": [{"offset": 18, "before_hex": "63", "after_hex": "0a"}]}
        self.files[producer.HEIGHT] = entry
        self.host_contract["crosswalk"].update(rows=3, bytes=len(self.cw_before),
                                              source_sha256=metadata(self.cw_before)["sha256"],
                                              postimage_sha256=metadata(self.cw_after)["sha256"])
        self.components["host5"]["inputs"][host.CW] = metadata(self.cw_before)
        self.components["host5"]["outputs"][host.CW] = metadata(self.cw_after)
        self.ledgers = {
            "etna": {producer.HGT: [{"offset": 8, "before_hex": "00", "after_hex": "01"}],
                     producer.HEIGHT: [{"offset": 18, "before_hex": "0a", "after_hex": "0b"}],
                     producer.ROUGH: [{"offset": 18, "before_hex": "14", "after_hex": "15"}]},
            "eryri": {producer.HGT: [{"offset": 12, "before_hex": "00", "after_hex": "02"}],
                      producer.HEIGHT: [{"offset": 21, "before_hex": "0a", "after_hex": "0c"}],
                      producer.ROUGH: [{"offset": 21, "before_hex": "14", "after_hex": "16"}]}}
        self.terrain_inputs = {name: metadata(raw) for name, raw in self.physical.items()}
        self.terrain_inputs.update({host.MAP: metadata(self.map_before), host.CW: metadata(self.cw_before)})
        self.recipe["inputs"] = {name: metadata(raw) for name, raw in self.physical.items()}
        self.recipe["components"] = {name: {"edits": rows} for name, rows in self.ledgers.items()}
        self.recipe["map_crosswalk_guard_pairs"] = [
            {"name": "observed47", "map_sha256": metadata(self.map_before)["sha256"], "crosswalk_sha256": metadata(self.cw_before)["sha256"]},
            {"name": "host5", "map_sha256": metadata(self.map_after)["sha256"], "crosswalk_sha256": metadata(self.cw_after)["sha256"]}]
        self.terrain_postimages = {"+".join(selected): self.expected_terrain_bytes(selected) for selected in TERRAIN_SETS[1:]}
        self.recipe["postimages"] = {key: {name: metadata(raw) for name, raw in values.items()} for key, values in self.terrain_postimages.items()}
        self.om_patch = {"stable_id": 1254, "region": "Tepan_Milli_province", "rgb": [77, 88, 99],
                         "field": "candidate_tiles", "before": 156, "after": 163}
        self.om_cw_after = om._patch_crosswalk(self.cw_before, self.om_patch)
        self.om_edits = {
            geo.MAP: [{"offset": 18, "before": self.map_before[18:21].hex(), "after": "63584d"}],
            geo.HGT: [{"offset": 16, "before": "00", "after": "03"}],
            geo.HEIGHT: [{"offset": 24, "before": "0a", "after": "0d"}],
            geo.ROUGH: [{"offset": 24, "before": "14", "after": "17"}],
            geo.GROUND: [{"offset": 18, "before": "1e", "after": "1f"}],
            geo.CLIMATE: [{"offset": 18, "before": "28", "after": "29"}]}
        om_files = {}
        for name in geo.MAP_FILES:
            width, height, kind = (8, 5, "tga24") if name == geo.MAP else (2, 2, "hgt_float32" if name == geo.HGT else "tga24")
            om_files[name] = {"header": {"width": width, "height": height, "format": kind}, "edits": self.om_edits[name]}
        self.om_recipe = {"files": om_files, "crosswalk_patch": self.om_patch, "profiles": {"runtime47": {
            "files": {name: {"bytes": len(self.originals[name]), "source_sha256": metadata(self.originals[name])["sha256"],
                              "postimage_sha256": metadata(self.project(self.originals[name], self.om_edits[name]))["sha256"]}
                      for name in geo.MAP_FILES},
            "crosswalk": {"bytes": len(self.cw_before), "source_sha256": metadata(self.cw_before)["sha256"],
                          "postimage_sha256": metadata(self.om_cw_after)["sha256"]}}}}
        self.geo_inputs = {name: metadata(self.originals[name]) for name in geo.INPUTS}
        self.union_outputs = {}
        for flags in itertools.product((False, True), repeat=4):
            labels = tuple(name for name, enabled in zip(geo.LABELS, flags) if enabled)
            self.union_outputs[labels] = self.expected_union(labels)
        self.contract = {"input_bindings": {name: {"actual": self.geo_inputs[name], "observed_plan_binding": copy.deepcopy(self.files[name])} for name in geo.INPUTS}}
        self.union_calls, self.metadata_calls = [], []
        mock.patch.object(builder, "map_components", side_effect=self.fixture_map_components).start()
        mock.patch.object(geo, "_union_checks", side_effect=self.small_union_checks).start()

    @staticmethod
    def project(raw, edits):
        # Explicit fixture projection, independent of the production coalescer.
        result = bytearray(raw)
        for edit in edits:
            after = bytes.fromhex(edit["after"])
            result[edit["offset"]:edit["offset"] + len(after)] = after
        return bytes(result)

    def expected_union(self, labels):
        outputs = {name: self.originals[name] for name in geo.OUTPUTS}
        if "ometepe-rincon" in labels:
            for name, edits in self.om_edits.items():
                outputs[name] = self.project(outputs[name], edits)
            outputs[geo.CW] = self.om_cw_after
        if "host5" in labels:
            outputs[geo.MAP] = self.project(outputs[geo.MAP], self.host_contract["map"]["edits"])
            outputs[geo.CW] = outputs[geo.CW].replace(b'"candidate_tiles": 19', b'"candidate_tiles": 20').replace(b'"candidate_tiles": 21', b'"candidate_tiles": 20')
        for label in (name for name in ("etna", "eryri") if name in labels):
            for name, rows in self.ledgers[label].items():
                outputs[name] = self.project(outputs[name], [{"offset": row["offset"], "after": row["after_hex"]} for row in rows])
        return outputs

    def fixture_map_components(self, plan, names, repair_names=(), terrain_names=(), saved_names=()):
        if not names:
            return None, None
        try:
            selected = geo.selected_names(names)
            self.metadata_calls.append(list(selected))
            repairs = {name: self.components[name] for name in adapter.selected_names(repair_names)}
            terrain_selected = adapter.selected_terrain_names(terrain_names)
            labels = [name for name in geo.LABELS if name == "ometepe-rincon" or name in repairs or name in terrain_selected]
            context = {"adapter": adapter, "contract": self.contract, "om": om, "om_recipe": self.om_recipe,
                       "terrain_tool": self.terrain_tool, "terrain_recipe": self.recipe, "repairs": repairs,
                       "terrain_selected": terrain_selected, "selected": selected, "labels": labels,
                       "inputs": self.geo_inputs, "outputs": {name: metadata(raw) for name, raw in self.union_outputs[tuple(labels)].items()},
                       "binding": {"path": "fixture-small-geography-v2", "sha256": "a" * 64}}
            geo.validate_bindings(plan, context, saved_names)
            return geo, context
        except ValueError as error:
            raise builder.BuildError("Map-component metadata validation failed: " + str(error)) from error

    def small_union_checks(self, original, outputs, all_edits, context):
        """Composition-only stand-in; no physical/native success is asserted."""
        self.assertEqual(set(original), set(geo.INPUTS))
        self.assertEqual(set(outputs), set(geo.OUTPUTS))
        for name in geo.INPUTS:
            self.assertEqual(original[name], self.originals[name])
        self.union_calls.append({"labels": list(context["labels"]), "edits": copy.deepcopy(all_edits)})
        return {"fixture_scope": "small_byte_composition_only_physical_checks_not_run",
                "fixture_semantics_unqualified": True}

    def run_builder(self, maps=(), repairs=(), terrain=(), saved=False, controls="observed", output=None, schema=False):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")
        args = ["--repo-root", str(self.repo), "--controls", controls]
        for option, names in (("--map-component", maps), ("--repair", repairs), ("--terrain", terrain)):
            for name in names:
                args.extend((option, name))
        if saved:
            args.append("--saved-user-edits")
        if output is not None:
            args.extend(("--output-new", str(output)))
        if schema:
            args.append("--schema-only")
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = builder.main(args)
        return code, json.loads(stdout.getvalue()) if stdout.getvalue() else None, stderr.getvalue()

    def prepared(self, repair_names=(), terrain_names=()):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")
        _, specs, _, _ = builder.load_plan(self.plan_path, {"repository": self.repo, "original_donor_backup": None, "reviewed_recovery": None})
        repairs = builder.preflight_repairs(self.plan, specs, list(repair_names))
        terrain = builder.preflight_terrain(self.plan, specs, list(terrain_names), repairs)
        _, context = self.fixture_map_components(self.plan, ["ometepe-rincon"], list(repair_names), list(terrain_names))
        def reconstruct(spec):
            stream = io.BytesIO()
            builder.transfer(spec, stream)
            return stream.getvalue()
        return specs, repairs, terrain, context, reconstruct

    def test_all_128_builds_keep_observed_proof_and_write_shared_targets_once(self):
        for index, (maps, repairs, terrain, saved, controls) in enumerate(itertools.product(MAP_SETS, REPAIR_SETS, TERRAIN_SETS, (False, True), ("observed", "portable"))):
            with self.subTest(maps=maps, repairs=repairs, terrain=terrain, saved=saved, controls=controls):
                output = self.new_output(str(index))
                writes, baseline = Counter(), []
                original_write, original_verify = Path.write_bytes, builder.verify_output
                def verified(folder, expected, receipt_present=False):
                    result = original_verify(folder, expected, receipt_present)
                    baseline.append(True)
                    return result
                def write(path, raw):
                    if path.is_relative_to(output) and path.relative_to(output).as_posix() in geo.OUTPUTS:
                        self.assertTrue(baseline)
                        writes[path.relative_to(output).as_posix()] += 1
                    return original_write(path, raw)
                calls = len(self.union_calls)
                with mock.patch.object(Path, "write_bytes", new=write), mock.patch.object(builder, "verify_output", side_effect=verified):
                    code, result, error = self.run_builder(maps, repairs, terrain, saved, controls, output)
                self.assertEqual((code, error), (0, ""))
                receipt = json.loads((output / builder.RECEIPT_NAME).read_bytes())
                proof = receipt["exact_observed_replay"]
                self.assertTrue(proof["passed"])
                self.assertEqual(proof["files"], len(self.originals))
                self.assertEqual(proof["bytes"], sum(map(len, self.originals.values())))
                for field, expected in adapter.BASELINE.items():
                    self.assertEqual(proof[field], expected)
                self.assertEqual(result["map_components"], list(maps))
                self.assertEqual(receipt["map_components"]["selected"], list(maps))
                self.assertEqual(receipt["derived_profile"], bool(maps or repairs or terrain or saved or controls == "portable"))
                self.assertEqual(receipt["native_tests"], "UNRUN")
                labels = tuple(name for name in geo.LABELS if name in maps or name in repairs or name in terrain)
                expected = dict(self.originals)
                expected.update(self.union_outputs[labels])
                if "ireland-model-case" in repairs:
                    expected[fixtures.MODEL] = self.model_after
                if saved:
                    expected[fixtures.USER] = b"experimental user settings"
                for name, raw in expected.items():
                    if controls == "portable" and name in builder.CONTROL_NAMES:
                        continue
                    self.assertEqual((output / name).read_bytes(), raw)
                self.assertEqual(receipt["final_manifest"], {name: metadata((output / name).read_bytes()) for name in self.originals})
                self.assertEqual({p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}, set(self.originals) | {builder.RECEIPT_NAME})
                self.assertEqual(len(self.union_calls) - calls, bool(maps))
                if maps:
                    self.assertEqual(writes, Counter({name: 1 for name in geo.OUTPUTS}))
                    report = receipt["map_components"]["component"]
                    self.assertEqual(report["selected_map_components"], list(labels))
                    self.assertEqual(report["native_test"], "UNRUN")
                    self.assertEqual(report["cache_test"], "UNRUN")
                    self.assertTrue(report["exact_inverses"])
                    self.assertTrue(report["reverse_order_identical"])
                    self.assertTrue(report["technical_geography_only"])
                    self.assertEqual(report["observed_input_files"], self.geo_inputs)
                    self.assertEqual(report["final_output_files"], {name: metadata(expected[name]) for name in geo.OUTPUTS})
                    self.assertEqual(report["fixture_scope"], "small_byte_composition_only_physical_checks_not_run")
                    self.assertTrue(any("affiliation remains unqualified" in hold for hold in report["holds"]))
                    self.assertTrue(any("access" in hold and "UNRUN" in hold for hold in report["holds"]))
                    for report in receipt["repairs"]["components"]:
                        self.assertIn("standalone_baseline_preflight", report["proof_scope"])
                    if terrain:
                        self.assertIn("standalone_baseline_preflight", receipt["terrain"]["component"]["proof_scope"])
                else:
                    self.assertIsNone(receipt["map_components"]["component"])

    def test_64_verify_only_combinations_do_not_write(self):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")
        before = {p.relative_to(self.repo).as_posix(): p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}
        for maps, repairs, terrain, saved in itertools.product(MAP_SETS, REPAIR_SETS, TERRAIN_SETS, (False, True)):
            with self.subTest(maps=maps, repairs=repairs, terrain=terrain, saved=saved):
                code, result, error = self.run_builder(maps, repairs, terrain, saved)
                self.assertEqual((code, error), (0, ""))
                self.assertEqual(result["writes"], 0)
                self.assertEqual(result["map_components"], list(maps))
                self.assertEqual(result["native_tests"], "UNRUN")
                self.assertEqual({p.relative_to(self.repo).as_posix(): p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}, before)

    def test_64_schema_only_combinations_read_no_payloads(self):
        for entry in [*self.files.values(), self.saved_entry]:
            (self.repo / entry["source"]["path"]).unlink()
        with mock.patch.object(builder, "existing_root", side_effect=AssertionError("No provider resolution")), mock.patch.object(builder, "transfer", side_effect=AssertionError("No payload read")), mock.patch.object(builder, "preflight", side_effect=AssertionError("No payload preflight")):
            for maps, repairs, terrain, saved in itertools.product(MAP_SETS, REPAIR_SETS, TERRAIN_SETS, (False, True)):
                with self.subTest(maps=maps, repairs=repairs, terrain=terrain, saved=saved):
                    code, result, error = self.run_builder(maps, repairs, terrain, saved, schema=True)
                    self.assertEqual((code, error), (0, ""))
                    self.assertEqual(result["payloads_opened"], 0)
                    self.assertEqual(result["writes"], 0)
        self.assertEqual(self.union_calls, [])
        self.assertEqual(self.transform_calls, [])

    def test_default_off_does_not_load_or_preflight_ometepe(self):
        self.assertEqual(builder.parser().parse_args([]).map_component, [])
        original = Path.read_bytes
        def guarded(path):
            if path.name in {"current_1180_geography.py", "ometepe-full-build-v2.json", "build_ometepe_rincon_component.py", "ometepe-rincon-v1.json"}:
                raise AssertionError("Default must not load Ometepe metadata/code")
            return original(path)
        with mock.patch.object(builder, "map_components", side_effect=ORIGINAL_MAP_COMPONENTS), mock.patch.object(Path, "read_bytes", new=guarded), mock.patch.object(om, "_native_header", side_effect=AssertionError("No standalone Ometepe input work")):
            for schema in (False, True):
                code, result, error = self.run_builder(schema=schema)
                self.assertEqual((code, error), (0, ""))
                self.assertEqual(result["map_components"], [])
        self.assertEqual(self.metadata_calls, [])
        self.assertEqual(self.union_calls, [])

    def test_selection_types_duplicates_and_complete_nine_bindings(self):
        for value in (None, "ometepe-rincon", [True], ["other"], ["ometepe-rincon", "ometepe-rincon"]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                geo.selected_names(value)
        specs, repairs, terrain, context, reconstruct = self.prepared()
        for name in geo.INPUTS:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "reconstructed input missing"):
                geo.prepare(self.plan, [spec for spec in specs if spec["name"] != name], context, repairs, terrain, reconstruct)
        for kind in ("missing_input", "extra_input", "missing_output", "extra_output"):
            altered = dict(context, inputs=dict(context["inputs"]), outputs=dict(context["outputs"]))
            if kind == "missing_input": altered["inputs"].pop(geo.FEATURE)
            elif kind == "extra_input": altered["inputs"][fixtures.USER] = metadata(self.originals[fixtures.USER])
            elif kind == "missing_output": altered["outputs"].pop(geo.GROUND)
            else: altered["outputs"][geo.FEATURE] = self.geo_inputs[geo.FEATURE]
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "Incomplete geography inputs/outputs"):
                geo.validate_bindings(self.plan, altered)

    def test_original_provider_recipe_identity_stale_cache_and_saved_aliases(self):
        _, _, _, context, _ = self.prepared()
        plan = copy.deepcopy(self.plan)
        plan["files"][geo.HEIGHT]["recipe"]["edits"][0]["offset"] += 1
        with self.assertRaisesRegex(ValueError, "original provider/recipe binding differs"):
            geo.validate_bindings(plan, context)
        for name in geo.INPUTS:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Saved edit overlaps"):
                geo.validate_bindings(self.plan, context, [name.upper().replace("/", "\\")])
        self.files[geo.BASE + "map.rwm"] = self.copy_spec("payload/stale-map-cache", b"stale cache")
        output = self.new_output()
        code, _, error = self.run_builder(("ometepe-rincon",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("map.rwm", error)
        self.assertFalse(output.exists())

    def test_complete_host_pair_and_other_cross_layer_collisions(self):
        _, _, _, context, _ = self.prepared(repair_names=("host5",))
        component = context["repairs"]["host5"]
        for outputs in ({geo.MAP: component["outputs"][geo.MAP]}, {**component["outputs"], fixtures.MODEL: metadata(self.model_after)}):
            altered = dict(context, repairs={"host5": {**component, "outputs": outputs}})
            with self.subTest(outputs=list(outputs)), self.assertRaisesRegex(ValueError, "complete exact pair|exactly its existing"):
                geo.validate_bindings(self.plan, altered)
        component = self.components["ireland-model-case"]
        for kind in ("target", "dependency"):
            changed = {**component, "inputs": dict(component["inputs"]), "outputs": dict(component["outputs"]), "dependencies": dict(component["dependencies"])}
            if kind == "target":
                changed["inputs"][geo.GROUND] = self.geo_inputs[geo.GROUND]
                changed["outputs"][geo.GROUND] = self.geo_inputs[geo.GROUND]
            else:
                changed["dependencies"][geo.GROUND] = self.geo_inputs[geo.GROUND]
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "overlap"):
                geo.validate_bindings(self.plan, dict(context, repairs={"ireland-model-case": changed}))

    def test_corrupt_source_preimage_and_final_posthash_fail_before_output(self):
        path = self.repo / self.files[geo.GROUND]["source"]["path"]
        original = path.read_bytes()
        path.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        output = self.new_output("source")
        code, _, error = self.run_builder(("ometepe-rincon",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("source size/SHA-256 mismatch", error)
        self.assertFalse(output.exists())
        path.write_bytes(original)
        edit = self.om_edits[geo.GROUND][0]
        edit["before"] = "ff"
        output = self.new_output("preimage")
        code, _, error = self.run_builder(("ometepe-rincon",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("Stale geography ledger preimage", error)
        self.assertFalse(output.exists())
        edit["before"] = "1e"
        _, _, _, context, _ = self.prepared()
        context["outputs"][geo.GROUND] = {"bytes": len(self.ground), "sha256": "0" * 64}
        specs, prepared_repairs, prepared_terrain, _, reconstruct = self.prepared()
        with self.assertRaisesRegex(ValueError, "Final geography union"):
            geo.prepare(self.plan, specs, context, prepared_repairs, prepared_terrain, reconstruct)

    def test_prepared_repair_and_terrain_sets_hashes_guards_and_native_claims(self):
        specs, repairs, terrain, context, reconstruct = self.prepared(("host5",), ("etna",))
        for kind in ("missing_repair", "wrong_repair", "missing_terrain", "wrong_terrain", "native", "guard"):
            r = dict(repairs, outputs=dict(repairs["outputs"]))
            t = dict(terrain, outputs=dict(terrain["outputs"]), report=dict(terrain["report"]))
            if kind == "missing_repair": r["outputs"].pop(geo.CW)
            elif kind == "wrong_repair": r["outputs"][geo.CW] = self.cw_before
            elif kind == "missing_terrain": t["outputs"].pop(geo.HGT)
            elif kind == "wrong_terrain": t["outputs"][geo.HGT] = self.physical[geo.HGT]
            elif kind == "native": t["report"]["native_test"] = "PASS"
            else: t["report"]["guard_pair"] = "observed47"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                geo.prepare(self.plan, specs, context, r, t, reconstruct)

    def test_disjoint_ledger_guard_rejects_identical_overlapping_replacement(self):
        edit = {"offset": 1, "before": "62", "after": "78"}
        self.assertEqual(geo.apply(b"abc", [edit]), b"axc")
        for rows in ([edit, dict(edit)], [edit, {"offset": 1, "before": "62", "after": "79"}]):
            with self.assertRaisesRegex(ValueError, "Overlapping"):
                geo.apply(b"abc", rows)
        with self.assertRaisesRegex(ValueError, "token width changed"):
            geo._delta(b"abc", b"abcd")

    def test_cw_union_changes_only_distinct_candidate_rows_and_preserves_serialization(self):
        specs, repairs, terrain, context, reconstruct = self.prepared(("host5",), ("etna", "eryri"))
        result = geo.prepare(self.plan, specs, context, repairs, terrain, reconstruct)
        expected = self.om_cw_after.replace(b'"candidate_tiles": 19', b'"candidate_tiles": 20').replace(b'"candidate_tiles": 21', b'"candidate_tiles": 20')
        self.assertEqual(result["outputs"][geo.CW], expected)
        self.assertTrue(expected.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"\r\n", expected)
        self.assertIn(b'"candidate_tiles": 156', expected)  # untouched nested member
        self.assertIn(b'"owner": "unchanged"', expected)
        self.assertEqual(result["report"]["crosswalk_count_rows"], [1, 2, 1254])
        for kind in ("field", "id"):
            patch = dict(self.om_patch)
            patch["field" if kind == "field" else "stable_id"] = "owner" if kind == "field" else 9999
            recipe = {**self.om_recipe, "crosswalk_patch": patch}
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                geo.prepare(self.plan, specs, dict(context, om_recipe=recipe), repairs, terrain, reconstruct)

    def test_cw_carrier_overlap_is_rejected_even_if_same_replacement(self):
        specs, repairs, terrain, context, reconstruct = self.prepared(("host5",))
        recipe = copy.deepcopy(self.om_recipe)
        recipe["crosswalk_patch"] = {"stable_id": 1, "region": "Host_Province", "rgb": [11, 22, 33], "field": "candidate_tiles", "before": 19, "after": 20}
        changed = om._patch_crosswalk(self.cw_before, recipe["crosswalk_patch"])
        recipe["profiles"]["runtime47"]["crosswalk"]["postimage_sha256"] = metadata(changed)["sha256"]
        with self.assertRaisesRegex(ValueError, "crosswalk carrier overlap"):
            geo.prepare(self.plan, specs, dict(context, om_recipe=recipe), repairs, terrain, reconstruct)

    def test_actual_union_readback_corruption_retains_partial_and_refuses_reuse(self):
        output = self.new_output()
        expected = self.union_outputs[("ometepe-rincon", "host5", "etna")][geo.GROUND]
        original = builder.hash_file
        damaged = []
        def corrupt(path):
            if path == output / geo.GROUND and path.read_bytes() == expected and not damaged:
                raw = bytearray(expected)
                raw[-1] ^= 1
                path.write_bytes(raw)
                damaged.append(path)
            return original(path)
        with mock.patch.object(builder, "hash_file", side_effect=corrupt):
            code, _, error = self.run_builder(("ometepe-rincon",), ("host5",), ("etna",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("geography payload readback mismatch", error)
        self.assertIn("partial output retained", error)
        self.assertTrue(damaged)
        self.assertFalse((output / builder.RECEIPT_NAME).exists())
        code, _, error = self.run_builder(("ometepe-rincon",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("already exists", error)

    def production_metadata_copy(self):
        root = self.base / "producer-metadata-copy"
        for relative in (geo.CONTRACT_PATH, geo.OM_CODE, geo.OM_RECIPE, geo.TERRAIN_CODE, geo.TERRAIN_RECIPE):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / relative).read_bytes())
        return root

    def test_real_loader_pins_contract_and_verified_producer_source_metadata(self):
        root = self.production_metadata_copy()
        loaded = geo.load(root, ["ometepe-rincon"], [], [], adapter)
        self.assertEqual(set(loaded["inputs"]), set(geo.INPUTS))
        self.assertEqual(set(loaded["outputs"]), set(geo.OUTPUTS))
        self.assertEqual(loaded["labels"], ["ometepe-rincon"])
        for relative in (geo.CONTRACT_PATH, geo.OM_CODE, geo.OM_RECIPE, geo.TERRAIN_CODE, geo.TERRAIN_RECIPE):
            path = root / relative
            original = path.read_bytes()
            path.write_bytes(original + b" ")
            with self.subTest(path=relative), self.assertRaisesRegex(ValueError, "Pinned component hash differs"):
                geo.load(root, ["ometepe-rincon"], [], [], adapter)
            path.write_bytes(original)

    def test_verified_producer_source_ignores_matching_timestamp_pyc_shadows(self):
        root = self.production_metadata_copy()
        for relative in (geo.OM_CODE, geo.TERRAIN_CODE):
            source = root / relative
            stat = source.stat()
            shadow = compile("raise AssertionError('A cached producer must never execute')", str(source), "exec")
            raw = importlib.util.MAGIC_NUMBER + struct.pack("<III", 0, int(stat.st_mtime) & 0xffffffff, stat.st_size) + marshal.dumps(shadow)
            cached = Path(importlib.util.cache_from_source(str(source)))
            cached.parent.mkdir(parents=True, exist_ok=True)
            cached.write_bytes(raw)
            source.with_suffix(".pyc").write_bytes(raw)
        loaded = geo.load(root, ["ometepe-rincon"], [], [], adapter)
        self.assertEqual(loaded["om"].__file__, str(root / geo.OM_CODE))
        self.assertEqual(loaded["terrain_tool"].__file__, str(root / geo.TERRAIN_CODE))
        self.assertEqual(loaded["terrain_tool"].patch_bytes(b"abc", [{"offset": 1, "before_hex": "62", "after_hex": "78"}]), b"axc")

    def toy_adapter(self, raw=b"PROOF = 'verified raw source'\n"):
        tools = self.base / "toy-adapter-project" / "tools"
        tools.mkdir(parents=True)
        builder_anchor = tools / "build_current_1180.py"
        builder_anchor.write_bytes(b"# __file__ anchor only; never executed\n")
        source = tools / "toy_adapter.py"
        source.write_bytes(raw)
        return builder_anchor, source, raw

    def test_reviewed_glue_wrong_hash_refuses_before_executing_toy_source(self):
        anchor, source, raw = self.toy_adapter(b"raise AssertionError('Unreviewed toy source must not execute')\n")
        self.assertNotEqual(metadata(raw)["sha256"], "0" * 64)
        with mock.patch.object(builder, "__file__", str(anchor)):
            with self.assertRaisesRegex(builder.BuildError, "Reviewed build adapter hash differs"):
                builder._load_reviewed_adapter(source.name, "0" * 64, "_wrong_hash_toy_adapter")

    def test_reviewed_glue_refuses_parent_escape_from_its_own_tools_root(self):
        anchor, _, _ = self.toy_adapter()
        escaped = anchor.parent.parent / "escaped_adapter.py"
        raw = b"raise AssertionError('Escaped toy source must not execute')\n"
        escaped.write_bytes(raw)
        with mock.patch.object(builder, "__file__", str(anchor)):
            with self.assertRaisesRegex(builder.BuildError, "Build adapter escapes tools root"):
                builder._load_reviewed_adapter("../escaped_adapter.py", metadata(raw)["sha256"], "_escaped_toy_adapter")

    def test_reviewed_glue_executes_the_verified_buffer_if_file_changes_after_read(self):
        anchor, source, raw = self.toy_adapter()
        replacement = b"raise AssertionError('A second source read would execute changed bytes')\n"
        original_read, original_write = Path.read_bytes, Path.write_bytes
        reads = []
        def change_after_read(path):
            observed = original_read(path)
            if path == source:
                reads.append(path)
                original_write(path, replacement)
            return observed
        with mock.patch.object(builder, "__file__", str(anchor)), mock.patch.object(Path, "read_bytes", new=change_after_read):
            module = builder._load_reviewed_adapter(source.name, metadata(raw)["sha256"], "_changing_toy_adapter")
        self.assertEqual(module.PROOF, "verified raw source")
        self.assertEqual(reads, [source])
        self.assertEqual(source.read_bytes(), replacement)

    def test_reviewed_glue_ignores_valid_matching_timestamp_pyc_shadows(self):
        anchor, source, raw = self.toy_adapter()
        stat = source.stat()
        malicious = compile("raise AssertionError('Cached toy adapter must never execute')", str(source), "exec")
        pyc = importlib.util.MAGIC_NUMBER + struct.pack("<III", 0, int(stat.st_mtime) & 0xffffffff, stat.st_size) + marshal.dumps(malicious)
        cached = Path(importlib.util.cache_from_source(str(source)))
        cached.parent.mkdir(parents=True)
        cached.write_bytes(pyc)
        source.with_suffix(".pyc").write_bytes(pyc)
        with mock.patch.object(builder, "__file__", str(anchor)):
            module = builder._load_reviewed_adapter(source.name, metadata(raw)["sha256"], "_pyc_shadow_toy_adapter")
        self.assertEqual(module.PROOF, "verified raw source")
        self.assertEqual(module.__file__, str(source))
        self.assertEqual(source.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
