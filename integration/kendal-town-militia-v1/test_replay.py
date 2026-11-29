"""Check Kendal scope, refusals and exact replay on a supplied virtual fixture."""
import os
from pathlib import Path
import tempfile
import unittest
import replay


class KendalReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = (b"scenario\n" + replay.FACTION + replay.TOWN + replay.KENDAL
                       + replay.PEASANTS + replay.FIELDS + replay.NORWICH + replay.MILITIA
                       + replay.FIELDS + replay.EXETER + replay.MILITIA + replay.FIELDS
                       + b"\nfaction france, balanced smith\n")

    def test_exact_virtual_chain_and_reverse(self):
        path = os.environ.get("DLVA_KENDAL_VIRTUAL_SCENE")
        if path is None:
            self.skipTest("Supply the exact virtual post-Exeter scene to replay")
        before = Path(path).read_bytes()
        after = replay.replay(before)
        at = replay.PINS["token_offset"]
        self.assertEqual(after, before[:at] + replay.MILITIA + before[at + len(replay.PEASANTS):])
        self.assertEqual(replay.replay(after, inverse=True), before)
        for wrong in (after, b"!" + before[1:]):
            with self.assertRaisesRegex(ValueError, "input pin"):
                replay.replay(wrong)

    def test_scope_and_protected_rosters(self):
        body = self.fixture
        self.assertGreater(replay.locate(body, replay.PEASANTS), 0)
        cases = (
            (b"creator england", b"creator france", "settlement owner"),
            (b"level village", b"level town", "settlement owner"),
            (b"x 2277", b"x 2278", "actor coordinate"),
            (replay.KENDAL + replay.PEASANTS, replay.KENDAL + replay.MILITIA, "single-company"),
            (replay.NORWICH + replay.MILITIA, replay.NORWICH + replay.PEASANTS, "Protected Norwich"),
            (replay.EXETER + replay.MILITIA, replay.EXETER + replay.PEASANTS, "Protected Exeter"),
        )
        for old, new, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                replay.locate(body.replace(old, new), replay.PEASANTS)

    def test_provider_refusal(self):
        name = "data/ui/units/england/#Town_Militia.tga"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            expected = {name: replay.pin(b"expected")}
            with self.assertRaises(FileNotFoundError):
                replay.verify_providers(root, expected)
            path = root / name
            path.parent.mkdir(parents=True)
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "provider pin"):
                replay.verify_providers(root, expected)
            path.write_bytes(b"expected")
            replay.verify_providers(root, expected)


if __name__ == "__main__":
    unittest.main()
