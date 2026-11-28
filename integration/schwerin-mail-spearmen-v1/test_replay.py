"""Test the Schwerin scope, source profiles and receiver dependencies."""
import json
import os
from pathlib import Path
from struct import unpack_from
import tempfile
import unittest

import replay


class SchwerinReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.main_root = Path(os.environ["DLVA_MAIN_FIXTURE"]).resolve(strict=True)
        cls.receiver = Path(os.environ["DLVA_MSI_READONLY"]).resolve(strict=True)

    def test_one_span_and_exact_inverse_on_both_inputs(self):
        for profile, root, pos, line in (
            ("main", self.main_root, 64303, 4379),
            ("msi", self.receiver, 64509, 4384),
        ):
            with self.subTest(profile=profile):
                before = replay.read(root, replay.PROFILES[profile][0])
                after = replay.replay(before, profile)
                self.assertEqual(before[:pos].count(b"\n") + 1, line)
                self.assertEqual(before[pos:pos + 8], replay.PEASANTS)
                self.assertEqual(after, before[:pos] + replay.MAIL_SPEARMEN + before[pos + 8:])
                self.assertEqual(replay.replay(after, profile, inverse=True), before)
                with self.assertRaisesRegex(ValueError, "input pin"):
                    replay.replay(after, profile)

    def test_wrong_phase_and_stale_source_refused(self):
        raw = replay.read(self.main_root, replay.SELECTED)
        for value, profile in ((raw, "msi"), (raw + b"\n", "main")):
            with self.assertRaisesRegex(ValueError, "input pin"):
                replay.replay(value, profile)

    def test_wrong_castle_or_army_refused(self):
        body = replay.read(self.main_root, replay.SELECTED)
        old_company = replay.UNIT % replay.PEASANTS
        inputs = (
            body.replace(replay.SCHWERIN, replay.SCHWERIN.replace(b"motte_and_bailey", b"castle")),
            body.replace(replay.ACTOR, replay.ACTOR.replace(b"1163", b"1164")),
            body.replace(replay.ACTOR + old_company, replay.ACTOR + old_company[:-1] + old_company),
        )
        for altered in inputs:
            self.assertNotEqual(altered, body)
            with self.assertRaisesRegex(ValueError, "owner differs|single-company"):
                replay.change_army(altered, replay.PEASANTS, replay.MAIL_SPEARMEN)

    def test_pinned_mod_local_providers(self):
        expected = json.loads(Path(__file__).with_name("PROVIDERS.json").read_bytes())
        self.assertEqual(len(expected), 29)
        replay.check_providers(self.receiver, expected)

    def test_missing_and_byte_drift_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            path = root / "data" / "provider.tga"
            expect = {"data/provider.tga": replay.pin(b"known")}
            with self.assertRaises(FileNotFoundError):
                replay.check_providers(root, expect)
            path.parent.mkdir()
            path.write_bytes(b"stale")
            with self.assertRaisesRegex(ValueError, "provider pin"):
                replay.check_providers(root, expect)
            path.write_bytes(b"known")
            replay.check_providers(root, expect)

    def test_target_and_control_are_settlement_markers(self):
        raster = replay.read(self.receiver, Path("data/world/maps/base/map_regions.tga"))
        width, height, depth, origin = unpack_from("<HHBB", raster, 12)
        self.assertEqual((width, height, depth, origin), (3400, 1540, 24, 0))
        for x, y, rgb in ((2468, 1163, (56, 222, 184)), (2475, 1169, (209, 30, 215))):
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                offset = 18 + 3 * ((y + dy) * width + x + dx)
                self.assertEqual(tuple(raster[offset:offset + 3][::-1]), rgb if dx or dy else (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
