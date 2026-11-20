import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

import replay


def encoded(grey):
    return struct.pack("<f", float(grey * replay.QUANTUM))


class PlateauReplayTests(unittest.TestCase):
    def setUp(self):
        points = {p for target in replay.TARGETS for p in replay.taps(*target)}
        self.source = {p: encoded(37) for p in points}
        for x, y in self.source:
            if y == 2699 or (x <= 5953 and y == 2698):
                self.source[x, y] = encoded(40)
        self.source[5952, 2696] = encoded(38)
        self.r12 = dict.fromkeys(replay.TARGETS, replay.PLATEAU)
        self.a = dict.fromkeys((replay.a_point(*p) for p in replay.TARGETS), replay.PLATEAU)

    def test_synthetic_land_pattern(self):
        result = replay.analyze(self.source, self.r12, self.a)
        rows = {tuple(row["r12_raw_xy"]): row for row in result["rows"]}
        self.assertEqual(result["source_support_words"], 20)
        self.assertEqual(result["observed_height"], 1380.06689453125)
        self.assertEqual(sum(row["taps_in_old_platform"] == 4 for row in rows.values()), 4)
        self.assertEqual({k for k, row in rows.items() if row["predicted_vs_observed"] == "higher"}, replay.HIGHER)
        self.assertEqual(rows[5060, 2292]["predicted_vs_observed"], "equal")
        self.assertEqual(rows[5060, 2292]["distinct_positive_source_words"], 2)
        self.assertEqual(rows[5061, 2293]["a_raw_xy"], [4925, 2075])

    def test_mixed_sign_and_nonfinite_support_are_refused(self):
        for height in (-1, 0, float("nan"), float("inf")):
            with self.subTest(height=height), self.assertRaisesRegex(ValueError, "positive land"):
                replay.analyze(self.source | {(5952, 2696): struct.pack("<f", height)}, self.r12, self.a)

    def test_plateau_observation_drift_is_refused(self):
        with self.assertRaisesRegex(ValueError, "Observed output plateau"):
            replay.analyze(self.source, self.r12, self.a | {(4925, 2075): encoded(38)})

    def test_incomplete_support_is_refused(self):
        del self.source[5952, 2696]
        with self.assertRaisesRegex(ValueError, "sample set"):
            replay.analyze(self.source, self.r12, self.a)

    def test_changed_pure_platform_tap_is_refused(self):
        self.source[5956, 2697] = encoded(38)
        with self.assertRaisesRegex(ValueError, "Old-platform-only"):
            replay.analyze(self.source, self.r12, self.a)

    def test_changed_model_result_is_refused(self):
        self.source[5953, 2697] = encoded(80)
        with self.assertRaisesRegex(ValueError, "Predicted word relation"):
            replay.analyze(self.source, self.r12, self.a)

    def test_reader_checks_raw_order_header_size_and_hash(self):
        raw = struct.pack("<II6f", 3, 2, 11, 12, 13, 21, 22, 23)
        pin = replay.HgtPin(3, 2, hashlib.sha256(raw).hexdigest())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "synthetic.hgt")
            path.write_bytes(raw)
            words = replay.read_words(path, pin, {(0, 0), (0, 1), (2, 1)})
            self.assertEqual({k: replay.decode(v) for k, v in words.items()}, {(0, 0): 11, (0, 1): 21, (2, 1): 23})
            with self.assertRaisesRegex(ValueError, "outside pinned HGT"):
                replay.read_words(path, pin, {(3, 0)})
            path.write_bytes(raw + b"\x00")
            with self.assertRaisesRegex(ValueError, "size or header"):
                replay.read_words(path, pin, {(0, 0)})
            path.write_bytes(struct.pack("<II", 2, 3) + raw[8:])
            with self.assertRaisesRegex(ValueError, "size or header"):
                replay.read_words(path, pin, {(0, 0)})
            path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                replay.read_words(path, pin, {(0, 0)})

    def test_integer_axis_edge_weight(self):
        self.assertEqual(replay.axis_support(17), [(20, 17)])
        self.assertEqual(replay.taps(17, 17), {(20, 20): 289})
        self.assertEqual(replay.axis_support(6936), [(8160, 17)])
        self.assertEqual(replay.axis_support(3468), [(4080, 17)])
