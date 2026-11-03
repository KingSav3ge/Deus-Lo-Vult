"""Small terrain adapter integration; no native/runtime/PowerShell execution.

The terrain transform below is explicitly a small adapter fixture, not the
21-million-node physical algorithm. It uses the admitted producer's real
patch_bytes/inverse guard. The producer's unchanged component tests retain its
native-format, geometry, water, roughness, marker, and physical-pair guards.
"""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import copy
import hashlib
import importlib.util
import io
import itertools
import json
import marshal
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fixtures = load_module("_terrain_integration_repair_fixtures", ROOT / "tests/test_current_1180_repairs.py")
builder, helper, host = fixtures.builder, fixtures.repairs, fixtures.host
producer = load_module("_terrain_integration_admitted_producer", ROOT / "tools/build_current_1180_terrain_component.py")
metadata = fixtures.metadata
TERRAIN_SETS = ((), ("etna",), ("eryri",), ("etna", "eryri"))
REPAIR_SETS = fixtures.REPAIR_SETS


class TerrainIntegrationTests(unittest.TestCase):
    # Reuse only the existing small fixture constructors, not their test methods.
    copy_spec = fixtures.RepairIntegrationTests.copy_spec
    make_host_fixture = fixtures.RepairIntegrationTests.make_host_fixture
    make_ireland_fixture = fixtures.RepairIntegrationTests.make_ireland_fixture
    fixture_components = fixtures.RepairIntegrationTests.fixture_components
    new_output = fixtures.RepairIntegrationTests.new_output

    def setUp(self):
        fixtures.RepairIntegrationTests.setUp(self)
        self.physical = {producer.HGT: b"01234567", producer.HEIGHT: b"abcdefgh",
                         producer.ROUGH: b"ABCDEFGH", producer.FEATURE: b"unchanged feature guard",
                         producer.TERRAIN: b"unchanged terrain-frame guard"}
        self.originals.update(self.physical)
        for name, raw in self.physical.items():
            self.files[name] = self.copy_spec("payload/" + name, raw)
        # Exercise provider-to-observed reconstruction before terrain too.
        entry = self.copy_spec("payload/" + producer.HEIGHT, b"Abcdefgh")
        entry.pop("operation")
        entry.update(metadata(self.physical[producer.HEIGHT]))
        entry["recipe"] = {"kind": "byte_edits", "edits": [{"offset": 0, "before_hex": "41", "after_hex": "61"}]}
        self.files[producer.HEIGHT] = entry
        self.ledgers = {
            "etna": {producer.HGT: [{"offset": 1, "before_hex": "31", "after_hex": "45"}],
                     producer.HEIGHT: [{"offset": 1, "before_hex": "62", "after_hex": "65"}],
                     producer.ROUGH: [{"offset": 1, "before_hex": "42", "after_hex": "4b"}]},
            "eryri": {producer.HGT: [{"offset": 5, "before_hex": "35", "after_hex": "52"}],
                      producer.HEIGHT: [{"offset": 5, "before_hex": "66", "after_hex": "72"}],
                      producer.ROUGH: [{"offset": 5, "before_hex": "46", "after_hex": "53"}]}}
        self.terrain_inputs = {name: metadata(raw) for name, raw in self.physical.items()}
        self.terrain_inputs.update({host.MAP: metadata(self.map_before), host.CW: metadata(self.cw_before)})
        self.recipe = {"fixture_kind": "small_adapter_only_not_physical_qualification",
                       "inputs": {name: metadata(raw) for name, raw in self.physical.items()},
                       "components": {name: {"edits": rows} for name, rows in self.ledgers.items()},
                       "map_crosswalk_guard_pairs": [
                           {"name": "observed47", "map_sha256": metadata(self.map_before)["sha256"], "crosswalk_sha256": metadata(self.cw_before)["sha256"]},
                           {"name": "host5", "map_sha256": metadata(self.map_after)["sha256"], "crosswalk_sha256": metadata(self.cw_after)["sha256"]}],
                       "postimages": {}}
        self.terrain_postimages = {}
        for selected in TERRAIN_SETS[1:]:
            payloads = self.expected_terrain_bytes(selected)
            self.terrain_postimages["+".join(selected)] = payloads
            self.recipe["postimages"]["+".join(selected)] = {name: metadata(raw) for name, raw in payloads.items()}
        self.transform_calls = []
        self.terrain_tool = SimpleNamespace(OUTPUTS=producer.OUTPUTS, REGIONS=host.MAP, CROSSWALK=host.CW,
                                            transform=self.small_transform)
        self.terrain_binding = {"code": "fixture-only-small-adapter", "code_sha256": "e" * 64,
                                "recipe": "fixture-only-two-disjoint-ledgers", "recipe_sha256": "f" * 64}
        mock.patch.object(builder, "terrain_components", side_effect=self.fixture_terrain).start()

    def expected_terrain_bytes(self, selected):
        # This is only the tiny ledger's expected byte projection. Native
        # physical validation is deliberately not simulated by this fixture.
        return {name: producer.patch_bytes(self.physical[name], sorted(
                    [row for component in selected for row in self.ledgers[component][name]],
                    key=lambda row: row["offset"])) for name in producer.OUTPUTS}

    def small_transform(self, inputs, recipe, selected):
        """Labelled stand-in for adapter wiring; actual byte edit guard is real."""
        self.transform_calls.append({"selected": list(selected), "inputs": dict(inputs)})
        if set(inputs) != set(self.terrain_inputs):
            raise ValueError("Small adapter fixture needs exactly seven inputs")
        for name, expected in recipe["inputs"].items():
            helper._check(inputs[name], expected, "Small adapter physical input " + name)
        pairs = [pair for pair in recipe["map_crosswalk_guard_pairs"]
                 if metadata(inputs[host.MAP])["sha256"] == pair["map_sha256"]
                 and metadata(inputs[host.CW])["sha256"] == pair["crosswalk_sha256"]]
        if len(pairs) != 1:
            raise ValueError("Small adapter map/CW guard pair is mixed")
        payloads = {name: producer.patch_bytes(inputs[name], sorted(
                        [row for component in selected for row in recipe["components"][component]["edits"][name]],
                        key=lambda row: row["offset"])) for name in producer.OUTPUTS}
        return {"schema": "synthetic-terrain-adapter-test/1", "fixture_kind": recipe["fixture_kind"],
                "selected": list(selected), "guard_pair": pairs[0]["name"], "exact_inverse": True,
                "native_test": "UNRUN"}, payloads

    def fixture_terrain(self, plan, names, repair_names=(), saved_names=()):
        if not names:
            return None, None
        try:
            selected = helper.selected_terrain_names(names)
            components = {name: self.components[name] for name in helper.selected_names(repair_names)}
            terrain = {"module": self.terrain_tool, "recipe": self.recipe, "binding": self.terrain_binding,
                       "selected": selected, "inputs": self.terrain_inputs,
                       "outputs": self.recipe["postimages"]["+".join(selected)], "repair_components": components}
            if components:
                helper.validate_bindings(plan, components, saved_names)
            helper.validate_terrain_bindings(plan, terrain, saved_names)
            return helper, terrain
        except ValueError as error:
            raise builder.BuildError("Terrain metadata validation failed: " + str(error)) from error

    def run_builder(self, terrain=(), repairs=(), controls="observed", saved=False, output=None, schema=False):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")
        args = ["--repo-root", str(self.repo), "--controls", controls]
        for name in repairs:
            args.extend(("--repair", name))
        for name in terrain:
            args.extend(("--terrain", name))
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

    def prepared(self, selected=("etna",), repair_names=()):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")
        _, specs, _, _ = builder.load_plan(self.plan_path, {"repository": self.repo, "original_donor_backup": None, "reviewed_recovery": None})
        prepared_repairs = builder.preflight_repairs(self.plan, specs, list(repair_names))
        _, terrain = self.fixture_terrain(self.plan, list(selected), list(repair_names))
        def reconstruct(spec):
            stream = io.BytesIO()
            builder.transfer(spec, stream)
            return stream.getvalue()
        return specs, prepared_repairs, terrain, reconstruct

    def test_all_sixty_four_build_combinations_preserve_observed_proof_and_manifest(self):
        for index, (terrain, repairs, controls, saved) in enumerate(itertools.product(
                TERRAIN_SETS, REPAIR_SETS, ("observed", "portable"), (False, True))):
            with self.subTest(terrain=terrain, repairs=repairs, controls=controls, saved=saved):
                calls_before = len(self.transform_calls)
                output = self.new_output(str(index))
                code, result, error = self.run_builder(terrain, repairs, controls, saved, output)
                self.assertEqual((code, error), (0, ""))
                self.assertEqual(len(self.transform_calls) - calls_before, bool(terrain))
                receipt = json.loads((output / builder.RECEIPT_NAME).read_bytes())
                proof = receipt["exact_observed_replay"]
                self.assertTrue(proof["passed"])
                self.assertEqual(proof["files"], len(self.originals))
                self.assertEqual(proof["bytes"], sum(map(len, self.originals.values())))
                for key, expected in helper.BASELINE.items():
                    self.assertEqual(proof[key], expected)
                self.assertEqual(receipt["terrain"]["selected"], list(terrain))
                self.assertEqual(result["terrain"], list(terrain))
                self.assertEqual(receipt["repairs"]["selected"], list(repairs))
                self.assertEqual(receipt["saved_user_edits"]["selected"], saved)
                self.assertEqual(receipt["derived_profile"], bool(terrain or repairs or saved or controls == "portable"))
                self.assertEqual(receipt["native_tests"], "UNRUN")
                expected = dict(self.originals)
                if "host5" in repairs:
                    expected.update({host.MAP: self.map_after, host.CW: self.cw_after})
                if "ireland-model-case" in repairs:
                    expected[fixtures.MODEL] = self.model_after
                if saved:
                    expected[fixtures.USER] = b"experimental user settings"
                if terrain:
                    expected.update(self.terrain_postimages["+".join(terrain)])
                    report = receipt["terrain"]["component"]
                    self.assertEqual(report["native_test"], "UNRUN")
                    self.assertEqual(report["cache_test"], "UNRUN")
                    self.assertTrue(report["fresh_cache_required_after_explicit_integration"])
                    self.assertEqual(report["input_files"], self.terrain_inputs)
                    self.assertEqual(report["fixture_kind"], "small_adapter_only_not_physical_qualification")
                    self.assertEqual(report["guard_pair"], "host5" if "host5" in repairs else "observed47")
                    self.assertEqual(report["effective_guard_inputs"], {name: metadata(expected[name]) for name in (host.MAP, host.CW)})
                    self.assertEqual(self.transform_calls[-1]["selected"], list(terrain))
                    self.assertEqual(self.transform_calls[-1]["inputs"][host.MAP], expected[host.MAP])
                    self.assertEqual(self.transform_calls[-1]["inputs"][host.CW], expected[host.CW])
                else:
                    self.assertIsNone(receipt["terrain"]["component"])
                for name, raw in expected.items():
                    if controls == "portable" and name in builder.CONTROL_NAMES:
                        continue
                    self.assertEqual((output / name).read_bytes(), raw)
                self.assertEqual(receipt["final_manifest"], {name: metadata((output / name).read_bytes()) for name in self.originals})
                self.assertEqual({p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}, set(self.originals) | {builder.RECEIPT_NAME})
                self.assertEqual((self.repo / self.files[producer.HEIGHT]["source"]["path"]).read_bytes(), b"Abcdefgh")

    def test_thirty_two_verify_only_combinations_do_not_write(self):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")
        before = {p.relative_to(self.repo).as_posix(): p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}
        for terrain, repairs, saved in itertools.product(TERRAIN_SETS, REPAIR_SETS, (False, True)):
            with self.subTest(terrain=terrain, repairs=repairs, saved=saved):
                calls = len(self.transform_calls)
                code, result, error = self.run_builder(terrain, repairs, saved=saved)
                self.assertEqual((code, error), (0, ""))
                self.assertEqual(result["writes"], 0)
                self.assertEqual(result["terrain"], list(terrain))
                self.assertEqual(result["native_tests"], "UNRUN")
                self.assertEqual(len(self.transform_calls) - calls, bool(terrain))
                self.assertEqual({p.relative_to(self.repo).as_posix(): p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}, before)

    def test_thirty_two_schema_only_combinations_never_read_or_resolve_inputs(self):
        for entry in [*self.files.values(), self.saved_entry]:
            (self.repo / entry["source"]["path"]).unlink()
        with mock.patch.object(builder, "existing_root", side_effect=AssertionError("No provider resolution")), mock.patch.object(builder, "transfer", side_effect=AssertionError("No payload read")), mock.patch.object(builder, "preflight", side_effect=AssertionError("No payload preflight")):
            for terrain, repairs, saved in itertools.product(TERRAIN_SETS, REPAIR_SETS, (False, True)):
                with self.subTest(terrain=terrain, repairs=repairs, saved=saved):
                    code, result, error = self.run_builder(terrain, repairs, saved=saved, schema=True)
                    self.assertEqual((code, error), (0, ""))
                    self.assertEqual(result["terrain"], list(terrain))
                    self.assertEqual(result["payloads_opened"], 0)
                    self.assertEqual(result["writes"], 0)
        self.assertEqual(self.transform_calls, [])

    def test_default_is_no_terrain_and_reverse_order_is_canonical_single_transform(self):
        self.assertEqual(builder.parser().parse_args([]).terrain, [])
        self.assertEqual(helper.selected_terrain_names(["eryri", "etna"]), ["etna", "eryri"])
        code, result, error = self.run_builder(("eryri", "etna"))
        self.assertEqual((code, error), (0, ""))
        self.assertEqual(result["terrain"], ["etna", "eryri"])
        self.assertEqual(len(self.transform_calls), 1)
        self.assertEqual(self.transform_calls[0]["selected"], ["etna", "eryri"])

    def test_duplicate_unknown_and_wrong_type_selections_rejected(self):
        for value in (["etna", "etna"], ["etna", "eryri", "etna"], ["Etna"], [True], "etna", None, ["etna", 1]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                helper.selected_terrain_names(value)
        output = self.new_output()
        code, _, error = self.run_builder(("etna", "etna"), output=output)
        self.assertEqual(code, 1)
        self.assertIn("Duplicate --terrain", error)
        self.assertFalse(output.exists())

    def test_observed_source_and_terrain_preimage_posthash_fail_before_output(self):
        path = self.repo / self.files[producer.HGT]["source"]["path"]
        path.write_bytes(b"x1234567")
        output = self.new_output("source")
        code, _, error = self.run_builder(("etna",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("source size/SHA-256 mismatch", error)
        self.assertFalse(output.exists())
        path.write_bytes(self.physical[producer.HGT])
        row = self.ledgers["etna"][producer.HGT][0]
        old = row["before_hex"]
        row["before_hex"] = "ff"
        output = self.new_output("preimage")
        code, _, error = self.run_builder(("etna",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("Stale or repeated ledger preimage", error)
        self.assertFalse(output.exists())
        row["before_hex"] = old
        self.recipe["postimages"]["etna"][producer.HGT] = {"bytes": 8, "sha256": "0" * 64}
        output = self.new_output("postimage")
        code, _, error = self.run_builder(("etna",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("Terrain postimage", error)
        self.assertFalse(output.exists())

    def test_all_seven_inputs_are_required_in_plan_metadata_and_reconstruction(self):
        specs, prepared, terrain, reconstruct = self.prepared()
        for name in self.terrain_inputs:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "reconstructed input missing"):
                helper.prepare_terrain(self.plan, [spec for spec in specs if spec["name"] != name], terrain, prepared, reconstruct)
        for kind in ("missing", "extra"):
            altered = dict(terrain, inputs=dict(terrain["inputs"]))
            if kind == "missing":
                altered["inputs"].pop(producer.FEATURE)
            else:
                altered["inputs"][fixtures.USER] = metadata(self.originals[fixtures.USER])
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                helper.validate_terrain_bindings(self.plan, altered)
        original = self.files.pop(producer.FEATURE)
        output = self.new_output()
        code, _, error = self.run_builder(("etna",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("Terrain observed input missing", error)
        self.assertFalse(output.exists())
        self.files[producer.FEATURE] = original

    def test_host_pair_must_be_complete_exact_and_only_from_prepared_repairs(self):
        specs, prepared, terrain, reconstruct = self.prepared(repair_names=("host5",))
        incomplete = dict(prepared, outputs=dict(prepared["outputs"]))
        incomplete["outputs"].pop(host.CW)
        with self.assertRaisesRegex(ValueError, "Incomplete or extra prepared repair output"):
            helper.prepare_terrain(self.plan, specs, terrain, incomplete, reconstruct)
        mixed = dict(prepared, outputs=dict(prepared["outputs"]))
        mixed["outputs"][host.CW] = self.cw_before
        with self.assertRaisesRegex(ValueError, "Terrain prepared repair"):
            helper.prepare_terrain(self.plan, specs, terrain, mixed, reconstruct)
        altered = dict(terrain, repair_components={"host5": {**self.components["host5"], "outputs": {host.MAP: metadata(self.map_after)}}})
        with self.assertRaisesRegex(ValueError, "complete pair|exact"):
            helper.validate_terrain_bindings(self.plan, altered)
        altered["repair_components"]["host5"]["outputs"][host.CW] = metadata(self.cw_after)
        altered["repair_components"]["host5"]["outputs"][fixtures.MODEL] = metadata(self.model_after)
        with self.assertRaisesRegex(ValueError, "complete pair|exact"):
            helper.validate_terrain_bindings(self.plan, altered)
        # Valid full host5 input is overlaid only after the seven observed
        # inputs have been reconstructed and hash-checked.
        result = helper.prepare_terrain(self.plan, specs, terrain, prepared, reconstruct)
        self.assertEqual(result["report"]["effective_guard_inputs"], {host.MAP: metadata(self.map_after), host.CW: metadata(self.cw_after)})

    def test_saved_edits_cannot_overlap_any_of_seven_inputs_or_guards(self):
        _, terrain = self.fixture_terrain(self.plan, ["etna"])
        for name in self.terrain_inputs:
            for alias in (name, name.upper().replace("/", "\\")):
                with self.subTest(name=alias), self.assertRaisesRegex(ValueError, "Saved user edit overlaps"):
                    helper.validate_terrain_bindings(self.plan, terrain, [alias])

    def test_other_repairs_and_preserved_dependencies_cannot_overlap_terrain(self):
        _, terrain = self.fixture_terrain(self.plan, ["etna"])
        for kind in ("output", "dependency"):
            component = {**self.components["ireland-model-case"], "outputs": dict(self.components["ireland-model-case"]["outputs"]), "dependencies": dict(self.components["ireland-model-case"]["dependencies"])}
            if kind == "output":
                component["outputs"][producer.FEATURE] = metadata(self.physical[producer.FEATURE])
            else:
                component["dependencies"][producer.HGT] = metadata(self.physical[producer.HGT])
            altered = dict(terrain, repair_components={"ireland-model-case": component})
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "overlap|collision"):
                helper.validate_terrain_bindings(self.plan, altered)

    def test_stale_cache_is_rejected_before_terrain_or_output(self):
        self.files["data/world/maps/base/map.rwm"] = self.copy_spec("payload/stale-cache", b"stale cache")
        output = self.new_output()
        code, _, error = self.run_builder(("etna",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("map.rwm", error)
        self.assertFalse(output.exists())
        self.assertEqual(self.transform_calls, [])

    def test_native_success_claim_and_unexpected_postimage_set_are_rejected(self):
        specs, prepared, terrain, reconstruct = self.prepared()
        original = self.terrain_tool.transform
        def native_claim(*args):
            report, outputs = original(*args)
            report["native_test"] = "PASS"
            return report, outputs
        with mock.patch.object(self.terrain_tool, "transform", side_effect=native_claim):
            with self.assertRaisesRegex(ValueError, "native result must remain UNRUN"):
                helper.prepare_terrain(self.plan, specs, terrain, prepared, reconstruct)
        def extra_output(*args):
            report, outputs = original(*args)
            outputs[producer.FEATURE] = self.physical[producer.FEATURE]
            return report, outputs
        with mock.patch.object(self.terrain_tool, "transform", side_effect=extra_output):
            with self.assertRaisesRegex(ValueError, "Unexpected terrain postimage set"):
                helper.prepare_terrain(self.plan, specs, terrain, prepared, reconstruct)

    def test_actual_terrain_readback_corruption_retains_partial_and_refuses_reuse(self):
        output = self.new_output()
        postimage = self.terrain_postimages["etna"][producer.HGT]
        original = builder.hash_file
        damaged = []
        def corrupt(path):
            if path == output / producer.HGT and path.read_bytes() == postimage and not damaged:
                raw = bytearray(postimage)
                raw[-1] ^= 1
                path.write_bytes(raw)
                damaged.append(path)
            return original(path)
        with mock.patch.object(builder, "hash_file", side_effect=corrupt):
            code, _, error = self.run_builder(("etna",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("terrain payload readback mismatch", error)
        self.assertIn("partial output retained", error)
        self.assertTrue(damaged)
        self.assertFalse((output / builder.RECEIPT_NAME).exists())
        code, _, error = self.run_builder(("etna",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("already exists", error)

    def component_copy(self):
        component_root = self.base / "pinned-component-copy"
        for key in ("code", "recipe"):
            path = component_root / helper.TERRAIN_BINDING[key]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / helper.TERRAIN_BINDING[key]).read_bytes())
        return component_root

    def test_real_terrain_loader_pins_code_recipe_and_canonical_selection(self):
        root = self.component_copy()
        loaded = helper.load_terrain(root, ["eryri", "etna"])
        self.assertEqual(loaded["selected"], ["etna", "eryri"])
        self.assertEqual(len(loaded["inputs"]), 7)
        self.assertEqual(set(loaded["outputs"]), set(producer.OUTPUTS))
        for key in ("code", "recipe"):
            path = root / helper.TERRAIN_BINDING[key]
            original = path.read_bytes()
            path.write_bytes(original + b" ")
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Pinned component hash differs"):
                helper.load_terrain(root, ["etna"])
            path.write_bytes(original)

    def test_verified_source_exec_ignores_matching_timestamp_pyc_shadow(self):
        root = self.component_copy()
        code_path = root / helper.TERRAIN_BINDING["code"]
        stat = code_path.stat()
        malicious = compile("raise AssertionError('PYC shadow must never execute')", str(code_path), "exec")
        pyc = importlib.util.MAGIC_NUMBER + struct.pack("<III", 0, int(stat.st_mtime) & 0xffffffff, stat.st_size) + marshal.dumps(malicious)
        cache = Path(importlib.util.cache_from_source(str(code_path)))
        cache.parent.mkdir(parents=True)
        cache.write_bytes(pyc)
        code_path.with_suffix(".pyc").write_bytes(pyc)
        loaded = helper.load_terrain(root, ["etna"])
        self.assertEqual(loaded["module"].__file__, str(code_path))
        self.assertEqual(loaded["module"].patch_bytes(b"abc", [{"offset": 1, "before_hex": "62", "after_hex": "78"}]), b"axc")
        self.assertEqual(hashlib.sha256(code_path.read_bytes()).hexdigest(), helper.TERRAIN_BINDING["code_sha256"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
