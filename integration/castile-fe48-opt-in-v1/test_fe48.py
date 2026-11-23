"""Scratch-only Castile FE48 tests with synthetic receiver paths."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import crest
import fe48


FACTIONS = b"faction castile\nsymbol models_strat/symbol_spain.CAS\nfaction spain\n"
SCENE = b"playable\ncastile\nend\nfaction castile, religious caesar\nfaction spain, balanced smith\n"
RECEIVER_TABLE = FACTIONS + b"; separate receiver faction-table epoch\n"
RECEIVER_SCENE = SCENE + b"; separate receiver epoch\n"


class CastileChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "authoring"
        self.game = self.root / "game"
        self.mod = self.game / "mods" / "isolated"
        self.mod.mkdir(parents=True)
        self.output = self.root / "overlay"
        self.scene_sha = sha256(RECEIVER_SCENE).hexdigest()
        self.factions = self.mod / fe48.FACTIONS
        self.scene = self.mod / fe48.IMPERIAL
        self.scene.parent.mkdir(parents=True, exist_ok=True)
        self.factions.write_bytes(RECEIVER_TABLE)
        self.scene.write_bytes(RECEIVER_SCENE)
        self.controls = [
            self.mod / crest.FE48 / "symbol48_almohads.tga",
            self.mod / crest.FE48 / "symbol48_portugal.tga",
            self.game / crest.FE48 / "symbol48_spain.tga",
        ]
        for path in self.controls:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(path.name.encode())
        self.inputs = dict(zip(fe48.SOURCE, (FACTIONS, SCENE), strict=True))
        for relative, body in self.inputs.items():
            path = self.source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        pins = {relative: (len(body), sha256(body).hexdigest()) for relative, body in self.inputs.items()}
        source = patch.object(fe48, "SOURCE", pins)
        source.start()
        self.addCleanup(source.stop)
        receiver_pin = (len(RECEIVER_TABLE), sha256(RECEIVER_TABLE).hexdigest())
        receiver = patch.object(fe48, "RECEIVER_FACTIONS", receiver_pin)
        receiver.start()
        self.addCleanup(receiver.stop)

    def stage(self):
        fe48.generate(self.source, self.game, self.mod, self.scene_sha, self.output)

    def test_exact_four_bodies_headers_and_alpha(self):
        self.stage()
        found = {path.relative_to(self.output).as_posix() for path in self.output.rglob("*") if path.is_file()}
        self.assertEqual(found, set(fe48.OUTPUTS))
        bodies = [(self.output / relative).read_bytes() for relative in fe48.OUTPUTS]
        self.assertEqual(len(set(bodies)), 4)
        for body in bodies:
            self.assertEqual(body[:18].hex(), "0000020000000000000000003b003b002008")
            alpha = body[21:-26:4]
            self.assertEqual(len(alpha), 59 * 59)
            self.assertEqual((min(alpha), max(alpha)), (0, 255))
            self.assertTrue(any(0 < value < 255 for value in alpha))
        self.assertEqual(len({body[21:-26:4] for body in bodies}), 1)
        self.assertEqual(self.factions.read_bytes(), RECEIVER_TABLE)
        self.assertEqual(self.scene.read_bytes(), RECEIVER_SCENE)
        for path in self.controls:
            self.assertEqual(path.read_bytes(), path.name.encode())
        fe48.check_family(self.mod, applied=False)
        fe48.check_family(self.game, applied=False)

    def test_refuses_partial_mod_and_competing_game_variants(self):
        for root, name in ((self.mod, "symbol48_castile_select.tga"),
                           (self.game, "SYMBOL48_CASTILE_grey.TGA.DDS"),
                           (self.mod, "symbol48_castile.dds")):
            with self.subTest(name=name):
                path = root / crest.FE48 / name
                path.write_bytes(b"existing")
                with self.assertRaisesRegex(ValueError, "Occupied Castile"):
                    self.stage()
                self.assertEqual(path.read_bytes(), b"existing")
                self.assertFalse(self.output.exists())
                path.unlink()

    def test_refuses_both_authoring_input_drifts_before_write(self):
        for relative, body in self.inputs.items():
            with self.subTest(path=relative):
                path = self.source / relative
                path.write_bytes(b"#" + body[1:])
                with self.assertRaisesRegex(ValueError, "Pin differs"):
                    self.stage()
                self.assertFalse(self.output.exists())
                path.write_bytes(body)

    def test_refuses_wrong_receiver_epoch_and_faction_table(self):
        self.scene.write_bytes(SCENE)
        with self.assertRaisesRegex(ValueError, "Receiver scene pin differs"):
            self.stage()
        self.scene.write_bytes(RECEIVER_SCENE)
        self.factions.write_bytes(FACTIONS.replace(b"castile", b"aragon "))
        with self.assertRaisesRegex(ValueError, "Pin differs"):
            self.stage()
        self.assertFalse(self.output.exists())

    def test_refuses_substituting_the_authoring_table_for_the_receiver_table(self):
        self.factions.write_bytes(FACTIONS)
        with self.assertRaisesRegex(ValueError, "Receiver faction table"):
            self.stage()
        self.assertFalse(self.output.exists())

    def test_refuses_quoted_comment_match_or_separate_faction_loss(self):
        with self.assertRaisesRegex(ValueError, "Imperial source"):
            fe48.verify_selector(FACTIONS, SCENE.replace(b"\ncastile\n", b"\n;castile\n"))
        with self.assertRaisesRegex(ValueError, "distinct castile and spain"):
            fe48.verify_selector(FACTIONS.replace(b"faction spain", b"faction castile"), SCENE)

    def test_refuses_existing_or_installed_output(self):
        self.output.mkdir()
        with self.assertRaises(FileExistsError):
            self.stage()
        self.assertEqual(list(self.output.iterdir()), [])
        self.output = self.mod / "unexpected"
        with self.assertRaisesRegex(ValueError, "outside the authoring, game and mod trees"):
            self.stage()
        self.assertFalse(self.output.exists())

    def test_refuses_renderer_drift_before_creation(self):
        with patch.object(crest, "render", return_value=b"unauthorized replacement"):
            with self.assertRaisesRegex(ValueError, "Pin differs"):
                self.stage()
        self.assertFalse(self.output.exists())

    def test_rejects_incomplete_or_tampered_postimage(self):
        self.stage()
        family = self.output / crest.FE48
        clash = family / "symbol48_castile.dds"
        clash.write_bytes(b"alternate")
        with self.assertRaisesRegex(ValueError, "Missing or conflicting"):
            fe48.check_family(self.output, applied=True)
        clash.unlink()
        normal = self.output / crest.target("normal")
        original = normal.read_bytes()
        normal.write_bytes(original[:18] + bytes(13968 - 18))
        with self.assertRaisesRegex(ValueError, "Pin differs"):
            fe48.check_family(self.output, applied=True)
        normal.unlink()
        with self.assertRaisesRegex(ValueError, "Missing or conflicting"):
            fe48.check_family(self.output, applied=True)


if __name__ == "__main__":
    unittest.main()
