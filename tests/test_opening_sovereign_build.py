"""Regression tests for the active authoring exporter and its scene composition."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(os.environ.get("DLVA_CURRENT_ROOT", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / "tools"))

import export_current_authoring_source as export
import opening_sovereign as sovereign


class OpeningSovereignBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bodies = {name: (ROOT / name).read_bytes() for name in
                      (sovereign.COMPONENT, sovereign.PROVIDER, export.TARGET_MAP)}
        cls.component = json.loads(cls.bodies[sovereign.COMPONENT])
        cls.scene = cls.bodies[sovereign.PROVIDER]

    def compose(self, scene, pin=None):
        return export.render_opening_delta(self.bodies, campaigns_scene=scene,
                    campaigns_pin=pin or sovereign.fingerprint(scene),
                    opening_reference="1180-04-14-Julian")

    def test_default_target_matches_native_hotfix_exactly_and_roundtrips(self):
        target, result, route = export.render_opening_delta(self.bodies)
        self.assertEqual(target, f"runtime-delta/{sovereign.TARGET}")
        self.assertEqual(len(result), 536298)
        self.assertEqual(hashlib.sha256(result).hexdigest(),
                         "05923d70db2c455d5b973ba5fc5a87b7862d032773112f26aacfaeb6f1287f22")
        self.assertEqual(route["built_postimage"], route["reported_installed_preimage"])
        self.assertEqual(sovereign.reverse(result, self.component), self.scene)

    def test_regenerated_body_is_new_and_will_not_be_overwritten_by_base_export(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "first"
            second = root / "second"
            receipt = export.build(ROOT, first)
            route = receipt["runtime_delta"]
            file = first / route["staged_provider"]
            self.assertEqual(file.read_bytes(), sovereign.regenerate(self.scene, self.component))
            self.assertEqual((first / sovereign.PROVIDER).read_bytes(), self.scene)
            self.assertFalse((first / sovereign.TARGET).exists())
            # Regenerating from the first export must select the authoritative layer again.
            rebuilt = export.build(first, second)
            self.assertEqual(rebuilt["runtime_delta"], route)
            terrain = receipt["terrain_delta"]
            terrain_path = f"runtime-delta/{export.TERRAIN_TARGET}"
            self.assertEqual(terrain["staged_provider"], terrain_path)
            self.assertEqual(terrain["retained_source_provider"], export.TERRAIN_PROVIDER)
            self.assertEqual(terrain["composition_input"], {
                "bytes": 62861661,
                "sha256": "3b008c4ad368fc80cfa67d5377d9a5925c835244f99004591423728de92f80be",
            })
            self.assertEqual(terrain["built_postimage"], {
                "bytes": 62861661,
                "sha256": "da124766f480222f769ef63ccf4b911936acf7beb689e6a9c9328034a7640795",
            })
            for output in (first, second):
                self.assertEqual(export.current_authoring.pin((output / terrain_path).read_bytes()),
                                 terrain["built_postimage"])
                self.assertEqual(export.current_authoring.pin((output / export.TERRAIN_PROVIDER).read_bytes()),
                                 terrain["composition_input"])
                self.assertFalse((output / export.TERRAIN_TARGET).exists())
            self.assertEqual(rebuilt["terrain_delta"], terrain)
            authoring = export.current_authoring
            descriptor = Path(authoring.PROFILE) / authoring.ARTWORK_DESCRIPTOR
            for output in (first, second):
                self.assertEqual(authoring.pin((output / descriptor).read_bytes())["sha256"],
                                 "a44550e5876af8bdbb494c21ecf960adbf232767f76fa0dce73d7674af8aee53")
                self.assertTrue(all(not (output / authoring.PROFILE / name).exists()
                                    for name in authoring.ARTWORK_SIDECARS))
            self.assertEqual(
                {p.relative_to(first).as_posix() for p in (first / "runtime-delta").rglob("*") if p.is_file()},
                {route["staged_provider"], terrain_path},
            )
            self.assertEqual((second / route["staged_provider"]).read_bytes(), file.read_bytes())
            with self.assertRaisesRegex(ValueError, "Fresh output"):
                export.build(ROOT, first)
            self.assertEqual(file.read_bytes(), (second / route["staged_provider"]).read_bytes())

    def test_existing_hotfix_is_idempotent_on_a_pinned_campaigns_input(self):
        _, after, _ = export.render_opening_delta(self.bodies)
        _, output, receipt = self.compose(after)
        self.assertEqual(output, after)
        self.assertTrue(receipt["unchanged_when_already_composed"])

    def test_disjoint_campaigns_edit_commutes_and_reverses(self):
        # A review-only edit before the carrier intentionally moves its byte offset.
        old = b"start_date\t1180 summer"
        if old not in self.scene:
            old = b"start_date 1180 summer"
        self.assertEqual(self.scene.count(old), 1)
        england = b"Henry of_Normandy, named character, male, leader, age 47, x 2330, y 1127"
        self.assertEqual(self.scene.count(england), 1)

        def edit(raw):
            return raw.replace(old, b"start_date  1180 summer", 1).replace(
                england, england.replace(b"age 47", b"age 48"), 1)

        changed = edit(self.scene)
        self.assertNotEqual(changed, self.scene)
        _, fixed, _ = export.render_opening_delta(self.bodies)
        _, combined, receipt = self.compose(changed)
        self.assertEqual(combined, edit(fixed))
        self.assertEqual(sovereign.reverse(combined, self.component,
                         source_pin=receipt["composition_input"], result_pin=receipt["built_postimage"]),
                         changed)
        self.assertEqual(self.compose(edit(fixed))[1], combined)

    def test_campaigns_require_exact_scene_pin_and_reviewed_opening(self):
        with self.assertRaisesRegex(ValueError, "approved input pin"):
            self.compose(self.scene, {"bytes": 0, "sha256": "0" * 64})
        with self.assertRaisesRegex(ValueError, "required together"):
            export.render_opening_delta(self.bodies, campaigns_scene=self.scene)
        with self.assertRaisesRegex(ValueError, "outside the reviewed"):
            export.render_opening_delta(self.bodies, campaigns_scene=self.scene,
                        campaigns_pin=sovereign.fingerprint(self.scene), opening_reference="1181-01-01")
        with self.assertRaisesRegex(ValueError, "not been reviewed for this native opening"):
            self.compose(self.scene.replace(b"start_date 1180 summer", b"start_date 1180 winter", 1))

    def test_campaigns_edited_sovereign_span_refused(self):
        start, end, _ = sovereign.carrier(self.scene, self.component["locator"])
        original = self.scene[start:end]
        for change in (original.replace(b"age 35", b"age 36", 1),
                       original.replace(b"Greek Bodyguard", b"Southern Peasants", 1)):
            with self.subTest(change=change):
                self.assertNotEqual(change, original)
                with self.assertRaisesRegex(ValueError, "actor or army span conflicts"):
                    self.compose(self.scene[:start] + change + self.scene[end:])

    def test_same_name_in_same_faction_refused(self):
        start, end, _ = sovereign.carrier(self.scene, self.component["locator"])
        duplicate = b"character\tManouil Komnenos, general, male, age 20, x 1, y 2\n"
        with self.assertRaisesRegex(ValueError, "collides"):
            self.compose(self.scene[:end] + duplicate + self.scene[end:])

    def test_confirmed_sidecars_are_excluded_and_checked(self):
        authoring = export.current_authoring
        _, _, manifest = authoring.load(ROOT)
        record = manifest["files"][authoring.ARTWORK_DESCRIPTOR]
        frozen = authoring.historical_culture_descriptor(ROOT, record)
        expected = "a44550e5876af8bdbb494c21ecf960adbf232767f76fa0dce73d7674af8aee53"
        self.assertEqual(authoring.pin(frozen)["sha256"], expected)
        if not (ROOT / authoring.PROFILE / next(iter(authoring.ARTWORK_SIDECARS))).is_file():
            return  # An already-exported frozen selection has no sidecars.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in (*authoring.ARTWORK_SIDECARS, authoring.ARTWORK_DESCRIPTOR):
                relative = Path(authoring.PROFILE) / name
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / relative).read_bytes())
            self.assertEqual(authoring.historical_culture_descriptor(root, record), frozen)
            for name in (next(iter(authoring.ARTWORK_SIDECARS)), authoring.ARTWORK_DESCRIPTOR):
                with self.subTest(name=name):
                    target = root / authoring.PROFILE / name
                    exact = target.read_bytes()
                    target.write_bytes(exact[:-1] + bytes([exact[-1] ^ 1]))
                    with self.assertRaisesRegex(ValueError, "Current source body mismatch"):
                        authoring.historical_culture_descriptor(root, record)
                    target.write_bytes(exact)
            target = root / authoring.PROFILE / next(iter(authoring.ARTWORK_SIDECARS))
            target.rename(root / "held-artwork")
            with self.assertRaisesRegex(ValueError, "Missing tracked artwork sidecar"):
                authoring.historical_culture_descriptor(root, record)

    def test_terrain_refuses_a_different_selected_raster(self):
        before = bytearray((ROOT / export.TERRAIN_PROVIDER).read_bytes())
        before[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "source raster"):
            export.render_terrain_delta(ROOT, {export.TERRAIN_PROVIDER: before})

    def test_provider_mismatch_refuses_without_using_root_data(self):
        bodies = dict(self.bodies)
        bodies[sovereign.PROVIDER] += b"\n"
        with self.assertRaisesRegex(ValueError, "provider or preimage differs"):
            export.render_opening_delta(bodies)
