"""Check the published continuation and read-only receiver gates."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import verify_index as v


ROOT = Path(os.environ.get("DLVA_REPLAY_INDEX_REPO", v.HERE.parents[1])).resolve()


class OpeningSourceTests(unittest.TestCase):
    def test_published_sources_join_in_exact_order(self):
        chain, providers = v.read_opening_chain(ROOT)
        self.assertEqual(chain["source_base"], "29811946fe0077ac0f00d870410513879d157ea0")
        self.assertEqual(chain["forward_order"], ["eberhard", "kendal", "chester"])
        self.assertEqual(chain["inverse_order"], ["chester", "kendal", "eberhard"])
        self.assertEqual(chain["checkpoints"]["chester"], {
            "bytes": 536931,
            "sha256": "4d2a75c8f1e8133412b0d13efa6d4b65b6259b3169f1d16c02eee92bdf549ece",
        })
        self.assertEqual(len(providers), 57)
        self.assertNotIn(v.SCENE, providers)

    def test_changed_manifest_and_changed_predecessor_refuse_first(self):
        with tempfile.TemporaryDirectory() as scratch:
            work = Path(scratch)
            for name in ("OPENING-CHAIN.json", "INDEX.json"):
                (work / name).write_bytes((v.HERE / name).read_bytes())
            for name, diagnostic in (
                ("INDEX.json", "Predecessor replay index differs"),
                ("OPENING-CHAIN.json", "Opening continuation manifest differs"),
            ):
                with self.subTest(name=name):
                    target = work / name
                    original = target.read_bytes()
                    target.write_bytes(original + b" ")
                    with patch.object(v, "HERE", work):
                        with self.assertRaisesRegex(ValueError, diagnostic):
                            v.read_opening_chain(ROOT)
                    target.write_bytes(original)

    def test_same_size_packet_drift_refuses(self):
        document = json.loads((v.HERE / "OPENING-CHAIN.json").read_bytes())
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch).resolve()
            for relative in document["source_pins"]:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / relative).read_bytes())
            relative = v.opening_path("chester", "replay.py")
            path = root / relative
            path.write_bytes(b"#" + path.read_bytes()[1:])
            with self.assertRaisesRegex(ValueError, "Source packet differs: .*chester"):
                v.load_sources(root, document["source_pins"], set(document["source_pins"]))

    def test_pin_conflict_and_stale_receipt_refuse(self):
        doc = json.loads((v.HERE / "OPENING-CHAIN.json").read_bytes())
        sources = {p: (ROOT / p).read_bytes() for p in doc["source_pins"]}
        model, checks = v.read_index(ROOT)
        exeter = model["accepted_runtime"]["checkpoints"]["exeter"][v.SCENE]
        exeter_providers = checks["exeter"][0]
        with self.assertRaisesRegex(ValueError, "provider conflict"):
            v.derive_opening(sources, exeter, {**exeter_providers, v.GROUND: v.pin(b"drift")})
        path = v.opening_path("chester", "NATIVE-ACCEPTED.json")
        receipt = json.loads(sources[path])
        receipt["baseline"] = receipt["tested_and_installed"]
        with self.assertRaisesRegex(ValueError, "native receipt disagrees"):
            v.derive_opening({**sources, path: json.dumps(receipt)}, exeter, exeter_providers)

    def test_actual_cli_default_and_opt_in(self):
        command = [sys.executable, "-B", str(v.HERE / "verify_index.py"), "--repo", str(ROOT)]
        for flags, status in (([], "INDEX_VERIFIED"), (["--opening-chain"], "OPENING_INDEX_VERIFIED")):
            with self.subTest(flags=flags):
                run = subprocess.run(command + flags, capture_output=True, text=True, check=True)
                self.assertEqual(json.loads(run.stdout)["status"], status)
        bad = subprocess.run(command + ["--opening-chain", "--next", "chester"],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)
        self.assertEqual(json.loads(bad.stdout)["status"], "REFUSED")


class OpeningReceiverTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.chain, original_providers = v.read_opening_chain(ROOT)
        self.scene = self.root / v.SCENE
        self.scene.parent.mkdir(parents=True)
        self.providers = {}
        for relative in original_providers:
            body = relative.encode("ascii")
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
            self.providers[relative] = v.pin(body)
        self.chain["checkpoints"] = {key: v.pin(key.encode("ascii")) for key in self.chain["checkpoints"]}

    def run_check(self, **options):
        return v.verify_opening_receiver(self.root, self.chain, self.providers, **options)

    def test_exact_checkpoints_and_next_order_leave_receiver_unchanged(self):
        for step, stage in self.chain["stages"].items():
            with self.subTest(step=step):
                previous = stage["from"]
                self.scene.write_bytes(previous.encode("ascii"))
                before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob("*") if p.is_file()}
                result = self.run_check(step=step)
                self.assertEqual(result["checkpoint"], previous)
                self.assertTrue(result["published_packet_guard_required"])
                self.assertEqual(result["checked_files"], 58)
                self.assertEqual({p: (p.read_bytes(), p.stat().st_mtime_ns) for p in before}, before)
        self.scene.write_bytes(b"chester")
        self.assertEqual(self.run_check(checkpoint="chester")["status"], "MATCHED_OPENING_CHECKPOINT")

    def test_refuses_jump_duplicate_and_legacy_selected_scene(self):
        for body, step in ((b"exeter", "chester"), (b"chester", "chester"),
                           (b"legacy selected authoring", "eberhard")):
            with self.subTest(body=body, step=step):
                self.scene.write_bytes(body)
                with self.assertRaisesRegex(ValueError, "Stale checkpoint or provider: .*descr_strat"):
                    self.run_check(step=step)

    def test_refuses_same_size_provider_drift_on_exact_scene(self):
        self.scene.write_bytes(b"kendal")
        ground = self.root / v.GROUND
        ground.write_bytes(b"x" + ground.read_bytes()[1:])
        with self.assertRaisesRegex(ValueError, "Stale checkpoint or provider: .*map_ground_types"):
            self.run_check(step="chester")

    def test_refuses_scene_change_during_provider_run(self):
        self.scene.write_bytes(b"kendal")
        original = v.match

        def after_provider_reads(root, expected, observed):
            original(root, expected, observed)
            if expected is self.providers:
                self.scene.write_bytes(b"chester")

        with patch.object(v, "match", side_effect=after_provider_reads):
            with self.assertRaisesRegex(ValueError, "Stale checkpoint or provider: .*descr_strat"):
                self.run_check(step="chester")
