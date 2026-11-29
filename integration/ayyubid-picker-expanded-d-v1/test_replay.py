import contextlib
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import replay


class PortableReplay(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.contract = replay.load_contract()
        prefix = replay.BOM + replay.ANCHOR
        self.contract["offset"] = len(prefix)
        self.before = [prefix + ("{TOY}example " + str(i)).encode("utf-16le") for i in range(2)]
        self.after = [prefix + replay.INSERT + body[len(prefix):] for body in self.before]
        self.donor = b"toy portrait"
        for row, before, after in zip(self.contract["mirrors"], self.before, self.after, strict=True):
            row.update(before=replay.fingerprint(before), after=replay.fingerprint(after))
            self.write(row["path"], before)
        art = self.contract["portrait"]
        art.update(replay.fingerprint(self.donor))
        self.write(art["source"], self.donor)
        (self.root / art["path"]).parent.parent.mkdir(parents=True)

    def write(self, rel, body):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        return path

    def state(self):
        return {
            path.relative_to(self.root).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in self.root.rglob("*") if path.is_file()
        }

    def evaluate(self, expect=None):
        return replay._replay(self.root, self.contract, expect)

    def test_forward_and_subtractive_inverse(self):
        original = self.state()
        report, outputs = self.evaluate("before")
        self.assertEqual((report["direction"], report["row_bytes"]), ("forward", 48))
        self.assertEqual(list(outputs.values()), self.after)
        self.assertEqual(original, self.state())
        self.assertEqual(report["portrait"]["target"], "verified_absent")
        for row, body in zip(self.contract["mirrors"], self.after, strict=True):
            self.write(row["path"], body)
        self.write(self.contract["portrait"]["path"], self.donor)
        post = self.state()
        report, restored = self.evaluate("after")
        self.assertEqual(report["direction"], "inverse")
        self.assertEqual(list(restored.values()), self.before)
        self.assertEqual(post, self.state())
        self.assertEqual(report["portrait"]["target"], "verified_present")

    def test_mixed_locale_states_and_unexpected_phase(self):
        with self.assertRaisesRegex(ValueError, "expected receiver state after"):
            self.evaluate("after")
        self.write(self.contract["mirrors"][1]["path"], self.after[1])
        with self.assertRaisesRegex(ValueError, "mixed caption mirror states"):
            self.evaluate()

    def test_portrait_mixed_states(self):
        portrait = self.write(self.contract["portrait"]["path"], self.donor)
        with self.assertRaisesRegex(ValueError, "destination is occupied"):
            self.evaluate()
        portrait.unlink()
        portrait.parent.rmdir()
        for row, body in zip(self.contract["mirrors"], self.after, strict=True):
            self.write(row["path"], body)
        with self.assertRaisesRegex(ValueError, "portrait is absent"):
            self.evaluate()

    def test_after_portrait_scope_or_hash(self):
        for row, body in zip(self.contract["mirrors"], self.after, strict=True):
            self.write(row["path"], body)
        target = self.write(self.contract["portrait"]["path"], b"x" * len(self.donor))
        with self.assertRaisesRegex(ValueError, "installed portrait scope or pin"):
            self.evaluate()
        target.write_bytes(self.donor)
        (target.parent / "unrelated.tga").touch()
        with self.assertRaisesRegex(ValueError, "installed portrait scope or pin"):
            self.evaluate()

    def test_wrong_donor_same_size(self):
        self.write(self.contract["portrait"]["source"], b"x" * len(self.donor))
        with self.assertRaisesRegex(ValueError, "donor pin differs"):
            self.evaluate()

    def test_wrong_locale_same_size(self):
        self.write(self.contract["mirrors"][0]["path"], b"x" * len(self.before[0]))
        with self.assertRaisesRegex(ValueError, "unrecognized locale"):
            self.evaluate()

    def test_case_alias(self):
        path = self.root / self.contract["mirrors"][0]["path"]
        temp = path.rename(path.with_name("temporary.txt"))
        temp.rename(path.with_name("EXPANDED.TXT"))
        with self.assertRaisesRegex(ValueError, "aliased receiver entry"):
            self.evaluate()

    def test_hardlink_donor(self):
        donor = self.root / self.contract["portrait"]["source"]
        os.link(donor, donor.with_name("linked.tga"))
        with self.assertRaisesRegex(ValueError, "linked or wrong-type"):
            self.evaluate()

    def test_symlink_directory(self):
        path = self.root / "data/text/english"
        real = path.rename(path.with_name("english-real"))
        try:
            path.symlink_to(real, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"cannot create a directory symlink on this receiver ({exc.errno})")
        with self.assertRaisesRegex(ValueError, "linked or wrong-type"):
            self.evaluate()

    def test_exact_inverse_refuses_wrong_row_even_with_supplied_pin(self):
        row = self.contract["mirrors"][0]
        at = self.contract["offset"]
        bad = self.after[0][:at] + b"\x00" + self.after[0][at + 1:]
        row["after"] = replay.fingerprint(bad)
        with self.assertRaisesRegex(ValueError, "inverse row differs"):
            replay.edit(bad, row, at, inverse=True)

    def test_cli_metadata_only(self):
        original = self.state()
        out = io.StringIO()
        with patch.object(replay, "load_contract", return_value=self.contract), contextlib.redirect_stdout(out):
            replay.main([str(self.root)])
        report = json.loads(out.getvalue())
        self.assertEqual(report["status"], "VERIFIED_READ_ONLY")
        self.assertNotIn(str(self.root), out.getvalue())
        self.assertNotIn("toy portrait", out.getvalue())
        self.assertEqual(original, self.state())


if __name__ == "__main__":
    unittest.main()
