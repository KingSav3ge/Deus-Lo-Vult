from collections import Counter
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import replay


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["DLVA_ANCILLARY_REPLAY_ROOT"]).resolve(strict=True)
        cls.before = (cls.root / replay.ANCILLARIES).read_bytes()
        cls.roster = (cls.root / replay.ROSTER).read_bytes()

    def test_exact_postimage_and_inverse(self):
        after, pin = replay.replay(self.before, self.roster)
        self.assertEqual(pin, replay.AFTER)
        self.assertEqual(replay.pin(after), replay.AFTER)
        self.assertEqual(replay.replay(self.before, self.roster, after),
                         (self.before, replay.BEFORE))

    def test_every_changed_line_is_one_reviewed_operand(self):
        candidate, _ = replay.replay(self.before, self.roster)
        before_lines = self.before.splitlines(keepends=True)
        after_lines = candidate.splitlines(keepends=True)
        self.assertEqual(len(before_lines), len(after_lines))
        actual = Counter()
        negated_lines = []
        for number, (old, new) in enumerate(zip(before_lines, after_lines), 1):
            if old == new:
                continue
            code = old.partition(b";")[0].split()
            predicate = b"CharFactionType" if b"CharFactionType" in code else b"I_SettlementOwner"
            self.assertIn(predicate, code)
            old_id = code[-1]
            new_id = replay.ALIASES[old_id][0]
            token = re.search(rb"(?<!\w)" + old_id + rb"(?=[ \t]*(?:;|\r?\n|$))", old)
            self.assertIsNotNone(token)
            start, end = token.span()
            self.assertEqual(new, old[:start] + new_id + old[end:])
            actual[predicate, old_id] += 1
            if b"not" in code:
                negated_lines.append(number)
        expected = {
            b"hre": 20, b"byzantium": 16, b"milan": 15, b"moors": 15,
            b"turks": 15, b"egypt": 15,
        }
        self.assertEqual(actual, {(kind, key): count if kind == b"CharFactionType" else 60
                                  for key, count in expected.items()
                                  for kind in (b"CharFactionType", b"I_SettlementOwner")})
        self.assertEqual(negated_lines, [8694, 8704, 12044])

    def test_predicate_anchors_exclude_non_operands(self):
        sample = (
            b"; Condition CharFactionType hre\r\n"
            b"Trigger hre\r\n"
            b"Condition SettlementName milan\r\n"
            b"and not CharFactionType hre ; hre\r\n"
            b"or I_SettlementOwner milan = egypt ; egypt\r\n"
            b"and FactionType turks\r\n"
            b"and CharFactionType moors extra\r\n"
            b"and CharFactionType byzantium_extra\r\n"
        )
        keys = [match["key"] for match in replay.PREDICATE.finditer(sample)]
        self.assertEqual(keys, [b"hre", b"egypt"])
        old_line = b"          and not CharFactionType hre\r\n"
        self.assertIn(old_line, self.before)
        modified = self.before.replace(old_line, old_line.replace(b"not ", b""), 1)
        with self.assertRaisesRegex(ValueError, "negation anchors"):
            replay.edits_for(modified)

    def test_rejects_stale_preimage_roster_and_inverse_input(self):
        after, _ = replay.replay(self.before, self.roster)
        cases = (
            (self.before.replace(b"\r\n", b"\n"), self.roster, None, "canonical preimage"),
            (self.before, self.roster + b"\r\n", None, "faction roster"),
            (self.before, self.roster, self.before, "postimage for inverse"),
            (self.before, self.roster, after[:-1] + b"!", "postimage for inverse"),
        )
        for before, roster, inverse_input, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                replay.replay(before, roster, inverse_input)

    def test_cli_dry_run_export_and_protected_destinations(self):
        def cli(*args):
            return subprocess.run(
                [sys.executable, "-B", replay.__file__, str(self.root), *map(str, args)],
                capture_output=True, text=True,
            )

        files_before = sorted(self.root.rglob("*"))
        dry_run = cli()
        self.assertEqual(dry_run.returncode, 0, dry_run.stderr)
        self.assertIn(replay.AFTER[1], dry_run.stdout)
        self.assertEqual(sorted(self.root.rglob("*")), files_before)
        result = cli("--output-new", self.root / "excluded.txt")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertFalse((self.root / "excluded.txt").exists())
        with TemporaryDirectory() as folder:
            output = Path(folder) / "candidate.txt"
            restore = Path(folder) / "restored.txt"
            generated = cli("--output-new", output)
            self.assertEqual(generated.returncode, 0, generated.stderr)
            self.assertEqual(replay.pin(output.read_bytes()), replay.AFTER)
            self.assertEqual(cli("--output-new", output).returncode, 2)
            self.assertEqual(replay.pin(output.read_bytes()), replay.AFTER)
            reversed_ = cli("--restore-from", output, "--output-new", restore)
            self.assertEqual(reversed_.returncode, 0, reversed_.stderr)
            self.assertEqual(restore.read_bytes(), self.before)


if __name__ == "__main__":
    unittest.main()
