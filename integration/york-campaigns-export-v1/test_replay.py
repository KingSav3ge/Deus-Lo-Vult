"""Verify the opt-in York replay using exact local source and London inputs."""

import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import replay


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["DLVA_YORK_EXACT_ROOT"]).resolve()
        cls.contract = json.loads(replay.PINS.read_bytes())
        cls.bodies = {
            name: replay.read_pinned(cls.root, name, expected)
            for name, expected in cls.contract["input_pins"].items()
        }
        cls.scene = cls.bodies[cls.contract["scene"]]
        cls.london_dir = cls.root / "integration/installed-replay-20261122-0655"
        cls.london = Path(os.environ["DLVA_LONDON_0655_PREIMAGE"]).read_bytes()

    def command(self, *args):
        return subprocess.run([sys.executable, "-I", "-B", replay.__file__, str(self.root), *map(str, args)],
                              capture_output=True, text=True, check=False)

    def test_exact_scratch_output_and_readback(self):
        with TemporaryDirectory() as temp:
            scratch = Path(temp) / "proof"
            dry = self.command()
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertFalse(scratch.exists())
            staged = self.command("--output-new", scratch)
            self.assertEqual(staged.returncode, 0, staged.stderr)
            receipt = json.loads((scratch / "OUTPUT-PINS.json").read_bytes())
            self.assertEqual(receipt, json.loads(staged.stdout))
            self.assertEqual(receipt, json.loads(dry.stdout))
            self.assertEqual({p.name for p in scratch.iterdir()}, {"OUTPUT-PINS.json", *receipt["output_pins"]})
            self.assertEqual({name: replay.pin((scratch / name).read_bytes()) for name in receipt["output_pins"]},
                             self.contract["outputs"])
            self.assertEqual(self.command("--output-new", scratch).returncode, 2)
            self.assertEqual(receipt, json.loads((scratch / "OUTPUT-PINS.json").read_bytes()))

    def test_default_exporter_and_precise_sovereign_inverse(self):
        exporter = replay.load_exporter(self.bodies)
        default_before = exporter.render_opening_delta(self.bodies)
        combined, receipt = replay.compose(self.bodies, self.contract)
        self.assertEqual(exporter.render_opening_delta(self.bodies), default_before)
        default_body = default_before[1]
        self.assertEqual(replay.pin(default_body), self.contract["default_sovereign"])
        york = combined["york-only.scene"]
        both = combined["york-and-sovereign.scene"]
        component = json.loads(self.bodies[replay.SOVEREIGN])
        sovereign = exporter.opening_sovereign
        route = receipt["exporter_route"]
        self.assertEqual(sovereign.reverse(both, component, source_pin=route["composition_input"],
                                           result_pin=route["built_postimage"]), york)
        same_army = replay.ROGER + replay.PEASANTS
        at = default_body.index(same_army + replay.PEASANTS + b"\n") + len(same_army)
        self.assertEqual(both, default_body[:at] + replay.MILITIA + default_body[at + len(replay.PEASANTS):])
        plain_start, plain_stop, _ = sovereign.carrier(default_body, component["locator"])
        both_start, both_stop, _ = sovereign.carrier(both, component["locator"])
        self.assertEqual(default_body[plain_start:plain_stop], both[both_start:both_stop])
        self.assertEqual(york[:replay.OFFSET] + replay.PEASANTS + york[replay.OFFSET + len(replay.MILITIA):], self.scene)

    def test_stale_scene_and_mistargeted_first_company_refused(self):
        before = self.contract["input_pins"][self.contract["scene"]]
        after = self.contract["outputs"]["york-only.scene"]
        previous = replay.york_scene(self.scene, before, after)
        with self.assertRaisesRegex(ValueError, "Exact canonical Imperial scene input differs"):
            replay.york_scene(previous, before, after)
        old = replay.ROGER + replay.PEASANTS + replay.PEASANTS
        wrong = replay.ROGER + replay.MILITIA + replay.PEASANTS
        mistargeted = self.scene.replace(old, wrong, 1)
        with self.assertRaisesRegex(ValueError, "second-company anchor differs"):
            replay.york_scene(mistargeted, replay.pin(mistargeted), after)

    def test_existing_hook_refuses_wrong_sovereign(self):
        exporter = replay.load_exporter(self.bodies)
        component = json.loads(self.bodies[replay.SOVEREIGN])
        start, stop, _ = exporter.opening_sovereign.carrier(self.scene, component["locator"])
        wrong = self.scene[:start] + self.scene[start:stop].replace(b"Adrianos", b"Adrianoz", 1) + self.scene[stop:]
        self.assertNotEqual(wrong, self.scene)
        with self.assertRaisesRegex(ValueError, "actor or army span conflicts"):
            exporter.render_opening_delta(self.bodies, campaigns_scene=wrong,
                                          campaigns_pin=exporter.current_authoring.pin(wrong),
                                          opening_reference=self.contract["opening_reference"])

    def test_london_runtime_replay_and_rouen_unchanged(self):
        replay_files = self.contract["regression_london_pins"]
        for name, expected in replay_files.items():
            replay.read_pinned(self.root, name, expected)
        spec = json.loads((self.london_dir / "REPLAY.json").read_bytes())
        london = next(stage for stage in spec["stages"] if stage["id"] == "london")["files"][0]
        splice = runpy.run_path(str(self.london_dir / "replay.py"))["splice"]
        self.assertEqual(replay.pin(self.london), london["pre"])
        cooked = splice(self.london, london)
        self.assertEqual(replay.pin(cooked), london["post"])
        self.assertEqual(splice(cooked, london, inverse=True), self.london)
        rouen = (b"character\tHenry, general, male, age 30, x 2358, y 1091\narmy\n"
                 + replay.PEASANTS + replay.MILITIA + b"\n")
        self.assertEqual(self.london.count(rouen), 1)
        self.assertEqual(cooked.count(rouen), 1)
        combined, _ = replay.compose(self.bodies, self.contract)
        for scene in (self.scene, *combined.values()):
            with self.assertRaises(ValueError):
                splice(scene, london)
        for name, expected in replay_files.items():
            replay.read_pinned(self.root, name, expected)

    def test_output_inside_source_is_refused_and_inputs_rehash(self):
        dest = self.root / "refused-york-output"
        self.assertFalse(dest.exists())
        rejected = self.command("--output-new", dest)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("disjoint", rejected.stderr)
        self.assertFalse(dest.exists())
        for name, expected in self.contract["input_pins"].items():
            replay.read_pinned(self.root, name, expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
