"""Small synthetic integration fixtures for optional current-1180 repairs.

The real frozen component algorithms run over a 138-byte map, two CW rows,
one short model record, and one synthetic texture. No game/runtime is read.
"""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import copy
import hashlib
import importlib.util
import io
import itertools
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


def module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


builder = module("_repairs_test_builder", "tools/build_current_1180.py")
repairs = module("_repairs_test_helper", "tools/current_1180_repairs.py")
host = module("_repairs_test_host", "tools/build_host5_component.py")
ireland = module("_repairs_test_ireland", "tools/ireland_model_case_component.py")
MODEL = "data/unit_models/battle_models.modeldb"
TEXTURE = "data/unit_models/textures/keep.texture"
USER = "data/user.txt"
CFG = (b"# mixed newline fixture\n[features]\r\nmod = mods/Observed\r\neditor = false\r\n"
       b"[io]\r\nfile_first = true\r\n[game]\r\nenglish = true\r\nauto_save = false\r\n"
       b"[multiplayer]\r\nplayable = false\r\n")
REPAIR_SETS = ((), ("host5",), ("ireland-model-case",), ("host5", "ireland-model-case"))


def metadata(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


class RepairIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dlva-unified-repairs-synthetic-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        self.plan_path = self.repo / "profiles/1180-observed/BUILD-INPUTS.json"
        self.plan_path.parent.mkdir(parents=True)
        self.make_host_fixture()
        self.make_ireland_fixture()
        self.originals = {host.MAP: self.map_before, host.CW: self.cw_before,
                          MODEL: self.model_before, TEXTURE: b"unchanged texture payload",
                          USER: b"observed user settings", "dlva.cfg": CFG,
                          "Verify-DLVA.ps1": b"historical verifier\r\n",
                          "Launch-DLVA.cmd": b"historical launcher\r\n"}
        self.files = {name: self.copy_spec("payload/" + name, raw) for name, raw in self.originals.items()}
        # The selected repair must see the target of this existing recipe, not
        # the provider's different initial byte.
        model_source = self.model_before.replace(b"4 base-version", b"7 base-version", 1)
        entry = self.copy_spec("payload/" + MODEL, model_source)
        entry.pop("operation")
        entry.update(metadata(self.model_before))
        entry["recipe"] = {"kind": "byte_edits", "edits": [{"offset": 0, "before_hex": "37", "after_hex": "34"}]}
        self.files[MODEL] = entry
        self.plan = {"schema": builder.PLAN_SCHEMA, **repairs.BASELINE, "files": self.files,
                     "engine": {"path": "M2EX.exe", **metadata(b"never executed fixture engine")}}
        # Terrain/map fixture constructors reuse this setup and append their
        # own tiny targets; the production anchor itself has no bypass flag.
        expected = mock.patch.object(builder, "_expected_observed_targets",
                                     side_effect=lambda: builder.target_map_binding(self.files)[1])
        expected.start()
        self.addCleanup(expected.stop)
        self.saved_entry = self.copy_spec("saved/user.txt", b"experimental user settings")
        self.plan["saved_user_edits"] = {"status": "experimental_unplayed", "files": {USER: self.saved_entry}}
        self.components = {
            "host5": {"module": host, "contract": self.host_contract,
                      "binding": {"recipe_sha256": "a" * 64, "code_sha256": "b" * 64},
                      "inputs": {host.MAP: metadata(self.map_before), host.CW: metadata(self.cw_before)},
                      "outputs": {host.MAP: metadata(self.map_after), host.CW: metadata(self.cw_after)}, "dependencies": {}},
            "ireland-model-case": {"module": ireland, "contract": self.ireland_contract,
                                   "binding": {"recipe_sha256": "c" * 64, "code_sha256": "d" * 64},
                                   "inputs": {MODEL: metadata(self.model_before)}, "outputs": {MODEL: metadata(self.model_after)},
                                   "dependencies": {TEXTURE: metadata(self.originals[TEXTURE])}}}
        self.addCleanup(mock.patch.stopall)
        mock.patch.object(builder, "repair_components", side_effect=self.fixture_components).start()

    def copy_spec(self, relative, raw):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return {"operation": "copy", **metadata(raw), "source": {"provider": "repository", "path": relative, **metadata(raw)}}

    def make_host_fixture(self):
        width, height = 8, 5
        a, b = [11, 22, 33], [44, 55, 66]
        header = bytearray(18)
        header[2], header[16] = 2, 24
        struct.pack_into("<HH", header, 12, width, height)
        pixels = [bytes((a if x < 4 else b)[::-1]) for y in range(height) for x in range(width)]
        pixels[2 * width + 2] = pixels[2 * width + 6] = b"\0\0\0"
        pixels[2 * width + 3] = bytes(b[::-1])
        self.map_before = bytes(header) + b"".join(pixels)
        offset = 18 + 3 * (2 * width + 3)
        self.map_after = self.map_before[:offset] + bytes(a[::-1]) + self.map_before[offset + 3:]
        rows = [{"index": 1, "region": "Host_Province", "rgb": a, "candidate_tiles": 19,
                 "city_game_xy": [2, 2], "ports_game_xy": [], "active": True, "unchanged": {"candidate_tiles": 999}},
                {"index": 2, "region": "Donor_Province", "rgb": b, "candidate_tiles": 21,
                 "city_game_xy": [6, 2], "ports_game_xy": [], "active": True}]
        self.cw_before = b"\xef\xbb\xbf" + json.dumps(rows, indent=2).replace("\n", "\r\n").encode() + b"\r\n"
        self.cw_after = self.cw_before.replace(b'"candidate_tiles": 19', b'"candidate_tiles": 20').replace(b'"candidate_tiles": 21', b'"candidate_tiles": 20')
        self.host_contract = {"schema": "dlva-host5-component/1", "component_id": "host5-v1",
                              "scope": "isolated_component_not_a_runnable_mod", "baseline": copy.deepcopy(host.BASELINE),
                              "map": {"path": host.MAP, "width": width, "height": height, "bytes": len(self.map_before),
                                      "source_sha256": metadata(self.map_before)["sha256"], "postimage_sha256": metadata(self.map_after)["sha256"],
                                      "edits": [{"site_id": 1, "image_xy": [3, 2], "game_xy": [3, 2], "from_id": 2, "to_id": 1,
                                                 "offset": offset, "before": bytes(b[::-1]).hex(), "after": bytes(a[::-1]).hex()}]},
                              "crosswalk": {"path": host.CW, "rows": 2, "bytes": len(self.cw_before),
                                            "source_sha256": metadata(self.cw_before)["sha256"], "postimage_sha256": metadata(self.cw_after)["sha256"],
                                            "changes": [{"id": 1, "region": "Host_Province", "rgb": a, "field": "candidate_tiles", "before": 19, "after": 20},
                                                        {"id": 2, "region": "Donor_Province", "rgb": b, "field": "candidate_tiles", "before": 21, "after": 20}]},
                              "sites": [{"name": "Fixture", "id": 1, "region": "Host_Province", "town_game_xy": [2, 2], "changed_region_cells": 1}],
                              "expected_shared_edge_changes": [{"region_pair": [1, 2], "before": 7, "after": 5}],
                              "excluded_site_ids": [255, 1282, 239, 531, 622, 773], "native_retest": "UNRUN"}
        host._validate_contract(self.host_contract)

    def make_ireland_fixture(self):
        self.model_before = (b"4 base-version\n1 peasant_spearmen\n7 Ireland\n1 body_diff.texture\n1 body_norm.texture\n1 model.spr\n"
                             b"7 ireland\n1 weapons_diff.texture\n1 weapons_norm.texture\n16 -0.090000004 tail\n")
        offset = self.model_before.index(b"Ireland")
        self.model_after = self.model_before[:offset] + b"i" + self.model_before[offset + 1:]
        self.ireland_contract = {"target": MODEL, "input": metadata(self.model_before), "output": metadata(self.model_after),
                                 "edits": [{"model": "peasant_spearmen", "role_to_normalize": "body", "offset": offset,
                                            "before_hex": "49", "after_hex": "69"}]}
        self.assertEqual(ireland.transform_bytes(self.model_before, self.ireland_contract), self.model_after)

    def fixture_components(self, plan, names, saved_names=()):
        if not names:
            return None, {}
        try:
            selected = repairs.selected_names(names)
            components = {name: self.components[name] for name in selected}
            repairs.validate_bindings(plan, components, saved_names)
        except ValueError as error:
            raise builder.BuildError("Repair metadata validation failed: " + str(error)) from error
        return repairs, components

    def run_builder(self, selected=(), controls="observed", saved=False, output=None, schema=False):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")
        args = ["--repo-root", str(self.repo), "--controls", controls]
        for repair in selected:
            args.extend(("--repair", repair))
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

    def new_output(self, label="case"):
        parent = self.base / label
        parent.mkdir()
        return parent / "Deus_Lo_Vult_Ascendance"

    def test_all_sixteen_build_combinations_keep_exact_observed_proof(self):
        for index, (selected, controls, saved) in enumerate(itertools.product(REPAIR_SETS, ("observed", "portable"), (False, True))):
            with self.subTest(repairs=selected, controls=controls, saved=saved):
                output = self.new_output(str(index))
                code, result, error = self.run_builder(selected, controls, saved, output)
                self.assertEqual((code, error), (0, ""))
                receipt = json.loads((output / builder.RECEIPT_NAME).read_bytes())
                proof = receipt["exact_observed_replay"]
                self.assertTrue(proof["passed"])
                self.assertEqual(proof["files"], len(self.originals))
                self.assertEqual(proof["bytes"], sum(map(len, self.originals.values())))
                for field, expected in repairs.BASELINE.items():
                    self.assertEqual(proof[field], expected)
                self.assertEqual(receipt["repairs"]["selected"], list(selected))
                self.assertEqual(result["repairs"], list(selected))
                self.assertEqual(receipt["derived_profile"], bool(selected or controls == "portable" or saved))
                self.assertEqual(receipt["saved_user_edits"]["selected"], saved)
                self.assertEqual(receipt["native_tests"], "UNRUN")
                expected = dict(self.originals)
                if "host5" in selected:
                    expected.update({host.MAP: self.map_after, host.CW: self.cw_after})
                if "ireland-model-case" in selected:
                    expected[MODEL] = self.model_after
                if saved:
                    expected[USER] = b"experimental user settings"
                for name, raw in expected.items():
                    if controls == "portable" and name in builder.CONTROL_NAMES:
                        continue
                    self.assertEqual((output / name).read_bytes(), raw)
                actual_names = {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}
                self.assertEqual(actual_names, set(self.originals) | {builder.RECEIPT_NAME})
                self.assertEqual(receipt["final_manifest"], {name: metadata((output / name).read_bytes()) for name in self.originals})
                for component in receipt["repairs"]["components"]:
                    self.assertTrue(component["inverse_exact"])
                    self.assertEqual(component["native_tests"], "UNRUN")
                if controls == "portable":
                    self.assertEqual((output / "dlva.cfg").read_bytes(), CFG.replace(b"mods/Observed", b"mods/Deus_Lo_Vult_Ascendance").replace(b"auto_save = false", b"auto_save = true"))
                self.assertEqual((self.repo / self.files[MODEL]["source"]["path"]).read_bytes()[0:1], b"7")

    def test_verify_only_eight_combinations_validate_without_writes(self):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")
        original = {p.relative_to(self.repo).as_posix(): p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}
        for selected, saved in itertools.product(REPAIR_SETS, (False, True)):
            with self.subTest(repairs=selected, saved=saved):
                code, result, error = self.run_builder(selected, saved=saved)
                self.assertEqual((code, error), (0, ""))
                self.assertEqual(result["status"], "verified-only")
                self.assertEqual(result["writes"], 0)
                self.assertEqual(result["repairs"], list(selected))
                self.assertEqual(result["native_tests"], "UNRUN")
                self.assertEqual({p.relative_to(self.repo).as_posix(): p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}, original)

    def test_schema_only_eight_combinations_do_not_resolve_or_read_payloads(self):
        for entry in [*self.files.values(), self.saved_entry]:
            (self.repo / entry["source"]["path"]).unlink()
        with mock.patch.object(builder, "existing_root", side_effect=AssertionError("No provider resolution")), mock.patch.object(builder, "transfer", side_effect=AssertionError("No native payload read")), mock.patch.object(builder, "preflight", side_effect=AssertionError("No payload preflight")):
            for selected, saved in itertools.product(REPAIR_SETS, (False, True)):
                with self.subTest(repairs=selected, saved=saved):
                    code, result, error = self.run_builder(selected, saved=saved, schema=True)
                    self.assertEqual((code, error), (0, ""))
                    self.assertEqual(result["payloads_opened"], 0)
                    self.assertEqual(result["writes"], 0)
                    self.assertEqual(result["repairs"], list(selected))

    def test_repairs_follow_observed_readback_and_preserve_provider_recipe(self):
        original = builder.verify_output
        seen = []
        def observe(output, expected, receipt_present=False):
            seen.append({name: (output / name).read_bytes() for name in (host.MAP, host.CW, MODEL, USER)})
            return original(output, expected, receipt_present)
        output = self.new_output()
        with mock.patch.object(builder, "verify_output", side_effect=observe):
            code, _, error = self.run_builder(REPAIR_SETS[-1], saved=True, output=output)
        self.assertEqual((code, error), (0, ""))
        self.assertEqual(seen, [{name: self.originals[name] for name in (host.MAP, host.CW, MODEL, USER)}])
        receipt = json.loads((output / builder.RECEIPT_NAME).read_bytes())
        ireland_report = next(row for row in receipt["repairs"]["components"] if row["repair"] == "ireland-model-case")
        self.assertEqual(ireland_report["input_files"][MODEL], metadata(self.model_before))
        self.assertEqual(ireland_report["verified_texture_files"], 1)
        self.assertEqual((output / MODEL).read_bytes()[0:1], b"4")

    def test_repair_selection_is_opt_in_canonical_and_rejects_duplicates(self):
        self.assertEqual(builder.parser().parse_args([]).repair, [])
        self.assertEqual(repairs.selected_names(["ireland-model-case", "host5"]), ["host5", "ireland-model-case"])
        output = self.new_output()
        code, _, error = self.run_builder(("host5", "host5"), output=output)
        self.assertEqual(code, 1)
        self.assertIn("Duplicate --repair", error)
        self.assertFalse(output.exists())

    def test_missing_or_wrong_observed_target_metadata_fails_before_output(self):
        original = self.files[host.MAP]
        for kind in ("missing", "wrong_hash"):
            if kind == "missing":
                self.files.pop(host.MAP)
            else:
                self.files[host.MAP] = original
                self.components["host5"]["inputs"][host.MAP] = {"bytes": len(self.map_before), "sha256": "0" * 64}
            output = self.new_output(kind)
            code, _, error = self.run_builder(("host5",), output=output)
            self.assertEqual(code, 1)
            self.assertIn("Repair observed target", error)
            self.assertFalse(output.exists())
        self.files[host.MAP] = original

    def test_wrong_observed_identity_token_rejected(self):
        self.plan["observed_target_token"] = "0" * 32
        output = self.new_output()
        code, _, error = self.run_builder(("host5",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("exact observed47", error)
        self.assertFalse(output.exists())

    def test_case_collision_and_cross_layer_target_collisions_rejected(self):
        for kind in ("case", "saved_target", "saved_dependency", "other_repair", "control"):
            plan, components = copy.deepcopy(self.plan), {name: {**value, "inputs": dict(value["inputs"]), "outputs": dict(value["outputs"]), "dependencies": dict(value["dependencies"])} for name, value in self.components.items()}
            if kind == "case":
                plan["files"][host.MAP.upper()] = plan["files"][host.MAP]
            elif kind == "saved_target":
                pass
            elif kind == "saved_dependency":
                pass
            else:
                target = host.MAP if kind == "other_repair" else "dlva.cfg"
                components["ireland-model-case"]["inputs"] = {target: metadata(self.originals[target])}
                components["ireland-model-case"]["outputs"] = {target: metadata(self.originals[target])}
            saved_names = [host.MAP] if kind == "saved_target" else [TEXTURE] if kind == "saved_dependency" else []
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "collision|overlaps"):
                repairs.validate_bindings(plan, components, saved_names)

    def test_saved_target_collision_rejected_by_full_builder_before_output(self):
        self.plan["saved_user_edits"]["files"] = {host.MAP: self.copy_spec("saved/map.tga", self.map_after)}
        output = self.new_output()
        code, _, error = self.run_builder(("host5",), saved=True, output=output)
        self.assertEqual(code, 1)
        self.assertIn("target collision", error)
        self.assertFalse(output.exists())

    def test_backslash_saved_dependency_alias_is_rejected_in_metadata_gate(self):
        with self.assertRaisesRegex(ValueError, "preserved repair dependency"):
            repairs.validate_bindings(self.plan, self.components, [TEXTURE.replace("/", "\\")])

    def test_host5_rejects_a_plan_that_would_ship_observed_map_cache(self):
        self.files["data/world/maps/base/map.rwm"] = self.copy_spec("payload/cache.bin", b"stale cache fixture")
        output = self.new_output()
        code, _, error = self.run_builder(("host5",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("map.rwm", error)
        self.assertFalse(output.exists())

    def test_wrong_repair_preimage_postimage_or_model_role_fails_before_output(self):
        for kind in ("preimage", "postimage", "model_role"):
            components = self.components
            original_host = copy.deepcopy(self.host_contract)
            original_outputs = dict(components["host5"]["outputs"])
            original_role = self.ireland_contract["edits"][0]["role_to_normalize"]
            if kind == "preimage":
                self.host_contract["map"]["edits"][0]["before"] = "ffffff"
            elif kind == "postimage":
                components["host5"]["outputs"][host.MAP] = {"bytes": len(self.map_after), "sha256": "0" * 64}
            else:
                self.ireland_contract["edits"][0]["role_to_normalize"] = "weapons"
            output = self.new_output(kind)
            code, _, error = self.run_builder(REPAIR_SETS[-1], output=output)
            self.assertEqual(code, 1)
            self.assertIn("Repair payload validation failed", error)
            self.assertFalse(output.exists())
            self.host_contract.clear()
            self.host_contract.update(original_host)
            components["host5"]["outputs"] = original_outputs
            self.ireland_contract["edits"][0]["role_to_normalize"] = original_role

    def test_component_code_and_recipe_pins_reject_changed_private_copies(self):
        component_root = self.base / "component-files"
        for binding in repairs.BINDINGS.values():
            for key in ("code", "recipe"):
                target = component_root / binding[key]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / binding[key]).read_bytes())
        for name in repairs.SUPPORTED:
            self.assertEqual(set(repairs.load_components(component_root, [name])), {name})
            for kind in ("code", "recipe"):
                path = component_root / repairs.BINDINGS[name][kind]
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                with self.subTest(repair=name, kind=kind), self.assertRaisesRegex(ValueError, "Pinned component hash differs"):
                    repairs.load_components(component_root, [name])
                path.write_bytes(original)

    def test_actual_repaired_readback_corruption_retains_output_and_refuses_reuse(self):
        output = self.new_output()
        original = builder.hash_file
        damaged = []
        def corrupt(path):
            if path == output / host.MAP and path.read_bytes() == self.map_after and not damaged:
                raw = bytearray(self.map_after)
                raw[-1] ^= 1
                path.write_bytes(raw)
                damaged.append(path)
            return original(path)
        with mock.patch.object(builder, "hash_file", side_effect=corrupt):
            code, _, error = self.run_builder(("host5",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("repaired payload readback mismatch", error)
        self.assertIn("partial output retained", error)
        self.assertTrue(damaged)
        self.assertFalse((output / builder.RECEIPT_NAME).exists())
        code, _, error = self.run_builder(("host5",), output=output)
        self.assertEqual(code, 1)
        self.assertIn("already exists", error)


if __name__ == "__main__":
    unittest.main(verbosity=2)
