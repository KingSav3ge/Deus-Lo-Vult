"""Complete observed-profile metadata binding and tiny output-proof regressions.

Production-anchor cases read only the canonical74d68 plan JSON (or its native
repository location after admission), never provider payloads. Small fixtures
mock only the internal expected-target anchor; there is no CLI/env bypass.
No native, runtime, UI, PowerShell, CMD or remote access is performed.
"""
from __future__ import annotations

from contextlib import ExitStack, redirect_stderr, redirect_stdout
import copy
import hashlib
import importlib.util
import inspect
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("_complete_profile_binding_builder", ROOT / "tools/build_current_1180.py")
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)
REFERENCE_PLAN_SHA256 = "74d68ee2e7d3e00872e656e39ecabb254a756e5870d6361e2df7682ab89b1949"
PRODUCTION_BINDING = {"files": 18694, "bytes": 5994305442,
                      "sha256": "58331d83898bbee3483235a9ec574d7cffbf1a6f2ee523f6a54bb5fc695d0fe7"}
EDU = "data/export_descr_unit.txt"


def metadata(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


class ProductionProfileBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reference = ROOT / "profiles/1180-observed/BUILD-INPUTS.json"
        if not reference.is_file():
            reference = Path(r"C:\Users\ian_c\Documents\DLVA\Deus-Lo-Vult\profiles\1180-observed\BUILD-INPUTS.json")
        cls.reference_raw = reference.read_bytes()
        if hashlib.sha256(cls.reference_raw).hexdigest() != REFERENCE_PLAN_SHA256:
            raise AssertionError("The production regression reference is not the frozen74d68 plan JSON")
        cls.reference = json.loads(cls.reference_raw, object_pairs_hook=builder.unique_json_object)
        if EDU not in cls.reference["files"]:
            raise AssertionError("The real reference must contain the non-geography EDU target")

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dlva-profile-binding-metadata-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.plan_path = self.base / "plan.json"
        self.output = self.base / "never-created-output"

    def run_metadata(self, raw, mode):
        self.plan_path.write_bytes(raw)
        args = ["--repo-root", str(self.base / "unavailable-provider-root"), "--plan", str(self.plan_path)]
        if mode == "schema":
            args.append("--schema-only")
        elif mode == "build":
            args.extend(("--controls", "observed", "--output-new", str(self.output)))
        stdout, stderr = io.StringIO(), io.StringIO()
        with ExitStack() as guards:
            for name in ("existing_root", "transfer", "preflight", "output_destination"):
                guards.enter_context(mock.patch.object(builder, name, side_effect=AssertionError("Metadata binding must precede provider/output access: " + name)))
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = builder.main(args)
        return code, stdout.getvalue(), stderr.getvalue()

    def assert_metadata_rejected(self, raw):
        for mode in ("schema", "verify", "build"):
            with self.subTest(mode=mode):
                code, stdout, stderr = self.run_metadata(raw, mode)
                self.assertEqual(code, 1)
                self.assertEqual(stdout, "")
                self.assertIn("ERROR:", stderr)
                self.assertFalse(self.output.exists())

    def test_real_complete_map_matches_all_fixed_production_anchors(self):
        self.assertEqual(builder._expected_observed_targets(), PRODUCTION_BINDING)
        targets, binding = builder.observed_profile_binding(self.reference)
        self.assertEqual(binding, PRODUCTION_BINDING)
        self.assertEqual(len(targets), 18694)
        self.assertEqual(self.reference["observed_manifest_sha256"], builder.OBSERVED_MANIFEST_SHA256)
        self.assertEqual(self.reference["observed_file_map_sha256"], builder.OBSERVED_FILE_MAP_SHA256)
        self.assertEqual(self.reference["observed_target_token"], builder.OBSERVED_TARGET_TOKEN)
        code, stdout, stderr = self.run_metadata(self.reference_raw, "schema")
        self.assertEqual((code, stderr), (0, ""))
        result = json.loads(stdout)
        self.assertEqual(result["files"], 18694)
        self.assertEqual(result["payloads_opened"], 0)
        self.assertEqual(result["writes"], 0)

    def test_captured_one_file_false_claim_is_rejected_with_unmocked_production_anchor(self):
        expected_sha = "b6248d1df9ed3ae1e38b3bd750928317a2bbbac556e8631aa78ec9c320a5e3ba"
        tiny_plan = {"schema": builder.PLAN_SCHEMA,
                     "observed_manifest_sha256": builder.OBSERVED_MANIFEST_SHA256,
                     "observed_file_map_sha256": builder.OBSERVED_FILE_MAP_SHA256,
                     "observed_target_token": builder.OBSERVED_TARGET_TOKEN,
                     "files": {"data/one.txt": {"operation": "copy", "bytes": 31, "sha256": expected_sha,
                                               "source": {"provider": "repository", "path": "assets/one.txt",
                                                          "bytes": 31, "sha256": expected_sha}}}}
        self.assertEqual(builder._expected_observed_targets(), PRODUCTION_BINDING)
        self.assertEqual(builder.target_map_binding(tiny_plan["files"])[1],
                         {"files": 1, "bytes": 31,
                          "sha256": "1648f9d7df5f682a1b21176e2b18e5c97460e29bdf2df4d91fe4640e563ec38d"})
        # Metadata only: no witness path or assets/one.txt payload is created.
        self.assert_metadata_rejected(json.dumps(tiny_plan, separators=(",", ":")).encode("utf-8"))

    def test_deleted_non_geography_unexpected_changed_and_case_alias_targets_rejected(self):
        for kind in ("missing_nongeography", "unexpected", "changed_bytes", "changed_hash", "case_alias", "separator_alias", "renamed"):
            plan = copy.deepcopy(self.reference)
            entry = plan["files"][EDU]
            if kind == "missing_nongeography":
                plan["files"].pop(EDU)
            elif kind == "unexpected":
                plan["files"]["data/unexpected-profile-file.bin"] = copy.deepcopy(entry)
            elif kind == "changed_bytes":
                entry["bytes"] += 1
            elif kind == "changed_hash":
                entry["sha256"] = "0" * 64
            elif kind == "case_alias":
                plan["files"][EDU.upper()] = copy.deepcopy(entry)
            elif kind == "separator_alias":
                plan["files"][EDU.replace("/", "\\")] = copy.deepcopy(entry)
            else:
                plan["files"]["data/renamed-export-descr-unit.txt"] = plan["files"].pop(EDU)
            with self.subTest(kind=kind):
                self.assert_metadata_rejected(json.dumps(plan, separators=(",", ":")).encode())

    def test_mismatched_or_missing_declared_profile_identities_rejected(self):
        for field in ("observed_manifest_sha256", "observed_file_map_sha256", "observed_target_token"):
            for kind in ("wrong", "missing"):
                plan = dict(self.reference)
                if kind == "missing":
                    plan.pop(field)
                else:
                    plan[field] = "0" * (32 if field == "observed_target_token" else 64)
                with self.subTest(field=field, kind=kind):
                    self.assert_metadata_rejected(json.dumps(plan, separators=(",", ":")).encode())

    def test_duplicate_json_target_key_rejected_before_provider_or_output_access(self):
        text = json.dumps(self.reference, separators=(",", ":"))
        key = json.dumps(EDU) + ":"
        start = text.index(key, text.index('"files":{'))
        duplicate = key + json.dumps(self.reference["files"][EDU], separators=(",", ":")) + ","
        self.assert_metadata_rejected((text[:start] + duplicate + text[start:]).encode())

    def test_reordered_escaped_and_newline_json_metadata_is_semantically_accepted(self):
        plan = dict(reversed(list(self.reference.items())))
        plan["files"] = {name: dict(reversed(list(entry.items()))) for name, entry in reversed(list(self.reference["files"].items()))}
        plan["metadata_only_test_note"] = "line one\nline two\tŷ"
        variants = [json.dumps(plan, separators=(",", ":"), ensure_ascii=False).encode("utf-8"),
                    (json.dumps(plan, indent=2, ensure_ascii=True).replace("/", "\\/").replace("\n", "\r\n") + "\r\n").encode("utf-8")]
        unicode_json = json.dumps(plan, ensure_ascii=False, separators=(",", ":"))
        variants.extend(unicode_json.encode(encoding) for encoding in ("utf-8-sig", "utf-16", "utf-32"))
        encoded_paths = copy.deepcopy(plan)
        encoded_paths["files"] = {name.replace("/", "\\"): {**entry, "sha256": entry["sha256"].upper()} for name, entry in plan["files"].items()}
        variants.append(json.dumps(encoded_paths, ensure_ascii=True).encode())
        for raw in variants:
            with self.subTest(serialization_sha256=hashlib.sha256(raw).hexdigest()):
                self.assertNotEqual(hashlib.sha256(raw).hexdigest(), REFERENCE_PLAN_SHA256)
                code, stdout, stderr = self.run_metadata(raw, "schema")
                self.assertEqual((code, stderr), (0, ""))
                self.assertEqual(json.loads(stdout)["files"], 18694)
                loaded, _ = builder.read_plan(self.plan_path)
                self.assertEqual(builder.target_map_binding(loaded["files"])[1], PRODUCTION_BINDING)

    def test_plan_fields_and_process_environment_cannot_supply_a_fixture_anchor(self):
        plan = copy.deepcopy(self.reference)
        plan["files"].pop(EDU)
        plan["expected_observed_targets"] = builder.target_map_binding(plan["files"])[1]
        plan["counts"] = dict(plan["expected_observed_targets"])
        self.assert_metadata_rejected(json.dumps(plan, separators=(",", ":")).encode())
        self.assertEqual(len(inspect.signature(builder._expected_observed_targets).parameters), 0)
        anchor_source = inspect.getsource(builder._expected_observed_targets)
        self.assertNotIn("os.environ", anchor_source)
        self.assertNotIn("getenv", anchor_source)
        options = {option for action in builder.parser()._actions for option in action.option_strings}
        self.assertFalse(any("fixture" in option or "expected-target" in option for option in options))
        self.assertEqual(builder._expected_observed_targets(), PRODUCTION_BINDING)

    def test_pure_target_projection_normalizes_paths_hash_case_and_ignores_source_metadata(self):
        files = {"data\\toy.txt": {"bytes": 3, "sha256": "A" * 64, "source": {"ignored": "metadata"}},
                 "another.txt": {"bytes": 0, "sha256": "B" * 64}}
        expected = {"data/toy.txt": {"bytes": 3, "sha256": "a" * 64},
                    "another.txt": {"bytes": 0, "sha256": "b" * 64}}
        targets, binding = builder.target_map_binding(files)
        self.assertEqual(targets, expected)
        canonical = json.dumps(expected, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        self.assertEqual(binding, {"files": 2, "bytes": 3, "sha256": hashlib.sha256(canonical).hexdigest()})
        with self.assertRaisesRegex(builder.BuildError, "case collision"):
            builder.target_map_binding({**files, "DATA/TOY.TXT": files["data\\toy.txt"]})


class SyntheticProfileProofTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dlva-profile-binding-synthetic-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        self.files, self.specs = {}, []
        for name, raw in (("data/one.bin", b"one"), ("data/two.bin", b"two")):
            relative = "payload/" + name
            path = self.repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            info = metadata(raw)
            self.files[name] = {"operation": "copy", **info, "source": {"provider": "repository", "path": relative, **info}}
            self.specs.append({"name": name, "path": path, "source_size": info["bytes"], "source_sha": info["sha256"], **info, "edits": []})
        self.plan = {"schema": builder.PLAN_SCHEMA, "observed_manifest_sha256": builder.OBSERVED_MANIFEST_SHA256,
                     "observed_file_map_sha256": builder.OBSERVED_FILE_MAP_SHA256,
                     "observed_target_token": builder.OBSERVED_TARGET_TOKEN, "files": self.files}
        self.expected_targets, self.expected_binding = builder.target_map_binding(self.files)
        anchor = mock.patch.object(builder, "_expected_observed_targets", return_value=self.expected_binding)
        anchor.start()
        self.addCleanup(anchor.stop)
        self.roots = {"repository": self.repo.resolve()}

    def args(self, output):
        return builder.parser().parse_args(["--repo-root", str(self.repo), "--controls", "observed", "--output-new", str(output)])

    def test_intended_small_fixture_still_builds_with_verified_readback_binding(self):
        output = self.base / "valid-new-output"
        result = builder.build(self.plan, self.specs, self.roots, "a" * 64, self.args(output))
        self.assertEqual(result["status"], "built")
        receipt = json.loads((output / builder.RECEIPT_NAME).read_bytes())
        self.assertTrue(receipt["exact_observed_replay"]["passed"])
        self.assertEqual(receipt["exact_observed_replay"]["verified_target_map_sha256"], self.expected_binding["sha256"])
        self.assertEqual(receipt["exact_observed_replay"]["observed_file_map_sha256"], builder.OBSERVED_FILE_MAP_SHA256)
        self.assertEqual(receipt["final_manifest"], self.expected_targets)

    def test_resolved_spec_omission_addition_alias_and_metadata_changes_refuse_before_output(self):
        variants = {"missing": self.specs[:1], "extra": [*self.specs, {**self.specs[0], "name": "data/extra.bin"}],
                    "case_alias": [*self.specs, {**self.specs[0], "name": "DATA/ONE.BIN"}],
                    "size": [{**self.specs[0], "bytes": 4}, self.specs[1]],
                    "hash": [{**self.specs[0], "sha256": "0" * 64}, self.specs[1]]}
        for label, specs in variants.items():
            output = self.base / label
            with self.subTest(variant=label), mock.patch.object(builder, "output_destination", side_effect=AssertionError("No output guard before resolved binding")), mock.patch.object(builder, "preflight", side_effect=AssertionError("No source preflight before resolved binding")):
                with self.assertRaises(builder.BuildError):
                    builder.build(self.plan, specs, self.roots, "a" * 64, self.args(output))
            self.assertFalse(output.exists())

    def test_main_rebinds_injected_resolved_spec_set_before_provider_or_output_work(self):
        output = self.base / "main-output"
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(builder, "load_plan", return_value=(self.plan, self.specs[:1], self.roots, "a" * 64)), mock.patch.object(builder, "preflight", side_effect=AssertionError("No input read after incomplete resolution")), mock.patch.object(builder, "output_destination", side_effect=AssertionError("No output after incomplete resolution")):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = builder.main(["--repo-root", str(self.repo), "--controls", "observed", "--output-new", str(output)])
        self.assertEqual(code, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("Resolved specs differ", stderr.getvalue())
        self.assertFalse(output.exists())

    def test_malformed_observed_readback_cannot_get_a_passed_receipt(self):
        variants = {"missing": {"data/one.bin": self.expected_targets["data/one.bin"]},
                    "extra": {**self.expected_targets, "data/extra.bin": self.expected_targets["data/one.bin"]},
                    "case_alias": {**self.expected_targets, "DATA/ONE.BIN": self.expected_targets["data/one.bin"]},
                    "size": {**self.expected_targets, "data/one.bin": {**self.expected_targets["data/one.bin"], "bytes": 4}},
                    "hash": {**self.expected_targets, "data/one.bin": {"bytes": 3, "sha256": "0" * 64}}}
        for label, malformed in variants.items():
            output = self.base / ("readback-" + label)
            with self.subTest(variant=label), mock.patch.object(builder, "verify_output", return_value=malformed):
                with self.assertRaisesRegex(builder.BuildError, "partial output retained"):
                    builder.build(self.plan, self.specs, self.roots, "a" * 64, self.args(output))
            self.assertTrue(output.is_dir())
            self.assertFalse((output / builder.RECEIPT_NAME).exists())
            self.assertEqual((output / "data/one.bin").read_bytes(), b"one")
            self.assertEqual((output / "data/two.bin").read_bytes(), b"two")


if __name__ == "__main__":
    unittest.main(verbosity=2)
