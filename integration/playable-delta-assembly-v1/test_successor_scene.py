"""Exercise exact scene composition and receipt-verified isolated staging."""

from contextlib import redirect_stderr, redirect_stdout
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import assemble as a
import successor_scene as tool


class SuccessorSceneTests(unittest.TestCase):
    before = b"head:aaaa\nmiddle:bbbb\ntail:cccc\n"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base, self.inputs, self.out = (self.root/name for name in ("snapshot","admissions","output"))
        self.inputs.mkdir()
        guard_paths = tool.deployed_pins(Path(tool.__file__).parent)
        fixtures = {path: f"fixture {path}".encode() for path in guard_paths}
        fixtures[a.SCENE] = self.before
        for path, body in fixtures.items():
            self.write(self.base/path, body)
        self.guards = self.mapping = {path: a.pin(body) for path, body in fixtures.items()}
        self.plan = {"schema": tool.PLAN_SCHEMA, "source": tool.SOURCE, "predecessor": a.pin(self.before), "lanes": {}}
        self.lane("Campaigns", 5, b"aaaa", b"campaigns")
        self.lane("Factions", 17, b"bbbb", b"FX")

    @staticmethod
    def write(path, body):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)

    def lane(self, lane, offset, old, new):
        body = self.before[:offset] + new + self.before[offset+len(old):]
        packet = {"schema": tool.EDIT_SCHEMA, "lane": lane, "target": a.SCENE, "before": a.pin(self.before),
                  "after": a.pin(body),
                  "edits": [{"offset": offset, "before_hex": old.hex(), "after_hex": new.hex()}]}
        self.write_packet(lane, packet)
        return packet

    def write_packet(self, lane, packet):
        raw = a.json_bytes(packet)
        path = lane+".json"
        self.write(self.inputs/path, raw)
        self.plan["lanes"][lane] = {"path": path, "pin": a.pin(raw)}

    def cli(self, operation="stage", *, out=None, raw_plan=None, approved=None):
        raw_plan = raw_plan or a.json_bytes(self.plan)
        raw_map = a.json_bytes(self.mapping)
        plan_path, map_path = self.root/"PLAN.json", self.root/"SNAPSHOT.json"
        self.write(plan_path, raw_plan)
        self.write(map_path, raw_map)
        args = ["successor_scene.py",operation,"--base",str(self.base),"--base-map",str(map_path),
                "--base-map-sha256",a.pin(raw_map)["sha256"],"--plan",str(plan_path),
                "--plan-sha256",approved or a.pin(raw_plan)["sha256"],"--admissions",str(self.inputs),
                "--out",str(out or self.out)]
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(sys, "argv", args),
            patch.object(tool, "deployed_pins", return_value=self.guards),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            status = tool.main()
        return status, stdout.getvalue(), stderr.getvalue()

    def refuses(self, reason, **kwargs):
        status, output, failure = self.cli(**kwargs)
        self.assertEqual(status, 2, failure)
        self.assertEqual(output, "")
        self.assertIn(reason, failure)
        self.assertFalse(self.out.exists())

    def test_exact_deployed_guards_are_postimages_and_keep_names_and_audio(self):
        guards = tool.deployed_pins(Path(tool.__file__).parent)
        self.assertEqual(len(guards), 11)
        self.assertEqual(guards[a.SCENE], a.GARRISONS_AFTER)
        self.assertEqual(guards[a.HEIGHT], a.HEIGHT_AFTER)
        self.assertEqual(guards[a.GUILD], a.GUILD_AFTER)
        self.assertEqual(guards[a.NAMES], a.MSI_NAMES)
        self.assertEqual(guards[a.AUDIO], a.AUDIO_AFTER)
        self.assertEqual({path: guards[path] for path in a.FE48_TARGETS}, a.FE48_TARGETS)

    def test_stage_verify_and_inverse_touch_only_the_new_scene_overlay(self):
        status, output, errors = self.cli()
        self.assertEqual(status, 0, errors)
        self.assertEqual(a.parse(output.encode())["status"], "PASS_SUCCESSOR_SCENE_OVERLAY")
        after = b"head:campaigns\nmiddle:FX\ntail:cccc\n"
        self.assertEqual((self.out/"forward"/a.SCENE).read_bytes(), after)
        self.assertEqual((self.out/"rollback"/a.SCENE).read_bytes(), self.before)
        self.assertEqual((self.base/a.SCENE).read_bytes(), self.before)
        receipt = a.parse((self.out/"RECEIPT.json").read_bytes())
        self.assertEqual(set(receipt["changes"]), {a.SCENE})
        for path, pin in self.mapping.items():
            self.assertEqual(a.pin((self.base/path).read_bytes()), pin)
        self.assertEqual(self.cli("verify")[0], 0)
        (self.out/"rollback"/a.SCENE).write_bytes(b"T"+self.before[1:])
        self.assertIn("Input SHA-256 differs", self.cli("verify")[2])

    def test_plan_lane_order_does_not_change_merged_scene(self):
        after, evidence = tool.compose(self.plan, self.inputs, self.before, a.pin(self.before))
        self.plan["lanes"] = dict(reversed(list(self.plan["lanes"].items())))
        self.assertEqual(tool.compose(self.plan, self.inputs, self.before, a.pin(self.before)), (after,evidence))

    def test_invalid_predecessor_scope_or_byte_span_refuses(self):
        packet = self.lane("Campaigns", 5, b"aaaa", b"new")
        for key, wrong, reason in (("before", a.pin(b"another scene"), "predecessor pin differs"),
                                   ("target", a.GUILD, "Wrong scene edit packet"),
                                   ("after", a.pin(b"another outcome"), "standalone scene postimage differs")):
            with self.subTest(key=key):
                self.write_packet("Campaigns", packet | {key:wrong})
                self.refuses(reason)
        self.lane("Campaigns", 5, b"xxaa", b"new")
        self.refuses("Exact predecessor bytes differ")

    def test_overlapping_lanes_and_same_offset_insertions_refuse(self):
        self.lane("Factions", 7, b"aa", b"overlap")
        self.refuses("Overlapping or same-offset")
        self.lane("Campaigns", 5, b"", b"first")
        self.lane("Factions", 5, b"", b"second")
        self.refuses("Overlapping or same-offset")

    def test_adjacent_deletions_inverse_restores_both_at_one_output_offset(self):
        self.assertEqual(tool.reversible(b"abcdef", [
            tool.Edit(4,b"e",b"","Factions"), tool.Edit(2,b"cd",b"","Campaigns"),
        ]), b"abf")

    def test_old_or_drifted_baseline_refuses_even_with_consistent_inventory(self):
        self.write(self.base/a.SCENE, b"older scene")
        self.mapping = self.mapping | {a.SCENE:a.pin(b"older scene")}
        self.refuses("Installed baseline pin differs: "+a.SCENE)

    def test_unlisted_path_and_payload_drift_refuse(self):
        self.write(self.base/"data/unlisted.txt", b"unlisted")
        self.refuses("Unexpected baseline or delta path")
        (self.base/"data/unlisted.txt").unlink()
        packet = self.inputs/"Campaigns.json"
        packet.write_bytes(packet.read_bytes().replace(b"61616161", b"61616162"))
        self.refuses("Input SHA-256 differs")

    def test_output_overlap_and_plan_digest_refuse(self):
        self.refuses("must be disjoint", out=self.base/"staged")
        self.refuses("Successor plan SHA-256 differs", approved="0"*64)

    def test_exact_authored_scene_with_synthetic_two_lane_edits(self):
        scene = os.environ.get("DLVA_INSTALLED_SCENE_WITNESS")
        if not scene:
            self.skipTest("Optional previously reproduced exact scene not supplied")
        self.before = Path(scene).read_bytes()
        self.assertEqual(a.pin(self.before), a.GARRISONS_AFTER)
        self.plan["predecessor"] = a.GARRISONS_AFTER
        lead, tail = b"; synthetic start fixture\n", b"\n; synthetic end fixture\n"
        self.lane("Campaigns", 0, b"", lead)
        self.lane("Factions", len(self.before), b"", tail)
        after, _ = tool.compose(self.plan, self.inputs, self.before, a.GARRISONS_AFTER)
        self.assertEqual(after, lead+self.before+tail)
