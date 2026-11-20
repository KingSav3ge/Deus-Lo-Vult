"""Offline integration checks with exact admitted text and a synthetic HGT."""

from pathlib import Path
from types import SimpleNamespace
import os
import tempfile
import unittest
from unittest.mock import patch

import assemble as a
import successor_overlay as tool
import successor_scene as scene


class MapGateTests(unittest.TestCase):
    body = b"header--abcd1234"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        proof = b"synthetic qualification fixture"
        (self.root/"proof.json").write_bytes(proof)
        self.new = b"header--wxyz5678"
        self.approval = {
            "schema": tool.MAP_SCHEMA, "source": scene.SOURCE, "target": a.HEIGHT,
            "before": a.pin(self.body), "after": a.pin(self.new),
            "edits": [{"offset": 8, "before_hex": b"abcd".hex(), "after_hex": b"wxyz".hex()},
                      {"offset": 12, "before_hex": b"1234".hex(), "after_hex": b"5678".hex()}],
            "qualification": {"scope":"EXACT_ISOLATED_NATIVE_COMPILE","before":a.pin(self.body),
                              "after":a.pin(self.new),"receipt":{"path":"proof.json","pin":a.pin(proof)}},
        }

    def attempt(self):
        return tool.admitted_map(self.body,(self.approval,self.root,a.pin(a.json_bytes(self.approval))),a.pin(self.body))

    def test_two_exact_words_and_inverse(self):
        output, receipt = self.attempt()
        self.assertEqual(output, self.new)
        self.assertEqual(receipt["word_count"], 2)
        self.assertEqual(receipt["inverse"], "EXACT")

    def test_full_mode_refuses_missing_unpinned_or_changed_admission(self):
        for mode in ("stage","verify"):
            with self.assertRaisesRegex(ValueError,"requires an exact qualified Map admission"):
                tool.map_input(mode,None,None)
        admission = self.root/"map.json"
        admission.write_bytes(a.json_bytes(self.approval))
        with self.assertRaisesRegex(ValueError,"Map admission SHA-256 differs"):
            tool.map_input("stage",admission,"0"*64)
        with self.assertRaisesRegex(ValueError,"rehearsal excludes Map"):
            tool.map_input("rehearse",admission,a.pin(admission.read_bytes())["sha256"])

    def test_refuses_wrong_span_duplicate_and_unbound_evidence(self):
        first, second = self.approval["edits"]
        for row, expected in (
            (first | {"offset": 9}, "start at a full HGT word"),
            (first | {"after_hex": "000000"}, "one changed four-byte word"),
            (second, "Overlapping or same-offset"),
            (first | {"before_hex": "00000000"}, "Exact predecessor bytes differ"),
        ):
            self.approval["edits"]=[row,second]
            with self.subTest(row=row), self.assertRaisesRegex(ValueError,expected):
                self.attempt()
        self.approval["edits"]=[first,second]
        (self.root/"proof.json").write_bytes(b"different qualification data")
        with self.assertRaisesRegex(ValueError,"SHA-256 differs|size differs"):
            self.attempt()
        self.approval["qualification"]["after"]=a.pin(b"unrelated output")
        with self.assertRaisesRegex(ValueError,"qualification must bind"):
            self.attempt()


@unittest.skipUnless(os.environ.get("DLVA_SUCCESSOR_SCENE") and os.environ.get("DLVA_SUCCESSOR_GUILD"),
                     "Requires independently reconstructed exact installed scene and guild witnesses")
class KnownOverlayTests(unittest.TestCase):
    def setUp(self):
        self.toolkit=Path(tool.__file__).parent
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.base=self.root/"baseline"
        self.out=self.root/"output"
        self.map=self.root/"inventory.json"
        expected=scene.deployed_pins(self.toolkit)
        self.scene_before=Path(os.environ["DLVA_SUCCESSOR_SCENE"]).read_bytes()
        self.guild_before=Path(os.environ["DLVA_SUCCESSOR_GUILD"]).read_bytes()
        self.assertEqual(a.pin(self.scene_before),expected[a.SCENE])
        self.assertEqual(a.pin(self.guild_before),expected[a.GUILD])
        self.files={path:("fixture/"+path).encode() for path in expected}
        self.files.update({a.SCENE:self.scene_before,a.GUILD:self.guild_before,a.HEIGHT:MapGateTests.body})
        for path,body in self.files.items():
            disk=self.base/path
            disk.parent.mkdir(parents=True,exist_ok=True)
            disk.write_bytes(body)
        self.guards={path:a.pin(body) for path,body in self.files.items()}
        self.inventory=dict(self.guards)
        self.metadata=a.parse((self.toolkit/"SUCCESSOR-OVERLAY-ADMISSIONS.json").read_bytes())

    def run_tool(self, operation, output=None, admission=None):
        raw=a.json_bytes(self.inventory)
        self.map.write_bytes(raw)
        args=SimpleNamespace(operation=operation,base=self.base,base_map=self.map,base_map_sha256=a.pin(raw)["sha256"],
                             out=output,map_plan=admission,
                             map_plan_sha256=a.pin(admission.read_bytes())["sha256"] if admission else None)
        with patch.object(scene,"deployed_pins",return_value=self.guards):
            return tool.run(args)

    def test_preflight_stage_verify_exact_known_six_and_inverse(self):
        preflight=self.run_tool("preflight")
        self.assertFalse(self.out.exists())
        staged=self.run_tool("rehearse", self.out)
        self.assertEqual(staged,preflight)
        self.assertEqual(self.run_tool("verify-rehearsal",self.out),staged)
        self.assertEqual(staged["scope"],"SIX_FILE_REHEARSAL_MAP_HELD")
        self.assertEqual(len(staged["changes"]),6)
        self.assertEqual(staged["rollback_remove_paths"],sorted(self.metadata["hre"]["paths"]))
        self.assertEqual(a.pin((self.out/"forward"/a.SCENE).read_bytes()),self.metadata["scene"]["after"])
        self.assertEqual(a.pin((self.out/"forward"/a.GUILD).read_bytes()),self.metadata["guild"]["after"])
        self.assertEqual((self.out/"rollback"/a.SCENE).read_bytes(),self.scene_before)
        self.assertEqual((self.out/"rollback"/a.GUILD).read_bytes(),self.guild_before)
        self.assertNotIn(a.HEIGHT,staged["changes"])
        self.assertEqual((self.base/a.SCENE).read_bytes(),self.scene_before)
        self.assertEqual((self.base/a.GUILD).read_bytes(),self.guild_before)
        with self.assertRaisesRegex(ValueError,"requires an exact qualified Map admission"):
            self.run_tool("stage",self.root/"full")
        self.assertFalse((self.root/"full").exists())

    def test_stage_refuses_hre_alias_without_creating_output(self):
        target=next(iter(self.metadata["hre"]["paths"]))
        alias=target.upper()
        disk=self.base/alias
        disk.parent.mkdir(parents=True,exist_ok=True)
        disk.write_bytes(b"already present")
        self.inventory[alias]=a.pin(b"already present")
        with self.assertRaisesRegex(ValueError,"Case alias"):
            self.run_tool("rehearse",self.out)
        self.assertFalse(self.out.exists())

    def test_seventh_path_is_reachable_only_in_synthetic_map_fixture(self):
        evidence=self.root/"map-evidence"
        evidence.mkdir()
        proof=b"synthetic evidence fixture"
        (evidence/"receipt.json").write_bytes(proof)
        before=self.guards[a.HEIGHT]
        body=b"header--wxyz1234"
        after=a.pin(body)
        approved={"schema":tool.MAP_SCHEMA,"source":scene.SOURCE,"target":a.HEIGHT,"before":before,"after":after,
                  "edits":[{"offset":8,"before_hex":b"abcd".hex(),"after_hex":b"wxyz".hex()}],
                  "qualification":{"scope":"EXACT_ISOLATED_NATIVE_COMPILE","before":before,"after":after,
                                   "receipt":{"path":"receipt.json","pin":a.pin(proof)}}}
        admission=evidence/"admission.json"
        admission.write_bytes(a.json_bytes(approved))
        staged=self.run_tool("stage",self.out,admission)
        self.assertEqual(staged["scope"],"SEVEN_FILE_OFFLINE_STAGING")
        self.assertEqual(len(staged["changes"]),7)
        self.assertEqual(self.run_tool("verify",self.out,admission),staged)
        self.assertEqual((self.out/"forward"/a.HEIGHT).read_bytes(),body)
        self.assertEqual((self.out/"rollback"/a.HEIGHT).read_bytes(),MapGateTests.body)
