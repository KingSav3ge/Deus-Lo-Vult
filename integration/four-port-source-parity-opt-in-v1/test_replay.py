import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import replay


class PortReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["DLVA_FOUR_PORT_SOURCE_ROOT"]).resolve(strict=True)
        cls.raster, cls.crosswalk, cls.regions = replay.source_inputs(cls.root)

    def test_exact_eight_raster_words_and_inverse(self):
        raster, crosswalk, receipt = replay.replay(self.raster, self.crosswalk, self.regions)
        self.assertEqual(replay.pin(raster), replay.MAP_AFTER)
        self.assertEqual(replay.pin(crosswalk), replay.CROSSWALK_AFTER)
        changes = receipt["changed_words"]
        offsets = [row["offset"] for row in changes]
        self.assertEqual(offsets, [5623335, 5623338, 6776604, 6776607,
                                   7286382, 7286385, 12451797, 12461994])
        expected = {i for offset in offsets for i in range(offset, offset + 3)}
        self.assertEqual({i for i, (a, b) in enumerate(zip(raster, self.raster)) if a != b}, expected)
        self.assertEqual(raster[12451797:12451800].hex(), "5fb13a")
        prior_map, prior_crosswalk, inverse = replay.replay(raster, crosswalk, self.regions, inverse=True)
        self.assertTrue((prior_map, prior_crosswalk) == (self.raster, self.crosswalk))
        self.assertEqual(inverse["crosswalk_after"], replay.CROSSWALK_BEFORE)

    def test_crosswalk_changes_only_four_fields(self):
        candidate = replay.move_crosswalk(self.crosswalk, inverse=False)
        before, after = map(json.loads, (self.crosswalk, candidate))
        self.assertEqual(len(before), len(after))
        changed = [(old["index"], {key for key in old if old[key] != new[key]})
                   for old, new in zip(before, after) if old != new]
        self.assertEqual(changed, [(i, {"ports_game_xy"}) for i in (231, 989, 1118, 1864)])
        self.assertTrue(replay.move_crosswalk(candidate, inverse=True) == self.crosswalk)

    def test_malformed_header_and_geometry_are_refused(self):
        for i, value in ((0, 1), (2, 10), (12, 255), (16, 32), (17, 32)):
            mutated = bytearray(self.raster)
            mutated[i] = value
            with self.subTest(header_byte=i), self.assertRaisesRegex(ValueError, "raster header"):
                replay.offset_reader(mutated)
        offset = replay.offset_reader(self.raster)
        for cell in ((-1, 0), (3400, 0), (0, 1540)):
            with self.subTest(cell=cell), self.assertRaisesRegex(ValueError, "Out-of-range"):
                offset(cell)

    def test_tampered_inputs_and_wrong_direction_are_refused(self):
        cases = (
            (self.raster[:-1], self.crosswalk, self.regions, False, "raster preimage"),
            (self.raster, self.crosswalk + b"\n", self.regions, False, "crosswalk preimage"),
            (self.raster, self.crosswalk, self.regions + b"\n", False, "native definitions"),
            (self.raster, self.crosswalk, self.regions, True, "raster preimage"),
        )
        for raster, crosswalk, regions, inverse, label in cases:
            with self.subTest(label=label, inverse=inverse), self.assertRaisesRegex(ValueError, label):
                replay.replay(raster, crosswalk, regions, inverse=inverse)

    def test_sparse_and_host_checks_refuse_drift(self):
        malformed = bytearray(self.raster)
        malformed[5623335:5623338] = replay.SEA
        with self.assertRaisesRegex(ValueError, "Raster preimage differs"):
            replay.patch_map(malformed, inverse=False)
        interior = bytearray(self.raster)
        to_offset = replay.offset_reader(interior)
        move = replay.MOVES[0]
        for dx, dy in replay.CARDINAL:
            at = to_offset((move.new[0] + dx, move.new[1] + dy))
            if interior[at:at + 3] == replay.SEA:
                interior[at:at + 3] = move.host
        with self.assertRaisesRegex(ValueError, "not on the authored coast"):
            replay.patch_map(interior, inverse=False)
        rows = json.loads(self.crosswalk)
        next(row for row in rows if row["index"] == 231)["ports_game_xy"] = [[2592, 1221]]
        with self.assertRaisesRegex(ValueError, "Crosswalk host or port preimage"):
            replay.move_crosswalk(replay.encode_crosswalk(rows), inverse=False)
        with self.assertRaisesRegex(ValueError, "palette changed"):
            replay.validate_hosts(self.regions.replace(b"58 177 95", b"59 177 95", 1))

    def test_cli_creates_only_new_outputs_and_restores_both(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", replay.__file__, "--source-root",
                                   str(self.root), *map(str, args)], text=True, capture_output=True)

        with TemporaryDirectory(prefix="dlva-four-port-check-") as tmp:
            folder = Path(tmp)
            forward, inverse = folder / "forward", folder / "inverse"
            verified = run()
            self.assertEqual(verified.returncode, 0, verified.stderr)
            self.assertFalse(list(folder.iterdir()))
            protected = run("--output-new", self.root / "would-overwrite")
            self.assertEqual(protected.returncode, 2)
            self.assertIn("separate from all inputs", protected.stderr)
            generated = run("--output-new", forward)
            self.assertEqual(generated.returncode, 0, generated.stderr)
            self.assertEqual(run("--output-new", forward).returncode, 2)
            alias = folder / "alias"
            try:
                alias.symlink_to(folder / "absent")
            except OSError:
                # Some Windows accounts cannot create a symlink fixture.
                pass
            else:
                self.assertEqual(run("--output-new", alias).returncode, 2)
                self.assertFalse((folder / "absent").exists())
            self.assertEqual(replay.pin((forward / "map_regions.tga").read_bytes()), replay.MAP_AFTER)
            restored = run("--restore-from", forward, "--output-new", inverse)
            self.assertEqual(restored.returncode, 0, restored.stderr)
            self.assertTrue((inverse / "map_regions.tga").read_bytes() == self.raster)
            self.assertTrue((inverse / replay.CROSSWALK).read_bytes() == self.crosswalk)


if __name__ == "__main__":
    unittest.main()
