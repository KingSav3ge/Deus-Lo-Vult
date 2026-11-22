import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import stage


class KutaisiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["DLVA_KUTAISI_SOURCE"]).resolve(strict=True)
        cls.input = Path(os.environ["DLVA_KUTAISI_PREIMAGE"])
        cls.before = cls.input.read_bytes()
        cls.evidence = {name: (cls.root / fields[0]).read_bytes()
                        for name, fields in stage.PATHS.items()}

    def test_exact_byte_and_inverse(self):
        stage.verify_readset(self.root)
        candidate = stage.change(self.before)
        self.assertEqual(stage.fingerprint(candidate), stage.AFTER)
        self.assertEqual(self.before.count(b"\n", 0, stage.OFFSET) + 1, 12462)
        insert = stage.OFFSET + len(b"Kutais")
        self.assertEqual(candidate, self.before[:insert] + b"i" + self.before[insert:])
        self.assertEqual(stage.change(candidate, True), self.before)

    def test_both_scenarios_are_required_and_must_be_unique(self):
        for scene in ("imperial", "editing"):
            with self.subTest(scene=scene, cause="duplicate"), self.assertRaisesRegex(ValueError, "opening seat"):
                evidence = {**self.evidence, scene: self.evidence[scene] * 2}
                self.verify_opening(evidence)
            with self.subTest(scene=scene, cause="missing"), self.assertRaisesRegex(ValueError, "opening seat"):
                evidence = {**self.evidence, scene: self.evidence[scene].replace(b"Kutaisi_Province", b"Other_Province")}
                self.verify_opening(evidence)

    def verify_opening(self, evidence):
        stage.verify_opening(evidence["regions"], evidence["imperial"], evidence["editing"], evidence["crosswalk"])

    def test_rejects_stale_input_and_inverse_preimage(self):
        after = stage.change(self.before)
        for body, reverse in ((self.before + b"\r\n", False), (after, False),
                              (self.before, True), (after[:-1], True)):
            with self.subTest(reverse=reverse), self.assertRaisesRegex(ValueError, "Exact input"):
                stage.change(body, reverse)

    def test_read_only_default_and_exclusive_export(self):
        def cli(*options):
            return subprocess.run(
                [sys.executable, "-B", stage.__file__, str(self.root), "forward",
                 "--input", str(self.input), *map(str, options)],
                capture_output=True, text=True,
            )

        snapshot = sorted(self.root.rglob("*"))
        dry = cli()
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn(stage.AFTER[1], dry.stdout)
        self.assertEqual(sorted(self.root.rglob("*")), snapshot)
        with TemporaryDirectory() as directory:
            target = Path(directory) / "candidate.txt"
            applied = cli("--output-new", target)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            self.assertEqual(cli("--output-new", target).returncode, 2)
            self.assertEqual(stage.fingerprint(target.read_bytes()), stage.AFTER)
        self.assertEqual(cli("--output-new", self.root / "excluded.txt").returncode, 2)
        self.assertFalse((self.root / "excluded.txt").exists())


if __name__ == "__main__":
    unittest.main()
