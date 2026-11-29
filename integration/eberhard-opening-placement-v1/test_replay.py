import copy
import unittest

import replay as r


class PlacementTests(unittest.TestCase):
    def setUp(self):
        start = b"faction holy_roman_empire, balanced smith\n"
        start += b"\n" * (64065 - len(start) - r.OLD.index(b"2396"))
        self.a = start + r.OLD + r.ARMY
        self.b = start + r.NEW + r.ARMY
        self.patch = copy.deepcopy(r.manifest())
        self.patch["before"] = r.pin(self.a)
        self.patch["after"] = r.pin(self.b)

    def test_exact_inverse_and_preserved_army(self):
        self.assertEqual(r.apply(self.a, self.patch), self.b)
        self.assertEqual(r.apply(self.b, self.patch, inverse=True), self.a)

    def test_stale_scene_refuses(self):
        with self.assertRaisesRegex(ValueError, "preimage"):
            r.apply(self.a + b"\n", self.patch)

    def test_ambiguous_actor_refuses(self):
        content = self.a + r.OLD + r.ARMY
        self.patch["before"] = r.pin(content)
        with self.assertRaisesRegex(ValueError, "Eberhard/army"):
            r.apply(content, self.patch)

    def test_wrong_faction_refuses_even_on_matching_hash(self):
        content = self.a.replace(b"holy_roman_empire", b"flanders")
        self.patch["before"] = r.pin(content)
        with self.assertRaisesRegex(ValueError, "wrong faction"):
            r.apply(content, self.patch)

    def test_wrong_coordinate_offset_refuses(self):
        self.patch["forward"]["offset"] += 1
        with self.assertRaisesRegex(ValueError, "coordinate offset"):
            r.apply(self.a, self.patch)

    def test_occupancy_detects_both_formats(self):
        text = b"resource wool, 2416, 1136\ncharacter\tOther, x 2415, y 1137\n"
        self.assertEqual(len(r.occupants(text, 2416, 1136)), 2)
        self.assertEqual(r.occupants(text, 2419, 1136), [])

    def test_scene_owner_binds_distinct_factions(self):
        scene = (b"faction flanders, balanced smith\n\tregion Utrecht_Province\n"
                 b"faction holy_roman_empire, balanced smith\n\tregion Siatutanda_Province\n")
        self.assertEqual(r.owner(scene, b"Utrecht_Province"), b"flanders")
        self.assertEqual(r.owner(scene, b"Siatutanda_Province"), b"holy_roman_empire")


if __name__ == "__main__":
    unittest.main()
