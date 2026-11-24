"""Exact Main receiver, independent legacy comparison and default-export controls."""

import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import replay


LEGACY = "f1f8eaf7da8433f71e83235537598c4122d65967"
GRANADA = "integration/granada778-opening-transfer-v1/stage.py"
PAIR = "integration/iberia-paired-opening-v1/receiver.py"
VITORIA = "integration/vitoria849-imperial-opt-in-v1/scene.py"
EXPORT = "tools/export_current_authoring_source.py"
AUTH = "tools/current_authoring.py"
TERRAIN = "data/world/maps/base/map_ground_types.tga"
TERRAIN_RECIPE = "integration/iberia-phase1-guadalcanal-ground-v1/replay.py"


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Path(os.environ["DLVA_IBERIA_REPO"])
        cls.inputs = replay.read_inputs(cls.repo)
        cls.main_scene = cls.inputs[replay.SCENE]

    def test_exact_candidate_and_full_inverse_using_main_receiver(self):
        actual, receipt = replay.review(self.inputs, scenario=replay.SCENARIO)
        self.assertEqual(replay.fingerprint(actual), replay.FINAL)
        self.assertEqual(replay.replay(actual, inverse=True), self.main_scene)
        self.assertEqual([x["after"] for x in receipt["steps"]], [replay.GRANADA, replay.PAIR, replay.FINAL])
        self.assertIs(receipt["native_qualified"], False)

    @unittest.skipUnless(os.environ.get("DLVA_IBERIA_VERIFY_LEGACY") == "1",
                         "Enable the separate legacy Git provenance witness")
    def test_legacy_recipes_commute_with_two_main_key_translations(self):
        paths = (GRANADA, PAIR, VITORIA, EXPORT, AUTH, "tools/opening_sovereign.py", replay.RECEIVER)
        with TemporaryDirectory(prefix="dlva-iberia-old-code-witness-") as work:
            root = Path(work)
            for path in paths:
                file = root / path
                file.parent.mkdir(exist_ok=True, parents=True)
                file.write_bytes(replay.git_read(self.repo, path, LEGACY))
            scripts = [runpy.run_path(str(root / path)) for path in (GRANADA, PAIR, VITORIA)]
            legacy_replay = (scripts[0]["SOURCE"].replay, scripts[1]["replay"], scripts[2]["replay"])
            old = replay.git_read(self.repo, replay.SCENE, LEGACY)
            self.assertEqual(replay.fingerprint(old),
                             (536290, "afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22"))

            def translate(body):
                for needle, amended in ((b'\n\tslave\n\ttarascans', b'\n\tindependents\n\ttarascans'),
                                        (b'\nfaction slave,', b'\nfaction independents,')):
                    self.assertEqual(body.count(needle), 1)
                    body = body.replace(needle, amended, 1)
                return body

            self.assertEqual(translate(old), self.main_scene)
            current = self.main_scene
            for prior, selected in zip(legacy_replay, replay.STEPS):
                old = prior(old)
                current = selected.replay(current)
                self.assertEqual(translate(old), current)

    def test_exact_handling_of_residents_and_unrelated_controls(self):
        actual = replay.replay(self.main_scene)

        def selected_actor(body, coords):
            hits = re.findall(rb"(?m)^character[^\n]+x " + coords + rb"[^\n]*\narmy\n(?:unit[^\n]+\n)+", body)
            self.assertEqual(len(hits), 1)
            return hits[0]

        for xy in (b"2350, y 878", b"2340, y 977", b"2323, y 810", b"2387, y 919", b"2662, y 951"):
            self.assertEqual(selected_actor(actual, xy), selected_actor(self.main_scene, xy))
        for xy, old, new in ((b"2368, y 872", b"sub_faction almohads, A_id,", b"Miswar,"),
                             (b"2339, y 870", b"sub_faction almohads, Aban,", b"Aban,")):
            self.assertEqual(selected_actor(actual, xy), selected_actor(self.main_scene, xy).replace(old, new, 1))
        self.assertIn(b"Adrianos, named character", selected_actor(actual, b"2662, y 951"))
        self.assertNotIn(b"Manouil Komnenos", actual)
        self.assertNotIn(b"ME Town Militia", selected_actor(actual, b"2339, y 870"))

    def test_vitoria_expectation_refuses_other_preimages_and_leaves_crosswalk_exact(self):
        before_crosswalk = self.inputs[replay.CROSSWALK]
        read = replay.owner_rows(self.inputs)
        actual = replay.replay(self.main_scene)
        with self.assertRaisesRegex(ValueError, "Nonblank crosswalk"):
            read(actual)
        seats, _ = read(actual, vitoria=True)
        self.assertIn("Vitoria_Province", seats["navarre"]["settlement_regions"])
        with self.assertRaisesRegex(ValueError, "Vitoria expectation receiver"):
            read(self.main_scene, vitoria=True)
        crosswalk = json.loads(before_crosswalk)
        next(row for row in crosswalk if row["index"] == 849)["owner"] = "navarre"
        altered = {**self.inputs, replay.CROSSWALK: json.dumps(crosswalk).encode()}
        with self.assertRaisesRegex(ValueError, replay.CROSSWALK):
            replay.owner_rows(altered)
        self.assertEqual(self.inputs[replay.CROSSWALK], replay.git_read(self.repo, replay.CROSSWALK))
        self.assertEqual(replay.fingerprint(before_crosswalk), replay.INPUTS[replay.CROSSWALK])

    def test_wrong_input_order_scenario_actor_drift_and_repeat_refuse(self):
        first, pair, last = replay.STEPS
        with self.assertRaisesRegex(ValueError, "Málaga–Almería preimage"):
            pair.replay(self.main_scene)
        with self.assertRaisesRegex(ValueError, "Vitoria preimage"):
            last.replay(first.replay(self.main_scene))
        with self.assertRaisesRegex(ValueError, "Imperial Summer 1180"):
            replay.review(self.inputs, scenario="Ascendance_Editing")
        for body in (replay.replay(self.main_scene),
                     self.main_scene.replace(b"x 2339, y 870", b"x 2340, y 870", 1),
                     self.main_scene.replace(b"faction independents,", b"faction slave,", 1)):
            with self.assertRaisesRegex(ValueError, "Granada preimage"):
                replay.replay(body)
        with self.assertRaisesRegex(ValueError, "Vitoria preimage"):
            replay.replay(self.main_scene, inverse=True)

    def test_mismatched_selected_name_pool_and_roster_refused(self):
        wrong_name_pool = self.inputs[replay.NAMES].replace(b"\tMiswar", b"\tMiswaz", 1)
        self.assertNotEqual(wrong_name_pool, self.inputs[replay.NAMES])
        for path, body in ((replay.NAMES, wrong_name_pool),
                           (replay.ROSTER, self.inputs[replay.ROSTER].replace(b"independents", b"slave", 1))):
            with self.assertRaisesRegex(ValueError, re.escape(path)):
                replay.owner_rows({**self.inputs, path: body})

    def test_default_export_keeps_main_scene_and_real_terrain_route(self):
        terrain_path = os.environ.get("DLVA_IBERIA_TERRAIN")
        if terrain_path is None:
            self.skipTest("Provide a hydrated Main terrain body for the real route control")
        terrain = Path(terrain_path).read_bytes()
        profile_terrain = replay.PROFILE + TERRAIN
        self.assertEqual(replay.fingerprint(terrain),
                         (62861661, "3b008c4ad368fc80cfa67d5377d9a5925c835244f99004591423728de92f80be"))
        manifest = json.loads(replay.git_read(self.repo, "reports/source36-sync/AUTHORING-INPUTS.json"))
        manifest_scene = manifest["files"][replay.IMPERIAL]
        self.assertEqual((manifest_scene["repository_path"], manifest_scene["bytes"], manifest_scene["sha256"]),
                         (replay.SCENE, *replay.BASELINE))
        with TemporaryDirectory(prefix="dlva-iberia-main-code-witness-") as work:
            root = Path(work)
            for path in (EXPORT, AUTH, TERRAIN_RECIPE):
                file = root / path
                file.parent.mkdir(exist_ok=True, parents=True)
                file.write_bytes(replay.git_read(self.repo, path))
            # Execute the actual Main terrain route. The fenced transaction passes no scene override.
            sys.path.insert(0, str(root / "tools"))
            try:
                exporter = runpy.run_path(str(root / EXPORT))
                inputs = {profile_terrain: terrain, replay.SCENE: self.main_scene}
                before = exporter["render_terrain_delta"](root, inputs, manifest)
                replay.review(self.inputs, scenario=replay.SCENARIO)
                after = exporter["render_terrain_delta"](root, inputs, manifest)
                self.assertEqual(before, after)
                self.assertEqual(after[1]["staged_provider"], f"runtime-delta/{TERRAIN}")
                self.assertEqual(replay.fingerprint(after[0]),
                                 (62861661, "da124766f480222f769ef63ccf4b911936acf7beb689e6a9c9328034a7640795"))
                self.assertEqual(inputs[replay.SCENE], self.main_scene)
            finally:
                sys.path.remove(str(root / "tools"))
                sys.modules.pop("current_authoring", None)

    def test_cli_receipt_only_and_no_wrong_scenario(self):
        cmd = [sys.executable, "-B", replay.__file__, "--repo", str(self.repo)]
        with TemporaryDirectory(prefix="dlva-iberia-receipt-only-") as work:
            test = subprocess.run([*cmd, "--scenario", replay.SCENARIO], check=True, capture_output=True, cwd=work)
            self.assertEqual(json.loads(test.stdout)["after"], list(replay.FINAL))
            refusal = subprocess.run([*cmd, "--scenario", "Ascendance_Editing"], capture_output=True, cwd=work)
            self.assertEqual(refusal.returncode, 2)
            self.assertEqual(list(Path(work).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
