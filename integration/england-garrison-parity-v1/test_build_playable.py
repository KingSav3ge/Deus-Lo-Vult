import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import build_playable
import stage_a13


def package(root):
    return {file.relative_to(root).as_posix(): file.read_bytes()
            for file in root.rglob("*") if file.is_file()}


@unittest.skipUnless(os.environ.get("DLVA_PLAYABLE_TEST_ROOT")
                     and os.environ.get("DLVA_GARRISON_A13_ROOT"),
                     "Set the hydrated checkout and exact historical A13 package roots")
class PlayableSelectionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(os.environ["DLVA_PLAYABLE_TEST_ROOT"]).resolve()
        self.parent = Path(os.environ["DLVA_GARRISON_A13_ROOT"]).resolve()
        self.work = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.output = self.work / "playable"

    def test_documented_command_does_not_need_a_prebuilt_package(self):
        script = Path(build_playable.__file__)
        result = subprocess.check_output(
            [sys.executable, "-B", str(script), "--root", str(self.root),
             "--output-new", str(self.output)], text=True)
        head = subprocess.check_output(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"], text=True).strip()
        self.assertEqual(json.loads(result),
                         {"projection": stage_a13.ID, "source_git_head": head})

        files = package(self.output)
        before = package(self.parent)
        self.assertEqual(files.keys(), before.keys())
        self.assertEqual(len(files), 10)
        scene = "runtime-delta/" + stage_a13.SCENE
        self.assertEqual({name for name in files if files[name] != before[name]},
                         {scene, stage_a13.MANIFEST})
        self.assertEqual(stage_a13.replay.pin(files[stage_a13.MANIFEST]), stage_a13.SUCCESSOR_PIN)
        self.assertEqual(stage_a13.replay.pin(files[scene]), stage_a13.replay.PINS["quarterly"][1])
        restored = self.work / "restored"
        stage_a13.stage(self.output, restored, inverse=True)
        self.assertEqual(package(restored), before)

    def test_existing_output_refused(self):
        self.output.mkdir()
        marker = self.output / "old-output.txt"
        marker.write_bytes(b"keep")
        with self.assertRaisesRegex(ValueError, "fresh output"):
            build_playable.build(self.root, self.output)
        self.assertEqual(package(self.output), {"old-output.txt": b"keep"})

    def test_checkout_subdirectory_refused(self):
        with self.assertRaisesRegex(ValueError, "root of the DLVA checkout"):
            build_playable.build(self.root / "integration", self.output)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
