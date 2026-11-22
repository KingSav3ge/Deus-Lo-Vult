import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import replay
import stage


class ExactReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["DLVA_KONIGSBERG_SOURCE"]).resolve(strict=True)

    def run_cli(self, root, *options):
        return subprocess.run(
            [sys.executable, "-B", replay.__file__, str(root), *map(str, options)],
            capture_output=True, text=True,
        )

    def test_exact_forward_inverse_and_trigger_scope(self):
        before, candidate = replay.replay(self.root)
        offset = 48372
        self.assertEqual(before[offset:offset + 7], b"Bisleda")
        self.assertEqual(candidate, before[:offset] + b"Konigsberg" + before[offset + 7:])
        self.assertEqual(stage.change(candidate, reverse=True), before)
        headers = rb"(?m)^[ \t]*Trigger[ \t]+(\w+)[ \t]*\r?$"
        keys = re.findall(headers, before)
        self.assertEqual(len(set(keys)), 308)
        self.assertEqual(keys, re.findall(headers, candidate))
        self.assertEqual(candidate.count(stage.HEADER + stage.NEW + stage.TAIL), 1)

    def test_dry_run_and_explicit_exclusive_output(self):
        dry_run = self.run_cli(self.root)
        self.assertEqual(dry_run.returncode, 0, dry_run.stderr)
        self.assertIn(stage.AFTER[1], dry_run.stdout)
        self.assertIn(stage.BEFORE[1], dry_run.stdout)
        with TemporaryDirectory() as scratch:
            output = Path(scratch) / "candidate.txt"
            first = self.run_cli(self.root, "--output-new", output)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(stage.pin(output.read_bytes()), stage.AFTER)
            repeat = self.run_cli(self.root, "--output-new", output)
            self.assertEqual(repeat.returncode, 2, repeat.stderr)
            self.assertEqual(stage.pin(output.read_bytes()), stage.AFTER)
        blocked = self.run_cli(self.root, "--output-new", self.root / "candidate.txt")
        self.assertEqual(blocked.returncode, 2, blocked.stderr)
        self.assertIn("outside the source tree", blocked.stderr)

    def test_refuses_stale_source_before_writing(self):
        original = json.loads(Path(stage.__file__).with_name("RECEIPT.json").read_bytes())
        paths = [item["path"] for item in original["inputs"].values()]
        paths += [stage.TARGET, replay.GUILD_CREDIT]
        with TemporaryDirectory() as scratch:
            output = Path(scratch) / "candidate.txt"
            root = Path(scratch) / "source"
            for relative in paths:
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((self.root / relative).read_bytes())

            for relative in (original["inputs"]["crosswalk.json"]["path"],
                             stage.TARGET, replay.GUILD_CREDIT):
                with self.subTest(path=relative):
                    target = root / relative
                    body = target.read_bytes()
                    target.write_bytes(body + b"\n")
                    bad = self.run_cli(root, "--output-new", output)
                    self.assertEqual(bad.returncode, 2, bad.stderr)
                    self.assertIn(f"Source pin differs: {relative}", bad.stderr)
                    self.assertFalse(output.exists())
                    target.write_bytes(body)


if __name__ == "__main__":
    unittest.main()
