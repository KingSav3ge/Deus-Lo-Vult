from hashlib import sha256
from io import BytesIO
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

import build_lombard_fe48 as builder

DONOR = Path(os.environ["DLVA_LOMBARD_EMBLEM"])
DESCRIPTOR = (b"faction sicily\r\nfaction lombard_league\r\n"
              b"loading_logo loading_screen/symbols/symbol128_milan.tga\r\nfaction scotland\r\n")
SCENE = (b"playable\r\n\tsicily\r\n\tlombard_league\r\n\tscotland\r\nend\r\n"
         b"faction lombard_league, balanced smith\r\n")


def digest(body):
    return sha256(body).hexdigest()


def inventory(root):
    return {p.relative_to(root): digest(p.read_bytes()) for p in root.rglob("*") if p.is_file()}


class OverlayTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.receiver = self.root / "receiver"
        self.menu = self.receiver / builder.ASSET_ROOT
        self.menu.mkdir(parents=True)
        self.put(builder.DESCRIPTOR, DESCRIPTOR)
        self.put(builder.SCENE, SCENE)
        (self.menu / "symbol48_scotland.tga").write_bytes(b"other faction")
        self.before = inventory(self.receiver)

    def put(self, path, body):
        target = self.receiver / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)

    def generate(self, name="new-overlay", *, descriptor=DESCRIPTOR, scene=SCENE, donor=DONOR):
        return subprocess.run(
            [sys.executable, "-B", str(Path(builder.__file__).resolve()),
             "--receiver", str(self.receiver), "--donor", str(donor),
             "--descriptor-sha256", digest(descriptor), "--scene-sha256", digest(scene),
             "--output-new", str(self.root / name)],
            text=True, capture_output=True, check=False,
        )

    def assert_refusal(self, expected, **kwargs):
        before = inventory(self.receiver)
        result = self.generate(**kwargs)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(expected, result.stderr)
        self.assertFalse((self.root / "new-overlay").exists())
        self.assertEqual(inventory(self.receiver), before)

    def test_visual_and_format_contract(self):
        masks, colors = [], []
        for relative, body in builder.build(DONOR).items():
            self.assertEqual(len(body), 13968)
            self.assertEqual(body[:18].hex(), "0000020000000000000000003b003b002008")
            with Image.open(BytesIO(body)) as image:
                self.assertEqual((image.mode, image.size), ("RGBA", (59, 59)))
                self.assertEqual(image.getchannel("A").getbbox(), (4, 4, 55, 55))
                self.assertEqual(image.getchannel("A").getextrema(), (0, 255))
                masks.append(image.getchannel("A").tobytes())
                colors.append(image.convert("RGB").tobytes())
                if "_grey" in str(relative):
                    self.assertTrue(all(r == g == b for r, g, b in image.convert("RGB").get_flattened_data()))
        self.assertEqual(len(set(masks)), 1)
        self.assertEqual(len(set(colors)), 4)

    def test_two_fresh_runs_and_exact_file_inverse(self):
        for name in ("one", "two"):
            result = self.generate(name)
            self.assertEqual(result.returncode, 0, result.stderr)
        first = inventory(self.root / "one")
        self.assertEqual(first, inventory(self.root / "two"))
        self.assertEqual(len(first), 4)
        self.assertEqual(inventory(self.receiver), self.before)
        for path in first:
            with (self.receiver / path).open("xb") as output:
                output.write((self.root / "one" / path).read_bytes())
        self.assertEqual(inventory(self.receiver), self.before | first)
        self.assertTrue(all(digest((self.receiver / p).read_bytes()) == pin for p, pin in first.items()))
        for path in first:
            (self.receiver / path).unlink()
        self.assertEqual(inventory(self.receiver), self.before)

    def test_refuses_case_and_extension_variant(self):
        (self.menu / "SYMBOL48_LOMBARD_LEAGUE_ROLL.DDS").touch()
        self.assert_refusal("destination selector states already present")

    def test_refuses_wrong_hash_before_output(self):
        self.assert_refusal("SHA-256 mismatch", scene=SCENE + b"; edited")

    def test_refuses_hist_milan_even_with_valid_hash(self):
        old = DESCRIPTOR.replace(b"faction lombard_league", b"faction milan")
        self.put(builder.DESCRIPTOR, old)
        self.assert_refusal("Lombard League declaration", descriptor=old)

    def test_refuses_unselectable_exact_actor(self):
        not_playable = SCENE.replace(b"\tlombard_league\r\n", b"")
        self.put(builder.SCENE, not_playable)
        self.assert_refusal("one declared playable Lombard League", scene=not_playable)

    def test_refuses_wrong_donor(self):
        different = self.root / "wrong.tga"
        different.write_bytes(b"unvetted")
        self.assert_refusal("SHA-256 mismatch", donor=different)

    def test_refuses_existing_output_or_receiver_destination(self):
        existing = self.root / "existing"
        existing.mkdir()
        marker = existing / "keep"
        marker.write_bytes(b"do not replace")
        self.assertEqual(self.generate("existing").returncode, 2)
        self.assertEqual(marker.read_bytes(), b"do not replace")
        self.assertEqual(self.generate("receiver/new").returncode, 2)
        self.assertEqual(inventory(self.receiver), self.before)
