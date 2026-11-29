"""Offline adversarial checks for the four-file Novgorod recipe."""
import hashlib
import os
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import build_novgorod_fe48 as picker


class NovgorodTests(unittest.TestCase):
    def test_exact_render_hashes_and_states(self):
        files = picker.create_images(Path(os.environ["DLVA_NOVGOROD_EMBLEM"]).read_bytes())
        self.assertEqual(set(files), set(picker.OUTPUTS))
        images = []
        for name, body in files.items():
            self.assertEqual((len(body), body[:18], body[-26:]), (13968, picker.HEADER, picker.FOOTER))
            self.assertEqual(hashlib.sha256(body).hexdigest(), picker.OUTPUTS[name])
            with Image.open(BytesIO(body)) as image:
                self.assertEqual((image.format, image.size, image.mode), ("TGA", (59, 59), "RGBA"))
                images.append(image.copy())
        self.assertEqual(len({im.tobytes() for im in images}), 4)
        self.assertEqual(len({im.getchannel("A").tobytes() for im in images}), 1)
        alpha = images[0].getchannel("A")
        self.assertEqual(alpha.getextrema(), (0, 255))
        self.assertTrue(any(0 < value < 255 for value in alpha.tobytes()))
        self.assertEqual(images[1].getpixel((30, 30))[0], images[1].getpixel((30, 30))[1])

    def test_wrong_emblem_is_refused(self):
        with self.assertRaisesRegex(ValueError, "byte pin disagrees"):
            picker.create_images(b"wrong source art")

    def test_casefold_tga_dds_and_occupied_partial_are_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directory = root / picker.FE
            directory.mkdir(parents=True)
            other = directory / "symbol48_novgorod_backup.tga"
            other.touch()
            picker.check_vacancy(root)
            for name in ("SYMBOL48_NOVGOROD_ROLL.TGA.DDS", "symbol48_novgorod_select.tga"):
                conflict = directory / name
                conflict.touch()
                with self.assertRaisesRegex(ValueError, "occupied selector provider"):
                    picker.check_vacancy(root)
                conflict.unlink()
            self.assertTrue(other.is_file())

    def test_alien_control_and_missing_or_occupied_packed_target(self):
        art = (picker.ART.as_posix(), 65580)
        members = [art, *((picker.FE.as_posix() + f"/symbol48_russia{s}.tga", 13968)
                          for s in picker.STATES)]
        picker.check_members(members + [("unrelated/symbol48_novgorod.tga", 13968)])
        for bad in (members[:-1], [*members, art], [(art[0], 51648), *members[1:]]):
            with self.assertRaisesRegex(ValueError, "legacy positive control"):
                picker.check_members(bad)
        with self.assertRaisesRegex(ValueError, "occupied packed selector provider"):
            picker.check_members(members + [(picker.FE.as_posix() + "/symbol48_novgorod.dds", 9)])

    def test_faction_binding_requires_declared_emblem_and_unique_playable_actor(self):
        descriptor = b"faction novgorod\nloading_logo loading_screen/symbols/symbol128_russia.tga\n"
        scene = b"playable\n\tnovgorod\nend\nfaction novgorod, balanced smith\n"
        picker.check_binding(descriptor, scene)
        with self.assertRaisesRegex(ValueError, "emblem binding"):
            picker.check_binding(descriptor.replace(b"russia", b"turks"), scene)
        with self.assertRaisesRegex(ValueError, "one playable"):
            picker.check_binding(descriptor, scene.replace(b"\tnovgorod", b"\tmoscow"))
        with self.assertRaisesRegex(ValueError, "one playable"):
            picker.check_binding(descriptor, scene + b"faction novgorod, balanced smith\n")

    def test_no_scratch_write_on_stale_receiver_or_occupied_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            game = root / "game"
            game.mkdir()
            output = root / "output"
            with self.assertRaisesRegex(ValueError, "outside"):
                picker.stage(game, game / "new")
            with patch.object(picker, "check_receiver", side_effect=ValueError("stale input")):
                with self.assertRaisesRegex(ValueError, "stale input"):
                    picker.stage(game, output)
                self.assertFalse(output.exists())
                output.mkdir()
                with self.assertRaisesRegex(ValueError, "output already exists"):
                    picker.stage(game, output)
                self.assertEqual(list(output.iterdir()), [])

    def test_add_only_and_inverse_keep_existing_neighbour_bytes(self):
        source = Path(os.environ["DLVA_NOVGOROD_EMBLEM"]).read_bytes()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / picker.FE).mkdir(parents=True)
            neighbour = root / picker.FE / "symbol48_almohads.tga"
            neighbour.write_bytes(b"protected fixture")
            images = picker.create_images(source)
            for relative, body in images.items():
                with (root / relative).open("xb") as out:
                    out.write(body)
            with self.assertRaises(FileExistsError):
                with (root / next(iter(images))).open("xb"):
                    pass
            for relative, body in images.items():
                self.assertEqual((root / relative).read_bytes(), body)
            for relative in images:
                (root / relative).unlink()
            self.assertEqual(tuple((root / picker.FE).iterdir()), (neighbour,))
            self.assertEqual(neighbour.read_bytes(), b"protected fixture")
