"""Check Norwich scope, refusals and byte-exact source rollback."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import replay

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / "PINS.json").read_bytes())


class NorwichReplay(unittest.TestCase):
    def setUp(self):
        self.fixture = (b"scenario\n" + replay.FACTION + replay.TOWN + replay.ACTOR
                        + replay.PEASANTS + replay.UNIT_FIELDS
                        + b"family Henry\n\nfaction france, balanced smith\n")

    def test_current_source_span_and_inverse(self):
        path = Path(os.environ.get(
            "DLVA_NORWICH_MAIN_SCENE", HERE.parents[1] / replay.SELECTED))
        if not path.is_file() and "DLVA_NORWICH_MAIN_SCENE" not in os.environ:
            self.skipTest("Exact canonical scene not present in this handoff")
        body = path.read_bytes()
        change = PINS["source_scene"]
        after = replay.replay(body, "main")
        offset = change["token_offset_zero_based"]
        self.assertEqual(after, body[:offset] + replay.MILITIA + body[offset + len(replay.PEASANTS):])
        self.assertEqual(replay.replay(after, "main", inverse=True), body)
        self.assertEqual(replay.pin(after), (change["after"]["bytes"], change["after"]["sha256"]))
        with self.assertRaisesRegex(ValueError, "Exact scene input pin"):
            replay.replay(after, "main")
        with self.assertRaisesRegex(ValueError, "Exact scene input pin"):
            replay.replay(b"!" + body[1:], "main")

    def test_exact_owner_and_tier(self):
        self.assertGreater(replay.locate(self.fixture, replay.PEASANTS), 0)
        for field, wrong in ((b"creator england", b"creator france"),
                             (b"level village", b"level town")):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "settlement owner"):
                replay.locate(self.fixture.replace(field, wrong), replay.PEASANTS)

    def test_exact_actor_and_company(self):
        for old, wrong, pattern in (
            (b"x 2342", b"x 2343", "actor coordinate"),
            (replay.PEASANTS, replay.MILITIA, "single-company"),
            (replay.UNIT_FIELDS, b"\t\texp 0 armour 0 weapon_lvl 0\nunit\t\tPeasants\n\n", "single-company"),
        ):
            with self.subTest(old=old), self.assertRaisesRegex(ValueError, pattern):
                replay.locate(self.fixture.replace(old, wrong), replay.PEASANTS)

    def test_missing_and_changed_provider(self):
        name = "data/ui/units/england/#Town_Militia.tga"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            with patch.dict(replay.PROVIDERS, {name: replay.pin(b"expected")}, clear=True):
                with self.assertRaises(FileNotFoundError):
                    replay.check_providers(root)
                path = root / name
                path.parent.mkdir(parents=True)
                path.write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "Exact provider pin"):
                    replay.check_providers(root)
                path.write_bytes(b"expected")
                replay.check_providers(root)


if __name__ == "__main__":
    unittest.main()
