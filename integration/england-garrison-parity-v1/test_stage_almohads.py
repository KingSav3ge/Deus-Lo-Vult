import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import build_playable
import stage_a13
import stage_almohads


SCENE = "runtime-delta/" + stage_a13.SCENE


def package(root):
    return {file.relative_to(root).as_posix(): file.read_bytes()
            for file in root.rglob("*") if file.is_file()}


@unittest.skipUnless(os.environ.get("DLVA_PLAYABLE_FIXTURE_ROOT"),
                     "Set DLVA_PLAYABLE_FIXTURE_ROOT to the exact existing playable projection")
class AlmohadSelectionTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.parent = self.work / "playable"
        shutil.copytree(os.environ["DLVA_PLAYABLE_FIXTURE_ROOT"], self.parent)
        self.output = self.work / "compatible"

    def check_projection(self):
        before, after = package(self.parent), package(self.output)
        self.assertEqual(before.keys(), after.keys())
        self.assertEqual(len(after), 10)
        self.assertEqual({name for name in before if before[name] != after[name]},
                         {SCENE, stage_a13.MANIFEST})
        old, new = before[SCENE].splitlines(keepends=True), after[SCENE].splitlines(keepends=True)
        self.assertEqual(len(old), len(new))
        changed = [(i, before, after) for i, (before, after) in enumerate(zip(old, new), 1)
                   if before != after]
        self.assertEqual([(i, after) for i, _, after in changed],
                         [(6382, b"character\tAsad, general, male, age 20, x 2556, y 851\n"),
                          (6386, b"character\tAsbat, general, male, age 20, x 2550, y 871\n")])
        for _, old_line, new_line in changed:
            self.assertEqual(old_line.replace(b"sub_faction almohads, ", b"", 1), new_line)
        self.assertEqual(stage_a13.replay.pin(after[SCENE]),
                         (536325, "dc2e4e5b4a0c3899b76af61a4e4141e04a725ae39db0ce8411946fa4aa52e606"))
        self.assertEqual(json.loads(before[stage_a13.MANIFEST])["profiles"]["msi"],
                         json.loads(after[stage_a13.MANIFEST])["profiles"]["msi"])

    def test_exact_forward_and_inverse(self):
        stage_almohads.stage(self.parent, self.output)
        self.check_projection()
        restored = self.work / "restored"
        stage_almohads.stage(self.output, restored, inverse=True)
        self.assertEqual(package(self.parent), package(restored))

    def test_unrelated_runtime_drift_refuses(self):
        (self.parent / "runtime-delta/data/text/strat.txt").write_bytes(b"drift")
        with self.assertRaisesRegex(ValueError, "payload moved or changed"):
            stage_almohads.stage(self.parent, self.output)
        self.assertFalse(self.output.exists())

    def test_extra_path_refuses(self):
        (self.parent / "unknown.txt").touch()
        with self.assertRaisesRegex(ValueError, "path set"):
            stage_almohads.stage(self.parent, self.output)
        self.assertFalse(self.output.exists())

    def test_inverse_refuses_changed_successor_metadata(self):
        stage_almohads.stage(self.parent, self.output)
        manifest = self.output / stage_a13.MANIFEST
        data = json.loads(manifest.read_bytes())
        data[stage_almohads.KEY]["rows"] = 3
        manifest.write_bytes(stage_a13.encode(data))
        restored = self.work / "restored"
        with self.assertRaisesRegex(ValueError, "successor manifest differs"):
            stage_almohads.stage(self.output, restored, inverse=True)
        self.assertFalse(restored.exists())

    def test_repeated_forward_refuses(self):
        stage_almohads.stage(self.parent, self.output)
        repeated = self.work / "repeated"
        with self.assertRaisesRegex(ValueError, "parent manifest differs"):
            stage_almohads.stage(self.output, repeated)
        self.assertFalse(repeated.exists())

    @unittest.skipUnless(os.environ.get("DLVA_PLAYABLE_TEST_ROOT"), "Set the hydrated source root")
    def test_explicit_build_command(self):
        root = Path(os.environ["DLVA_PLAYABLE_TEST_ROOT"]).resolve()
        report = subprocess.check_output(
            [sys.executable, "-B", str(build_playable.__file__), "--root", str(root),
             "--output-new", str(self.output), "--almohad-compat"], text=True)
        self.assertEqual(json.loads(report)["projection"], stage_almohads.ID)
        self.check_projection()


if __name__ == "__main__":
    unittest.main()
