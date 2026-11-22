"""Synthetic byte-level tests. The miniature raster and masks contain no game data."""

from hashlib import sha256
import io
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import harz_preflight as h


REVIEW = sha256(b"synthetic route review").hexdigest()


class HeightFootprintTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / h.BASE).mkdir(parents=True)
        dimensions = patch.dict(h.SHAPES, {h.HGT: (13, 9), h.TGA: (13, 9)})
        dimensions.start()
        self.addCleanup(dimensions.stop)
        self.words = {h.HGT: (struct.pack("<f", 42), struct.pack("<f", 60)),
                      h.TGA: (bytes.fromhex("010101"), bytes.fromhex("020202"))}
        self.originals = {}
        for layer, (word, _) in self.words.items():
            header, _, _ = h.layer_layout(layer)
            self.originals[layer] = header + word * (13 * 9)
            (self.root / h.BASE / layer).write_bytes(self.originals[layer])
        pins = patch.dict(h.PINS, {layer: sha256(raw).hexdigest()
                                  for layer, raw in self.originals.items()})
        pins.start()
        self.addCleanup(pins.stop)
        self.core = h.cells((1, 1, 4, 3))
        self.blocked = {(2, 1): ["roads"], (2, 2): ["settlement_port_approaches"],
                        (2, 3): ["settlement_port_approaches"], (3, 2): ["passes_crossings_and_alternates"]}

    def layer(self, layer, nodes):
        # Build the independent expected postimage by indexed word offset.
        old, new = self.words[layer]
        header, _, stride = h.layer_layout(layer)
        after = bytearray(self.originals[layer])
        for x, y in nodes:
            offset = len(header) + stride * (13*y + x)
            after[offset:offset+stride] = new
        return {"before_sha256": h.PINS[layer], "after_sha256": sha256(after).hexdigest(),
                "changes": [{"raw_xy": list(xy), "before_hex": old.hex(), "after_hex": new.hex()} for xy in nodes]}

    def proposal(self, targets):
        return {"schema": h.DELTA_SCHEMA, "frame": h.FRAME, "staging_commit": h.STAGING_BASELINE,
                "review_sha256": REVIEW, "layers": {layer: self.layer(layer, points)
                                                    for layer, points in targets.items()}}

    def check(self, proposal):
        return h.check_height_delta(self.root, proposal, REVIEW, self.core - self.blocked.keys(),
                                    [{"xy": list(xy), "reasons": reasons}
                                     for xy, reasons in self.blocked.items()])

    def test_each_layer_independently_and_dual_delta_pass_read_only(self):
        for layers in ((h.HGT,), (h.TGA,), (h.HGT, h.TGA)):
            with self.subTest(layers=layers):
                result = self.check(self.proposal({key: [(9, 3)] for key in layers}))
                self.assertEqual(result["status"], "CLEAR_OF_REVIEWED_FOOTPRINTS")
                self.assertEqual(set(result["layers"]), set(layers))
                self.assertEqual(result["conflicts"], [])
                self.assertEqual(result["post_edit_height_and_slope"], "NOT_CHECKED")
                self.assertEqual(result["native_pathfinding"], "NOT_RUN")
        for layer, raw in self.originals.items():
            self.assertEqual((self.root / h.BASE / layer).read_bytes(), raw)

    def test_hgt_corner_and_tga_edge_cannot_escape_protection(self):
        result = self.check(self.proposal({h.HGT: [(4, 4)], h.TGA: [(4, 7)]}))
        self.assertEqual(result["status"], "HOLD_PROTECTED_HEIGHT_DELTA")
        self.assertEqual(result["conflicts"], [
            {"layer": h.HGT, "raw_xy": [4, 4], "tiles": [
                {"xy": [2, 1], "reasons": ["roads"]},
                {"xy": [2, 2], "reasons": ["settlement_port_approaches"]}]},
            {"layer": h.TGA, "raw_xy": [4, 7], "tiles": [
                {"xy": [2, 3], "reasons": ["settlement_port_approaches"]}]},
        ])

    def test_position_beyond_core_and_map_edge_hold(self):
        result = self.check(self.proposal({h.TGA: [(0, 0), (9, 8)]}))
        self.assertEqual(result["status"], "HOLD_PROTECTED_HEIGHT_DELTA")
        self.assertEqual([row["raw_xy"] for row in result["conflicts"]], [[0, 0], [9, 8]])
        self.assertTrue(all(tile["reasons"] == ["outside_reviewed_core"]
                            for row in result["conflicts"] for tile in row["tiles"]))

    def test_bottom_left_centre_and_shared_support(self):
        self.assertEqual(h.incident_tiles(5, 7), {(2, 3)})
        self.assertEqual(h.incident_tiles(4, 7), {(1, 3), (2, 3)})
        self.assertEqual(h.incident_tiles(5, 6), {(2, 2), (2, 3)})
        self.assertEqual(h.incident_tiles(4, 4), {(1, 1), (1, 2), (2, 1), (2, 2)})

    def test_omitted_protected_word_does_not_match_pinned_postimage(self):
        proposal = self.proposal({h.HGT: [(9, 3), (4, 4)]})
        proposal["layers"][h.HGT]["changes"].pop()
        with self.assertRaisesRegex(ValueError, "Delta postimage SHA-256 differs"):
            self.check(proposal)

    def test_bad_before_words_wrong_format_and_stale_baseline_refuse(self):
        path = self.root / h.BASE / h.HGT
        raw = self.originals[h.HGT]
        for changed, reason in ((raw[:8] + bytes.fromhex("00002042") + raw[12:], "Delta base SHA-256"),
                                (raw[:4] + b"\x08" + raw[5:], "dimensions or origin")):
            with self.subTest(reason=reason):
                path.write_bytes(changed)
                with self.assertRaisesRegex(ValueError, reason):
                    self.check(self.proposal({h.HGT: [(9, 3)]}))
        path.write_bytes(raw)
        proposal = self.proposal({h.TGA: [(9, 3)]})
        proposal["layers"][h.TGA]["changes"][0]["before_hex"] = "050505"
        with self.assertRaisesRegex(ValueError, "Preimage word differs"):
            self.check(proposal)

    def test_wrong_bindings_duplicate_and_partial_pixel_fail(self):
        for key in ("review_sha256", "frame", "staging_commit"):
            proposal = self.proposal({h.HGT: [(9, 3)]})
            proposal[key] = "wrong"
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "another schema"):
                self.check(proposal)
        with self.assertRaisesRegex(ValueError, "Duplicate high node"):
            self.check(self.proposal({h.HGT: [(9, 3), (9, 3)]}))
        proposal = self.proposal({h.TGA: [(9, 3)]})
        proposal["layers"][h.TGA]["changes"][0]["after_hex"] = "02"
        with self.assertRaisesRegex(ValueError, "complete encoded words"):
            self.check(proposal)
        with self.assertRaisesRegex(ValueError, "Empty or oversized"):
            self.check(self.proposal({h.HGT: []}))

    def test_cli_partial_option_holds_without_map_reads(self):
        args = ["harz", "--mod-root", str(self.root), "--runtime-crosswalk", "unused",
                "--review", "unused", "--review-sha256", REVIEW, "--height-delta", "unused"]
        with patch("sys.argv", args), patch("sys.stdout", (out := io.StringIO())):
            self.assertEqual(h.main(), 2)
        result = json.loads(out.getvalue())
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("height delta and its verified SHA-256", result["reason"])

    def test_cli_exit_status_tracks_the_verified_delta(self):
        scene_pin = sha256(b"synthetic").hexdigest()
        receipt = self.root / "review.json"
        receipt.write_text(json.dumps({
            "scene_sha256": dict.fromkeys(h.SCENES, scene_pin),
            "movement_scene": h.SCENES[0],
            "engine_sha256": REVIEW,
            "map_rwm_sha256": REVIEW,
        }))
        crosswalk = self.root / "crosswalk"
        crosswalk.write_bytes(b"synthetic")
        for name in h.SCENES:
            path = self.root / h.CAMPAIGNS / name / "descr_strat.txt"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"synthetic")
        delta = self.root / "delta.json"
        review_pin = sha256(receipt.read_bytes()).hexdigest()
        for xy, status, exit_code in (
            ((9, 3), "CLEAR_OF_REVIEWED_FOOTPRINTS", 0),
            ((4, 4), "HOLD_PROTECTED_HEIGHT_DELTA", 2),
        ):
            with self.subTest(xy=xy):
                proposal = self.proposal({h.HGT: [xy]})
                proposal["review_sha256"] = review_pin
                delta.write_text(json.dumps(proposal))
                args = ["harz", "--mod-root", str(self.root), "--runtime-crosswalk", str(crosswalk),
                        "--review", str(receipt), "--review-sha256", review_pin,
                        "--height-delta", str(delta), "--height-delta-sha256",
                        sha256(delta.read_bytes()).hexdigest()]
                blocked = [{"xy": list(tile), "reasons": reasons} for tile, reasons in self.blocked.items()]
                eligible = h.row_major(self.core - self.blocked.keys())
                with patch("sys.argv", args), patch("sys.stdout", (out := io.StringIO())), \
                        patch.object(h, "review_exclusions", return_value={}), \
                        patch.object(h, "scene_geometry", return_value=set()), \
                        patch.object(h, "crosswalk_geometry", return_value=({}, {})), \
                        patch.object(h, "read_layer", return_value={}), \
                        patch.object(h, "screen", return_value=(eligible, blocked)), \
                        patch.dict(h.PINS, {h.CROSSWALK: scene_pin}):
                    self.assertEqual(h.main(), exit_code, out.getvalue())
                result = json.loads(out.getvalue())
                self.assertEqual(result["status"], status)
                self.assertEqual(result["height_delta"]["status"], status)


if __name__ == "__main__":
    unittest.main()
