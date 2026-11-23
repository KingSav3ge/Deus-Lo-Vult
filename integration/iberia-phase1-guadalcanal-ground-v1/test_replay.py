"""Run with the exact hydrated authoring raster in DLVA_GROUND_SOURCE."""

import os
from pathlib import Path
import unittest
from unittest.mock import patch

import replay as terrain


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = Path(os.environ["DLVA_GROUND_SOURCE"])
        cls.source = cls.path.read_bytes()
        cls.candidate = terrain.replay(cls.source)

    def test_exact_forward_and_inverse(self):
        self.assertEqual(terrain.digest(self.candidate), terrain.AFTER)
        self.assertEqual(terrain.replay(self.candidate, inverse=True), self.source)

    def test_only_reviewed_words_changed(self):
        self.assertEqual(len(self.candidate), len(self.source))
        self.assertEqual(len(terrain.OFFSETS), 161)
        self.assertEqual((terrain.OFFSETS[0], terrain.OFFSETS[-1]), (36780108, 37065792))
        previous = 0
        for offset in terrain.OFFSETS:
            self.assertEqual(self.candidate[previous:offset], self.source[previous:offset])
            self.assertEqual(self.source[offset:offset + 3], terrain.OLD_WORD)
            self.assertEqual(self.candidate[offset:offset + 3], terrain.NEW_WORD)
            previous = offset + 3
        self.assertEqual(self.candidate[previous:], self.source[previous:])

    def test_refuses_wrong_epoch_in_both_directions(self):
        for body, inverse in ((self.candidate, False), (self.source, True)):
            with self.subTest(inverse=inverse), self.assertRaisesRegex(ValueError, "source raster"):
                terrain.replay(body, inverse=inverse)

    def test_refuses_same_length_drift_and_lfs_pointer(self):
        wrong = bytearray(self.source)
        wrong[-1] ^= 1
        for body in (wrong, b"version https://git-lfs.github.com/spec/v1\n"):
            with self.subTest(length=len(body)), self.assertRaisesRegex(ValueError, "source raster"):
                terrain.replay(body)

    def test_refuses_outside_word_whose_old_value_is_not_reviewed(self):
        last = terrain.OFFSETS[-1]
        neighbor = next(offset for offset in range(last + 3, last + 3000, 3)
                        if self.source[offset:offset + 3] != terrain.OLD_WORD)
        with patch.object(terrain, "OFFSETS", terrain.OFFSETS[:-1] + (neighbor,)):
            with self.assertRaisesRegex(ValueError, "Unexpected BGR word"):
                terrain.replay(self.source)

    def test_refuses_correct_old_word_at_wrong_position(self):
        first = terrain.OFFSETS[0]
        neighbor = next(offset for offset in range(first - 3, first - 3000, -3)
                        if self.source[offset:offset + 3] == terrain.OLD_WORD)
        with patch.object(terrain, "OFFSETS", (neighbor,) + terrain.OFFSETS[1:]):
            with self.assertRaisesRegex(ValueError, "Replay failed to produce"):
                terrain.replay(self.source)

    def test_does_not_overwrite_existing_file(self):
        with self.assertRaises(SystemExit) as result:
            terrain.main([str(self.path), "--output", str(self.path)])
        self.assertEqual(result.exception.code, 2)
        self.assertEqual(terrain.digest(self.path.read_bytes()), terrain.BEFORE)


if __name__ == "__main__":
    unittest.main()
