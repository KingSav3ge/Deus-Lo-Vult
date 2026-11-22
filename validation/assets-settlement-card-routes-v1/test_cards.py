"""Synthetic fixtures for settlement-card scope and source closure."""

from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from verify_cards import AUTHORED_PATHS, DESCRIPTOR, EXPECTED_ROUTES, PROFILE, TGA_HEADER, verify


NATIVE = ("nativeindian", "village")
FORTRESS = ("northern_european", "fortress")
LEGACY = "data/ui/middle_eastern/cities/middle_eastern-egyptian_village.tga"


class CardRouteTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.profile = self.root / PROFILE
        self.routes = dict(EXPECTED_ROUTES)
        self.routes.update({NATIVE: LEGACY, FORTRESS: "data/ui/southern_european/cities/graeco-roman_city.tga"})
        for path in AUTHORED_PATHS:
            target = self.profile / path
            target.parent.mkdir(parents=True, exist_ok=True)
            # Only a header fixture. This suite does not claim TGA decode or native rendering.
            target.write_bytes(TGA_HEADER + b"\x00")
        self.write_descriptor()

    def write_descriptor(self):
        groups = defaultdict(list)
        for (culture, tier), path in sorted(self.routes.items()):
            groups[culture].append((tier, path))
        rows = ["; exact type checks ignore comments", "; card data/ui/example/cities/ignored.tga"]
        for culture, tiers in groups.items():
            rows.extend((f"culture\t{culture}", "portrait_mapping\tmesoamerican", "{"))
            for tier, path in tiers:
                rows.extend((tier, "{", "\tnormal\tdata/models_strat/example.CAS, variant",
                             f"\tcard\t{path} ; actual declaration", "}"))
            rows.append("}")
        (self.profile / DESCRIPTOR).write_bytes(("\r\n".join(rows) + "\r\n").encode("ascii"))

    def result(self):
        return verify(self.root)

    def test_exact_selector_table_and_all_nine_files(self):
        result = self.result()
        self.assertEqual((result["verified_selectors"], result["verified_cards"]), (31, 9))
        self.assertEqual(result["native_rendering"], "NOT_RUN")
        self.assertFalse(result["matches_baseline_descriptor"])

    def test_crossed_maya_nile_cities_and_middle_eastern_tiers_fail(self):
        pairs = (
            (("mesoamerican", "village"), ("middle_eastern", "village")),
            (("northern_european", "city"), ("southern_european", "city")),
            (("middle_eastern", "town"), ("middle_eastern", "large_town")),
        )
        for left, right in pairs:
            with self.subTest(left=left, right=right):
                self.routes[left], self.routes[right] = self.routes[right], self.routes[left]
                self.write_descriptor()
                with self.assertRaisesRegex(ValueError, "expected .*found"):
                    self.result()
                self.routes[left], self.routes[right] = self.routes[right], self.routes[left]

    def test_native_and_fortress_cannot_claim_an_authored_city_or_village(self):
        for extra, target in ((NATIVE, ("mesoamerican", "village")),
                              (FORTRESS, ("northern_european", "city"))):
            original = self.routes[extra]
            with self.subTest(extra=extra):
                self.routes[extra] = self.routes[target]
                self.write_descriptor()
                with self.assertRaisesRegex(ValueError, f"unreviewed consumer {'/'.join(extra)}"):
                    self.result()
            self.routes[extra] = original

    def test_missing_card_file_and_wrong_filename_case_fail(self):
        file = self.profile / EXPECTED_ROUTES[("middle_eastern", "large_town")]
        wrong_case = file.with_name(file.name.upper())
        file.rename(wrong_case)
        with self.assertRaisesRegex(ValueError, "missing exact source path"):
            self.result()
        wrong_case.unlink()
        with self.assertRaisesRegex(ValueError, "missing exact source path"):
            self.result()

    def test_mis_cased_route_literal_fails(self):
        key = ("middle_eastern", "village")
        self.routes[key] = self.routes[key].replace("dlva_nile", "DLVA_Nile")
        self.write_descriptor()
        with self.assertRaisesRegex(ValueError, "middle_eastern/village: expected"):
            self.result()

    def test_wrong_header_pointer_and_header_only_body_fail(self):
        file = self.profile / EXPECTED_ROUTES[("southern_european", "city")]
        for body in (b"version https://git-lfs.github.com/spec/v1\n",
                     TGA_HEADER, TGA_HEADER[:17] + b"\x28\x00",
                     TGA_HEADER[:12] + b"\x4d" + TGA_HEADER[13:] + b"\x00"):
            with self.subTest(body=body):
                file.write_bytes(body)
                with self.assertRaisesRegex(ValueError, "expected a 76x76"):
                    self.result()

    def test_duplicate_card_and_missing_tier_fail(self):
        file = self.profile / DESCRIPTOR
        original = file.read_bytes()
        row = b"\tcard\t" + EXPECTED_ROUTES[("mesoamerican", "village")].encode("ascii")
        file.write_bytes(original.replace(row, row + b"\r\n" + row, 1))
        with self.assertRaisesRegex(ValueError, "duplicate card"):
            self.result()
        self.routes.pop(("mesoamerican", "village"))
        self.write_descriptor()
        with self.assertRaisesRegex(ValueError, "mesoamerican/village: expected .*no card"):
            self.result()


if __name__ == "__main__":
    unittest.main()
