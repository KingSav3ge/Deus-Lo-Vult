"""Offline path semantics, template source, and strict build readback tests.

PowerShell, launcher, and native execution are UNRUN under the active OS
policy. This module neither executes them nor implements an alternate runtime
checker. Native input files and runtime directories are never read.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("_runtime_generated_policy_builder", ROOT / "tools" / "build_current_1180.py")
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)
FIXTURE = Path(__file__).with_name("fixtures") / "stage1-generated-paths.json"
CFG = b"[features]\r\nmod = mods/Observed\r\neditor = false\r\n[game]\r\nauto_save = false\r\n"
OLD_VERIFIER_SHA256 = "b176e64656f27299135fee63027fe1268cf91cd9f114ea03ef4279adaacb9fb9"
MANAGED_LOOP_SHA256 = "65a55bff8c7a9643f520b9be62876dce52cf3775f136361ec7cd885a730979ff"


def metadata(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


class RuntimeGeneratedPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_bytes())
        cls.evidenced_paths = cls.fixture["observed_paths"]

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dlva-runtime-policy-synthetic-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)

    def controls(self):
        source = self.base / "observed.cfg"
        source.write_bytes(CFG)
        spec = {"name": "dlva.cfg", "path": source, "source_size": len(CFG),
                "source_sha": metadata(CFG)["sha256"], **metadata(CFG), "edits": []}
        plan = {"engine": {"path": "M2EX.exe", "bytes": 1, "sha256": "0" * 64}}
        return builder.portable_controls(plan, "Deus_Lo_Vult_Ascendance",
                                         [spec, {"name": "Verify-DLVA.ps1"}, {"name": "Launch-DLVA.cmd"}])

    def test_evidence_schema_provenance_and_exact_finite_set(self):
        self.assertEqual(self.fixture["schema"], "dlva-stage1-generated-path-evidence/1")
        self.assertEqual(self.fixture["source"], "native-testing-20261103/NATIVE-GENERATED-OUTPUTS.json")
        self.assertEqual(self.fixture["source_commit"], "29801a3c66efa8a56ee4a3efc535db6bd7fbf82d")
        self.assertEqual(self.fixture["source_sha256"], "686b76654e7dee36ee4f4942ca4f8567dae36612249b9252963c22305bab36fa")
        self.assertIn("Path evidence only", self.fixture["scope"])
        self.assertEqual(len(self.evidenced_paths), 49)
        self.assertEqual(len(set(path.casefold() for path in self.evidenced_paths)), 49)
        saves = {"saves/Autosave.sav", "saves/dlva29801a3start.sav"}
        self.assertTrue(saves.issubset(self.evidenced_paths))
        self.assertEqual(set(builder.RUNTIME_GENERATED_EXACT_PATHS), set(self.evidenced_paths) - saves)
        self.assertEqual(len(builder.RUNTIME_GENERATED_EXACT_PATHS), 47)
        self.assertEqual(len(set(path.casefold() for path in builder.RUNTIME_GENERATED_EXACT_PATHS)), 47)
        self.assertEqual(builder.RUNTIME_SAVE_PATH_PATTERN, r"^saves/([^/]+)\.sav$")

    def test_all_evidenced_exact_paths_and_saves_are_allowed(self):
        for path in self.evidenced_paths:
            with self.subTest(path=path):
                self.assertTrue(builder.runtime_generated_path(path))

    def test_case_and_backslash_aliases_preserve_the_same_finite_policy(self):
        for path in self.evidenced_paths:
            for alias in (path.upper(), path.replace("/", "\\"), path.upper().replace("/", "\\")):
                with self.subTest(path=alias):
                    self.assertTrue(builder.runtime_generated_path(alias))

    def test_direct_named_saves_allow_only_the_save_extension(self):
        allowed = ("saves/slot.sav", "saves/slot 01.sav", "SAVES/My Campaign.SAV",
                   "saves/user.profile.sav", "saves/.hidden.sav", "saves/éire.sav")
        for path in allowed:
            with self.subTest(path=path):
                self.assertTrue(builder.runtime_generated_path(path))
        denied = ("saves", "saves/", "saves/.sav", "saves/ .sav", "saves/..sav", "saves/... .sav",
                  "saves/. .sav", "saves/slot", "saves/slot.save", "saves/slot.saves", "saves/slot.sav2",
                  "saves/slot.sav.bak", "saves/nested/slot.sav", "saves/slot.sav/child",
                  "saves/sub/slot.SAV", "saves/slot.txt", "saves/slot.sav/", "save/slot.sav")
        for path in denied:
            with self.subTest(path=path):
                self.assertFalse(builder.runtime_generated_path(path))

    def test_nearby_unlisted_assets_are_not_presence_exceptions(self):
        denied = (
            "custom/next battle.cbx", "custom/previous battle.cbx.bak", "custom/previous battle2.cbx",
            "preferences/advice.txt", "preferences/keys.dat.bak", "preferences/player2.txt", "preferences/options.cfg",
            "data/animations/other.cache", "data/animations/aninterp.cache.bak",
            "data/world/maps/base/map2.rwm", "data/world/maps/base/map.rwm.bak", "data/world/maps/custom/map.rwm",
            "terrain/aerial_map/ground_types/texture7.dds", "terrain/aerial_map/ground_types/texture1_hilly_a.dds",
            "terrain/aerial_map/ground_types/fertility_1.dds", "terrain/aerial_map/ground_types/arctic.png",
            "terrain/aerial_map/ground_types/arctic.dds.bak", "terrain/aerial_map/ground_types/unlisted.dds",
            "terrain/aerial_map/other/arctic.dds", "terrain/aerial_map/ground_types/nested/arctic.dds",
            "data/export_descr_unit.txt", "data/world/maps/base/map_regions.tga", "data/unit_models/battle_models.modeldb",
        )
        for path in denied:
            with self.subTest(path=path):
                self.assertFalse(builder.runtime_generated_path(path))

    def test_empty_non_string_and_unsafe_paths_are_denied(self):
        denied = (
            None, False, True, 0, 1, b"saves/slot.sav", [], {}, Path("saves/slot.sav"), "", " ",
            "../preferences/advice", "./preferences/advice", "preferences/../preferences/advice",
            "saves/../slot.sav", "saves/./slot.sav", "saves/sub/../slot.sav", "saves//slot.sav",
            "/preferences/advice", "/saves/slot.sav", "C:/saves/slot.sav", r"C:\saves\slot.sav",
            r"\\server\share\saves\slot.sav", "file:///saves/slot.sav", "saves/slot.sav:payload",
            "preferences/advice:stream", "saves./slot.sav", "saves /slot.sav", "saves/slot.sav.",
            "saves/slot.sav ", "preferences/advice.", "preferences/advice ", "saves/slot?.sav", "saves/slot*.sav",
            'saves/slot".sav', "saves/slot|.sav", "saves/slot<.sav", "saves/slot>.sav",
            "saves/slot\x00.sav", "saves/slot\n.sav", "saves/slot\t.sav",
            "saves/CON.sav", "saves/aux.sav", "saves/NUL.sav", "saves/COM1.sav", "saves/LPT9.sav",
            "saves/con.extra.sav", "saves/COM9.log.sav", "saves/prn.sav",
        )
        for path in denied:
            with self.subTest(path=path):
                self.assertFalse(builder.runtime_generated_path(path))

    def test_controls_and_receipt_are_never_generated_path_exceptions(self):
        for path in (*builder.CONTROL_NAMES, builder.RECEIPT_NAME):
            for alias in (path, path.upper(), "saves/" + path, "preferences/" + path):
                with self.subTest(path=alias):
                    self.assertFalse(builder.runtime_generated_path(alias))

    def test_policy_renderer_contains_only_exact_names_and_direct_save_pattern(self):
        source = builder.runtime_generated_policy_source()
        self.assertIn("# dlva-runtime-generated-path-policy/1; stage1 presence evidence only.", source)
        block = re.search(r"foreach \(\$generatedName in @\(\n(.*?)\n\)\) \{", source, re.DOTALL)
        self.assertIsNotNone(block)
        paths = re.findall(r"^    '([^']+)'[,]?$", block[1], re.MULTILINE)
        self.assertEqual(paths, sorted(builder.RUNTIME_GENERATED_EXACT_PATHS))
        self.assertEqual(len(paths), 47)
        self.assertIn("if ($generatedExact.ContainsKey($normalized)) { return $true }", source)
        self.assertIn("if ($normalized -match '" + builder.RUNTIME_SAVE_PATH_PATTERN + "')", source)
        self.assertIn("$Matches[1].Trim([char[]]' .').Length -gt 0", source)
        self.assertIn("$RelativePath -isnot [string]", source)
        self.assertIn("$normalized.Split('/')", source)
        self.assertIn("con|prn|aux|nul|com[1-9]|lpt[1-9]", source)
        self.assertNotIn("__EXACT_PATHS__", source)
        self.assertNotIn("__SAVE_PATTERN__", source)
        self.assertNotIn("-like", source)
        self.assertNotIn("StartsWith", source)

    def test_cfg_launcher_and_managed_hash_loop_match_published_goldens(self):
        controls = self.controls()
        self.assertEqual(metadata(controls["dlva.cfg"])["sha256"], "5f4978c064276751d7cef796b025a245772d93a645e3439fcccdfa74d9994b6b")
        self.assertEqual(metadata(controls["Launch-DLVA.cmd"])["sha256"], "18b398149eb8a88bc3be9ad66a0ca7ea694d7d314b3777cbf563bfc53add6201")
        self.assertNotEqual(metadata(controls["Verify-DLVA.ps1"])["sha256"], OLD_VERIFIER_SHA256)
        verifier = controls["Verify-DLVA.ps1"].decode("ascii").replace("\r\n", "\n")
        start = verifier.index("    foreach ($entry in $receipt.final_manifest.PSObject.Properties) {")
        end = verifier.index("    $seen = 0", start)
        self.assertEqual(hashlib.sha256(verifier[start:end].encode("ascii")).hexdigest(), MANAGED_LOOP_SHA256)
        self.assertNotIn("Test-DLVAGeneratedPath", verifier[start:end])
        self.assertIn("Get-FileHash -LiteralPath $path -Algorithm SHA256", verifier[start:end])
        self.assertIn("Payload hash mismatch", verifier[start:end])

    def test_template_checks_managed_entries_before_extra_file_exceptions(self):
        controls = self.controls()
        verifier = controls["Verify-DLVA.ps1"].decode("ascii").replace("\r\n", "\n")
        self.assertIn(builder.runtime_generated_policy_source(), verifier)
        self.assertNotIn("__RUNTIME_GENERATED_POLICY__", verifier)
        enumeration = verifier[verifier.index("    $actualNames = @{}"):verifier.index("    if ($seen -ne $expected.Count)")]
        reparse = enumeration.index("if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)")
        duplicate = enumeration.index("if ($actualNames.ContainsKey($name))")
        directory = enumeration.index("if ($item.PSIsContainer)")
        self.assertLess(reparse, duplicate)
        self.assertLess(duplicate, directory)
        self.assertIn('throw "Duplicate case-insensitive runtime path: $name"', enumeration)
        self.assertIn('if (Test-DLVAGeneratedPath $name) { throw "Generated file path is a directory: $name" }', enumeration)
        files = enumeration[enumeration.index("        if ($name -eq 'BUILD-RECEIPT.json')"):]
        self.assertLess(files.index("$expected.ContainsKey($name)"), files.index("Test-DLVAGeneratedPath $name"))
        self.assertIn("if ($expected.ContainsKey($name)) { $seen++; continue }", files)
        self.assertIn("if (Test-DLVAGeneratedPath $name) { $generated++; continue }", files)
        self.assertIn('throw "Unexpected payload file: $name"', files)
        self.assertIn("if ($seen -ne $expected.Count) { throw 'Payload file set mismatch.' }", verifier)
        self.assertIn("Native/game tests remain UNRUN", verifier)
        self.assertNotIn("ExecutionPolicy", controls["Launch-DLVA.cmd"].decode("ascii"))
        self.assertNotIn("Bypass", controls["Launch-DLVA.cmd"].decode("ascii"))

    def test_offline_build_readback_rejects_every_evidenced_generated_extra(self):
        for index, generated in enumerate(self.evidenced_paths):
            with self.subTest(path=generated):
                output = self.base / str(index)
                managed = output / "data/managed.bin"
                managed.parent.mkdir(parents=True)
                managed.write_bytes(b"managed bytes")
                extra = output / generated
                extra.parent.mkdir(parents=True, exist_ok=True)
                extra.write_bytes(b"generated presence fixture")
                with self.assertRaisesRegex(builder.BuildError, "Output file set mismatch"):
                    builder.verify_output(output, {"data/managed.bin": metadata(b"managed bytes")})

    def test_allowed_runtime_names_still_require_correct_managed_bytes_when_declared(self):
        for index, name in enumerate(self.evidenced_paths):
            with self.subTest(path=name):
                output = self.base / str(index)
                path = output / name
                path.parent.mkdir(parents=True)
                path.write_bytes(b"required managed bytes")
                expected = {name: metadata(b"required managed bytes")}
                self.assertEqual(builder.verify_output(output, expected), expected)
                path.write_bytes(b"corrupt! managed bytes")
                with self.assertRaisesRegex(builder.BuildError, "readback size/SHA-256 mismatch"):
                    builder.verify_output(output, expected)
                path.unlink()
                with self.assertRaisesRegex(builder.BuildError, "Output file set mismatch"):
                    builder.verify_output(output, expected)

    def test_path_predicate_and_renderer_are_pure_without_filesystem_access(self):
        with mock.patch.object(Path, "open", side_effect=AssertionError("No filesystem access")), mock.patch.object(Path, "resolve", side_effect=AssertionError("No path resolution")):
            self.assertTrue(builder.runtime_generated_path("preferences/player.txt"))
            self.assertTrue(builder.runtime_generated_path("saves/direct.sav"))
            self.assertFalse(builder.runtime_generated_path("data/export_descr_unit.txt"))
            self.assertIn("Test-DLVAGeneratedPath", builder.runtime_generated_policy_source())


if __name__ == "__main__":
    unittest.main(verbosity=2)
