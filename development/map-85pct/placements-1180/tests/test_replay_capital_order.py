import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import replay_capital_order as p
import copy
import json
import os
import shutil
import stat
import subprocess
import tempfile
from types import SimpleNamespace
from unittest import mock


def fixture(eol=b"\n"):
    text = b"""campaign fixture
faction byzantium, balanced smith
; prefix unchanged
settlement
{
 region Skopje_Province
 ; comment with } ignored by brace matching
 building
 {
  type core_building village
 }
}
; separator remains in its ordinal slot
settlement
{
 region Constantinople_Province
 population 400
}
character Adrianos, named character, male, leader, age 35, x 1, y 2
faction sicily, balanced smith
settlement
{
 region Reggio_Province
}
settlement
{
 region Palermo_Province
}
character Ademaro, named character, male, leader, age 35, x 3, y 4
faction england, balanced smith
settlement
{
 region London_Province
}
"""
    return text.replace(b"\n", eol)


class Tests(unittest.TestCase):
    def test_full_blocks_move_and_other_bytes_unchanged(self):
        source = fixture(); result, ledger = p.transform(source)
        self.assertEqual(source, p.inverse(result, ledger))
        self.assertEqual(len(source), len(result))
        a,b=p.faction_span(source,"england");x,y=p.faction_span(result,"england")
        self.assertEqual(source[a:b],result[x:y])
        self.assertEqual([r for r,_,_ in p.block_spans(result[slice(*p.faction_span(result,"byzantium"))])],["Constantinople_Province","Skopje_Province"])

    def test_crlf_preserved(self):
        source=fixture(b"\r\n");result,ledger=p.transform(source)
        self.assertEqual(source,p.inverse(result,ledger))
        self.assertEqual(p.line_ending_counts(source),p.line_ending_counts(result))

    def test_missing_target_rejected(self):
        with self.assertRaises(ValueError):p.transform(fixture().replace(b"Constantinople_Province",b"Unknown_Province"))

    def test_wrong_current_capital_rejected(self):
        with self.assertRaises(ValueError):p.transform(fixture().replace(b"Skopje_Province",b"Other_Province"))

    def test_duplicate_region_rejected(self):
        with self.assertRaises(ValueError):p.transform(fixture().replace(b"Skopje_Province",b"Constantinople_Province"))

    def test_cannot_insert_unowned_target(self):
        section=b"settlement\n{\n region A\n}\nsettlement\n{\n region B\n}\n"
        with self.assertRaises(ValueError):p.permute_section(section,["B","Foreign"])

    def test_cannot_duplicate_or_drop(self):
        section=b"settlement\n{\n region A\n}\nsettlement\n{\n region B\n}\n"
        for order in [["A","A"],["B"],["A","B","C"]]:
            with self.assertRaises(ValueError):p.permute_section(section,order)

    def test_inverse_refuses_changed_payload(self):
        result,ledger=p.transform(fixture())
        with self.assertRaises(ValueError):p.inverse(result.replace(b"population 400",b"population 401"),ledger)

    def test_target_must_be_same_owned_faction(self):
        with self.assertRaises(ValueError):p.transform(fixture().replace(b"faction byzantium,",b"faction unknown,"))


class PortableControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = os.environ.get("DLVA_R8_PARENT_ROOT")
        if not source:
            raise unittest.SkipTest("Set DLVA_R8_PARENT_ROOT to exact frozen R8 for the scoped three-file integration tests")
        cls.source = Path(source)
        ref = os.environ.get("DLVA_R9_REFERENCE_ROOT")
        cls.reference = Path(ref) if ref else None
        cls.contract = p.load_contract()
        cls.scratch = Path(__file__).resolve().parent / "test-scratch"
        cls.scratch.mkdir(exist_ok=True)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="capital-replay-", dir=self.scratch)
        self.base = Path(self.temp.name).resolve()
        self.assertTrue(self.base.is_relative_to(self.scratch))
        self.parent = self.base / "parent"
        self.parent.mkdir()
        for relative in ["CANDIDATE-MANIFEST.json", *p.SCENE_PATHS.values()]:
            dest = self.parent / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.source / relative, dest)

    def tearDown(self):
        # Only synthetic test files in this checked, dedicated QA scratch root.
        self.assertTrue(self.base.is_relative_to(self.scratch))
        self.temp.cleanup()

    def test_actual_three_files_match_frozen_R9_and_inverse(self):
        out = self.base / "derived"
        receipt = p.replay(self.source, out)
        self.assertEqual(receipt["output_file_count"], 3)
        self.assertFalse(receipt["complete_candidate_assembled"])
        self.assertEqual({x.relative_to(out).as_posix() for x in out.rglob("*") if x.is_file()}, set(p.SCENE_PATHS.values()))
        for profile, relative in p.SCENE_PATHS.items():
            before = (self.source / relative).read_bytes()
            after = (out / relative).read_bytes()
            self.assertEqual(p.sha(after), self.contract["files"][profile]["after_sha256"])
            if self.reference:
                self.assertEqual(after, (self.reference / relative).read_bytes())
            _, ledger = p.transform(before)
            self.assertEqual(p.inverse(after, ledger), before)

    def test_default_CLI_no_write_and_cold_deterministic(self):
        work = self.base / "empty-cwd"; work.mkdir()
        command = [sys.executable, "-B", p.__file__, "--parent-root", str(self.source)]
        a = subprocess.run(command, cwd=work, capture_output=True, check=False)
        b = subprocess.run(command, cwd=work, capture_output=True, check=False)
        self.assertEqual(a.returncode, 0, a.stderr)
        self.assertEqual(b.returncode, 0, b.stderr)
        self.assertEqual(a.stdout, b.stdout)
        receipt = json.loads(a.stdout)
        self.assertFalse(receipt["output_written"])
        self.assertEqual(receipt["output_file_count"], 0)
        self.assertEqual(list(work.iterdir()), [])
        self.assertNotIn(b"timestamp", a.stdout.lower())

    def test_explicit_output_CLI_writes_exactly_frozen_three_files(self):
        out = self.base / "cli-derived"
        command = [sys.executable, "-B", p.__file__, "--parent-root", str(self.source), "--output-root", str(out)]
        run = subprocess.run(command, cwd=self.base, capture_output=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        receipt = json.loads(run.stdout)
        self.assertTrue(receipt["output_written"])
        self.assertEqual(receipt["output_file_count"], 3)
        self.assertEqual({x.relative_to(out).as_posix() for x in out.rglob("*") if x.is_file()}, set(p.SCENE_PATHS.values()))
        for profile, relative in p.SCENE_PATHS.items():
            result = (out / relative).read_bytes()
            self.assertEqual(p.sha(result), self.contract["files"][profile]["after_sha256"])
            if self.reference:
                self.assertEqual(result, (self.reference / relative).read_bytes())

    def test_receipts_have_no_machine_path_dependency(self):
        self.assertEqual(p.replay(self.source), p.replay(self.parent))

    def test_required_parent_CLI_missing_rejected(self):
        run = subprocess.run([sys.executable, "-B", p.__file__], cwd=self.base, capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b"--parent-root", run.stderr)

    def test_missing_third_input_does_not_create_output(self):
        (self.parent / p.SCENE_PATHS["corrected"]).unlink()
        out = self.base / "derived"
        with self.assertRaises(ValueError): p.replay(self.parent, out)
        self.assertFalse(out.exists())

    def test_corrupt_third_input_does_not_create_output(self):
        path = self.parent / p.SCENE_PATHS["corrected"]
        path.write_bytes(path.read_bytes() + b";")
        out = self.base / "derived"
        with self.assertRaises(ValueError): p.replay(self.parent, out)
        self.assertFalse(out.exists())

    def test_wrong_manifest_does_not_create_output(self):
        path = self.parent / "CANDIDATE-MANIFEST.json"
        path.write_bytes(path.read_bytes() + b" ")
        out = self.base / "derived"
        with self.assertRaises(ValueError): p.replay(self.parent, out)
        self.assertFalse(out.exists())

    def test_all_inputs_validate_before_transform(self):
        (self.parent / p.SCENE_PATHS["corrected"]).unlink()
        with mock.patch.object(p, "transform", side_effect=AssertionError("Transform must not run")) as transform:
            with self.assertRaises(ValueError): p.replay(self.parent, self.base / "derived")
            transform.assert_not_called()

    def test_late_derivation_failure_does_not_create_output(self):
        real = p.transform; calls = 0
        def fail_second(data):
            nonlocal calls
            calls += 1
            if calls == 2: raise ValueError("Synthetic late transform failure")
            return real(data)
        out = self.base / "derived"
        with mock.patch.object(p, "transform", side_effect=fail_second):
            with self.assertRaises(ValueError): p.replay(self.parent, out)
        self.assertFalse(out.exists())

    def test_parent_child_ancestor_root_overlaps_rejected(self):
        for out in [self.parent, self.parent / "child", self.base]:
            with self.subTest(out=out):
                with self.assertRaisesRegex(ValueError, "overlap"): p.replay(self.parent, out)
        self.assertFalse((self.parent / "child").exists())

    def test_existing_empty_output_refused(self):
        out = self.base / "existing"; out.mkdir()
        with self.assertRaisesRegex(ValueError, "already exists"): p.replay(self.parent, out)
        self.assertEqual(list(out.iterdir()), [])

    def test_output_parent_must_exist(self):
        out = self.base / "missing-parent" / "derived"
        with self.assertRaisesRegex(ValueError, "parent must already exist"): p.replay(self.parent, out)
        self.assertFalse(out.parent.exists())

    def test_hardlinked_named_input_refused(self):
        source = self.parent / "CANDIDATE-MANIFEST.json"
        alias = self.base / "manifest-hardlink"
        try:
            os.link(source, alias)
        except OSError as exc:
            self.skipTest("OS refused a synthetic QA hardlink fixture: " + str(exc))
        with self.assertRaisesRegex(ValueError, "Hardlinked"): p.replay(self.parent, self.base / "derived")

    def test_contract_and_path_mutations_rejected(self):
        malformed = self.base / "changed-contract.json"
        data = copy.deepcopy(self.contract); data["files"]["editing"]["parent_relative_path"] = "../outside"
        malformed.write_text(json.dumps(data), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "contract differs"): p.load_contract(malformed)
        for bad in ["../outside", "/absolute", "C:\\absolute", "a//b", "a/./b"]:
            obj = copy.deepcopy(self.contract); obj["files"]["editing"]["parent_relative_path"] = bad
            with self.subTest(path=bad):
                with self.assertRaises(ValueError): p.validate_contract(obj)
        obj = copy.deepcopy(self.contract); obj["files"].pop("corrected")
        with self.assertRaises(ValueError): p.validate_contract(obj)
        obj = copy.deepcopy(self.contract); obj["files"]["extra"] = obj["files"]["raw"]
        with self.assertRaises(ValueError): p.validate_contract(obj)

    def test_link_reparse_flags_and_normal_file_classifier(self):
        self.assertTrue(p.is_linklike(SimpleNamespace(st_mode=stat.S_IFLNK, st_file_attributes=0)))
        self.assertTrue(p.is_linklike(SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x400)))
        self.assertFalse(p.is_linklike(SimpleNamespace(st_mode=stat.S_IFREG, st_file_attributes=0)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
