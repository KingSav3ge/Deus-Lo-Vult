"""Synthetic transaction tests; no donor assets, game or shared-library imports."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "dlva_strat_material_overlay_under_test",
    ROOT / "tools" / "apply_strat_material_overlay.py",
)
overlay = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = overlay
SPEC.loader.exec_module(overlay)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def synthetic_fixture():
    """Retain the public plan shape; replace every asset byte/hash/offset."""
    plan = json.loads(
        (ROOT / "config" / "strat-material-development-plan.json").read_text(
            encoding="utf-8"
        )
    )
    originals, candidates = {}, {}
    for number, row in enumerate(plan["files"]):
        raw = bytearray(bytes([number + 33]) * 512)
        block = struct.pack("<III", 64, 5, 1) + bytes(52)
        raw[350:414] = block
        for field_number, field in enumerate(row["fields"]):
            field["offset"] = 100 + field_number * 4
            if field["purpose"] == "chunk_length":
                field["before"], field["after"] = 220, 180
            else:
                field["before"], field["after"] = field_number + 1, 0
            struct.pack_into("<I", raw, field["offset"], field["before"])
            if "mesh" in field:
                marker = field["mesh"].encode("ascii") + b"\0"
                start = 40 + field_number * 24
                raw[start : start + len(marker)] = marker
        patched = bytearray(raw)
        for field in row["fields"]:
            struct.pack_into("<I", patched, field["offset"], field["after"])
        row["bytes"] = len(raw)
        row["before_sha256"], row["after_sha256"] = digest(raw), digest(patched)
        row["material_chunk"] = {
            "offset": 350,
            "bytes": 64,
            "count": 1,
            "sha256": digest(block),
        }
        originals[row["path"]], candidates[row["path"]] = bytes(raw), bytes(patched)
    return plan, originals, candidates


class OverlayTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dlva-strat-overlay-test-")
        self.addCleanup(self.temporary.cleanup)
        self.work = Path(self.temporary.name)
        self.source = self.work / "source"
        self.source.mkdir()
        self.backup = self.work / "transaction-backup"
        self.plan, self.originals, self.candidates = synthetic_fixture()
        self.install(self.originals)

    def install(self, payloads):
        for relative, payload in payloads.items():
            path = self.source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)

    def installed(self):
        return {relative: (self.source / relative).read_bytes() for relative in self.originals}

    def reject_unchanged(self, operation):
        before = self.installed()
        with self.assertRaises(overlay.OverlayError):
            operation()
        self.assertEqual(self.installed(), before)
        self.assertFalse(self.backup.exists())

    def apply(self, **kwargs):
        return overlay.execute(
            self.source, self.plan, apply=True, backup_dir=self.backup, **kwargs
        )

    def test_synthetic_plan_validates(self):
        self.assertIsNone(overlay.validate_plan(self.plan))

    def test_default_check_is_read_only(self):
        files_before = sorted(p.relative_to(self.work).as_posix() for p in self.work.rglob("*"))
        with mock.patch.object(os, "replace", side_effect=AssertionError("check attempted replace")):
            result = overlay.execute(self.source, self.plan)
        self.assertEqual(result["status"], "KNOWN_ORIGINALS")
        self.assertEqual(result["changes_needed"], 9)
        self.assertEqual(self.installed(), self.originals)
        self.assertFalse(self.backup.exists())
        self.assertEqual(
            sorted(p.relative_to(self.work).as_posix() for p in self.work.rglob("*")),
            files_before,
        )

    def test_apply_changes_exactly_declared_bytes(self):
        result = self.apply()
        self.assertEqual(result["status"], "APPLIED")
        self.assertEqual(result["changed_files"], 9)
        self.assertEqual(self.installed(), self.candidates)
        self.assertTrue(self.backup.is_dir())
        for row in self.plan["files"]:
            old, new = self.originals[row["path"]], self.candidates[row["path"]]
            allowed = {i for field in row["fields"] for i in range(field["offset"], field["offset"] + 4)}
            self.assertTrue(all(a == b for i, (a, b) in enumerate(zip(old, new)) if i not in allowed))

    def test_backup_contains_all_actual_original_payloads(self):
        self.apply()
        for relative, payload in self.originals.items():
            self.assertEqual((self.backup / "preimages" / relative).read_bytes(), payload)

    def test_all_nine_preimages_exist_before_first_replacement(self):
        real_replace = os.replace
        observed = []

        def inspect_first(source, target, *args, **kwargs):
            if not observed:
                for relative, payload in self.originals.items():
                    self.assertEqual((self.backup / "preimages" / relative).read_bytes(), payload)
                self.assertEqual(self.installed(), self.originals)
                observed.append(True)
            return real_replace(source, target, *args, **kwargs)

        with mock.patch.object(os, "replace", side_effect=inspect_first):
            self.apply()
        self.assertEqual(observed, [True])

    def test_all_candidate_check_and_apply_are_idempotent(self):
        self.install(self.candidates)
        result = overlay.execute(self.source, self.plan)
        self.assertEqual(result["status"], "ALREADY_APPLIED")
        self.assertEqual(result["changes_needed"], 0)
        with mock.patch.object(os, "replace", side_effect=AssertionError("idempotent replacement")):
            result = self.apply()
        self.assertEqual(result["status"], "ALREADY_APPLIED")
        self.assertEqual(result["changed_files"], 0)
        self.assertFalse(self.backup.exists())

    def test_apply_requires_backup_even_when_already_candidate(self):
        self.install(self.candidates)
        with self.assertRaises(overlay.OverlayError):
            overlay.execute(self.source, self.plan, apply=True)
        self.assertEqual(self.installed(), self.candidates)

    def test_known_mixture_only_patches_remaining_and_backs_up_actual_state(self):
        first = self.plan["files"][0]["path"]
        (self.source / first).write_bytes(self.candidates[first])
        initial = self.installed()
        result = overlay.execute(self.source, self.plan)
        self.assertEqual(result["status"], "MIXED_KNOWN_STATE")
        self.assertEqual(result["changes_needed"], 8)
        result = self.apply()
        self.assertEqual(result["changed_files"], 8)
        self.assertEqual(self.installed(), self.candidates)
        for relative, payload in initial.items():
            self.assertEqual((self.backup / "preimages" / relative).read_bytes(), payload)

    def test_last_unknown_file_aborts_entire_preflight_before_backup(self):
        last = self.plan["files"][-1]["path"]
        path = self.source / last
        raw = bytearray(path.read_bytes())
        raw[-1] ^= 1
        path.write_bytes(raw)
        self.reject_unchanged(self.apply)

    def test_missing_file_aborts_without_backup(self):
        last = self.plan["files"][-1]["path"]
        (self.source / last).unlink()
        with self.assertRaises(overlay.OverlayError):
            self.apply()
        self.assertFalse(self.backup.exists())
        for relative in list(self.originals)[:-1]:
            self.assertEqual((self.source / relative).read_bytes(), self.originals[relative])

    def test_existing_backup_preserved(self):
        self.backup.mkdir()
        marker = self.backup / "unique.txt"
        marker.write_text("preserve", encoding="utf-8")
        with self.assertRaises(overlay.OverlayError):
            self.apply()
        self.assertEqual(marker.read_text(encoding="utf-8"), "preserve")
        self.assertEqual(self.installed(), self.originals)

    def test_missing_backup_parent_is_not_created(self):
        target = self.work / "missing-parent" / "backup"
        with self.assertRaises(overlay.OverlayError):
            overlay.execute(self.source, self.plan, apply=True, backup_dir=target)
        self.assertFalse(target.parent.exists())
        self.assertEqual(self.installed(), self.originals)

    def test_backup_inside_root_rejected(self):
        self.reject_unchanged(lambda: overlay.execute(self.source, self.plan, apply=True, backup_dir=self.source / "backup"))

    def test_backup_ancestor_of_root_rejected(self):
        self.reject_unchanged(lambda: overlay.execute(self.source, self.plan, apply=True, backup_dir=self.work))

    def test_hardlinked_source_rejected(self):
        first = self.source / self.plan["files"][0]["path"]
        alias = self.work / "hardlink.cas"
        try:
            os.link(first, alias)
        except (OSError, NotImplementedError) as exc:
            self.skipTest("hard-link fixture unavailable: " + str(exc))
        self.reject_unchanged(self.apply)
        self.assertEqual(alias.read_bytes(), self.originals[self.plan["files"][0]["path"]])

    def test_symlink_source_rejected(self):
        relative = self.plan["files"][0]["path"]
        path = self.source / relative
        external = self.work / "external.cas"
        external.write_bytes(self.originals[relative])
        path.unlink()
        try:
            path.symlink_to(external)
        except (OSError, NotImplementedError) as exc:
            path.write_bytes(self.originals[relative])
            self.skipTest("symlink fixture privilege unavailable: " + str(exc))
        self.reject_unchanged(self.apply)
        self.assertEqual(external.read_bytes(), self.originals[relative])

    def test_symlink_backup_parent_rejected(self):
        real_parent = self.work / "real-parent"
        real_parent.mkdir()
        link = self.work / "linked-parent"
        try:
            link.symlink_to(real_parent, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest("symlink fixture privilege unavailable: " + str(exc))
        self.reject_unchanged(lambda: overlay.execute(self.source, self.plan, apply=True, backup_dir=link / "backup"))
        self.assertEqual(list(real_parent.iterdir()), [])

    def test_windows_reparse_parent_is_rejected_without_link_privilege(self):
        original_lstat = Path.lstat
        protected = self.source / "data"

        def simulated_reparse(path, *args, **kwargs):
            info = original_lstat(path, *args, **kwargs)
            if path == protected:
                return SimpleNamespace(st_mode=info.st_mode, st_file_attributes=0x400)
            return info

        with mock.patch.object(Path, "lstat", simulated_reparse):
            with self.assertRaises(overlay.OverlayError):
                self.apply()
        self.assertEqual(self.installed(), self.originals)
        self.assertFalse(self.backup.exists())

    def test_second_commit_failure_rolls_back_first(self):
        real_replace = os.replace
        calls = 0

        def fail_second(source, target, *args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("synthetic second replacement failure")
            return real_replace(source, target, *args, **kwargs)

        with mock.patch.object(os, "replace", side_effect=fail_second):
            with self.assertRaises(overlay.OverlayError):
                self.apply()
        self.assertEqual(self.installed(), self.originals)
        for relative, payload in self.originals.items():
            self.assertEqual((self.backup / "preimages" / relative).read_bytes(), payload)

    def test_first_result_receipt_failure_rolls_back_and_reports_remaining_work(self):
        real_exclusive_json = overlay._exclusive_json
        failed = []

        def fail_first_result(path, value):
            if path.name == "RESULT.json" and not failed:
                failed.append(True)
                raise OSError("synthetic first result receipt failure")
            return real_exclusive_json(path, value)

        with mock.patch.object(overlay, "_exclusive_json", side_effect=fail_first_result):
            with self.assertRaises(overlay.OverlayError) as caught:
                self.apply()
        self.assertEqual(failed, [True])
        self.assertEqual(self.installed(), self.originals)
        self.assertEqual(caught.exception.receipt["status"], "ROLLED_BACK")
        self.assertEqual(caught.exception.receipt["changed_files"], 0)
        self.assertEqual(caught.exception.receipt["changes_needed"], 9)
        for relative, payload in self.originals.items():
            self.assertEqual((self.backup / "preimages" / relative).read_bytes(), payload)

    def test_journal_callback_write_is_preserved_before_atomic_replacement(self):
        relative = self.plan["files"][0]["path"]
        target = self.source / relative
        concurrent = b"UNIQUE CONCURRENT CONTENT"
        phases = []

        def journal(event):
            phases.append(event["phase"])
            if event["phase"] == "REPLACE_BEGIN":
                target.write_bytes(concurrent)

        with self.assertRaises(overlay.OverlayError):
            overlay._replace_known(
                target, self.candidates[relative], digest(self.originals[relative]), journal
            )
        self.assertEqual(phases, ["REPLACE_BEGIN"])
        self.assertEqual(target.read_bytes(), concurrent)
        for other in list(self.originals)[1:]:
            self.assertEqual((self.source / other).read_bytes(), self.originals[other])

    def test_rollback_preserves_unknown_concurrent_write(self):
        real_replace = os.replace
        first = self.source / self.plan["files"][0]["path"]
        concurrent = b"unique concurrent writer content"
        calls = 0

        def fail_after_concurrent_write(source, target, *args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                first.write_bytes(concurrent)
                raise OSError("synthetic concurrent writer and commit failure")
            return real_replace(source, target, *args, **kwargs)

        with mock.patch.object(os, "replace", side_effect=fail_after_concurrent_write):
            with self.assertRaises(overlay.OverlayError) as caught:
                self.apply()
        self.assertEqual(caught.exception.receipt["status"], "PARTIAL_FAILURE_HOLD")
        self.assertIsNone(caught.exception.receipt["changes_needed"])
        self.assertEqual(first.read_bytes(), concurrent)
        for relative in list(self.originals)[1:]:
            self.assertEqual((self.source / relative).read_bytes(), self.originals[relative])

    def test_rollback_reports_concurrent_write_to_not_yet_attempted_asset(self):
        real_replace = os.replace
        last_relative = self.plan["files"][-1]["path"]
        last = self.source / last_relative
        concurrent = b"unique not-yet-attempted writer content"
        calls = 0

        def fail_after_other_file_changes(source, target, *args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                last.write_bytes(concurrent)
                raise OSError("synthetic later-file concurrent write")
            return real_replace(source, target, *args, **kwargs)

        with mock.patch.object(os, "replace", side_effect=fail_after_other_file_changes):
            with self.assertRaises(overlay.OverlayError) as caught:
                self.apply()
        self.assertEqual(caught.exception.receipt["status"], "PARTIAL_FAILURE_HOLD")
        self.assertIsNone(caught.exception.receipt["changes_needed"])
        self.assertTrue(caught.exception.receipt["unresolved"])
        self.assertEqual(last.read_bytes(), concurrent)
        for relative in list(self.originals)[:-1]:
            self.assertEqual((self.source / relative).read_bytes(), self.originals[relative])

    def test_plan_rejects_unknown_or_unsafe_paths(self):
        for value in ("../escape.cas", "C:/escape.cas", "data/DLV_ext/models_strat/unknown.cas", "data\\DLV_ext\\models_strat\\huscarl.cas"):
            with self.subTest(value=value):
                plan = copy.deepcopy(self.plan)
                plan["files"][0]["path"] = value
                with self.assertRaises(overlay.OverlayError):
                    overlay.validate_plan(plan)

    def test_plan_rejects_missing_duplicate_or_extra_asset(self):
        cases = [self.plan["files"][:-1], self.plan["files"] + [self.plan["files"][0]], [self.plan["files"][0]] * 9]
        for files in cases:
            with self.subTest(count=len(files)):
                plan = copy.deepcopy(self.plan)
                plan["files"] = copy.deepcopy(files)
                with self.assertRaises(overlay.OverlayError):
                    overlay.validate_plan(plan)

    def test_plan_rejects_bad_material_count(self):
        for value in (0, 2, True, "1"):
            with self.subTest(value=value):
                plan = copy.deepcopy(self.plan)
                plan["files"][0]["material_chunk"]["count"] = value
                with self.assertRaises(overlay.OverlayError):
                    overlay.validate_plan(plan)

    def test_plan_rejects_bad_offsets(self):
        for value in (-1, True, "100", 510, 352):
            with self.subTest(value=value):
                plan = copy.deepcopy(self.plan)
                plan["files"][0]["fields"][0]["offset"] = value
                with self.assertRaises(overlay.OverlayError):
                    overlay.validate_plan(plan)

    def test_plan_rejects_overlapping_fields(self):
        plan = copy.deepcopy(self.plan)
        row = next(r for r in plan["files"] if len(r["fields"]) == 2)
        row["fields"][1]["offset"] = row["fields"][0]["offset"] + 2
        with self.assertRaises(overlay.OverlayError):
            overlay.validate_plan(plan)

    def test_plan_rejects_invalid_material_semantics(self):
        for key, value in (("before", 0), ("before", 0xFFFFFFFF), ("before", True), ("after", 1), ("after", True), ("purpose", "arbitrary")):
            with self.subTest(key=key, value=value):
                plan = copy.deepcopy(self.plan)
                field = next(f for row in plan["files"] for f in row["fields"] if f["purpose"] == "material_index")
                field[key] = value
                with self.assertRaises(overlay.OverlayError):
                    overlay.validate_plan(plan)

    def test_malformed_material_chunk_rejected_even_with_known_full_hash(self):
        row = self.plan["files"][0]
        raw = bytearray(self.originals[row["path"]])
        struct.pack_into("<I", raw, 358, 2)
        row["before_sha256"] = digest(raw)
        row["material_chunk"]["sha256"] = digest(raw[350:414])
        self.originals[row["path"]] = bytes(raw)
        (self.source / row["path"]).write_bytes(raw)
        self.reject_unchanged(self.apply)

    def test_wrong_expected_candidate_hash_aborts_before_backup(self):
        self.plan["files"][-1]["after_sha256"] = "0" * 64
        self.reject_unchanged(self.apply)

    def test_empty_plan_and_non_mapping_plan_rejected(self):
        for value in ({}, [], None):
            with self.subTest(value=value):
                with self.assertRaises(overlay.OverlayError):
                    overlay.validate_plan(value)

    def test_load_plan_returns_pinned_adjacent_distribution_plan(self):
        plan = overlay.load_plan()
        self.assertEqual(plan, json.loads((ROOT / "config" / "strat-material-development-plan.json").read_text(encoding="utf-8")))
        self.assertEqual(len(plan["files"]), 9)

    def test_load_plan_refuses_tampered_plan_bytes(self):
        tampered = self.work / "tampered-plan.json"
        tampered.write_text(json.dumps(self.plan), encoding="utf-8")
        with mock.patch.object(overlay, "PLAN_PATH", tampered):
            with self.assertRaises(overlay.OverlayError):
                overlay.load_plan()

    def test_cli_has_no_external_plan_override(self):
        with mock.patch.object(sys, "stderr", io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                overlay.main(["--root", str(self.source), "--plan", "external.json"])
        self.assertEqual(caught.exception.code, 2)
        self.assertEqual(self.installed(), self.originals)


if __name__ == "__main__":
    unittest.main()
