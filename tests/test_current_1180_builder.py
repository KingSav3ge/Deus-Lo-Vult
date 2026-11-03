"""Small synthetic tests. No game, PowerShell, launcher or executable is run."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
MODULE_PATH = Path(__file__).resolve().parents[1] / "tools" / "build_current_1180.py"
SPEC = importlib.util.spec_from_file_location("current_1180_builder", MODULE_PATH)
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)
OBSERVED_CFG = (b"# Synthetic observed config\n[features]\r\nmod = mods/Synthetic_Old\r\n"
                b"editor = false\r\n\r\n[io]\r\nfile_first = true\r\n\r\n[log]\r\nlevel = * info\r\n"
                b"\r\n[video]\r\nwindowed = true\r\nno_background_fmv = true\r\n"
                b"\r\n[game]\r\nenglish = true\r\nauto_save = false\r\n"
                b"\r\n[multiplayer]\r\nplayable = false\r\n")


def metadata(data: bytes) -> dict:
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


class BuilderTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dlva-builder-synthetic-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        self.plan_path = self.repo / "profiles" / "1180-observed" / "BUILD-INPUTS.json"
        self.plan_path.parent.mkdir(parents=True)
        self.files = {"data/example.txt": self.copy_spec("assets/example.txt", b"frozen baseline\n")}
        self.plan = {"schema": builder.PLAN_SCHEMA, "observed_manifest_sha256": builder.OBSERVED_MANIFEST_SHA256,
                     "observed_file_map_sha256": builder.OBSERVED_FILE_MAP_SHA256,
                     "observed_target_token": builder.OBSERVED_TARGET_TOKEN,
                     "files": self.files, "engine": {"path": "M2EX.exe", **metadata(b"synthetic engine, never executed")}}
        expected = mock.patch.object(builder, "_expected_observed_targets",
                                     side_effect=lambda: builder.target_map_binding(self.files)[1])
        expected.start()
        self.addCleanup(expected.stop)

    def copy_spec(self, source_name, data, provider="repository", root=None):
        root = root or self.repo
        path = root / source_name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return {"operation": "copy", **metadata(data), "source": {"provider": provider, "path": source_name, **metadata(data)}, "provenance": "synthetic test"}

    def controls(self):
        for name in builder.CONTROL_NAMES:
            data = OBSERVED_CFG if name == "dlva.cfg" else b"historical absolute control, audit only\n"
            self.files[name] = self.copy_spec("controls/" + name, data)

    def write_plan(self):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")

    def run_builder(self, *args):
        self.write_plan()
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = builder.main(["--repo-root", str(self.repo), *map(str, args)])
        return status, stdout.getvalue(), stderr.getvalue()

    def load(self):
        self.write_plan()
        return builder.load_plan(self.plan_path, {"repository": self.repo, "original_donor_backup": None, "reviewed_recovery": None})

    def output(self):
        return self.base / "Deus_Lo_Vult_Ascendance"

    def layer(self):
        self.files["data/second.txt"] = self.copy_spec("assets/second.txt", b"second baseline")
        layer_files = {}
        for index, name in enumerate(("data/example.txt", "data/second.txt")):
            layer_files[name] = self.copy_spec(f"saved/{index}.txt", f"experimental saved {index}".encode())
        self.plan["saved_user_edits"] = {"status": "experimental_unplayed", "files": layer_files}
        return layer_files

    def test_default_verification_is_read_only(self):
        self.write_plan()
        before = {p.relative_to(self.base).as_posix(): p.read_bytes() for p in self.base.rglob("*") if p.is_file()}
        status, out, err = self.run_builder()
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(json.loads(out)["status"], "verified-only")
        after = {p.relative_to(self.base).as_posix(): p.read_bytes() for p in self.base.rglob("*") if p.is_file()}
        self.assertEqual(before, after)
        self.assertFalse(self.output().exists())

    def test_schema_only_does_not_open_or_resolve_payloads(self):
        (self.repo / "assets/example.txt").unlink()
        with mock.patch.object(builder, "existing_root", side_effect=AssertionError("No provider resolution")), mock.patch.object(builder, "preflight", side_effect=AssertionError("No payload reads")):
            status, out, err = self.run_builder("--schema-only")
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(json.loads(out)["payloads_opened"], 0)
        self.assertEqual(json.loads(out)["status"], "schema-only")

    def test_sourcefile_alias_is_rejected_even_with_valid_source(self):
        self.files["data/example.txt"]["sourcefile"] = self.files["data/example.txt"]["source"]
        status, _, err = self.run_builder("--schema-only")
        self.assertEqual(status, 1)
        self.assertIn("unsupported sourcefile key", err)

    def test_observed_build_and_full_receipt(self):
        status, out, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual((status, err), (0, ""))
        self.assertEqual((self.output() / "data/example.txt").read_bytes(), b"frozen baseline\n")
        receipt = json.loads((self.output() / builder.RECEIPT_NAME).read_text())
        self.assertTrue(receipt["exact_observed_replay"]["passed"])
        self.assertFalse(receipt["derived_profile"])
        self.assertEqual(receipt["final_manifest"], {name: metadata((self.output() / name).read_bytes()) for name in self.files})
        self.assertEqual(receipt["native_tests"], "UNRUN")
        self.assertEqual(json.loads(out)["observed_files"], 1)

    def test_portable_controls_are_relative_and_autosave_enabled(self):
        self.controls()
        status, _, err = self.run_builder("--output-new", self.output())
        self.assertEqual((status, err), (0, ""))
        cfg = (self.output() / "dlva.cfg").read_text()
        self.assertIn("mod = mods/Deus_Lo_Vult_Ascendance", cfg)
        self.assertIn("auto_save = true", cfg)
        expected_cfg = OBSERVED_CFG.replace(b"mods/Synthetic_Old", b"mods/Deus_Lo_Vult_Ascendance").replace(b"auto_save = false", b"auto_save = true")
        self.assertEqual((self.output() / "dlva.cfg").read_bytes(), expected_cfg)
        verifier = (self.output() / "Verify-DLVA.ps1").read_text()
        launcher = (self.output() / "Launch-DLVA.cmd").read_text()
        self.assertIn("Get-FileHash", verifier)
        self.assertIn("$modDir.Parent.Name -ne 'mods'", verifier)
        self.assertIn("Pinned M2EX.exe size/SHA-256 mismatch", verifier)
        self.assertIn("if errorlevel 1 exit /b 1", launcher)
        for content in (cfg, verifier, launcher):
            self.assertNotIn(str(self.repo), content)
            self.assertNotIn("ExecutionPolicy", content)
            self.assertNotIn("Bypass", content)
            self.assertNotIn("Invoke-WebRequest", content)
        receipt = json.loads((self.output() / builder.RECEIPT_NAME).read_text())
        self.assertTrue(receipt["derived_profile"])
        self.assertEqual(set(receipt["derived_controls"]), set(builder.CONTROL_NAMES))
        self.assertEqual(receipt["exact_observed_replay"]["files"], 4)

    def test_portable_build_never_launches_a_process_or_control(self):
        self.controls()
        with mock.patch.object(subprocess, "Popen", side_effect=AssertionError("No native invocation")), mock.patch.object(builder.os, "system", side_effect=AssertionError("No shell invocation")), mock.patch.object(builder.os, "startfile", side_effect=AssertionError("No control invocation"), create=True):
            status, _, err = self.run_builder("--output-new", self.output())
        self.assertEqual((status, err), (0, ""))

    def test_observed_mode_retains_exact_historical_controls(self):
        self.controls()
        status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual((status, err), (0, ""))
        for name in builder.CONTROL_NAMES:
            expected = OBSERVED_CFG if name == "dlva.cfg" else b"historical absolute control, audit only\n"
            self.assertEqual((self.output() / name).read_bytes(), expected)

    def test_cfg_preserves_other_bytes_comments_spacing_and_mixed_newlines(self):
        original = (b"; keep comment and unusual spacing\r\n[FEATURES]\n"
                    b"\tMOD \t=  mods/Synthetic_Old \t; keep this comment\r\neditor = false\r\n"
                    b"[game]\r\n english = true\nauto_save\t = \tfalse  # keep autosave comment\r\n"
                    b"[multiplayer]\r\nplayable = false")
        expected = original.replace(b"mods/Synthetic_Old", b"mods/Portable_Name").replace(b"false  #", b"true  #")
        self.assertEqual(builder.portable_configuration(original, "Portable_Name"), expected)

    def test_missing_duplicate_or_nonfalse_cfg_keys_fail_before_output(self):
        self.controls()
        invalid = {
            "missing_mod": OBSERVED_CFG.replace(b"mod = mods/Synthetic_Old\r\n", b""),
            "duplicate_mod": OBSERVED_CFG.replace(b"mod = mods/Synthetic_Old", b"mod = mods/First\r\nmod = mods/Second"),
            "missing_auto_save": OBSERVED_CFG.replace(b"auto_save = false\r\n", b""),
            "duplicate_auto_save": OBSERVED_CFG.replace(b"auto_save = false", b"auto_save = false\r\nauto_save = false"),
            "auto_save_already_true": OBSERVED_CFG.replace(b"auto_save = false", b"auto_save = true"),
            "wrong_section": OBSERVED_CFG.replace(b"[features]", b"[other]"),
        }
        for label, data in invalid.items():
            with self.subTest(label=label):
                self.files["dlva.cfg"] = self.copy_spec("controls/dlva.cfg", data)
                status, _, err = self.run_builder("--output-new", self.output())
                self.assertEqual(status, 1)
                self.assertIn("Observed cfg", err)
                self.assertFalse(self.output().exists())

    def test_cfg_source_hash_is_verified_before_portable_derivation(self):
        self.controls()
        (self.repo / "controls/dlva.cfg").write_bytes(OBSERVED_CFG.replace(b"editor = false", b"editor = true "))
        with mock.patch.object(builder, "portable_configuration", side_effect=AssertionError("No unverified cfg derivation")):
            status, _, err = self.run_builder("--output-new", self.output())
        self.assertEqual(status, 1)
        self.assertIn("source size/SHA-256 mismatch", err)
        self.assertFalse(self.output().exists())

    def test_wrong_hash_never_creates_output(self):
        (self.repo / "assets/example.txt").write_bytes(b"WRONG! baseline\n")
        status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("source size/SHA-256 mismatch", err)
        self.assertFalse(self.output().exists())

    def test_valid_recipe_changes_length_and_keeps_source_unchanged(self):
        original, target = b"one two three", b"one 2222 three"
        entry = self.copy_spec("assets/recipe.txt", original)
        entry.pop("operation")
        entry.update(metadata(target))
        entry["recipe"] = {"kind": "byte_edits", "edits": [{"offset": 4, "before_hex": b"two".hex(), "after_hex": b"2222".hex()}]}
        self.files["data/recipe.txt"] = entry
        with mock.patch.object(builder, "CHUNK_SIZE", 2):
            status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual((status, err), (0, ""))
        self.assertEqual((self.output() / "data/recipe.txt").read_bytes(), target)
        self.assertEqual((self.repo / "assets/recipe.txt").read_bytes(), original)

    def test_wrong_recipe_before_bytes_never_creates_output(self):
        entry = self.files["data/example.txt"]
        entry.pop("operation")
        entry["recipe"] = {"kind": "byte_edits", "edits": [{"offset": 0, "before_hex": b"X".hex(), "after_hex": b"Y".hex()}]}
        status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("before bytes mismatch", err)
        self.assertFalse(self.output().exists())

    def test_wrong_recipe_posthash_never_creates_output(self):
        entry = self.files["data/example.txt"]
        entry.pop("operation")
        entry["recipe"] = {"kind": "byte_edits", "edits": [{"offset": 0, "before_hex": b"f".hex(), "after_hex": b"F".hex()}]}
        status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("output size/SHA-256 mismatch", err)
        self.assertFalse(self.output().exists())

    def test_every_input_is_preflighted_before_output(self):
        self.files["zzz.txt"] = self.copy_spec("assets/bad-last.txt", b"last source")
        (self.repo / "assets/bad-last.txt").write_bytes(b"bad! source")
        status, _, _ = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertFalse(self.output().exists())

    def test_case_collision_rejected_before_output(self):
        self.files["DATA/EXAMPLE.TXT"] = self.files["data/example.txt"]
        status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("case collision", err)
        self.assertFalse(self.output().exists())

    def test_file_directory_collision_rejected(self):
        self.files["data"] = self.files["data/example.txt"]
        status, _, err = self.run_builder()
        self.assertEqual(status, 1)
        self.assertIn("file/directory collision", err)

    def test_unsafe_output_and_source_paths_rejected(self):
        for bad in ("../escape", "/absolute", "C:\\absolute", "data/../escape", "AUX.txt", "data/file. "):
            with self.subTest(path=bad):
                with self.assertRaises(builder.BuildError):
                    builder.relative_name(bad, "test")
        self.files["data/example.txt"]["source"]["path"] = "../outside.txt"
        status, _, err = self.run_builder()
        self.assertEqual(status, 1)
        self.assertIn("unsafe relative path", err)

    def test_existing_output_is_never_reused_or_modified(self):
        self.output().mkdir()
        marker = self.output() / "keep.txt"
        marker.write_bytes(b"keep")
        status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("already exists", err)
        self.assertEqual(marker.read_bytes(), b"keep")
        self.assertEqual(list(self.output().iterdir()), [marker])

    def test_output_inside_provider_is_rejected(self):
        output = self.repo / "new-output"
        status, _, err = self.run_builder("--output-new", output, "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("disjoint", err)
        self.assertFalse(output.exists())

    def test_portable_output_basename_must_match_mod_name(self):
        self.controls()
        output = self.base / "wrong-name"
        status, _, err = self.run_builder("--output-new", output)
        self.assertEqual(status, 1)
        self.assertIn("basename", err)
        self.assertFalse(output.exists())

    def test_missing_provider_fails_and_selected_donor_is_read_only(self):
        donor = self.base / "donor"
        donor.mkdir()
        self.files["data/donor.txt"] = self.copy_spec("asset.txt", b"donor bytes", "original_donor_backup", donor)
        status, _, err = self.run_builder()
        self.assertEqual(status, 1)
        self.assertIn("requires --donor-backup", err)
        status, _, err = self.run_builder("--donor-backup", donor)
        self.assertEqual((status, err), (0, ""))
        self.assertEqual((donor / "asset.txt").read_bytes(), b"donor bytes")

    def test_runtime_provider_is_not_accepted(self):
        self.files["data/example.txt"]["source"]["provider"] = "existing_runtime"
        status, _, err = self.run_builder()
        self.assertEqual(status, 1)
        self.assertIn("unsupported source provider", err)

    def test_non_string_provider_is_a_schema_error(self):
        self.files["data/example.txt"]["source"]["provider"] = ["repository"]
        status, _, err = self.run_builder()
        self.assertEqual(status, 1)
        self.assertIn("unsupported source provider", err)

    def test_symlink_source_escape_rejected_when_supported(self):
        outside = self.base / "outside.txt"
        outside.write_bytes(b"frozen baseline\n")
        link = self.repo / "escape.txt"
        try:
            link.symlink_to(outside)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        self.files["data/example.txt"]["source"]["path"] = "escape.txt"
        status, _, err = self.run_builder()
        self.assertEqual(status, 1)
        self.assertIn("escapes provider root", err)

    def test_write_failure_retains_partial_output_and_blocks_reuse(self):
        original = builder.transfer
        def fail_write(spec, destination=None):
            if destination is not None:
                destination.write(b"partial")
                raise OSError("synthetic write failure")
            return original(spec, destination)
        with mock.patch.object(builder, "transfer", side_effect=fail_write):
            status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("partial output retained", err)
        self.assertEqual((self.output() / "data/example.txt").read_bytes(), b"partial")
        status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("already exists", err)

    def test_source_changed_after_preflight_is_detected_and_retained(self):
        original = builder.preflight
        def mutate(specs):
            original(specs)
            (self.repo / "assets/example.txt").write_bytes(b"changed during!\n")
        with mock.patch.object(builder, "preflight", side_effect=mutate):
            status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("source size/SHA-256 mismatch", err)
        self.assertTrue(self.output().exists())
        self.assertFalse((self.output() / builder.RECEIPT_NAME).exists())

    def test_actual_readback_failure_is_detected_and_retained(self):
        with mock.patch.object(builder, "hash_file", return_value=(0, "0" * 64)):
            status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("readback size/SHA-256 mismatch", err)
        self.assertTrue(self.output().exists())

    def test_unexpected_actual_file_is_detected(self):
        original = builder.verify_output
        def inject(output, expected, receipt_present=False):
            (output / "unexpected.txt").write_bytes(b"unexpected")
            return original(output, expected, receipt_present)
        with mock.patch.object(builder, "verify_output", side_effect=inject):
            status, _, err = self.run_builder("--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertIn("file set mismatch", err)
        self.assertTrue((self.output() / "unexpected.txt").exists())

    def test_wrong_schema_and_frozen_manifest_are_rejected(self):
        self.plan["schema"] = "unknown"
        self.assertEqual(self.run_builder()[0], 1)
        self.plan["schema"] = builder.PLAN_SCHEMA
        self.plan["observed_manifest_sha256"] = "0" * 64
        self.assertEqual(self.run_builder()[0], 1)

    def test_invalid_recipe_offsets_and_hex_rejected(self):
        for edits in ([{"offset": 0, "before_hex": "zz", "after_hex": "11"}], [{"offset": 2, "before_hex": "0000", "after_hex": "11"}, {"offset": 3, "before_hex": "00", "after_hex": "11"}], [{"offset": 0, "before_hex": "", "after_hex": "11"}]):
            with self.subTest(edits=edits), self.assertRaises(builder.BuildError):
                builder.parse_edits({"kind": "byte_edits", "edits": edits}, "test")

    def test_duplicate_json_keys_rejected(self):
        self.plan_path.write_text('{"schema":"one","schema":"two"}')
        with self.assertRaisesRegex(builder.BuildError, "duplicate JSON key"):
            builder.load_plan(self.plan_path, {"repository": self.repo, "original_donor_backup": None, "reviewed_recovery": None})

    def test_saved_user_layer_is_opt_in_and_verified_separately(self):
        layer = self.layer()
        broken_source = self.repo / layer["data/example.txt"]["source"]["path"]
        broken_source.write_bytes(b"broken saved file")
        self.assertEqual(self.run_builder()[0], 0)
        status, _, _ = self.run_builder("--saved-user-edits", "--output-new", self.output(), "--controls", "observed")
        self.assertEqual(status, 1)
        self.assertFalse(self.output().exists())

    def test_saved_user_layer_applied_only_after_observed_readback(self):
        self.layer()
        original, calls = builder.verify_output, []
        def observed_check(output, expected, receipt_present=False):
            calls.append((output / "data/example.txt").read_bytes())
            return original(output, expected, receipt_present)
        with mock.patch.object(builder, "verify_output", side_effect=observed_check):
            status, _, err = self.run_builder("--saved-user-edits", "--output-new", self.output(), "--controls", "observed")
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(calls[0], b"frozen baseline\n")
        self.assertEqual((self.output() / "data/example.txt").read_bytes(), b"experimental saved 0")
        receipt = json.loads((self.output() / builder.RECEIPT_NAME).read_text())
        self.assertEqual(receipt["saved_user_edits"]["status"], "experimental_unplayed")
        self.assertEqual(len(receipt["saved_user_edits"]["files"]), 2)
        self.assertTrue(receipt["derived_profile"])
        self.assertEqual(receipt["exact_observed_replay"]["files"], 2)

    def test_saved_user_layer_cannot_add_unobserved_files(self):
        layer = self.layer()
        layer["data/new.txt"] = layer.pop("data/example.txt")
        status, _, err = self.run_builder("--saved-user-edits")
        self.assertEqual(status, 1)
        self.assertIn("must replace an exact observed target", err)

    def test_saved_user_layer_requires_unplayed_status(self):
        self.layer()
        self.plan["saved_user_edits"]["status"] = "played"
        status, _, err = self.run_builder("--saved-user-edits")
        self.assertEqual(status, 1)
        self.assertIn("experimental_unplayed", err)


if __name__ == "__main__":
    unittest.main(verbosity=2)
