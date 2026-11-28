import os
from pathlib import Path
import shutil
import tempfile
import unittest

import replay


class ExactScenes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["DLVA_GARRISON_TEST_ROOT"]).resolve()
        cls.source = (cls.root / replay.SELECTED).read_bytes()
        cls.selected, cls.quarterly = replay.plan(cls.root).values()
        cls.quarterly_before = replay.replay(cls.quarterly, "quarterly", inverse=True)

    def assert_exact_offsets(self, before, after, offsets):
        expected = before
        for offset in reversed(offsets):
            self.assertEqual(expected[offset:offset + 8], b"Peasants")
            expected = expected[:offset] + b"Town Militia" + expected[offset + 8:]
        self.assertEqual(after, expected)

    def test_only_three_source_tokens_change(self):
        self.assert_exact_offsets(self.source, self.selected, (39997, 40887, 41774))

    def test_only_three_quarterly_tokens_change(self):
        self.assert_exact_offsets(self.quarterly_before, self.quarterly, (40050, 40940, 41827))

    def test_cadence_and_company_edits_commute(self):
        legacy = b"start_date 1180 summer\nend_date 9999 winter\ntimescale 0.50\n"
        four_turn = (b"start_date 1180 summer\nend_date 9999 winter\ntimescale 0.25\n"
                     b"turns_per_year 4\nseasons spring summer autumn winter\n")
        self.assertEqual(self.quarterly_before, self.source.replace(legacy, four_turn, 1))
        self.assertEqual(self.quarterly, self.selected.replace(legacy, four_turn, 1))

    def test_wrong_profile_wrong_byte_and_reapply_refuse(self):
        for body in (self.quarterly_before, self.selected, self.source + b"\n"):
            with self.subTest(bytes=len(body)), self.assertRaisesRegex(ValueError, "input pin"):
                replay.replay(body, "selected")

    def test_wrong_ordinal_refuses_shape_check(self):
        offset = 39997
        first = self.source.rindex(b"Peasants", 0, offset)
        moved = self.source[:first] + b"Town Militia" + self.source[first + 8:]
        with self.assertRaisesRegex(ValueError, "company order.*London"):
            replay.change_companies(moved, replay.NEW, replay.OLD)

    def test_wrong_named_actor_or_faction_refuses_shape_check(self):
        for old, new, reason in ((b"Roger, general, male, age 30, x 2302, y 1168",
                                 b"Robin, general, male, age 30, x 2302, y 1168", "actor or army at York"),
                                 (b"faction england, balanced smith", b"faction france, balanced smith",
                                  "exact England opening block")):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                replay.change_companies(self.source.replace(old, new, 1), replay.OLD, replay.NEW)

    def test_readback_and_exact_inverse(self):
        with tempfile.TemporaryDirectory() as temp:
            forward, reverse = Path(temp) / "forward", Path(temp) / "reverse"
            result = replay.run(self.root, forward)
            self.assertEqual(result, replay.run(self.root))
            self.assertEqual((forward / replay.SELECTED).read_bytes(), self.selected)
            self.assertEqual((forward / replay.QUARTERLY).read_bytes(), self.quarterly)
            replay.run(forward, reverse, inverse=True)
            self.assertEqual((reverse / replay.SELECTED).read_bytes(), self.source)
            self.assertEqual((reverse / replay.QUARTERLY).read_bytes(), self.quarterly_before)
            with self.assertRaises(FileExistsError):
                replay.run(self.root, forward)
            self.assertEqual((forward / replay.QUARTERLY).read_bytes(), self.quarterly)

    def test_stale_producer_cannot_stage_any_output(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp)
            root, output = parent / "input", parent / "output"
            (root / replay.SELECTED).parent.mkdir(parents=True)
            shutil.copyfile(self.root / replay.SELECTED, root / replay.SELECTED)
            (root / replay.CADENCE).parent.mkdir(parents=True)
            (root / replay.CADENCE).write_bytes(b"raise AssertionError('untrusted producer')\n")
            with self.assertRaisesRegex(ValueError, "producer differs"):
                replay.run(root, output)
            self.assertFalse(output.exists())

    def test_changed_quarterly_output_cannot_leave_a_partial_inverse(self):
        with tempfile.TemporaryDirectory() as temp:
            forward, inverse = Path(temp) / "forward", Path(temp) / "inverse"
            replay.run(self.root, forward)
            (forward / replay.QUARTERLY).write_bytes(self.quarterly + b"\n")
            with self.assertRaisesRegex(ValueError, "quarterly input pin"):
                replay.run(forward, inverse, inverse=True)
            self.assertFalse(inverse.exists())


if __name__ == "__main__":
    unittest.main()
