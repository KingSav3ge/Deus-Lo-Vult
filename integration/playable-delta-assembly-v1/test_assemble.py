"""Offline acceptance, inverse and refusal cases; fixtures contain no game assets."""
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

import assemble as tool
import stage_msi


AUDIO = tool.AUDIO
STABLE = "data/unrelated.txt"
REPLACE = "data/focus.txt"
ADD = "data/new/letter.txt"
PRE = b"prefix keep-old suffix"
POST = b"prefix keep-new suffix"
SCENE_PRE = b"offset:"+tool.OLD_HEADER+b"\narmy\n"
SCENE_POST = b"offset:"+tool.NEW_HEADER+b"\narmy\n"
TABLE_BODIES = {path: f"fixture:{path}".encode() for path in tool.ALPHA10_TABLES}


class AssemblyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base, self.inputs, self.out = (self.root/name for name in ("local-snapshot","inputs","delta"))
        self.base.mkdir()
        self.inputs.mkdir()
        for path, raw in ((tool.SCENE,SCENE_POST),(AUDIO,POST),(STABLE,b"retain"),(REPLACE,b"before")):
            self.write(self.base/path,raw)
        for path, raw in TABLE_BODIES.items():
            self.write(self.base/path,raw)
        self.plan = {
            "schema":tool.SCHEMA,"authoring":dict(tool.AUTHORING),"base_map_sha256":"",
            "audio":{"path":AUDIO,"installed":tool.pin(POST),"reconstruction":None},
            "lanes":{lane:{"receipt":self.admit(f"receipts/{lane}.json",lane.encode()),"changes":[]}
                     for lane in tool.LANES},
        }
        self.plan["lanes"]["Map"]["changes"].append(self.change(REPLACE,b"before",b"after"))
        self.plan["lanes"]["Campaigns"]["changes"].append(self.change(ADD,None,b"new"))
        self.plan_file, self.map_file = (self.root/name for name in ("plan.json","base.json"))
        mocks = patch.multiple(tool, SCENE_BEFORE=tool.pin(SCENE_PRE), SCENE_AFTER=tool.pin(SCENE_POST),
                               SCENE_OFFSET=7, AUDIO_AFTER=tool.pin(POST),
                               ALPHA10_TABLES={path:tool.pin(raw) for path,raw in TABLE_BODIES.items()})
        mocks.start()
        self.addCleanup(mocks.stop)
        self.map = self.body_map(self.base)

    @staticmethod
    def write(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    @staticmethod
    def body_map(root):
        return {path.relative_to(root).as_posix():tool.pin(path.read_bytes())
                for path in root.rglob("*") if path.is_file()}

    def admit(self, name, body):
        self.write(self.inputs/name,body)
        return {"path":name,"pin":tool.pin(body)}

    def change(self, path, before, after):
        name = "bodies/"+path
        return {"target":path,"before":None if before is None else tool.pin(before),
                "after":tool.pin(after),"payload":self.admit(name,after)}

    def run_cli(self, action="assemble", *, wrong_plan=False, wrong_map=False, out=None):
        map_body = tool.json_bytes(self.map)
        self.plan["base_map_sha256"] = "a"*64 if wrong_map else tool.pin(map_body)["sha256"]
        self.map_file.write_bytes(map_body)
        raw = tool.json_bytes(self.plan)
        self.plan_file.write_bytes(raw)
        plan_sha = "b"*64 if wrong_plan else tool.pin(raw)["sha256"]
        cmd = ["assemble.py",action,"--plan",str(self.plan_file),"--plan-sha256",plan_sha,
               "--base-map",str(self.map_file),"--base",str(self.base),"--admissions",str(self.inputs),
               "--out",str(out or self.out)]
        out_stream, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", cmd), redirect_stdout(out_stream), redirect_stderr(err):
            code = tool.main()
        return code,out_stream.getvalue(),err.getvalue()

    def hold(self, message, **kwargs):
        code,out,err = self.run_cli(**kwargs)
        self.assertEqual(2,code,err)
        self.assertFalse(out)
        self.assertIn(message,err)
        self.assertFalse(self.out.exists())

    def rehearsal_receipt(self):
        code,out,err = self.run_cli()
        self.assertEqual(0,code,err)
        self.assertEqual("",err)
        self.assertIn("PASS_EXACT_LOCAL_DELTA",out)
        return tool.parse((self.out/"RECEIPT.json").read_bytes())

    def test_already_hotfixed_build_carries_both_without_copy(self):
        r = self.rehearsal_receipt()
        self.assertEqual(r["retained_hotfixes"],{tool.SCENE:tool.pin(SCENE_POST),AUDIO:tool.pin(POST)})
        self.assertEqual(set(r["changes"]),{ADD,REPLACE})
        self.assertEqual(self.body_map(self.base),self.map)
        self.assertFalse((self.out/"forward"/AUDIO).exists())
        self.assertFalse((self.out/"rollback"/AUDIO).exists())
        self.assertEqual(self.run_cli("verify")[0],0)

    def test_reconstruct_manuel_and_replay_exact_inverse_on_separate_tree(self):
        self.write(self.base/tool.SCENE,SCENE_PRE)
        self.map = self.body_map(self.base)
        receipt = self.rehearsal_receipt()
        self.assertEqual(self.run_cli("verify")[0],0)
        proof = self.root/"proof"
        for name in self.map:
            self.write(proof/name,(self.base/name).read_bytes())
        for name in receipt["changes"]:
            self.write(proof/name,(self.out/"forward"/name).read_bytes())
        self.assertEqual(tool.pin(tool.json_bytes(self.body_map(proof))),receipt["candidate_file_map"])
        self.assertEqual((proof/tool.SCENE).read_bytes(),SCENE_POST)
        self.assertEqual((proof/AUDIO).read_bytes(),POST)
        for name,row in receipt["changes"].items():
            if row["before"] is not None:
                self.write(proof/name,(self.out/"rollback"/name).read_bytes())
        for name in receipt["rollback_remove_paths"]:
            (proof/name).unlink()
        self.assertEqual(self.body_map(proof),self.map)
        self.assertEqual(self.body_map(self.base),self.map)

    def test_real_authoring_scene_bytes(self):
        # Use the unchanged source Git checkout, never an installed copy.
        source_root = os.environ.get("DLVA_AUTHORING_SOURCE")
        if not source_root:
            self.skipTest("Exact authoring source not supplied")
        source = (Path(source_root)/"authoring/current-source36"/tool.SCENE).read_bytes()
        old = {"bytes":536290,"sha256":"afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22"}
        new = {"bytes":536298,"sha256":"05923d70db2c455d5b973ba5fc5a87b7862d032773112f26aacfaeb6f1287f22"}
        self.assertEqual(tool.pin(source),old)
        self.write(self.base/tool.SCENE,source)
        self.map = self.body_map(self.base)
        with patch.multiple(tool,SCENE_BEFORE=old,SCENE_AFTER=new,SCENE_OFFSET=18930):
            receipt = self.rehearsal_receipt()
        self.assertEqual(receipt["retained_hotfixes"][tool.SCENE],new)
        self.assertEqual(tool.pin((self.out/"forward"/tool.SCENE).read_bytes()),new)
        self.assertEqual((self.out/"rollback"/tool.SCENE).read_bytes(),source)

    def test_admits_exact_systems_guild_delta_with_verified_msi_preimage(self):
        witness_root = os.environ.get("DLVA_GUILD_REHEARSAL")
        if not witness_root:
            self.skipTest("Exact admitted Systems rehearsal not supplied")
        root = Path(witness_root)
        name = "data/export_descr_guilds.txt"
        before = (root/"systems-tests/export_descr_guilds.txt").read_bytes()
        after = (root/"systems-staged/forward.txt").read_bytes()
        self.assertEqual(tool.pin(before), {"bytes":69600,"sha256":"05f9ffa7fa6f242585166f61c06bb16cf2f41798bcaa4d666ca05ccaeba3d83c"})
        self.assertEqual(tool.pin(after), {"bytes":69213,"sha256":"677bca22cdfc61f76822badc4f9463b73d7aaf99a7e40878f7c44c2ae8ff421b"})
        self.write(self.base/name,before)
        self.map = self.body_map(self.base)
        self.plan["lanes"]["Systems"]["changes"].append(self.change(name,before,after))
        receipt = self.rehearsal_receipt()
        self.assertEqual(receipt["changes"][name]["origin"],"Systems")
        self.assertEqual((self.out/"forward"/name).read_bytes(),after)
        self.assertEqual((self.out/"rollback"/name).read_bytes(),before)
        self.assertEqual(self.run_cli("verify")[0],0)

    def test_refuses_pre_alpha10_tables_even_with_consistent_map(self):
        path = next(iter(TABLE_BODIES))
        self.write(self.base/path,b"pre-alpha10")
        self.map = self.body_map(self.base)
        self.hold("exact installed Alpha 1.0 Wasteland tables")

    def test_inherited_audio_cannot_be_renamed_into_lane_payload(self):
        self.plan["lanes"]["Assets"]["changes"].append(self.change("data/inherited.bin.txt",None,POST))
        self.hold("Inherited audio may only come from the local base")

    def test_missing_audio_base_refuses_before_write(self):
        (self.base/AUDIO).unlink()
        del self.map[AUDIO]
        self.hold("Exact local audio override is required")

    def test_audio_wrong_bytes_even_with_consistent_map(self):
        self.write(self.base/AUDIO,PRE)
        self.map = self.body_map(self.base)
        self.hold("Exact local audio override is required")

    def test_audio_reconstruction_in_plan_is_refused(self):
        self.plan["audio"]["reconstruction"] = {"before":tool.pin(PRE),"edits":[]}
        self.hold("Bind the confirmed local audio override as-is")

    def test_audio_path_pin_cannot_be_rebound(self):
        self.plan["audio"]["path"] = "data/other.txt"
        self.hold("Bind the confirmed local audio override as-is")

    def test_partial_rehearsal_cannot_pass_as_full_assembly(self):
        del self.plan["lanes"]["Map"]
        self.hold("Six admitted lane receipts required")
        code, out, err = self.run_cli("rehearse")
        self.assertEqual(0, code, err)
        self.assertIn("PASS_PARTIAL_LOCAL_DELTA", out)
        receipt = tool.parse((self.out/"RECEIPT.json").read_bytes())
        self.assertEqual(receipt["assembly_scope"], "PARTIAL_REHEARSAL")
        self.assertEqual(self.run_cli("verify-rehearsal")[0], 0)

    def test_partial_fe48_set_refuses(self):
        name = next(iter(tool.FE48_TARGETS))
        body = b"synthetic FE48 test"
        pins = dict(tool.FE48_TARGETS)
        pins[name] = tool.pin(body)
        self.plan["lanes"]["Assets"]["changes"].append(self.change(name, None, body))
        with patch.object(tool, "FE48_TARGETS", pins):
            self.hold("All four exact FE48 additions are required together")

    def test_unpinned_fe48_body_refuses(self):
        name = next(iter(tool.FE48_TARGETS))
        self.plan["lanes"]["Assets"]["changes"].append(self.change(name, None, b"unexpected crest"))
        self.hold("Unexpected FE48 addition")

    def test_exact_known_payloads_compose_and_invert_on_synthetic_receiver(self):
        evidence = os.environ.get("DLVA_COMPOSITION_REHEARSAL")
        if not evidence:
            self.skipTest("Exact producer rehearsal files not supplied")
        root = Path(evidence)
        manuel = (root/"factions-staged/post-manuel.txt").read_bytes()
        garrisons = (root/"factions-staged/post-garrisons.txt").read_bytes()
        self.assertEqual(tool.pin(garrisons), tool.GARRISONS_AFTER)
        self.assertEqual((root/"factions-staged/rollback.txt").read_bytes(), manuel)
        self.write(self.base/tool.SCENE, manuel)
        contract_body = (root/"campaigns-review/GARRISONS.json").read_bytes()
        self.assertEqual(tool.pin(contract_body), tool.GARRISONS_CONTRACT)
        contract = json.loads(contract_body)
        self.assertEqual(contract["scene"]["before"], tool.pin(manuel))
        # Substitute provider and control fixtures. Scene and four asset outputs and
        # the two guild file bodies remain the exact producer readbacks.
        controls = contract["install_control_pins"]
        for path in controls:
            if path != tool.SCENE:
                body = TABLE_BODIES.get(path, ("synthetic control " + path).encode())
                self.write(self.base/path, body)
                controls[path] = tool.pin(body)
        paths = []
        for row in contract["initial_armour0_provider_checks"]:
            path = row["runtime_path"]
            body = ("synthetic provider " + path).encode()
            self.write(self.base/path, body)
            row["expected"] = tool.pin(body)
            paths.append(path)
        self.assertEqual(len(paths), 46)
        scene_controls = self.admit("test-fixtures/GARRISONS.json", tool.json_bytes(contract))
        self.plan["lanes"] = {
            lane: self.plan["lanes"][lane] for lane in ("Assets","Campaigns","Factions","Integration","Systems")
        }
        self.plan["lanes"]["Campaigns"].update({
            "changes": [self.change(tool.SCENE, manuel, garrisons)], "scene_controls": scene_controls,
        })
        for path in tool.FE48_TARGETS:
            self.plan["lanes"]["Assets"]["changes"].append(
                self.change(path, None, (root/"assets-admitted"/path).read_bytes())
            )
        guild = "data/export_descr_guilds.txt"
        before = (root/"systems-tests/export_descr_guilds.txt").read_bytes()
        after = (root/"systems-staged/forward.txt").read_bytes()
        self.write(self.base/guild, before)
        self.plan["lanes"]["Systems"]["changes"] = [self.change(guild, before, after)]
        self.map = self.body_map(self.base)
        with patch.multiple(tool, SCENE_AFTER=tool.pin(manuel), GARRISONS_CONTRACT=scene_controls["pin"]):
            for path in (paths[0], "data/export_descr_buildings.txt"):
                original = (self.base/path).read_bytes()
                self.write(self.base/path, b"fixture drift")
                self.map = self.body_map(self.base)
                self.hold("Campaigns receiver control differs: " + path, action="rehearse")
                self.write(self.base/path, original)
            self.map = self.body_map(self.base)
            code, out, err = self.run_cli("rehearse")
            self.assertEqual(0, code, err)
            self.assertIn("PASS_PARTIAL_LOCAL_DELTA", out)
            self.assertEqual(self.run_cli("verify-rehearsal")[0], 0)
        receipt = tool.parse((self.out/"RECEIPT.json").read_bytes())
        self.assertEqual(receipt["scene_chain"]["rollback"], tool.pin(manuel))
        self.assertEqual(set(receipt["changes"]), {tool.SCENE, guild, *tool.FE48_TARGETS})
        self.assertEqual(receipt["rollback_remove_paths"], sorted(tool.FE48_TARGETS))
        proof = self.root/"proof"
        for name in self.map:
            self.write(proof/name, (self.base/name).read_bytes())
        for name in receipt["changes"]:
            self.write(proof/name, (self.out/"forward"/name).read_bytes())
        self.assertEqual(tool.pin(tool.json_bytes(self.body_map(proof))), receipt["candidate_file_map"])
        for name, row in receipt["changes"].items():
            if row["before"] is not None:
                self.write(proof/name, (self.out/"rollback"/name).read_bytes())
        for name in receipt["rollback_remove_paths"]:
            (proof/name).unlink()
        self.assertEqual(self.body_map(proof), self.map)
        self.assertEqual(self.body_map(self.base), self.map)
        self.assertFalse((self.out/"forward"/AUDIO).exists())
        self.assertFalse((self.out/"rollback"/AUDIO).exists())
        # Exercise the separate MSI branch on an ordinary synthetic names body.
        # The unchanged provider contract fixture still binds the older control.
        self.out = self.root/"delta-msi-scoped"
        msi_names_body = b"distinct synthetic MSI names"
        msi_names = tool.pin(msi_names_body)
        self.write(self.base/tool.NAMES, msi_names_body)
        self.map = self.body_map(self.base)
        checker = self.admit("evidence/check.py", b"fixture, never executed")
        result = self.admit("evidence/result.json", tool.json_bytes(self.scoped_name_fixture(msi_names)))
        self.plan["lanes"]["Campaigns"]["name_bindings"] = {"checker":checker,"result":result}
        with patch.multiple(tool, SCENE_AFTER=tool.pin(manuel), GARRISONS_CONTRACT=scene_controls["pin"],
                            MSI_NAMES=msi_names, NAMES_CHECKER=checker["pin"],
                            NAMES_RESULT_SHA256=result["pin"]["sha256"]):
            system = self.plan["lanes"]["Systems"]["changes"]
            system.append(self.change(tool.NAMES, msi_names_body, b"bad replacement"))
            self.hold("Combined candidate changes a Campaigns prerequisite: " + tool.NAMES, action="rehearse")
            system.pop()
            system.append(self.change("data/unrelated-addon.txt", None, b"extra"))
            self.hold("admits only the known six files", action="rehearse")
            system.pop()
            system[0] = self.change(guild, before, b"unreviewed guild revision")
            self.hold("requires the exact guild delta", action="rehearse")
            system[0] = self.change(guild, before, after)
            code, out, err = self.run_cli("rehearse")
            self.assertEqual(0, code, err)
            self.assertIn("PASS_PARTIAL_LOCAL_DELTA", out)
            self.assertEqual(self.run_cli("verify-rehearsal")[0], 0)
        scoped = tool.parse((self.out/"RECEIPT.json").read_bytes())
        self.assertEqual(scoped["campaigns_scoped_names"]["outcome"], "PASS_SCOPED_BINDINGS")
        self.assertEqual(scoped["campaigns_scoped_names"]["retained_receiver_pin"], msi_names)
        scoped_map = self.map | {path: row["after"] for path, row in scoped["changes"].items()}
        self.assertEqual(scoped["candidate_file_map"], tool.pin(tool.json_bytes(scoped_map)))
        self.assertEqual(scoped_map[tool.NAMES], msi_names)
        self.assertNotIn(tool.NAMES, scoped["changes"])
        self.assertFalse((self.out/"forward"/tool.NAMES).exists())
        self.assertFalse((self.out/"rollback"/tool.NAMES).exists())
        self.verify_full_msi_driver(root, contract, msi_names, result, manuel)

    def verify_full_msi_driver(self, root, contract, names, result, manuel):
        toolkit = self.root/"toolkit"
        recipes = {
            "campaigns/stage.py": (root/"campaigns-review/stage.py").read_bytes(),
            "campaigns/GARRISONS.json": tool.json_bytes(contract),
            "campaigns/names_check.py.txt": b"synthetic checker",
            "systems/guild_credit.py": (root/"systems-review/integration/guild-duplicate-training-credit-v1/guild_credit.py").read_bytes(),
            "map/stage_yonne.py": b"""import argparse
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument('--base',type=Path)
p.add_argument('--stage-root',type=Path)
a = p.parse_args()
assert (a.base/'map_heights.hgt').read_bytes() == b'AA-old-ZZ'
path = a.stage_root/'yonne-hgt-4808-2120/map_heights.hgt'
path.parent.mkdir()
path.write_bytes(b'AA-new-ZZ')
""",
        }
        for path, body in recipes.items():
            self.write(toolkit/"recipes"/path, body)
        self.write(toolkit/"ACCEPTANCE.json", b'{"test_only":true}\n')
        self.write(self.base/tool.HEIGHT, b"AA-old-ZZ")
        file_map = tool.json_bytes(self.body_map(self.base))
        self.map_file.write_bytes(file_map)
        result_path = self.inputs/result["path"]
        archive = root/"incoming/Assets/DLVA-Byzantium-FE48-Exact-Isolated-Trial.zip"
        out = self.root/"full-test-overlay"
        options = ["--base",str(self.base),"--base-map",str(self.map_file),
                   "--base-map-sha256",tool.pin(file_map)["sha256"], "--name-result",str(result_path),
                   "--assets",str(archive),"--out",str(out)]
        recipe_pins = {path: tool.pin(body) for path, body in recipes.items()}
        with patch.multiple(stage_msi, __file__=str(toolkit/"stage_msi.py"), RECIPES=recipe_pins,
                            ACCEPTANCE_PIN=tool.pin((toolkit/"ACCEPTANCE.json").read_bytes())), patch.multiple(
            tool, SCENE_AFTER=tool.pin(manuel), MSI_NAMES=names, NAMES_CHECKER=recipe_pins["campaigns/names_check.py.txt"],
            NAMES_RESULT_SHA256=result["pin"]["sha256"], GARRISONS_CONTRACT=recipe_pins["campaigns/GARRISONS.json"],
            HEIGHT_BEFORE=tool.pin(b"AA-old-ZZ"), HEIGHT_AFTER=tool.pin(b"AA-new-ZZ"),
            HEIGHT_WORD=(3, b"old", b"new")
        ):
            for mode in ("stage","verify"):
                output, error = io.StringIO(), io.StringIO()
                with patch.object(sys, "argv", ["stage_msi.py",mode,*options]), redirect_stdout(output), redirect_stderr(error):
                    code = stage_msi.main()
                self.assertEqual(code, 0, error.getvalue())
                self.assertIn("PASS_SEVEN_FILE_TEST_OVERLAY", output.getvalue())
        receipt = tool.parse((out/"RECEIPT.json").read_bytes())
        self.assertEqual(len(receipt["changes"]), 7)
        self.assertEqual((out/"forward"/tool.HEIGHT).read_bytes(), b"AA-new-ZZ")
        self.assertEqual((out/"rollback"/tool.HEIGHT).read_bytes(), b"AA-old-ZZ")
        self.assertEqual(tool.json_bytes(self.body_map(self.base)), file_map)

    def test_snapshot_refuses_a_compiled_cache(self):
        self.write(self.base/"data/world/maps/base/map.rwm", b"fixture cache")
        with self.assertRaisesRegex(ValueError, "without compiled map caches"):
            stage_msi.record_snapshot(self.base, self.map_file)
        self.assertFalse(self.map_file.exists())

    def test_exact_campaign_contract_rejects_reported_msi_names_drift(self):
        evidence = os.environ.get("DLVA_COMPOSITION_REHEARSAL")
        if not evidence:
            self.skipTest("Exact Campaigns contract not supplied")
        raw = (Path(evidence)/"campaigns-review/GARRISONS.json").read_bytes()
        self.assertEqual(tool.pin(raw), tool.GARRISONS_CONTRACT)
        contract = tool.parse(raw)
        controls = contract["install_control_pins"] | {
            row["runtime_path"]: row["expected"] for row in contract["initial_armour0_provider_checks"]
        }
        name = "data/descr_names.txt"
        self.assertEqual(controls[name], {
            "bytes": 336945, "sha256": "aaa206f0b33063e330add9310e57f66097238ea8ba2dbf42f35ec64301852c0e",
        })
        controls[name] = {
            "bytes": 337112, "sha256": "fda78e850cc2c47d1c00cc346d29183da29d6b1cc77ae0e1a7a99f39926b824f",
        }
        authority = self.admit("receipts/exact-garrisons.json", raw)
        with patch.object(tool, "SCENE_AFTER", contract["scene"]["before"]):
            with self.assertRaisesRegex(ValueError, "Campaigns receiver control differs: " + name):
                tool.guard_campaign_controls(self.inputs, authority, controls)

    @staticmethod
    def scoped_name_fixture(pin):
        return {
            "outcome": "PASS_SCOPED_BINDINGS", "mode": "reported_msi_variant",
            "scope": "six retained leaders and Manuel I sentinel only",
            "msi_receiver_receipt_sha256": tool.MSI_GARRISON_BEFORE_SHA256,
            "actual": pin, "expected": pin,
            "bindings": [{
                "faction": faction, "kind": kind, "token": token, "matches": True,
                "faction_blocks": 1, "subsection_blocks": 1, "matching_lines": [n],
            } for n, (faction, kind, token) in enumerate(sorted(tool.NAMES_BINDINGS), 1)],
        }

    def test_scoped_evidence_applies_only_to_exact_receiver_and_preserves_old_pin(self):
        checker = self.admit("evidence/check.py", b"synthetic checker, never run")
        result = self.admit("evidence/result.json", tool.json_bytes(self.scoped_name_fixture(tool.MSI_NAMES)))
        witness = {"checker": checker, "result": result}
        original = tool.pin(b"original names")
        with patch.multiple(tool, NAMES_CHECKER=checker["pin"], NAMES_RESULT_SHA256=result["pin"]["sha256"]):
            got = tool.guard_scoped_names(self.inputs, witness, tool.SCENE_AFTER, tool.MSI_NAMES, original)
            self.assertEqual(got["broad_readback"]["matched"], 53)
            self.assertEqual(got["bindings_matched"], 8)
            self.assertEqual(got["original_contract_pin"], original)
            self.assertEqual(got["retained_receiver_pin"], tool.MSI_NAMES)
            for scene, names in ((tool.SCENE_BEFORE, tool.MSI_NAMES), (tool.SCENE_AFTER, original)):
                with self.assertRaisesRegex(ValueError, "only to the exact installed MSI predecessor"):
                    tool.guard_scoped_names(self.inputs, witness, scene, names, original)
            stale = self.admit("evidence/stale.json", b"{}")
            with self.assertRaisesRegex(ValueError, "result pin differs"):
                tool.guard_scoped_names(self.inputs, dict(witness, result=stale),
                                        tool.SCENE_AFTER, tool.MSI_NAMES, original)
            self.write(self.inputs/checker["path"], b"x" * checker["pin"]["bytes"])
            with self.assertRaisesRegex(ValueError, "Input SHA-256 differs"):
                tool.guard_scoped_names(self.inputs, witness, tool.SCENE_AFTER, tool.MSI_NAMES, original)

    def test_scoped_json_rejects_wrong_source_or_duplicate_bindings(self):
        checker = self.admit("evidence/check.py", b"fixture")
        for change, message in (("source", "Scoped names result differs"), ("duplicate", "Scoped name bindings differ")):
            body = self.scoped_name_fixture(tool.MSI_NAMES)
            if change == "source":
                body["msi_receiver_receipt_sha256"] = "0" * 64
            else:
                body["bindings"][0] = deepcopy(body["bindings"][1])
            result = self.admit("evidence/result.json", tool.json_bytes(body))
            with patch.multiple(tool, NAMES_CHECKER=checker["pin"], NAMES_RESULT_SHA256=result["pin"]["sha256"]):
                with self.assertRaisesRegex(ValueError, message):
                    tool.guard_scoped_names(self.inputs, {"checker":checker,"result":result},
                                            tool.SCENE_AFTER, tool.MSI_NAMES, tool.pin(b"prior"))

    def test_stale_selected_body_refuses(self):
        self.write(self.base/STABLE,b"different")
        self.hold("Input size differs")

    def test_scene_unknown_even_with_self_consistent_map(self):
        self.write(self.base/tool.SCENE,b"other")
        self.map = self.body_map(self.base)
        self.hold("Unexpected local Manuel scene identity")

    def test_unexpected_base_member_refuses(self):
        self.write(self.base/"data/extra.txt",b"extra")
        self.hold("Unexpected baseline or delta path")

    def test_bad_plan_or_base_map_digest_refuses(self):
        self.hold("Plan SHA-256 differs",wrong_plan=True)
        self.hold("Local base file-map SHA-256 differs",wrong_map=True)

    def test_admission_receipt_body_drift_refuses(self):
        self.write(self.inputs/"receipts/Map.json",b"XXX")
        self.hold("Input SHA-256 differs")

    def test_missing_lane_refuses(self):
        del self.plan["lanes"]["Systems"]
        self.hold("Six admitted lane receipts required")

    def test_overlapping_targets_refuse(self):
        self.plan["lanes"]["Systems"]["changes"].extend(deepcopy(self.plan["lanes"]["Map"]["changes"]))
        self.hold("Overlapping or inherited hotfix target")

    def test_audio_data_cannot_be_shipped_as_lane_payload(self):
        self.plan["lanes"]["Assets"]["changes"].append(self.change("data/sounds/copied.dat",None,b"copy"))
        self.hold("Protected runtime path")

    def test_inherited_scene_cannot_be_replaced_from_lane(self):
        self.plan["lanes"]["Assets"]["changes"].append(self.change(tool.SCENE,SCENE_POST,b"other"))
        self.hold("Only the exact post-Manuel Campaigns scene chain is admitted")

    def test_protected_paths_refuse_traversal_saves_and_cache(self):
        original = self.plan["lanes"]["Map"]["changes"][0]
        for name in ("data/../asset","data/saves/name","data/world/maps/base/map.rwm","data/aux.txt","data/a.txt:ads"):
            with self.subTest(name=name):
                original["target"] = name
                self.hold("path" if name!="data/aux.txt" else "Unsafe path")

    def test_case_aliases_and_path_ancestry_refuse(self):
        original = self.plan["lanes"]["Campaigns"]["changes"][0]
        for name,message in (("data/Unrelated.txt","Case alias"),
                             ("data/unrelated.txt/child.txt","File shadows a directory")):
            with self.subTest(name=name):
                original["target"] = name
                self.hold(message)

    def test_base_symlinks_and_hardlinks_refuse(self):
        path = self.base/STABLE
        other = self.root/"other"
        other.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(other)
        self.hold("Unexpected node type")
        path.unlink()
        os.link(other,path)
        self.hold("Hard link refused")

    def test_output_and_base_disjoint(self):
        self.hold("must be disjoint",out=self.base/"candidate")
        self.assertFalse((self.base/"candidate").exists())

    def test_output_tamper_is_detected_and_existing_output_refused(self):
        self.rehearsal_receipt()
        data = self.out/"rollback"/REPLACE
        data.write_bytes(b"target")
        code,out,err = self.run_cli("verify")
        self.assertEqual(2,code)
        self.assertFalse(out)
        self.assertIn("Input SHA-256 differs",err)
        code,out,err = self.run_cli()
        self.assertEqual(2,code)
        self.assertIn("Output already exists",err)
        self.assertEqual(b"target",data.read_bytes())


if __name__ == "__main__":
    unittest.main()
