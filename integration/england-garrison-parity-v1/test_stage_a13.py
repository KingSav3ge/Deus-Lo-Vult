import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

import stage_a13


def bodies(root):
    return {item.relative_to(root).as_posix(): item.read_bytes()
            for item in root.rglob("*") if item.is_file()}


@unittest.skipUnless(os.environ.get("DLVA_GARRISON_A13_ROOT"),
                     "Set DLVA_GARRISON_A13_ROOT to the exact staged A13 package")
class A13GarrisonSelectionTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.work = Path(temp).resolve()
        self.before = self.work / "before"
        shutil.copytree(os.environ["DLVA_GARRISON_A13_ROOT"], self.before)
        self.after = self.work / "after"

    def test_exact_forward_and_inverse_preserve_other_eight_paths(self):
        prior = bodies(self.before)
        stage_a13.stage(self.before, self.after)
        successor = bodies(self.after)
        self.assertEqual(prior.keys(), successor.keys())
        self.assertEqual(len(successor), 10)
        self.assertEqual({name for name in prior if prior[name] != successor[name]},
                         {stage_a13.MANIFEST, "runtime-delta/" + stage_a13.SCENE})
        profile = json.loads(successor[stage_a13.MANIFEST])
        baseline = json.loads(prior[stage_a13.MANIFEST])
        self.assertEqual(profile["profiles"]["msi"], baseline["profiles"]["msi"])
        self.assertEqual(profile["quarterly_options"], baseline["quarterly_options"])
        restored = self.work / "restored"
        stage_a13.stage(self.after, restored, inverse=True)
        self.assertEqual(bodies(restored), prior)
        self.assertEqual(bodies(self.before), prior)

    def test_manifest_drift_refuses_before_output(self):
        file = self.before / stage_a13.MANIFEST
        file.write_bytes(file.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "manifest pin differs"):
            stage_a13.stage(self.before, self.after)
        self.assertFalse(self.after.exists())

    def test_drift_in_unrelated_payload_refuses_before_output(self):
        file = self.before / "runtime-delta/data/text/strat.txt"
        raw = file.read_bytes()
        file.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
        with self.assertRaisesRegex(ValueError, "payload moved or changed"):
            stage_a13.stage(self.before, self.after)
        self.assertFalse(self.after.exists())

    def test_unexpected_path_refuses_before_output(self):
        (self.before / "unlisted.txt").write_bytes(b"extra")
        with self.assertRaisesRegex(ValueError, "Unexpected A13 package path set"):
            stage_a13.stage(self.before, self.after)
        self.assertFalse(self.after.exists())

    def test_wrong_direction_and_repeated_forward_refused(self):
        with self.assertRaisesRegex(ValueError, "manifest pin differs"):
            stage_a13.stage(self.before, self.after, inverse=True)
        stage_a13.stage(self.before, self.after)
        repeated = self.work / "repeated"
        with self.assertRaisesRegex(ValueError, "manifest pin differs"):
            stage_a13.stage(self.after, repeated)
        self.assertFalse(repeated.exists())


if __name__ == "__main__":
    unittest.main()
