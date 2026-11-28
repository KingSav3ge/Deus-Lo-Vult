import json
import os
import re
import struct
from collections import deque
from pathlib import Path
import tempfile
import unittest

from replay import ACTOR, MILITIA, PEASANTS, PROFILES, SCENE, SELECTED, UNIT
from replay import change_army, check_providers, pin, replay


class Gloucester(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.msi = Path(os.environ["DLVA_MSI_READONLY"]).resolve()
        cls.main = (Path(os.environ["DLVA_MAIN_FIXTURE"]) / SELECTED).read_bytes()
        cls.installed = (cls.msi / SCENE).read_bytes()

    def check_exact_delta(self, raw, profile, line_number):
        out = replay(raw, profile)
        before, after = raw.splitlines(keepends=True), out.splitlines(keepends=True)
        self.assertEqual(len(before), len(after))
        changes = [(number, a, b) for number, (a, b) in enumerate(zip(before, after), 1) if a != b]
        self.assertEqual(changes, [(line_number, (UNIT % PEASANTS).splitlines(keepends=True)[0],
                                    (UNIT % MILITIA).splitlines(keepends=True)[0])])
        self.assertEqual(replay(out, profile, inverse=True), raw)

    def test_main_exact_one_token_and_inverse(self):
        self.check_exact_delta(self.main, "main", 2840)

    def test_installed_exact_one_token_and_inverse(self):
        self.check_exact_delta(self.installed, "msi", 2844)

    def test_all_38_installed_pins(self):
        expected = json.loads(Path(__file__).with_name("PROVIDERS.json").read_bytes())
        self.assertEqual(len(expected), 38)
        check_providers(self.msi, expected)

    def test_gloucester_marker_connects_to_britain_without_kent(self):
        base = self.msi / "data/world/maps/base"
        regions = (base / "descr_regions.txt").read_bytes()
        raw = (base / "map_regions.tga").read_bytes()
        width, height, depth, descriptor = struct.unpack_from("<HHBB", raw, 12)
        self.assertEqual((raw[:3], width, height, depth, descriptor),
                         (b"\x00\x00\x02", 3400, 1540, 24, 0))
        palette = {tuple(map(int, m.groups())) for m in re.finditer(
            rb"(?m)^[ \t]+(\d{1,3}) (\d{1,3}) (\d{1,3})[ \t]*$", regions
        )}
        self.assertNotIn((0, 0, 0), palette)

        def pixel(x, y):
            pos = 18 + 3 * (y * width + x)
            return tuple(raw[pos:pos + 3][::-1])

        start, london, york, kent = (2317, 1119), (2330, 1127), (2302, 1168), (2357, 1116)
        terminals = {london, york, kent}
        self.assertTrue(all(pixel(*p) == (0, 0, 0) for p in terminals | {start}))
        directions = ((1, 0), (-1, 0), (0, 1), (0, -1))
        self.assertTrue(all(pixel(start[0] + dx, start[1] + dy) == (189, 215, 101)
                            for dx, dy in directions))
        todo, reached = deque([start]), {start: 0}
        while todo:
            x, y = todo.popleft()
            for dx, dy in directions:
                p = (x + dx, y + dy)
                if p in reached or not (2250 <= p[0] <= 2400 and 1060 <= p[1] <= 1210):
                    continue
                is_land = pixel(*p) in palette
                if is_land or p in terminals:
                    reached[p] = reached[(x, y)] + 1
                if is_land:
                    todo.append(p)
        self.assertEqual((reached.get(london), reached.get(york), reached.get(kent)),
                         (21, 64, None))

    def test_rejected_stale_scene_and_second_apply(self):
        for raw in (self.main, self.installed + b"\n", replay(self.installed, "msi")):
            with self.subTest(size=len(raw)), self.assertRaisesRegex(ValueError, "input pin"):
                replay(raw, "msi")

    def test_rejects_changed_site(self):
        a = b"level village\n\tregion Gloucestershire_Province"
        wrong = self.installed.replace(a, b"level town\n\tregion Gloucestershire_Province", 1)
        self.assertNotEqual(wrong, self.installed)
        with self.assertRaisesRegex(ValueError, "Gloucestershire settlement data or owner"):
            change_army(wrong, PEASANTS, MILITIA)

    def test_rejects_second_company(self):
        old = ACTOR + (UNIT % PEASANTS)
        crowded = self.installed.replace(old, old[:-1] + (UNIT % PEASANTS), 1)
        self.assertNotEqual(crowded, self.installed)
        with self.assertRaisesRegex(ValueError, "single-company"):
            change_army(crowded, PEASANTS, MILITIA)

    def test_missing_and_altered_provider_refuse(self):
        with tempfile.TemporaryDirectory() as p:
            root = Path(p).resolve()
            asset = root / "data" / "asset.tga"
            with self.assertRaises(FileNotFoundError):
                check_providers(root, {"data/asset.tga": pin(b"clear")})
            asset.parent.mkdir()
            asset.write_bytes(b"other")
            with self.assertRaisesRegex(ValueError, "provider pin"):
                check_providers(root, {"data/asset.tga": pin(b"clear")})
            check_providers(root, {"data/asset.tga": pin(b"other")})


if __name__ == "__main__":
    unittest.main()
