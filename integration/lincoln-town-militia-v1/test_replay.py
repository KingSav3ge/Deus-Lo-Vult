"""Lincoln garrison replay guards and the single-token delta."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

import replay


class LincolnReplayTests(unittest.TestCase):
    def setUp(self):
        self.scene = (
            b"campaign imperial_campaign\n"
            b"faction england, balanced smith\n"
            + replay.LINCOLN + replay.ACTOR + replay.UNIT % replay.PEASANTS
            + b"character\tJohn, general, male, age 30, x 2309, y 1146\narmy\n"
            + replay.UNIT % replay.PEASANTS + b"faction scotland, balanced smith\n"
        )
        self.expected = self.scene.replace(
            replay.ACTOR + replay.UNIT % replay.PEASANTS,
            replay.ACTOR + replay.UNIT % replay.MILITIA,
        )

    def test_exact_single_replacement(self):
        self.assertNotEqual(self.scene, self.expected)
        self.assertEqual(replay.change_army(self.scene, replay.PEASANTS, replay.MILITIA), self.expected)
        self.assertEqual(replay.change_army(self.expected, replay.MILITIA, replay.PEASANTS), self.scene)

    def test_pin_and_inverse(self):
        profile = (replay.SCENE, replay.pin(self.scene), replay.pin(self.expected))
        with patch.dict(replay.PROFILES, {"fixture": profile}):
            self.assertEqual(replay.replay(self.scene, "fixture"), self.expected)
            self.assertEqual(replay.replay(self.expected, "fixture", inverse=True), self.scene)
            for invalid in (self.scene + b"\n", self.expected):
                with self.assertRaisesRegex(ValueError, "input pin"):
                    replay.replay(invalid, "fixture")

    def test_wrong_owner_refused(self):
        changed = self.scene.replace(b"faction_creator england", b"faction_creator scotland")
        with self.assertRaisesRegex(ValueError, "settlement data or owner"):
            replay.change_army(changed, replay.PEASANTS, replay.MILITIA)

    def test_wrong_coordinates_or_second_company_refused(self):
        extra = replay.UNIT % replay.PEASANTS
        for wrong in (
            self.scene.replace(b"x 2314", b"x 2315"),
            self.scene.replace(replay.ACTOR + extra, replay.ACTOR + extra[:-1] + extra),
        ):
            with self.assertRaisesRegex(ValueError, "actor or single-company"):
                replay.change_army(wrong, replay.PEASANTS, replay.MILITIA)

    def test_provider_pin_enforcement(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path = root / "data" / "file"
            expected = {"data/file": replay.pin(b"same")}
            with self.assertRaises(FileNotFoundError):
                replay.check_providers(root, expected)
            path.parent.mkdir()
            path.write_bytes(b"new!")
            with self.assertRaisesRegex(ValueError, "provider pin"):
                replay.check_providers(root, expected)
            path.write_bytes(b"same")
            replay.check_providers(root, expected)

    def test_manifest_includes_both_upgrades(self):
        rows = json.loads(Path(__file__).with_name("PROVIDERS.json").read_bytes())
        self.assertEqual(len(rows), 47)
        for tier in (1, 2):
            self.assertIn(f"data/ui/units/england/#Town_Militia_ug{tier}.tga", rows)
            for ext in (".spr", "_000.texture", "_001.texture"):
                self.assertIn(f"data/unit_sprites/england_Dummy_EN_Spearmen_ug{tier}_sprite{ext}", rows)


if __name__ == "__main__":
    unittest.main()
