"""Run focused replay tests with stock Python and the pinned Git object."""

from base64 import b64decode, b64encode
import json
import os
from pathlib import Path
import subprocess
import unittest

from replay import BASE, CARD_PIN, DESCRIPTOR, replay, splice, checked_artwork, pin


HERE = Path(__file__).resolve().parent


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.packet = json.loads((HERE / "REPLAY.json").read_bytes())
        self.repo = Path(os.environ["DLVA_SOURCE_REPO"])

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args])

    def test_cold_replay_and_exact_inverse(self):
        status = self.git("status", "--porcelain=v1", "-z")
        result = replay(self.repo, self.packet)
        self.assertEqual(result["base"], BASE)
        self.assertEqual(result["baseline_verified_selectors"], 31)
        self.assertEqual(result["postimage_descriptor_selectors_compared"], 63)
        self.assertEqual(result["replayed_card_files"], 10)
        self.assertEqual(result["inverse"], "BYTE_EXACT")
        self.assertEqual(result["native_and_installed_checks"], "NOT_RUN")
        self.assertEqual(self.git("status", "--porcelain=v1", "-z"), status)

    def test_exact_one_row_and_wrong_epoch_refusals(self):
        before = self.git("show", f"{BASE['commit']}:{DESCRIPTOR['path']}")
        after = splice(before)
        rows = zip(before.splitlines(keepends=True), after.splitlines(keepends=True), strict=True)
        self.assertEqual([number for number, (left, right) in enumerate(rows, 1) if left != right], [99])
        self.assertEqual(splice(after, inverse=True), before)
        for body, inverse in ((before + b" ", False), (before, True), (after, False)):
            with self.subTest(inverse=inverse, digest=pin(body)["sha256"]):
                with self.assertRaisesRegex(ValueError, "Descriptor .* hash mismatch"):
                    splice(body, inverse=inverse)

    def test_wrong_base_pin_is_refused(self):
        self.packet["base"]["tree"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "Packet base mismatch"):
            checked_artwork(self.packet)

    def test_wrong_selector_or_context_is_refused(self):
        for field, replacement in (("selector", ["greek", "moot_and_bailey"]),
                                    ("line", 94), ("unchanged_normal_context", "unreviewed CAS")):
            original = self.packet["descriptor"][field]
            with self.subTest(field=field):
                self.packet["descriptor"][field] = replacement
                with self.assertRaisesRegex(ValueError, "Packet descriptor scope or pins mismatch"):
                    checked_artwork(self.packet)
                self.packet["descriptor"][field] = original

    def test_wrong_destination_case_is_refused(self):
        self.packet["card"]["source_path"] = self.packet["card"]["source_path"].upper()
        with self.assertRaisesRegex(ValueError, "Unexpected artwork destination"):
            checked_artwork(self.packet)

    def test_wrong_original_body_or_header_is_refused(self):
        card = self.packet["card"]
        original = card["base64_lines"]
        body = bytearray(b64decode("".join(original), validate=True))
        self.assertEqual(pin(body), CARD_PIN)
        body[0] ^= 1
        card["base64_lines"] = [b64encode(body).decode("ascii")]
        with self.assertRaisesRegex(ValueError, "Original TGA pin or header mismatch"):
            checked_artwork(self.packet)
        card["base64_lines"] = original
        card["header_hex"] = "00" * 18
        with self.assertRaisesRegex(ValueError, "Original TGA pin or header mismatch"):
            checked_artwork(self.packet)


if __name__ == "__main__":
    unittest.main()
