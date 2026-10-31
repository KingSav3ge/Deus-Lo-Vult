"""Synthetic metadata fixtures: no donor source payloads or local donor paths."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import audit_gr_feature_graph as gr


class GRMetadataTests(unittest.TestCase):
    def fixture(self, root, requirement="required_by_main_loader", target=True):
        self.dependencies = {
            "schema": "dlva-gr-portable-dependencies/1", "mainSourceId": "main",
            "loaderBaselineComment": "claimed baseline", "launcherProfileRequirement": "claimed profile",
            "baselineQualification": "untested", "requires": [{
                "sourceId": "main", "line": 1, "module": "other", "guards": [],
                "guardState": "unconditional_lexical", "sameLineTryCatch": False,
                "targetSourceIds": ["other"] if target else [], "resolution": "resolved" if target else "unresolved_or_external_module",
                "requirement": requirement, "reason": "Synthetic evidence", "externalRuntimeSupplied": False}],
            "overlayDirectives": []}
        self.documents = {"sources.json": [{"id": "main", "sha256": "a" * 64}, {"id": "other", "sha256": "b" * 64}],
            "feature-entrypoints.json": {"schema": "dlva-mechanics-feature-entrypoints/1", "entries": [{"sourceId": "main", "sourceSha256": "a" * 64}]},
            "gr-dependencies.json": self.dependencies}
        self.save(root)

    def save(self, root):
        members = []
        for name, value in self.documents.items():
            data = (json.dumps(value) + "\n").encode()
            (root / name).write_bytes(data)
            members.append({"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        (root / "FILE-MANIFEST.json").write_text(json.dumps({"schema": "dlva-portable-file-manifest/1", "donorPayloadsIncluded": False, "files": members}))

    def audit(self, root):
        self.save(root)
        return gr.assess(gr.audit_metadata(root, "baseline"))

    def cli(self, root):
        return subprocess.run([sys.executable, "-B", str(TOOLS / "audit_gr_feature_graph.py"),
            "--mechanics-index", str(root), "--baseline-commit", "baseline", "--output", str(root.parent / (root.name + "-report.json"))],
            capture_output=True, text=True)

    def test_cli_required_missing_fails_and_retains_metadata_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "index"
            root.mkdir()
            self.fixture(root, target=False)
            result = self.cli(root)
            self.assertEqual(result.returncode, 1, result.stderr)
            report = json.loads((root.parent / "index-report.json").read_text())
            self.assertEqual(report["input_kind"], "mechanics_metadata_only")
            self.assertFalse(report["input_receipt"]["source_bytes_verified_here"])
            self.assertEqual(report["imports"][0]["source_sha256"], "a" * 64)

    def test_optional_missing_is_nonfatal_and_retains_catch_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root, "optional_error_handled", target=False)
            self.dependencies["requires"][0]["sameLineTryCatch"] = True
            report = self.audit(root)
            self.assertEqual(report["required_dependency_failures"], [])
            self.assertEqual(report["missing_literal_imports"][0]["requirement"], "optional")
            self.assertTrue(report["imports"][0]["evidence"]["same_line_try_catch"])

    def test_conditional_disabled_unknowns_and_contradictions_remain_nonfatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root, target=False)
            prototype = self.dependencies["requires"][0]
            self.dependencies["requires"] = [
                {**prototype, "requirement": "conditional_call_path_dependency"},
                {**prototype, "requirement": "disabled_optional_in_this_snapshot", "guardState": "literal_false_guard",
                 "guards": [{"expression": "OFF", "literalValue": False}]},
                {**prototype, "requirement": "future_unknown_classification"},
                {**prototype, "sameLineTryCatch": True},
                {**prototype, "guards": [{"expression": "MAYBE", "literalValue": None}]}]
            report = self.audit(root)
            self.assertEqual([x["requirement"] for x in report["imports"]], ["conditional", "disabled", "unknown", "unknown", "unknown"])
            self.assertEqual(report["required_dependency_failures"], [])

    def test_six_enabled_overlay_modules_are_required_with_pinned_source_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            prototype = self.dependencies["requires"][0]
            self.dependencies["requires"] = [{**prototype, "module": f"overlay_{i}", "requirement": "required_by_enabled_main_flag",
                "guards": [{"expression": f"FLAGS.module{i}", "literalValue": True}], "guardState": "literal_true_guards"} for i in range(6)]
            report = self.audit(root)
            self.assertEqual(report["requirement_counts"], {"required": 6})
            self.assertTrue(all(x["candidate_sha256"] == {"other": "b" * 64} for x in report["imports"]))

    def test_launcher_only_absence_does_not_invent_optional_or_fatal_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            self.dependencies["overlayDirectives"] = [{"sourceId": "main", "line": 10, "source": "launcher_only.nut",
                "target": "script/launcher_only.nut", "physicalSourceExists": False, "originalSourceId": None,
                "originalSourceSha256": None, "requirement": "manifest_source_absent_no_main_require_observed",
                "fatalityAssessment": "No outcome inferred"}]
            report = self.audit(root)
            directive = report["launcher_directives"][0]
            self.assertEqual(directive["requirement"], "unknown")
            self.assertEqual(directive["fatality"], "unknown")
            self.assertEqual(report["required_dependency_failures"], [])

    def test_external_engine_require_is_untested_rather_than_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root, target=False)
            self.dependencies["requires"][0].update(module="game.events", externalRuntimeSupplied=True, resolution="external_m2ex_runtime_module")
            report = self.audit(root)
            self.assertEqual(report["required_dependency_failures"], [])
            self.assertEqual(report["runtime_api_compatibility"], "untested")
            self.assertEqual(report["imports"][0]["status"], "external_runtime_untested")

    def test_tampered_metadata_member_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            (root / "gr-dependencies.json").write_text('{}')
            with self.assertRaisesRegex(gr.PortError, "integrity mismatch"):
                gr.audit_metadata(root, "baseline")

    def test_stale_source_join_and_unlisted_payload_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            self.documents["feature-entrypoints.json"]["entries"][0]["sourceSha256"] = "c" * 64
            with self.assertRaisesRegex(gr.PortError, "identity mismatch"):
                self.audit(root)
            self.fixture(root)
            (root / "donor.nut").write_text("synthetic payload")
            with self.assertRaisesRegex(gr.PortError, "unlisted"):
                gr.audit_metadata(root, "baseline")

    def test_source_bundle_is_not_accepted_as_mechanics_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            (root / "FILE-MANIFEST.json").write_text(json.dumps({"schema": "dlva-feature-source-bundle/1", "files": {}}))
            with self.assertRaisesRegex(gr.PortError, "metadata-only"):
                gr.audit_metadata(root, "baseline")


if __name__ == "__main__":
    unittest.main()
