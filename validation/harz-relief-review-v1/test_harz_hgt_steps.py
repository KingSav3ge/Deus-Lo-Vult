"""Exact sparse HGT neighbor-step diagnostics on synthetic grids."""

from hashlib import sha256
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import harz_preflight as h


WIDTH, HEIGHT = 6, 5
REVIEW_PIN = sha256(b"synthetic route review").hexdigest()


def word(value):
    return struct.pack("<f", value)


class HgtNeighborStepsTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / h.BASE / h.HGT
        self.path.parent.mkdir(parents=True)
        sizes = patch.dict(h.SHAPES, {h.HGT: (WIDTH, HEIGHT)})
        sizes.start()
        self.addCleanup(sizes.stop)

    def build(self, changes, *, heights=None):
        header = struct.pack("<II", WIDTH, HEIGHT)
        source = bytearray(header + word(10) * (WIDTH * HEIGHT))

        def put(data, xy, value):
            x, y = xy
            offset = 8 + 4*(WIDTH*y+x)
            data[offset:offset+4] = word(value)
            return offset

        for xy, value in (heights or {}).items():
            put(source, xy, value)
        self.path.write_bytes(source)
        candidate = source.copy()
        entries = []
        for xy, value in changes.items():
            offset = put(candidate, xy, value)
            entries.append({"raw_xy": list(xy), "before_hex": source[offset:offset+4].hex(),
                            "after_hex": word(value).hex()})
        return {"schema": h.DELTA_SCHEMA, "frame": h.FRAME, "staging_commit": h.STAGING_BASELINE,
                "review_sha256": REVIEW_PIN, "layers": {h.HGT: {
                    "before_sha256": sha256(source).hexdigest(),
                    "after_sha256": sha256(candidate).hexdigest(),
                    "changes": entries}}}

    def check(self, proposal, *, eligible=(), blocked=()):
        with patch.dict(h.PINS, {h.HGT: proposal["layers"][h.HGT]["before_sha256"]}):
            return h.check_height_delta(self.root, proposal, REVIEW_PIN, eligible, blocked)

    def test_shared_edge_and_untouched_halo(self):
        proposal = self.build({(3, 2): 8, (2, 2): 16},
                              heights={(4, 2): 18, (0, 0): 99})
        before = self.path.read_bytes()
        result = self.check(proposal, eligible=[(1, 0), (1, 1)],
                            blocked=[{"xy": [0, 1], "reasons": ["roads"]}])
        self.assertEqual(result["status"], "HOLD_PROTECTED_HEIGHT_DELTA")
        self.assertEqual(result["native_pathfinding"], "NOT_RUN")
        self.assertEqual(self.path.read_bytes(), before)
        measured = result["layers"][h.HGT]["neighbor_steps"]
        self.assertEqual((measured["edge_count"], measured["halo_node_count"]), (15, 10))
        self.assertEqual(measured["max_before"], {"value": 8, "edge_raw_xy": [[3, 2], [4, 2]]})
        self.assertEqual(measured["max_after"], {"value": 10, "edge_raw_xy": [[3, 2], [4, 2]]})
        self.assertEqual(measured["max_after_minus_before"],
                         {"value": 8, "edge_raw_xy": [[2, 2], [3, 2]]})
        self.assertFalse(measured["raster_boundary_clipped"])

    def test_diagonal_retained_in_one_node_halo(self):
        proposal = self.build({(2, 2): 14}, heights={(3, 3): 3})
        measured = self.check(proposal)["layers"][h.HGT]["neighbor_steps"]
        self.assertEqual((measured["edge_count"], measured["halo_node_count"]), (8, 8))
        self.assertEqual(measured["max_after"], {"value": 11, "edge_raw_xy": [[2, 2], [3, 3]]})

    def test_raster_edges_clip_without_wrapping_rows(self):
        for xy, edge_count in (((0, 2), 5), ((0, 0), 3), ((5, 4), 3)):
            with self.subTest(xy=xy):
                proposal = self.build({xy: 12}, heights={(5, 1): 90, (0, 4): 95})
                result = self.check(proposal)
                self.assertEqual(result["status"], "HOLD_PROTECTED_HEIGHT_DELTA")
                measured = result["layers"][h.HGT]["neighbor_steps"]
                self.assertTrue(measured["raster_boundary_clipped"])
                self.assertEqual(measured["edge_count"], edge_count)
                self.assertEqual(measured["max_before"]["value"], 0)
                self.assertEqual(measured["max_after"]["value"], 2)

    def test_nonfinite_rejected_for_halo_preimage_and_postimage(self):
        for changes, heights, bad_xy in (
            ({(2, 2): 11}, {(3, 3): float("nan")}, (3, 3)),
            ({(2, 2): 11}, {(2, 2): float("-inf")}, (2, 2)),
            ({(2, 2): float("inf")}, {}, (2, 2)),
        ):
            with self.subTest(changes=changes, heights=heights):
                proposal = self.build(changes, heights=heights)
                with self.assertRaisesRegex(ValueError, "Non-finite HGT height") as refused:
                    self.check(proposal)
                self.assertIn(str(bad_xy), str(refused.exception))

    def test_mixed_baseline_and_wrong_frame_refuse(self):
        pinned = self.build({(2, 2): 12})
        other = self.build({(2, 2): 12}, heights={(0, 0): 9})
        other["layers"][h.HGT]["before_sha256"] = pinned["layers"][h.HGT]["before_sha256"]
        with self.assertRaisesRegex(ValueError, "Delta base SHA-256 differs"):
            self.check(other)
        pinned["frame"] = "TOP_LEFT"
        with self.assertRaisesRegex(ValueError, "another schema, frame"):
            self.check(pinned)


if __name__ == "__main__":
    unittest.main()
