"""Finite synthetic fixtures for the repository-only current-1180 source gate."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
SPEC = importlib.util.spec_from_file_location("current_1180_source", Path(__file__).resolve().parents[1] / "tools" / "verify_current_1180_source.py")
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


def metadata(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


class SourceGateTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dlva-source-gate-synthetic-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.plan = {"schema": gate.builder.PLAN_SCHEMA,
                     "observed_manifest_sha256": gate.builder.OBSERVED_MANIFEST_SHA256,
                     "observed_target_token": gate.builder.OBSERVED_TARGET_TOKEN,
                     "files": {"data/profile.txt": self.copy_entry("profiles/payload.txt", b"frozen source")}}
        self.bind_projection()

    def copy_entry(self, path, data):
        source = self.repo / path
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(data)
        return {"operation": "copy", **metadata(data),
                "source": {"provider": "repository", "path": path, **metadata(data)}}

    def bind_projection(self):
        _, self.projection_sha = gate.file_map_projection(self.plan)
        self.plan["observed_file_map_sha256"] = self.projection_sha

    def verify(self):
        return gate.verify_repository_sources(self.repo, self.plan,
                                              expected_projection_sha256=self.projection_sha,
                                              expected_files=len(self.plan["files"]),
                                              expected_bytes=sum(e["bytes"] for e in self.plan["files"].values()))

    def add_recipe(self, before=b"one old three", after=b"one NEWER three"):
        entry = self.copy_entry("profiles/recipe.txt", before)
        entry.pop("operation")
        entry.update(metadata(after))
        entry["recipe"] = {"kind": "byte_edits", "edits": [{"offset": 4, "before_hex": b"old".hex(), "after_hex": b"NEWER".hex()}]}
        self.plan["files"]["data/recipe.txt"] = entry
        self.bind_projection()
        return entry

    def add_saved(self):
        saved = self.copy_entry("profiles/saved.txt", b"experimental latest saved")
        self.plan["saved_user_edits"] = {"status": "experimental_unplayed", "files": {"data/profile.txt": saved}}
        return saved

    def test_small_valid_fixture_passes_without_writes(self):
        before = {p.relative_to(self.repo).as_posix(): p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}
        result = self.verify()
        self.assertEqual(result["status"], "PASS_REPOSITORY_SOURCE_GATE")
        self.assertEqual(result["repository_inputs"]["entries_verified"], 1)
        self.assertEqual(result["native_runtime_status"], "UNRUN")
        self.assertEqual(result["external_inputs"]["status"], "UNRUN")
        self.assertEqual(result["writes"], 0)
        after = {p.relative_to(self.repo).as_posix(): p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_missing_profile_payload_rejected(self):
        (self.repo / "profiles/payload.txt").unlink()
        with self.assertRaisesRegex(gate.builder.BuildError, "repository source unavailable"):
            self.verify()

    def test_same_size_stale_profile_payload_rejected(self):
        (self.repo / "profiles/payload.txt").write_bytes(b"stale! source")
        with self.assertRaisesRegex(gate.builder.BuildError, "source size/SHA-256 mismatch"):
            self.verify()

    def test_recipe_full_source_and_output_verified(self):
        self.add_recipe()
        with mock.patch.object(gate.builder, "CHUNK_SIZE", 2):
            result = self.verify()
        self.assertEqual(result["repository_inputs"]["byte_edit_recipes_verified"], 1)
        self.assertEqual((self.repo / "profiles/recipe.txt").read_bytes(), b"one old three")

    def test_recipe_wrong_preimage_rejected(self):
        entry = self.add_recipe()
        entry["recipe"]["edits"][0]["before_hex"] = b"bad".hex()
        with self.assertRaisesRegex(gate.builder.BuildError, "before bytes mismatch"):
            self.verify()

    def test_recipe_wrong_postimage_rejected(self):
        entry = self.add_recipe()
        entry["recipe"]["edits"][0]["after_hex"] = b"WRONG".hex()
        with self.assertRaisesRegex(gate.builder.BuildError, "output size/SHA-256 mismatch"):
            self.verify()

    def test_recipe_wrong_source_full_hash_rejected(self):
        self.add_recipe()
        (self.repo / "profiles/recipe.txt").write_bytes(b"ONE old three")
        with self.assertRaisesRegex(gate.builder.BuildError, "source size/SHA-256 mismatch"):
            self.verify()

    def test_source_path_escape_rejected(self):
        self.plan["files"]["data/profile.txt"]["source"]["path"] = "../outside.txt"
        with self.assertRaisesRegex(gate.builder.BuildError, "unsafe relative path"):
            self.verify()

    def test_resolved_source_escape_rejected_without_symlink_privileges(self):
        outside = self.root / "outside.txt"
        outside.write_bytes(b"frozen source")
        with mock.patch.object(gate.builder, "within", return_value=False):
            with self.assertRaisesRegex(gate.builder.BuildError, "source escapes root"):
                self.verify()

    def test_external_donor_not_resolved_or_opened(self):
        donor_bytes = b"external donor is not present"
        self.plan["files"]["data/external.bin"] = {"operation": "copy", **metadata(donor_bytes), "source": {"provider": "original_donor_backup", "path": "never-open-donor.bin", **metadata(donor_bytes)}}
        self.bind_projection()
        original = gate._repository_spec
        def repository_only(root, name, entry):
            self.assertEqual(entry["source"]["provider"], "repository")
            return original(root, name, entry)
        with mock.patch.object(gate, "_repository_spec", side_effect=repository_only):
            result = self.verify()
        self.assertEqual(result["external_inputs"], {"status": "UNRUN", "entries": 1, "source_bytes": len(donor_bytes), "providers": ["original_donor_backup"]})
        self.assertEqual(result["repository_inputs"]["entries_verified"], 1)
        self.assertEqual(result["native_runtime_status"], "UNRUN")

    def test_saved_user_layer_repo_source_is_verified_when_present(self):
        self.add_saved()
        result = self.verify()
        self.assertEqual(result["saved_user_edits"], {"status": "experimental_unplayed", "entries": 1, "repository_entries_verified": 1})
        self.assertEqual(result["repository_inputs"]["entries_verified"], 2)

    def test_stale_optional_user_layer_is_rejected(self):
        self.add_saved()
        (self.repo / "profiles/saved.txt").write_bytes(b"stale optional user layer")
        with self.assertRaises(gate.builder.BuildError):
            self.verify()

    def test_optional_user_layer_must_be_experimental(self):
        self.add_saved()
        self.plan["saved_user_edits"]["status"] = "played"
        with self.assertRaisesRegex(gate.builder.BuildError, "experimental_unplayed"):
            self.verify()

    def test_source_field_ambiguity_is_rejected(self):
        entry = self.plan["files"]["data/profile.txt"]
        entry["sourcefile"] = copy.deepcopy(entry["source"])
        with self.assertRaisesRegex(gate.builder.BuildError, "unsupported sourcefile key"):
            self.verify()

    def test_wrong_projection_declaration_or_targets_rejected(self):
        self.plan["observed_file_map_sha256"] = "0" * 64
        with self.assertRaisesRegex(gate.builder.BuildError, "Declared observed file-map"):
            self.verify()
        self.plan["observed_file_map_sha256"] = self.projection_sha
        self.plan["files"]["data/renamed.txt"] = self.plan["files"].pop("data/profile.txt")
        with self.assertRaisesRegex(gate.builder.BuildError, "projection SHA-256 mismatch"):
            self.verify()

    def test_expected_target_count_and_bytes_are_bound(self):
        with self.assertRaisesRegex(gate.builder.BuildError, "target count mismatch"):
            gate.verify_repository_sources(self.repo, self.plan, expected_projection_sha256=self.projection_sha, expected_files=2)
        with self.assertRaisesRegex(gate.builder.BuildError, "target byte count mismatch"):
            gate.verify_repository_sources(self.repo, self.plan, expected_projection_sha256=self.projection_sha, expected_bytes=1)

    def test_profile_schema_and_manifest_identity_rejected(self):
        self.plan["schema"] = "unknown"
        with self.assertRaisesRegex(gate.builder.BuildError, "Expected plan schema"):
            self.verify()
        self.plan["schema"] = gate.builder.PLAN_SCHEMA
        self.plan["observed_manifest_sha256"] = "0" * 64
        with self.assertRaisesRegex(gate.builder.BuildError, "frozen current-1180"):
            self.verify()

    def test_production_wrapper_pins_full_profile_totals(self):
        path = self.repo / gate.PROFILE_DIRECTORY / "BUILD-INPUTS.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        plan = dict(self.plan, observed_file_map_sha256=gate.builder.OBSERVED_FILE_MAP_SHA256)
        path.write_text(json.dumps(plan), encoding="utf-8")
        with mock.patch.object(gate.builder, "_expected_observed_targets",
                               side_effect=lambda: gate.builder.target_map_binding(plan["files"])[1]), mock.patch.object(gate, "verify_repository_sources", return_value={}) as verifier:
            gate.verify_profile(self.repo)
        self.assertEqual(verifier.call_args.kwargs, {"expected_projection_sha256": gate.OBSERVED_FILE_MAP_SHA256, "expected_files": 18694, "expected_bytes": 5994305442})

    def test_main_failure_reports_error_without_success(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = gate.main(["--repo-root", str(self.repo)])
        self.assertEqual(code, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("repository source gate", stderr.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
