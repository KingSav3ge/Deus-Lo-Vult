"""Check the exact accepted profile and exercise forward and inverse on synthetic receiver bytes."""

import os
from pathlib import Path
import tempfile
import unittest

import replay_post_ouche as post

REPO = Path(os.environ.get("DLVA_POST_OUCHE_REPO", post.HERE.parents[1])).resolve()


class ProfileTests(unittest.TestCase):
    def test_all_47_providers_preserved_except_ground(self):
        evidence, providers, archived = post.checked_profile(REPO)
        original = {name: tuple(pair) for name, pair in archived["PROVIDERS"].items()}
        self.assertEqual(len(providers), 47)
        self.assertEqual({name for name in providers if providers[name] != original[name]}, {post.GROUND})
        self.assertEqual(original[post.GROUND], post.identity(evidence["archived_ground"]))
        self.assertEqual(providers[post.GROUND], post.identity(evidence["ground"]))
        self.assertEqual(evidence["native_binding"]["candidate"], "B85")

    def test_changed_acceptance_record_and_changed_readback_refuse(self):
        evidence, _, _ = post.checked_profile(REPO)
        for changed in (post.PINS, post.ATLAS, post.OUCHE):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                for name in (*evidence["source_pins_sha256"], post.PROFILE_PINS):
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    body = (REPO / name).read_bytes()
                    target.write_bytes(body if name != changed else b"!" + body[1:])
                with self.assertRaisesRegex(ValueError, "Source evidence differs"):
                    post.checked_profile(root)


class ScratchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.scratch = Path(temp.name).resolve()
        self.root = self.scratch / "receiver"
        self.evidence, _, self.archived = post.checked_profile(REPO)
        scene, _, _, _ = self.archived["PROFILES"]["msi"]
        self.scene = scene
        code = self.archived
        prefix = b"scenario" + code["FACTION"] + code["TOWN"] + code["ACTOR"]
        suffix = code["UNIT_FIELDS"] + b"\nfaction france, balanced smith\n"
        self.before, self.after = (prefix + token + suffix for token in (code["PEASANTS"], code["MILITIA"]))
        code["PROFILES"]["msi"] = (scene, len(prefix), code["pin"](self.before), code["pin"](self.after))
        before_size, before_sha = code["pin"](self.before)
        self.evidence["scene"]["before"] = {"bytes": before_size, "sha256": before_sha}
        self.providers = {
            post.GROUND: code["pin"](b"tiny Ouche TGA fixture"),
            post.DESCR_REGIONS: code["pin"](b"tiny region descriptor fixture"),
        }
        self.write(scene, self.before)
        self.write(post.GROUND, b"tiny Ouche TGA fixture")
        self.write(post.DESCR_REGIONS, b"tiny region descriptor fixture")
        self.contract = self.evidence, self.providers, code

    def write(self, relative, body):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)

    def test_forward_and_separate_inverse_emit_only_one_scene(self):
        scene, source, output = post.prepare(self.root, self.contract)
        self.assertEqual((scene, source, output), (self.scene, self.before, self.after))
        forward = self.scratch / "forward"
        post.emit_scratch(forward, [self.root], scene, output)
        self.assertEqual(post.prepare(self.root, self.contract, inverse=True, staged_scene_root=forward),
                         (self.scene, self.after, self.before))
        inverse = self.scratch / "inverse"
        post.emit_scratch(inverse, [self.root, forward], scene, self.before)
        self.assertEqual([p for p in forward.rglob("*") if p.is_file()], [forward / scene])
        self.assertEqual((inverse / scene).read_bytes(), self.before)
        self.assertEqual((self.root / scene).read_bytes(), self.before)

    def test_archived_ground_or_other_provider_drift_refuses(self):
        for relative in self.providers:
            with self.subTest(relative=relative):
                raw = (self.root / relative).read_bytes()
                self.write(relative, b"!" + raw[1:])
                with self.assertRaisesRegex(ValueError, "Exact post-Ouche provider pin differs"):
                    post.prepare(self.root, self.contract)
                self.write(relative, raw)

    def test_stale_scene_wrong_direction_and_output_overlap_refuse(self):
        with self.assertRaisesRegex(ValueError, "input pin differs"):
            post.prepare(self.root, self.contract, inverse=True)
        self.write(self.scene, self.after)
        with self.assertRaisesRegex(ValueError, "input pin differs"):
            post.prepare(self.root, self.contract)
        with self.assertRaisesRegex(ValueError, "fresh scratch"):
            post.emit_scratch(self.root / "out", [self.root], self.scene, self.after)


if __name__ == "__main__":
    unittest.main()
