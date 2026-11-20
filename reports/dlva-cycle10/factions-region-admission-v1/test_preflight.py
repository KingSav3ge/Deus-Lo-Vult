"""Focused adversarial cases for the new stable-ID registration join."""
import struct
import unittest

from preflight import SEA, TOWN, by_region, registration, town_markers


def row(stable_id, name, color, point=None):
    return {"index": stable_id, "region": name, "active": True,
            "wasteland": False, "rgb": list(color), "city_game_xy": point}


def raster(colors, width=3, height=3):
    header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0,
                         width, height, 24, 0)
    return header + b"".join(bytes(color[::-1]) for color in colors)


class AdmissionTests(unittest.TestCase):
    def test_duplicate_stable_id(self):
        with self.assertRaisesRegex(ValueError, r"stable IDs \[1\]"):
            by_region([row(1, "A", (1, 2, 3)), row(1, "B", (4, 5, 6))], {SEA}, tuple)

    def test_duplicate_region_token(self):
        with self.assertRaisesRegex(ValueError, r"tokens \['A'\]"):
            by_region([row(1, "A", (1, 2, 3)), row(2, "A", (4, 5, 6))], {SEA}, tuple)

    def test_missing_stable_id(self):
        with self.assertRaisesRegex(ValueError, "Missing stable ID"):
            by_region([row(1, "A", (1, 2, 3)), row(3, "B", (4, 5, 6))], {SEA}, tuple)

    def test_water_palette_entry_refuses_stable_id(self):
        with self.assertRaisesRegex(ValueError, "Reserved RGB on stable ID 1"):
            by_region([row(1, "A", SEA)], {SEA}, tuple)

    def test_two_ids_cannot_share_marker_support_color(self):
        with self.assertRaisesRegex(ValueError, "Duplicate region RGB"):
            by_region([row(1, "A", (1, 2, 3)), row(2, "B", (1, 2, 3))], {SEA}, tuple)

    def test_scene_duplicates_absences_and_wrong_disposition_have_distinct_ids(self):
        rows = {"A": {"index": 41}, "B": {"index": 76}, "Wasteland": {"index": 99}}
        report = registration(["A", "A", "Wasteland", "Unknown", "Unknown"], {"A", "B"}, rows)
        self.assertEqual(report["duplicate_ids"], [41])
        self.assertEqual(report["active_land_absent_ids"], [76])
        self.assertEqual(report["unexpected_known_ids"], [99])
        self.assertEqual(report["unknown_region_tokens"], ["Unknown"])
        self.assertEqual(report["duplicate_unknown_tokens"], ["Unknown"])

    def test_bottom_origin_coastal_marker_and_water_center(self):
        own = (1, 2, 3)
        site = row(19, "A", own, [1, 0])
        colors = [own, TOWN, SEA] + [SEA] * 6
        self.assertEqual(town_markers(raster(colors), [site], 3, 3)["mismatches"], [])
        colors[1] = SEA
        result = town_markers(raster(colors), [site], 3, 3)
        self.assertEqual(result["mismatches"], [{"id": 19, "reason": "sea_pixel", "observed_rgb": SEA}])

    def test_wrong_land_only_and_duplicate_markers(self):
        own = (1, 2, 3)
        other = (4, 5, 6)
        sites = [row(19, "A", own, [1, 1]), row(20, "B", other, [1, 1])]
        colors = [other] * 4 + [TOWN] + [other] * 4
        result = town_markers(raster(colors), sites, 3, 3)
        self.assertEqual(result["mismatches"],
                         [{"id": 19, "reason": "no_same_region_land_neighbor", "observed_rgb": TOWN}])
        self.assertEqual(result["duplicate_marker_ids"], [19, 20])


if __name__ == "__main__":
    unittest.main()
