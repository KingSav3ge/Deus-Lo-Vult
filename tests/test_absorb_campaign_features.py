import codecs
import base64
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / "tools" / "absorb_campaign_features.py"
spec = importlib.util.spec_from_file_location("feature_port", MODULE)
port = importlib.util.module_from_spec(spec)
spec.loader.exec_module(port)

SCRIPT = b'''script\r\ndeclare_counter phase\r\ndeclare_counter phase ; repeated declaration\r\nmonitor_event FactionTurnStart FactionIsLocal\r\nand I_CompareCounter phase = 0\r\nset_counter phase 1\r\nset_event_counter summer 1\r\nend_monitor\r\nend_script\r\n'''


class FeaturePortTests(unittest.TestCase):
    def audit(self, data=SCRIPT):
        return port.inspect_script(data, "original")

    def module(self):
        audit = self.audit()
        return {"id": "season", "counter_owners": {"phase": "season"},
                "owned_event_counters": ["summer"], "external_event_counters": [],
                "dependency_policy": "no_external_native_references", "programs": [
                    {"source": "original", "code_sha256": audit["programs"][0]["code_sha256"]}]}

    def test_comment_stripping_preserves_quoted_semicolon(self):
        self.assertEqual(port.active_code('historic_event "a;b" ; comment'), 'historic_event "a;b"')
        self.assertEqual(port.active_code('; set_counter bogus 1'), '')

    def test_script_and_event_counter_namespaces_are_distinct(self):
        audit = self.audit()
        self.assertEqual(audit["references"]["counter_writes"], ["phase"])
        self.assertEqual(audit["references"]["event_writes"], ["summer"])
        self.assertEqual(audit["duplicate_declarations"], {"phase": [2, 3]})

    def test_repair_preserves_every_program_and_line_ending(self):
        fixed, receipt = port.repair_duplicate_declarations(SCRIPT, "original")
        expected = SCRIPT.replace(b'declare_counter phase ; repeated declaration\r\n', b'')
        self.assertEqual(fixed, expected)
        self.assertEqual(receipt["removed_declaration_lines"], [3])
        self.assertEqual(port.repair_duplicate_declarations(fixed, "original")[0], fixed)

    def test_utf16_repair_preserves_bom_and_byte_order(self):
        for bom, encoding in [(codecs.BOM_UTF16_LE, "utf-16-le"), (codecs.BOM_UTF16_BE, "utf-16-be")]:
            with self.subTest(encoding=encoding):
                original = bom + SCRIPT.decode().encode(encoding)
                repaired, _ = port.repair_duplicate_declarations(original, "original")
                self.assertEqual(repaired, bom + SCRIPT.decode().replace('declare_counter phase ; repeated declaration\r\n', '').encode(encoding))

    def test_malformed_monitors_are_rejected_before_repair(self):
        for data in [b'monitor_event A TrueCondition\n', b'end_monitor\n',
                     b'monitor_event A TrueCondition\nmonitor_event B TrueCondition\nend_monitor\n']:
            with self.subTest(data=data):
                with self.assertRaises(port.PortError):
                    port.repair_duplicate_declarations(data, "bad")

    def test_case_collisions_are_reported_and_never_merged(self):
        data = b'declare_counter Phase\ndeclare_counter phase\n'
        repaired, _ = port.repair_duplicate_declarations(data, "case")
        self.assertEqual(repaired, data)
        self.assertEqual(self.audit(data)["case_collisions"], [["Phase", "phase"]])

    def test_composer_requires_complete_counter_and_event_ownership(self):
        audits = {"original": self.audit()}
        for key in ("counter_owners", "owned_event_counters"):
            spec = self.module()
            spec[key] = {} if key == "counter_owners" else []
            with self.subTest(key=key), self.assertRaises(port.PortError):
                port.compose_module(audits, spec)

    def test_composer_rejects_repeated_programs_and_stale_selectors(self):
        for change in ("duplicate", "stale"):
            spec = self.module()
            if change == "duplicate":
                spec["programs"] *= 2
            else:
                spec["programs"][0]["code_sha256"] = "0" * 64
            with self.subTest(change=change), self.assertRaises(port.PortError):
                port.compose_module({"original": self.audit()}, spec)

    def test_pilot_rejects_external_geography_or_trait_dependencies(self):
        script = SCRIPT.replace(b'and I_CompareCounter', b'and FactionLeaderTrait Nobility = 1\r\nand I_CompareCounter')
        audit = self.audit(script)
        spec = self.module()
        spec["programs"][0]["code_sha256"] = audit["programs"][0]["code_sha256"]
        with self.assertRaises(port.PortError):
            port.compose_module({"original": audit}, spec)

    def test_pilot_rejects_unrecognized_effects_instead_of_assuming_no_dependencies(self):
        script = SCRIPT.replace(b'set_counter phase 1', b'console_command add_money england 100\r\nset_counter phase 1')
        audit = self.audit(script)
        spec = self.module()
        spec["programs"][0]["code_sha256"] = audit["programs"][0]["code_sha256"]
        with self.assertRaises(port.PortError):
            port.compose_module({"original": audit}, spec)

    def setup_files(self, root):
        baseline = root / "baseline"
        baseline.mkdir()
        manifest = baseline / "CURRENT-BUILD.json"
        manifest.write_text(json.dumps({"edition": "test"}))
        donor = root / "donors" / "original.txt"
        donor.parent.mkdir()
        donor.write_bytes(SCRIPT)
        plan = {"edition": "test", "baseline_commit": "a" * 40,
                "current_build_sha256": port.digest(manifest.read_bytes()),
                "sources": [{"id": "original", "sha256": port.digest(SCRIPT)}], "modules": [self.module()]}
        plan_path = root / "plan.json"
        plan_path.write_text(json.dumps(plan))
        locations = root / "locations.json"
        locations.write_text(json.dumps({"original": str(donor)}))
        return baseline, donor, plan_path, locations

    def test_end_to_end_stages_only_review_files_and_preserves_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline, donor, plan, locations = self.setup_files(root)
            before = donor.read_bytes()
            summary = port.run(plan, locations, baseline, root / "candidate")
            self.assertEqual(donor.read_bytes(), before)
            self.assertFalse((root / "candidate" / "data").exists())
            self.assertFalse(summary["installed"])
            self.assertFalse(summary["runtime_tested"])
            self.assertEqual(summary["repairs"][0]["removed_declaration_lines"], [3])
            self.assertTrue((root / "candidate" / "season" / "monitors.inc.txt").is_file())

    def test_bad_hash_and_existing_or_nested_output_do_not_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline, donor, plan, locations = self.setup_files(root)
            for output in (root / "donors" / "candidate", baseline / "candidate", baseline):
                with self.subTest(output=output), self.assertRaises(port.PortError):
                    port.run(plan, locations, baseline, output)
            donor.write_bytes(SCRIPT + b'; changed\n')
            with self.assertRaises(port.PortError):
                port.run(plan, locations, baseline, root / "candidate")
            self.assertFalse((root / "candidate").exists())

    def test_baseline_identity_is_hash_pinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline, donor, plan, locations = self.setup_files(root)
            (baseline / "CURRENT-BUILD.json").write_text('{"edition":"test","modified":true}')
            with self.assertRaises(port.PortError):
                port.run(plan, locations, baseline, root / "candidate")
            self.assertFalse((root / "candidate").exists())

    def test_two_modules_cannot_own_the_same_counter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline, donor, plan_path, locations = self.setup_files(root)
            plan = json.loads(plan_path.read_text())
            second = self.module()
            second["id"] = "other"
            second["counter_owners"] = {"phase": "other"}
            plan["modules"].append(second)
            plan_path.write_text(json.dumps(plan))
            with self.assertRaises(port.PortError):
                port.run(plan_path, locations, baseline, root / "candidate")
            self.assertFalse((root / "candidate").exists())

    def test_bundle_reproduces_location_based_output_without_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline, donor, plan, locations = self.setup_files(root)
            bundle_path = root / "bundle.json"
            bundle_path.write_text(json.dumps({"schema": "dlva-feature-source-bundle/1", "files": {"original": {
                "encoding": "gzip+base64", "bytes": len(SCRIPT), "sha256": port.digest(SCRIPT),
                "payload": base64.b64encode(gzip.compress(SCRIPT, mtime=0)).decode()}}}))
            a = port.run(plan, locations, baseline, root / "a")
            b = port.run(plan, None, baseline, root / "b", bundle_path)
            self.assertEqual(a, b)
            self.assertEqual({p.relative_to(root / "a"): p.read_bytes() for p in (root / "a").rglob('*') if p.is_file()},
                             {p.relative_to(root / "b"): p.read_bytes() for p in (root / "b").rglob('*') if p.is_file()})
            bundle = json.loads(bundle_path.read_text())
            bundle["files"]["original"]["sha256"] = "0" * 64
            bundle_path.write_text(json.dumps(bundle))
            with self.assertRaises(port.PortError):
                port.read_bundle(bundle_path)

    def test_path_escape_and_duplicate_module_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline, donor, plan_path, locations = self.setup_files(root)
            plan = json.loads(plan_path.read_text())
            plan["modules"][0]["id"] = "../../escape"
            plan_path.write_text(json.dumps(plan))
            with self.assertRaises(port.PortError):
                port.run(plan_path, locations, baseline, root / "candidate")
            self.assertFalse((root / "candidate").exists())


if __name__ == "__main__":
    unittest.main()
