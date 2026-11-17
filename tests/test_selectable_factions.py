"""Focused custody, exact-token and adversarial selector/declaration checks."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools/verify_selectable_factions.py"
FIXTURE = ROOT / "validation/selectable-factions-source70-v1"
spec = importlib.util.spec_from_file_location("selectable_contract_under_test", SCRIPT)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


def selector_edit(raw, old, new, section="playable"):
    """Change one finite test selector, leaving all actual scene-body bytes alone."""
    rows = raw.splitlines(keepends=True)
    inside = False
    for index, line in enumerate(rows):
        if line.strip() == section.encode():
            inside = True
        elif inside and line.strip() == b"end":
            break
        elif inside and line.strip() == old.encode():
            rows[index] = line.replace(old.encode(), new.encode(), 1)
            return b"".join(rows)
    raise AssertionError("Test mutation target absent: " + section + ":" + old)


class SelectableFactionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.descriptor = (FIXTURE / "fixtures/descr_sm_factions.txt").read_bytes()
        cls.scene = (FIXTURE / "fixtures/descr_strat.txt").read_bytes()
        cls.contract = (FIXTURE / "contract.json").read_bytes()
        cls.expected = json.loads(cls.contract)

    def check(self, descriptor=None, scene=None, contract=None):
        return api.validate(self.descriptor if descriptor is None else descriptor,
                            self.scene if scene is None else scene,
                            self.contract if contract is None else contract)

    def refused(self, code, **kwargs):
        with self.assertRaises(api.ContractError) as caught:
            self.check(**kwargs)
        self.assertEqual(caught.exception.code, code)

    def test_exact_source70_fixture_and_65_0_28_partition(self):
        result = self.check()
        self.assertEqual(result["input_identity"], "EXACT_SOURCE70_FIXTURE")
        self.assertEqual(result["native_declarations"], 93)
        self.assertEqual(result["selector_counts"], {"playable": 65, "unlockable": 0, "nonplayable": 28})
        for name, raw in [("descr_sm_factions.txt", self.descriptor), ("descr_strat.txt", self.scene)]:
            self.assertEqual({"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
                             self.expected["fixture_pins"][name])

    def test_independent_literal_membership_replay(self):
        # A separate simple walk, not the validator's parser or expected-order join.
        native = [line.split()[1].split(",")[0] for line in self.descriptor.decode().splitlines()
                  if line.split() and line.split()[0] == "faction"]
        current, tokens = None, []
        for line in self.scene.decode().splitlines():
            line = line.split(";", 1)[0].strip()
            if line.startswith("start_date "):
                break
            if line in ("playable", "unlockable", "nonplayable"):
                current = line
            elif line == "end":
                current = None
            elif current and line:
                tokens.append(line)
        self.assertEqual(len(native), len(set(native)))
        self.assertEqual(len(tokens), len(set(tokens)))
        self.assertEqual(set(tokens), set(native))
        self.assertIn("slave", native)
        self.assertNotIn("independents", native)

    def test_reserved_public_identity_is_metadata_not_lookup_alias(self):
        r = self.check()
        self.assertEqual(r["reserved_identity"]["public_actor"], "independents")
        self.assertEqual(r["reserved_identity"]["native_token"], "slave")
        self.assertEqual(r["reserved_identity"]["public_caption_expected"], "Independent Sovereignties")
        self.assertFalse(r["limits"]["public_caption_provider_checked"])
        self.assertTrue(all(value is False for value in r["limits"].values()))

    def test_spawned_on_event_declarations_are_real_declarations(self):
        rows = {row["token"]: row for row in api.declarations(self.descriptor)}
        self.assertTrue(rows["russia"]["spawned_on_event"])
        self.assertTrue(rows["timurids"]["spawned_on_event"])
        self.assertFalse(rows["england"]["spawned_on_event"])

    def test_actual_shadow_and_spawn_header_operands_join_exact_declarations(self):
        references = self.check()["declaration_header_references"]
        self.assertEqual([(r["source_token"], r["field"], r["target_token"]) for r in references], [
            ("barons_alliance", "shadowing", "england"),
            ("moscow", "spawned_by", "vladimir"),
            ("vladimir", "spawns_on_revolt", "moscow")])

    def test_unknown_or_case_mismatched_header_operand_is_refused(self):
        for old, new in [(b"shadowing england", b"shadowing England"),
                         (b"spawned_by vladimir", b"spawned_by invented_faction"),
                         (b"spawns_on_revolt moscow", b"spawns_on_revolt invented_faction")]:
            with self.subTest(new=new):
                self.refused("UNDECLARED_HEADER_REFERENCE", descriptor=self.descriptor.replace(old, new, 1))

    def test_unknown_native_selector(self):
        self.refused("UNDECLARED_SELECTOR", scene=selector_edit(self.scene, "england", "invented_faction"))

    def test_case_is_not_normalized(self):
        self.refused("UNDECLARED_SELECTOR", scene=selector_edit(self.scene, "england", "England"))

    def test_display_caption_is_not_a_native_token(self):
        self.refused("SELECTOR_SYNTAX", scene=selector_edit(self.scene, "england", "Independent Sovereignties"))

    def test_public_independents_selector_refused(self):
        self.refused("PUBLIC_ID_IN_NATIVE", scene=selector_edit(self.scene, "slave", "independents", "nonplayable"))

    def test_actual_before_projection_descriptor_refused(self):
        old = re.sub(rb"(?m)^(faction\s+)slave(?=\r?$)", rb"\1independents", self.descriptor, count=1)
        self.assertEqual(hashlib.sha256(old).hexdigest(), "ec79fabea38afd9f8c1856bb2e128a6f1c8bd237033354c1ba461d31703b1ec5")
        self.refused("PUBLIC_ID_IN_NATIVE", descriptor=old)

    def test_missing_reserved_declaration_refused(self):
        old = re.sub(rb"(?m)^(faction\s+)slave(?=\r?$)", rb"\1unused_slot", self.descriptor, count=1)
        self.refused("RESERVED_DECLARATION", descriptor=old)

    def test_reserved_cannot_be_playable(self):
        scene = selector_edit(self.scene, "england", "slave")
        scene = selector_edit(scene, "slave", "england", "nonplayable")
        self.refused("RESERVED_SELECTABLE", scene=scene)

    def test_reserved_cannot_be_unlockable(self):
        scene = selector_edit(self.scene, "slave", "", "nonplayable")
        scene = scene.replace(b"unlockable\n", b"unlockable\nslave\n", 1)
        self.refused("RESERVED_SELECTABLE", scene=scene)

    def test_reserved_special_type_required(self):
        self.refused("RESERVED_SPECIAL_TYPE", descriptor=self.descriptor.replace(b"slave_faction", b"ordinary_faction", 1))

    def test_special_slave_type_cannot_be_assigned_to_another_slot(self):
        self.refused("RESERVED_SPECIAL_TYPE", descriptor=self.descriptor.replace(b"papal_faction", b"slave_faction", 1))

    def test_duplicate_native_declaration_refused(self):
        self.refused("DUPLICATE_DECLARATION", descriptor=self.descriptor + b"\nfaction england\n")

    def test_duplicate_reserved_special_type_refused(self):
        descriptor = self.descriptor.replace(b"slave_faction", b"slave_faction\nspecial_faction_type slave_faction", 1)
        self.refused("DUPLICATE_SPECIAL_TYPE", descriptor=descriptor)

    def test_duplicate_within_playable_refused(self):
        self.refused("DUPLICATE_SELECTOR", scene=selector_edit(self.scene, "england", "france"))

    def test_duplicate_across_sections_refused(self):
        self.refused("DUPLICATE_SELECTOR", scene=selector_edit(self.scene, "mexica", "england", "nonplayable"))

    def test_omitted_nonplayable_declaration_refused(self):
        self.refused("UNCLASSIFIED_DECLARATION", scene=selector_edit(self.scene, "mexica", "", "nonplayable"))

    def test_selection_order_changes_require_review(self):
        scene = selector_edit(self.scene, "england", "temporary_token")
        scene = selector_edit(scene, "france", "england")
        scene = selector_edit(scene, "temporary_token", "france")
        self.refused("SELECTOR_BASELINE", scene=scene)

    def test_collision_sensitive_formed_tokens_do_not_replace_donor_identities(self):
        for existing, formed in [("castile", "spain"), ("novgorod", "russia"), ("georgia", "timurids")]:
            with self.subTest(existing=existing, formed=formed):
                scene = selector_edit(self.scene, existing, formed)
                scene = selector_edit(scene, formed, existing, "nonplayable")
                self.refused("SELECTOR_BASELINE", scene=scene)

    def test_native_order_changes_require_review(self):
        descriptor = re.sub(rb"(?m)^(faction\s+)england(?=\r?$)", rb"\1temporary_token", self.descriptor, count=1)
        descriptor = re.sub(rb"(?m)^(faction\s+)france(?=\r?$)", rb"\1england", descriptor, count=1)
        descriptor = descriptor.replace(b"temporary_token", b"france", 1)
        self.refused("DECLARATION_BASELINE", descriptor=descriptor)

    def test_malformed_declaration_header_refused(self):
        self.refused("DECLARATION_SYNTAX", descriptor=self.descriptor + b"\nfaction extra, invented_flag\n")

    def test_missing_or_repeated_sections_fail_closed(self):
        self.refused("SELECTOR_STRUCTURE", scene=self.scene.replace(b"unlockable\nend\n", b"", 1))
        self.refused("SELECTOR_STRUCTURE", scene=self.scene.replace(b"unlockable\n", b"playable\n", 1))

    def test_missing_end_or_extra_header_directive_refused(self):
        self.refused("SELECTOR_SYNTAX", scene=self.scene.replace(b"unlockable\nend\n", b"unlockable\n", 1))
        self.refused("SELECTOR_STRUCTURE", scene=self.scene.replace(b"start_date ", b"unknown_directive ", 1))

    def test_truncated_selector_prefix_is_not_a_full_input(self):
        self.refused("SELECTOR_STRUCTURE", scene=self.scene.split(b"start_date ", 1)[0])

    def test_campaign_must_match(self):
        self.refused("CAMPAIGN_HEADER", scene=self.scene.replace(b"campaign imperial_campaign", b"campaign unrelated_campaign", 1))

    def test_comments_do_not_create_declarations_or_selectors(self):
        result = self.check(descriptor=self.descriptor + b"\n; faction invented_faction\n",
                            scene=b"; playable\n; invented_faction\n" + self.scene)
        self.assertEqual(result["selector_counts"]["playable"], 65)
        self.assertEqual(result["input_identity"], "SELECTOR_COMPATIBLE_OTHER_BYTES_FULL_SOURCE_NOT_VALIDATED")

    def test_unrelated_body_changes_are_not_accepted_as_exact_source70(self):
        scene = self.scene.replace(b"denari 10000", b"denari 10001", 1)
        self.assertNotEqual(scene, self.scene)
        result = self.check(scene=scene)
        self.assertEqual(result["input_identity"], "SELECTOR_COMPATIBLE_OTHER_BYTES_FULL_SOURCE_NOT_VALIDATED")
        self.assertFalse(result["limits"]["campaign_body_or_ownership_validated"])

    def test_lfs_and_unsupported_encoding_refused(self):
        self.refused("LFS_POINTER", descriptor=b"version https://git-lfs.github.com/spec/v1\n")
        self.refused("ENCODING", scene=b"\xff")
        self.refused("ENCODING", descriptor=b"\x00" + self.descriptor)

    def test_unreviewed_contract_refused(self):
        self.refused("CONTRACT_PIN", contract=self.contract.replace(b"Independent Sovereignties", b"Independents"))

    def test_real_cli_accepts_explicit_baseline_paths(self):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--descriptor",
                                 str(FIXTURE / "fixtures/descr_sm_factions.txt"), "--scene",
                                 str(FIXTURE / "fixtures/descr_strat.txt")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(json.loads(result.stdout)["input_identity"], "EXACT_SOURCE70_FIXTURE")

    def test_real_cli_refuses_explicit_unknown_selector(self):
        with tempfile.TemporaryDirectory(prefix="dlva-selector-test-") as folder:
            scene = Path(folder) / "bad-scene.txt"
            scene.write_bytes(selector_edit(self.scene, "england", "invented_faction"))
            before = scene.read_bytes()
            result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--descriptor",
                                     str(FIXTURE / "fixtures/descr_sm_factions.txt"), "--scene", str(scene)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)["code"], "UNDECLARED_SELECTOR")
            self.assertEqual(scene.read_bytes(), before)

    def test_real_cli_has_no_implicit_root_or_shadow_fallback(self):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--descriptor",
                                 str(FIXTURE / "fixtures/absent-shadow.txt"), "--scene",
                                 str(FIXTURE / "fixtures/descr_strat.txt")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["code"], "INPUT_IO")


if __name__ == "__main__":
    unittest.main()
