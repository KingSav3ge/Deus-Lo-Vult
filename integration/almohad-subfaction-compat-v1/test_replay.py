import os
from pathlib import Path
import unittest

from replay import ACTORS, PREFIX, PROFILES, SCENE, SELECTED, replay, substitutions


class TestReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = (Path(os.environ["DLVA_MAIN_FIXTURE"]) / SELECTED).read_bytes()
        cls.msi = (Path(os.environ["DLVA_MSI_RECEIVER"]) / SCENE).read_bytes()
        cls.quarterly = cls.selected.replace(
            b"timescale 0.50\n",
            b"timescale 0.25\nturns_per_year 4\nseasons spring summer autumn winter\n",
            1,
        )
        for point in (b"x 2330, y 1127", b"x 2302, y 1168", b"x 2358, y 1091"):
            start = cls.quarterly.index(point)
            end = cls.quarterly.index(b"\n\n", start)
            last = cls.quarterly.rindex(b"Peasants", start, end)
            cls.quarterly = cls.quarterly[:last] + b"Town Militia" + cls.quarterly[last + 8:]

    def verify_profile(self, profile, body, expected_lines):
        output = replay(body, profile)
        previous, current = body.splitlines(keepends=True), output.splitlines(keepends=True)
        self.assertEqual(len(previous), len(current))
        changed = [(i, a, b) for i, (a, b) in enumerate(zip(previous, current), 1) if a != b]
        self.assertEqual([i for i, _, _ in changed], expected_lines)
        self.assertEqual([a for _, a, _ in changed],
                         [b"character\t" + PREFIX + actor + b"\n" for actor in ACTORS[:len(expected_lines)]])
        for _, before, after in changed:
            self.assertEqual(after, before.replace(PREFIX, b"", 1))
        self.assertEqual(replay(output, profile, inverse=True), body)
        return output

    def test_exact_selected_authoring(self):
        self.verify_profile("main", self.selected, [6380, 6384])

    def test_exact_quarterly_garrison_projection(self):
        output = self.verify_profile("main-quarterly-garrisons", self.quarterly, [6382, 6386])
        self.assertIn(b"turns_per_year 4\nseasons spring summer autumn winter\n", output)

    def test_exact_installed_readonly(self):
        output = self.verify_profile("msi", self.msi, [6427, 6431, 6435])
        for word in (b"character\tMiswar", b"character\tDarras"):
            self.assertEqual(output.count(word), self.msi.count(word))
        rebels = b"\nfaction slave, balanced smith\n"
        slave_before = self.msi.split(rebels, 1)[1]
        self.assertEqual(slave_before.count(b"\ncharacter\tsub_faction "), 1149)
        self.assertEqual(output.split(rebels, 1)[1], slave_before)

    def test_stale_and_cross_profile_inputs_refuse(self):
        for body in (self.selected, self.msi.replace(b"x 2556, y 851", b"x 2557, y 851", 1)):
            with self.subTest(size=len(body)), self.assertRaisesRegex(ValueError, "exact input"):
                replay(body, "msi")

    def test_qualifier_for_different_faction_refuses(self):
        changed = self.msi.replace(b"sub_faction almohads, Asad, general, male, age 20, x 2556",
                                   b"sub_faction rum, Asad, general, male, age 20, x 2556", 1)
        with self.assertRaisesRegex(ValueError, "Unexpected Almohad"):
            substitutions(changed, ACTORS, False)

    def test_army_change_refuses_even_with_valid_character_header(self):
        prefix = b"character\t" + PREFIX + ACTORS[0] + b"\narmy\nunit\t\tME Peasants"
        changed = self.msi.replace(prefix, prefix + b" Changed", 1)
        with self.assertRaisesRegex(ValueError, "retained army"):
            substitutions(changed, ACTORS, False)

    def test_reverse_requires_exact_postimage(self):
        with self.assertRaisesRegex(ValueError, "exact input"):
            replay(self.msi, "msi", inverse=True)

    def test_no_duplicate_apply(self):
        output = replay(self.msi, "msi")
        with self.assertRaisesRegex(ValueError, "exact input"):
            replay(output, "msi")


if __name__ == "__main__":
    unittest.main()
