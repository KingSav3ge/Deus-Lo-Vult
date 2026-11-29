"""Exeter span, wrong receiver and exact inverse tests."""

import os
from pathlib import Path
import tempfile
import unittest

import replay


class ExeterReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = (b"scenario\n" + replay.FACTION + replay.TOWN + replay.ACTOR
                       + replay.PEASANTS + replay.FIELDS + replay.NORWICH
                       + replay.MILITIA + replay.FIELDS + b"\nfaction france, balanced smith\n")

    def test_exact_canonical_source_and_inverse(self):
        name = os.environ.get("DLVA_EXETER_MAIN_SCENE")
        path = Path(name) if name else Path(__file__).resolve().parents[2] / replay.SCENES["main"]
        if not path.is_file() and name is None:
            self.skipTest("Exact canonical scene not staged")
        body = path.read_bytes()
        post = replay.replay(body, "main")
        offset = replay.PINS["profiles"]["main"]["offset"]
        self.assertEqual(post, body[:offset] + replay.MILITIA + body[offset + len(replay.PEASANTS):])
        self.assertEqual(replay.replay(post, "main", inverse=True), body)
        for profile, wrong in (("main", post), ("main", b"!" + body[1:]), ("msi", body)):
            with self.subTest(profile=profile), self.assertRaisesRegex(ValueError, "input pin"):
                replay.replay(wrong, profile)

    def test_wrong_owner_tier_actor_company_or_norwich_refused(self):
        day = self.fixture
        self.assertGreater(replay.locate(day, replay.PEASANTS, replay.MILITIA), 0)
        variants = (
            (day.replace(b"creator england", b"creator france"), "settlement owner"),
            (day.replace(b"level village", b"level town"), "settlement owner"),
            (day.replace(b"x 2289", b"x 2290"), "actor coordinate"),
            (day.replace(replay.PEASANTS + replay.FIELDS, replay.MILITIA + replay.FIELDS, 1), "single-company"),
            (day.replace(replay.MILITIA + replay.FIELDS, replay.PEASANTS + replay.FIELDS, 1), "Norwich army"),
        )
        for changed, expected in variants:
            with self.subTest(expected=expected), self.assertRaisesRegex(ValueError, expected):
                replay.locate(changed, replay.PEASANTS, replay.MILITIA)

    def test_missing_or_tampered_provider_refused(self):
        name = "data/ui/unit_info/england/town_militia_info.tga"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            expected = {name: replay.pin(b"expected")}
            with self.assertRaises(FileNotFoundError):
                replay.verify_providers(root, expected)
            path = root / name
            path.parent.mkdir(parents=True)
            path.write_bytes(b"altered")
            with self.assertRaisesRegex(ValueError, "provider pin"):
                replay.verify_providers(root, expected)
            path.write_bytes(b"expected")
            replay.verify_providers(root, expected)


if __name__ == "__main__":
    unittest.main()
