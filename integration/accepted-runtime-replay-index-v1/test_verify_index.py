"""Test published source bindings and replay order against tiny synthetic files."""

import copy
import json
import os
from pathlib import Path
import tempfile
import unittest

import verify_index as v

ROOT = Path(os.environ.get("DLVA_REPLAY_INDEX_REPO", v.HERE.parents[1])).resolve()
DOCUMENT = json.loads((v.HERE / "INDEX.json").read_bytes())


class SourceTests(unittest.TestCase):
    def test_published_model_is_reproduced_and_has_only_accepted_steps(self):
        model, guards = v.read_index(ROOT)
        self.assertEqual(model, DOCUMENT["model"])
        runtime = model["accepted_runtime"]
        self.assertEqual(runtime["order"], ["ouche", "norwich", "ireland", "wenlock", "exeter"])
        self.assertEqual(set(guards), set(v.ORDER))
        self.assertEqual(runtime["stages"]["exeter"]["guard"]["profile"], "msi")
        self.assertEqual(runtime["stages"]["norwich"]["guard"]["profile"], "msi-post-ouche")
        self.assertEqual(guards["norwich"][0][v.GROUND], runtime["checkpoints"]["ouche"][v.GROUND])
        self.assertEqual(len(guards["norwich"][0]), 47)
        self.assertEqual(set(runtime["separable_art_endpoints"]["novgorod-art"]["paths"]), v.NOVGOROD_ART)
        terminal = runtime["checkpoints"]["exeter"]
        self.assertEqual(set(terminal), {v.GROUND, v.SCENE} | v.IRELAND_ART)
        self.assertEqual(terminal[v.GROUND]["sha256"],
                         "338767c7abc0f5cc352c6cfd96acf880472edba98f8b4b0261c3450fc3e84772")
        self.assertEqual(terminal[v.SCENE]["sha256"],
                         "43f6dc4cf0c5208ab979e20c8cfed722f3ad9b8cb5a6f0c4d6a8080e5cf6b6eb")

    def test_legacy_pins_are_a_different_lineage(self):
        model, _ = v.read_index(ROOT)
        legacy = model["legacy_selected_authoring"]
        terminal = model["accepted_runtime"]["checkpoints"]["exeter"]
        self.assertNotEqual(legacy["scene"]["sha256"], terminal[v.SCENE]["sha256"])
        self.assertNotEqual(legacy["ground"]["sha256"], terminal[v.GROUND]["sha256"])
        self.assertNotEqual(legacy["separate_guadalcanal_delta"]["sha256"], terminal[v.GROUND]["sha256"])
        self.assertEqual(legacy["ireland_fe48_outputs_selected"], [])
        self.assertFalse(legacy["composed_scene_pin_available"])

    def test_extra_packet_and_stale_source_body_are_refused(self):
        pins = DOCUMENT["source_pins"]
        with self.assertRaisesRegex(ValueError, "allowlist differs"):
            v.load_sources(ROOT, {**pins, "integration/extra/PINS.json": {"bytes": 1, "sha256": "0" * 64}})
        with tempfile.TemporaryDirectory(prefix="replay-index-source-") as temp:
            staging = Path(temp).resolve()
            for relative in pins:
                target = staging / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / relative).read_bytes())
            target = staging / v.packet_path("exeter", "NATIVE-ACCEPTED.json")
            raw = target.read_bytes()
            target.write_bytes(b" " + raw[1:])
            with self.assertRaisesRegex(ValueError, "Source packet differs"):
                v.load_sources(staging, pins)


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="replay-index-receiver-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.model = copy.deepcopy(DOCUMENT["model"])
        self.points = self.model["accepted_runtime"]["checkpoints"]
        self.payloads = {}
        for state in self.points.values():
            for path, expected in state.items():
                if expected is None:
                    continue
                raw = f"{path} at {expected['sha256']}".encode("ascii")
                state[path] = v.pin(raw)
                self.payloads[(path, state[path]["sha256"])] = raw
        self.checks = {step: ({}, {}) for step in v.ORDER}

    def seed(self, checkpoint):
        for relative, expected in self.points[checkpoint].items():
            file = self.root / relative
            if expected is None:
                if file.exists():
                    file.unlink()
                continue
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(self.payloads[(relative, expected["sha256"])])
        return self.root

    def test_known_points_and_exact_next_steps(self):
        for current in self.points:
            with self.subTest(current=current):
                result = v.verify_receiver(self.seed(current), self.model, self.checks, checkpoint=current)
                self.assertEqual(result["checked_files"], 6)
        for step in self.checks:
            with self.subTest(step=step):
                before = self.model["accepted_runtime"]["stages"][step]["from"]
                result = v.verify_receiver(self.seed(before), self.model, self.checks, step=step)
                self.assertTrue(result["published_packet_guard_required"])

    def test_composed_forward_and_inverse_follow_exact_checkpoints(self):
        runtime = self.model["accepted_runtime"]
        self.seed("post-comminges")
        for step, stage in runtime["stages"].items():
            v.verify_receiver(self.root, self.model, self.checks, step=step)
            for relative in stage["changes"]:
                target = self.root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                after = self.points[stage["to"]][relative]
                target.write_bytes(self.payloads[(relative, after["sha256"])])
            v.verify_receiver(self.root, self.model, self.checks, checkpoint=stage["to"])
        for stage in reversed(tuple(runtime["stages"].values())):
            for relative in stage["changes"]:
                before = self.points[stage["from"]][relative]
                target = self.root / relative
                if before is None:
                    target.unlink()
                else:
                    target.write_bytes(self.payloads[(relative, before["sha256"])])
            v.verify_receiver(self.root, self.model, self.checks, checkpoint=stage["from"])

    def test_norwich_requires_the_post_ouche_checkpoint(self):
        matched = v.verify_receiver(self.seed("ouche"), self.model, self.checks, step="norwich")
        self.assertEqual(matched["guard"]["profile"], "msi-post-ouche")
        with self.assertRaisesRegex(ValueError, "Stale checkpoint"):
            v.verify_receiver(self.seed("post-comminges"), self.model, self.checks, step="norwich")

    def test_novgorod_is_a_separate_four_file_readback_only(self):
        paths = self.model["accepted_runtime"]["separable_art_endpoints"]["novgorod-art"]["paths"]
        for relative in paths:
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = relative.encode("ascii")
            path.write_bytes(raw)
            paths[relative] = v.pin(raw)
        result = v.verify_receiver(self.root, self.model, self.checks, checkpoint="novgorod-art")
        self.assertEqual(result["checked_files"], 4)
        self.assertEqual(result["status"], "MATCHED_SEPARABLE_ART_ENDPOINT")
        self.assertFalse((self.root / v.SCENE).exists())
        with self.assertRaisesRegex(ValueError, "Unknown step"):
            v.verify_receiver(self.root, self.model, self.checks, step="novgorod-art")
        path.write_bytes(b"wrong art")
        with self.assertRaisesRegex(ValueError, "Stale checkpoint or provider"):
            v.verify_receiver(self.root, self.model, self.checks, checkpoint="novgorod-art")

    def test_exeter_before_wenlock_and_duplicate_exeter_are_refused(self):
        for current in ("ireland", "exeter"):
            with self.subTest(current=current):
                self.seed(current)
                with self.assertRaisesRegex(ValueError, "Stale checkpoint"):
                    v.verify_receiver(self.root, self.model, self.checks, step="exeter")

    def test_loose_picker_case_alias_refuses_vacancy(self):
        self.seed("norwich")
        path = self.root / v.FE48 / "symbol48_Ireland.tga"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"already occupied")
        with self.assertRaisesRegex(ValueError, "Expected a vacant loose destination"):
            v.verify_receiver(self.root, self.model, self.checks, step="ireland")

    def test_provider_and_mtime_controls_and_read_only_match(self):
        self.seed("ireland")
        rel = "data/world/maps/base/map_heights.hgt"
        file = self.root / rel
        file.write_bytes(b"synthetic signed height")
        expected = v.pin(file.read_bytes())
        stamp = file.stat()
        self.checks["wenlock"] = ({rel: expected}, {rel: stamp.st_mtime_ns - 1})
        with self.assertRaisesRegex(ValueError, "timestamp"):
            v.verify_receiver(self.root, self.model, self.checks, step="wenlock")
        self.checks["wenlock"] = ({rel: expected}, {rel: stamp.st_mtime_ns})
        snapshot = {p: (p.stat().st_mtime_ns, p.stat().st_ctime_ns) for p in self.root.rglob("*")}
        result = v.verify_receiver(self.root, self.model, self.checks, step="wenlock")
        self.assertEqual(result["checked_files"], 7)
        self.assertEqual(snapshot, {p: (p.stat().st_mtime_ns, p.stat().st_ctime_ns)
                                   for p in self.root.rglob("*")})
        file.write_bytes(b"different signed height")
        with self.assertRaisesRegex(ValueError, "Stale checkpoint or provider"):
            v.verify_receiver(self.root, self.model, self.checks, step="wenlock")


if __name__ == "__main__":
    unittest.main()
