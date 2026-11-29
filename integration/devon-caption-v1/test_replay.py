"""Test the Devon sparse replay without distributing caption table bodies."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import replay


def table(text):
    return replay.BOM + text.encode(replay.ENCODING)


class DevonTests(unittest.TestCase):
    def setUp(self):
        self.text = ("{Exeter_Alt_Province}\t\tCornwall\n{Cornwall_Review}\t\tCornwall site (review)\n"
                     "{Other_Province}Devon_Province\n{Devon_Province}Devon_Province\n{Exeter}Exeter\n")
        self.raw = table(self.text)
        self.scope = {**replay.PINS["scope"], "line": 4,
                      "value_offset": len(table(self.text.split("{Devon_Province}", 1)[0] + "{Devon_Province}"))}
        self.controls = [{**row, "line": line} for row, line in zip(replay.PINS["controls"], (1, 2, 5))]
        self.changed = table(self.text.replace("{Devon_Province}Devon_Province", "{Devon_Province}Devon"))
        self.receiver = {"before": replay.pin(self.raw), "after": replay.pin(self.changed)}

    def edit(self, raw, **kwargs):
        return replay.splice(raw, self.scope, self.controls, **kwargs)

    def test_changes_only_one_caption_and_restores_exact_raw(self):
        self.assertEqual(self.edit(self.raw), self.changed)
        self.assertEqual(self.edit(self.changed, inverse=True), self.raw)
        self.assertIn(table("{Other_Province}Devon_Province\n")[2:], self.changed)

    def test_whole_file_hash_refuses_equal_length_drift(self):
        altered = table(self.text.replace("Exeter\n", "Exetex\n"))
        with self.assertRaisesRegex(ValueError, "mirror input differs"):
            replay.verify_receiver(altered, self.receiver, self.scope, self.controls)

    def test_duplicate_and_missing_key_refuse(self):
        for raw in (self.raw + table("{Devon_Province}Devon_Province\n")[2:],
                    table(self.text.replace("{Devon_Province}", "{Other}"))):
            with self.subTest(raw_length=len(raw)):
                with self.assertRaisesRegex(ValueError, "Devon_Province"):
                    self.edit(raw)

    def test_cornwall_control_drift_refuses(self):
        with self.assertRaisesRegex(ValueError, "Exeter_Alt_Province"):
            self.edit(table(self.text.replace("\t\tCornwall\n", "\tCornwall\n")))

    def test_wrong_offset_and_missing_bom_refuse(self):
        with self.assertRaisesRegex(ValueError, "offset differs"):
            replay.splice(self.raw, {**self.scope, "value_offset": 4}, self.controls)
        with self.assertRaisesRegex(ValueError, "UTF-16LE"):
            self.edit(self.raw[2:])

    def test_both_repository_routes_are_read_only(self):
        synthetic = {**replay.PINS, "scope": self.scope, "controls": self.controls,
                     "repository_receivers": dict.fromkeys(replay.PINS["repository_receivers"], self.receiver)}
        with tempfile.TemporaryDirectory() as tmp, patch.object(replay, "PINS", synthetic):
            root = Path(tmp).resolve()
            for route in synthetic["repository_receivers"]:
                path = root / route
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(self.raw)
            self.assertEqual(set(replay.verify(root)), set(synthetic["repository_receivers"]))
            for route in synthetic["repository_receivers"]:
                self.assertEqual((root / route).read_bytes(), self.raw)

    def test_wrong_after_pin_refuses(self):
        with self.assertRaisesRegex(ValueError, "Output pin or exact inverse differs"):
            replay.verify_receiver(self.raw, {**self.receiver, "after": self.receiver["before"]},
                                   self.scope, self.controls)


if __name__ == "__main__":
    unittest.main()
