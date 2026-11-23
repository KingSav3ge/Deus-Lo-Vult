"""Exact scenario, ownership, and runtime-export controls for Granada #778."""

import contextlib
import copy
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import stage
from receiver_prague_contract_v3 import inspect_current_scene


SECTION = re.compile(rb"(?m)^faction[ \t]+([a-z0-9_]+)[ \t]*,")
FIXTURE_ROOT = "DLVA_GRANADA_REVIEW_ROOT"


class GranadaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ[FIXTURE_ROOT]).resolve(strict=True)
        cls.body = (cls.root / stage.opening_sovereign.PROVIDER).read_bytes()
        cls.staged, cls.proof = stage.stage(cls.root, scenario=stage.SCENARIO)
        cls.crosswalk = json.loads((cls.root / stage.CROSSWALK).read_bytes())
        cls.edu = (cls.root / stage.EDU).read_bytes()
        cls.ids = {match[1].decode() for match in SECTION.finditer(cls.body)}
        cls.edu_names = {match[1].strip().decode("cp1252") for match in
                         re.finditer(rb"(?m)^type[ \t]+([^\r\n]+)", cls.edu)}
        cls.mapping = json.loads((cls.root / "Ascendance_AI/canonical_mapping.json").read_bytes())
        cls.profiles = json.loads((cls.root / "Ascendance_AI/personalities.json").read_bytes())
        cls.ai = (cls.root / "authoring/current-source36/data/descr_campaign_ai_db_ex.xml").read_bytes()

    def inspect(self, scene, crosswalk):
        return inspect_current_scene(scene, self.ids, "slave", self.edu_names, crosswalk,
                                     self.mapping, self.profiles, self.ai)

    def command(self, *args):
        return subprocess.run([sys.executable, "-B", stage.__file__, "--root", str(self.root), *args],
                              capture_output=True, text=True)

    def test_exact_moved_records_and_unrelated_bytes(self):
        a, b, c, d, e, f = stage.SOURCE.boundaries
        settlement, actor = self.body[c:d], self.body[e:f]
        self.assertEqual(self.staged.count(settlement), 1)
        self.assertEqual(self.staged.count(actor), 1)
        for block in (settlement, actor):
            offset = self.staged.index(block)
            self.assertEqual(list(SECTION.finditer(self.staged, 0, offset))[-1][1], b"almohads")
        self.assertEqual(self.staged.replace(settlement, b"", 1).replace(actor, b"", 1),
                         self.body.replace(settlement, b"", 1).replace(actor, b"", 1))
        self.assertEqual(stage.SOURCE.replay(self.staged, inverse=True), self.body)
        self.assertEqual((self.root / stage.CROSSWALK).read_bytes().count(b'"region": "Granada_Province"'), 1)
        granada = [row for row in self.crosswalk if row["index"] == 778]
        self.assertEqual([(r["region"], r["owner"], r["active"], r["city_game_xy"]) for r in granada],
                         [("Granada_Province", "", True, [2350, 878])])

    def test_existing_consumer_counts_and_ownership(self):
        before, old_counts = self.inspect(self.body, self.crosswalk)
        after, new_counts = self.inspect(self.staged, self.crosswalk)
        self.assertEqual(old_counts, new_counts)
        self.assertEqual(tuple(new_counts[k] for k in
                              ("native_slots", "settlements", "character_headers", "unit_records")),
                         (93, 1613, 1616, 1628))
        for faction, change in (("almohads", 1), ("slave", -1)):
            self.assertEqual(after[faction]["starting_unit_counts"]["ME Peasants"],
                             before[faction]["starting_unit_counts"]["ME Peasants"] + change)
            for key in ("settlement_count", "character_headers", "starting_unit_records"):
                self.assertEqual(after[faction][key], before[faction][key] + change)
        self.assertIn("Granada_Province", after["almohads"]["settlement_regions"])
        self.assertNotIn("Granada_Province", after["slave"]["settlement_regions"])
        for k in self.ids - {"slave", "almohads"}:
            self.assertEqual(before[k], after[k])
        peasants = re.search(rb"(?ms)^type\s+ME Peasants\s*?\r?\n(.*?)(?=^type\s+)", self.edu)[1]
        allowed = re.search(rb"(?m)^ownership[ \t]+([^\r\n]+)", peasants)[1].decode()
        self.assertIn("almohads", allowed.split(", "))
        self.assertNotRegex((self.root / stage.SCRIPT).read_text(), r"\b(?:Granada|Jalaf)\b")

    def test_crosswalk_conflict_refused_by_existing_consumer(self):
        edited = copy.deepcopy(self.crosswalk)
        next(row for row in edited if row["index"] == 778)["owner"] = "slave"
        with self.assertRaisesRegex(ValueError, "Nonblank crosswalk owner epoch differs"):
            self.inspect(self.staged, edited)

    def test_protected_source_drift_refuses(self):
        original = Path.read_bytes

        def drift(path):
            result = original(path)
            return result + b" " if path == self.root / stage.CROSSWALK else result

        with patch.object(Path, "read_bytes", drift):
            with self.assertRaisesRegex(ValueError, stage.CROSSWALK):
                stage.stage(self.root, scenario=stage.SCENARIO)

    def test_stock_export_requires_explicit_campaigns_pin_and_preserves_inverse(self):
        bodies = {p: (self.root / p).read_bytes() for p in
                  (stage.TARGET_MAP, stage.opening_sovereign.PROVIDER, stage.opening_sovereign.COMPONENT)}
        path, default, _ = stage.render_opening_delta(bodies)
        new_path, exported, route = stage.render_opening_delta(
            bodies, campaigns_scene=self.staged, campaigns_pin=self.proof["campaigns_scene_pin"],
            opening_reference=stage.OPENING_REFERENCE)
        self.assertEqual(path, new_path)
        self.assertEqual(route["campaigns_opening_reference"], "1180-06-14")
        self.assertEqual(stage.EXPORTED.replay(exported, inverse=True), default)
        self.assertEqual(stage.opening_sovereign.fingerprint(exported), self.proof["exported_scene_pin"])
        with self.assertRaises(ValueError):
            stage.render_opening_delta(bodies, campaigns_scene=self.staged)
        with self.assertRaisesRegex(ValueError, "selected scene preimage"):
            stage.opening_sovereign.regenerate(
                self.staged, json.loads(bodies[stage.opening_sovereign.COMPONENT]))
        with self.assertRaises(ValueError):
            stage.render_opening_delta(bodies, campaigns_scene=self.staged,
                                       campaigns_pin=stage.opening_sovereign.fingerprint(self.body),
                                       opening_reference=stage.OPENING_REFERENCE)

    def test_receiver_export_binds_the_exact_scene_to_the_stock_builder(self):
        with TemporaryDirectory() as scratch:
            output = Path(scratch) / "receiver"
            argv = [stage.__file__, "--root", str(self.root), "--scenario", stage.SCENARIO,
                    "--export-new", str(output)]
            route = self.proof["runtime_target"]
            binding = {"runtime_target": route, "built_postimage": self.proof["exported_scene_pin"],
                       "staged_provider": f"runtime-delta/{route}"}
            stdout = io.StringIO()
            with patch.object(sys, "argv", argv), patch.object(
                    stage, "build", return_value={"runtime_delta": binding}) as build:
                with contextlib.redirect_stdout(stdout):
                    stage.main()
            build.assert_called_once_with(
                self.root, output, campaigns_scene=self.staged,
                campaigns_pin=self.proof["campaigns_scene_pin"],
                opening_reference=stage.OPENING_REFERENCE,
            )
            self.assertEqual(json.loads(stdout.getvalue())["mode"], "export")

    def test_receiver_export_refuses_wrong_and_mixed_modes(self):
        with TemporaryDirectory() as scratch:
            output = Path(scratch) / "receiver"
            for options in (
                ("--scenario", "Ascendance_Editing"),
                ("--scenario", stage.SCENARIO, "--output-new", str(output / "scene.txt")),
                ("--scenario", stage.SCENARIO, "--restore-from", str(output / "inverse.txt")),
            ):
                with self.subTest(options=options):
                    result = self.command("--export-new", str(output), *options)
                    self.assertEqual(result.returncode, 2, result.stdout)
                    self.assertFalse(output.exists())

    def test_wrong_routes_leave_output_absent(self):
        with TemporaryDirectory() as scratch:
            output = Path(scratch) / "scene.txt"
            for option in ((), ("--scenario", "Ascendance_Editing"),
                           ("--scenario", "imperial-winter-1180")):
                with self.subTest(option=option):
                    result = self.command(*option, "--output-new", str(output))
                    self.assertEqual(result.returncode, 2, result.stdout)
                    self.assertFalse(output.exists())

    def test_write_readback_inverse_and_existing_file_refusal(self):
        with TemporaryDirectory() as scratch:
            output = Path(scratch) / "forward.txt"
            restored = Path(scratch) / "inverse.txt"
            args = ("--scenario", stage.SCENARIO, "--output-new", str(output))
            result = self.command(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(output.read_bytes(), self.staged)
            self.assertEqual(json.loads(result.stdout)["campaigns_scene_pin"], self.proof["campaigns_scene_pin"])
            self.assertEqual(self.command(*args).returncode, 2)
            result = self.command("--scenario", stage.SCENARIO, "--restore-from", str(output),
                                  "--output-new", str(restored))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(restored.read_bytes(), self.body)
            self.assertEqual(output.read_bytes(), self.staged)

    def test_rejects_tampered_or_wrong_layer_bytes(self):
        changed = b" " + self.body[1:]
        with self.assertRaisesRegex(ValueError, "scene preimage"):
            stage.SOURCE.replay(changed)
        with self.assertRaisesRegex(ValueError, "scene preimage"):
            stage.SOURCE.replay(self.body, inverse=True)
        with self.assertRaisesRegex(ValueError, "scene preimage"):
            stage.EXPORTED.replay(self.body)


if __name__ == "__main__":
    unittest.main()
