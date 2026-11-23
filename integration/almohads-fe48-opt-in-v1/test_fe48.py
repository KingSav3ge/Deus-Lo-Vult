"""Offline controls for the exact generated art and the opt-in receiver check."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import fe48
import render


class Fe48Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bodies = {render.relative(state): render.render(state) for state in render.SUFFIX}

    def test_exact_four_states_and_format(self):
        self.assertEqual(set(self.bodies), set(fe48.PATHS))
        alpha = set()
        for path, body in self.bodies.items():
            with self.subTest(path=path):
                fe48.verify_tga(path, body)
                opacity = body[21:-26:4]
                self.assertEqual(len(opacity), 59*59)
                self.assertEqual((min(opacity), max(opacity)), (0, 255))
                self.assertTrue(any(0 < value < 255 for value in opacity))
                alpha.add(opacity)
        self.assertEqual(len(alpha), 1)
        self.assertEqual(len(set(self.bodies.values())), 4)
        grey = self.bodies[render.relative("grey")][18:-26]
        self.assertTrue(all(grey[i] == grey[i+1] == grey[i+2] for i in range(0, len(grey), 4)))

    def test_two_fresh_generations_exact_and_create_only(self):
        with TemporaryDirectory() as temp:
            for name in ("first", "second"):
                root = Path(temp) / name
                fe48.generate(root)
                actual = {path.relative_to(root).as_posix(): path.read_bytes()
                          for path in root.rglob("*") if path.is_file()}
                self.assertEqual(actual, self.bodies)
                with self.assertRaises(FileExistsError):
                    fe48.generate(root)

    def test_render_drift_refused_before_directory_creation(self):
        with TemporaryDirectory() as temp, patch.object(render, "render", return_value=bytes(13968)):
            root = Path(temp) / "must-remain-absent"
            with self.assertRaisesRegex(ValueError, "state pin differs"):
                fe48.generate(root)
            self.assertFalse(root.exists())

    def test_exact_receiving_and_inverse_preserve_legacy_and_neighbors(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / fe48.BASE
            folder.mkdir(parents=True)
            controls = {folder / "symbol48_moors.tga": b"legacy control",
                        folder / "symbol48_portugal.tga": b"visible neighbor"}
            for path, data in controls.items():
                path.write_bytes(data)
            fe48.check_root(root, applied=False)
            for path, body in self.bodies.items():
                with (root / path).open("xb") as stream:
                    stream.write(body)
            fe48.check_root(root, applied=True)
            for path in self.bodies:
                (root / path).unlink()
            fe48.check_root(root, applied=False)
            self.assertEqual({path: path.read_bytes() for path in controls}, controls)

    def test_occupied_before_refuses_exact_and_casefolded_names(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / fe48.BASE
            folder.mkdir(parents=True)
            for name in ("symbol48_almohads.tga", "SYMBOL48_ALMOHADS_grey.TGA.DDS",
                         "symbol48_almohads_roll.dds", "symbol48_almohads_select.tga"):
                with self.subTest(name=name):
                    path = folder / name
                    path.write_bytes(b"occupied")
                    with self.assertRaisesRegex(ValueError, "Occupied state"):
                        fe48.check_root(root, applied=False)
                    path.unlink()

    def test_partial_set_refused_after(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "payload"
            fe48.generate(root)
            (root / render.relative("grey")).unlink()
            with self.assertRaisesRegex(ValueError, "Missing exact"):
                fe48.check_root(root, applied=True)

    def test_bad_bytes_refused_after(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "payload"
            fe48.generate(root)
            path = root / render.relative("normal")
            body = bytearray(path.read_bytes())
            body[120] ^= 1
            path.write_bytes(body)
            with self.assertRaisesRegex(ValueError, "state pin differs"):
                fe48.check_root(root, applied=True)

    def test_competing_extension_refused_after(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "payload"
            fe48.generate(root)
            (root / fe48.BASE / "symbol48_almohads_roll.dds").write_bytes(b"competitor")
            with self.assertRaisesRegex(ValueError, "competing applied state"):
                fe48.check_root(root, applied=True)

    def test_case_drift_in_path_refused(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "DATA").mkdir()
            for applied in (False, True):
                with self.subTest(applied=applied), self.assertRaisesRegex(ValueError, "Case-colliding"):
                    fe48.check_root(root, applied=applied)


if __name__ == "__main__":
    unittest.main()
