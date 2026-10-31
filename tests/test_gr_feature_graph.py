import importlib.util
import base64
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
spec = importlib.util.spec_from_file_location("gr_graph", TOOLS / "audit_gr_feature_graph.py")
gr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gr)


class GRGraphTests(unittest.TestCase):
    def audit(self, text, extra=None):
        files = {"main": text.encode(), **(extra or {})}
        metadata = {sid: {"source_relative_path": "script/" + sid + ".nut"} for sid in files}
        return gr.graph(files, metadata, "script/main.nut", "baseline", "sha")

    def test_comments_and_quoted_code_do_not_create_imports(self):
        text = '''// require("disabled")
        /* require("disabled2") */
        local text = "require(\\"string-only\\")";
        require /* annotation */ ("active");
        if (config) require("conditional");'''
        imports, dynamic = gr.literal_imports(text)
        self.assertEqual([x["name"] for x in imports], ["active", "conditional"])
        self.assertEqual(dynamic, [])

    def test_verbatim_string_and_dynamic_imports_are_distinct(self):
        imports, dynamic = gr.literal_imports('require(@"static"); require(moduleName); local x = @"require(""ignored"")";')
        self.assertEqual([x["name"] for x in imports], ["static"])
        self.assertEqual(len(dynamic), 1)

    def test_graph_reports_missing_import_and_handles_cycle(self):
        files = {"main": b'require("second"); require("external");', "second": b'require("main");'}
        metadata = {sid: {"source_relative_path": "script/" + sid + ".nut"} for sid in files}
        result = gr.graph(files, metadata, "script/main.nut", "baseline", "sha")
        self.assertEqual(result["reachable_source_candidates"], 2)
        self.assertEqual([x["name"] for x in result["missing_literal_imports"]], ["external"])
        self.assertFalse(result["donor_code_executed"])

    def test_ambiguous_basenames_are_not_silently_selected(self):
        files = {"main": b'require("shared");', "a": b'', "b": b''}
        metadata = {"main": {"source_relative_path": "script/main.nut"},
                    "a": {"source_relative_path": "a/shared.nut"}, "b": {"source_relative_path": "b/shared.nut"}}
        result = gr.graph(files, metadata, "script/main.nut", "baseline", "sha")
        self.assertEqual(len(result["ambiguous_literal_imports"]), 1)
        self.assertEqual(result["reachable_source_candidates"], 1)
        self.assertEqual(len(result["required_dependency_failures"]), 1)

    def test_required_missing_is_a_failure_but_game_api_is_untested(self):
        result = self.audit('require("required"); require("game.ui");')
        self.assertEqual([x["name"] for x in result["required_dependency_failures"]], ["required"])
        self.assertEqual(result["external_runtime_imports"][0]["name"], "game.ui")
        self.assertEqual(result["runtime_api_compatibility"], "untested")

    def test_optional_fallback_is_preserved_across_lines_and_transitive_loads(self):
        result = self.audit('''try {
            require("optional");
            require("available");
        } catch (error) {
            local fallback = true;
        }''', {"available": b'require("also_optional");'})
        self.assertEqual(result["required_dependency_failures"], [])
        self.assertTrue(all(x["effective_requirements"] == ["optional"] for x in result["missing_literal_imports"]))
        self.assertEqual(len(result["missing_literal_imports"]), 2)

    def test_catch_rethrow_does_not_claim_optional_fallback(self):
        result = self.audit('try { require("unknown"); } catch(e) { throw e; }')
        self.assertEqual(result["imports"][0]["requirement"], "unknown")
        self.assertEqual(result["required_dependency_failures"], [])

    def test_conditional_disabled_and_literal_true_guards(self):
        result = self.audit('''if (flag) require("conditional");
        if (false) { require("off"); }
        if (true) require("on");
        if (false) require("off2"); else require("on2");''')
        states = {x["name"]: x["requirement"] for x in result["imports"]}
        self.assertEqual(states, {"conditional": "conditional", "off": "disabled", "on": "required", "off2": "disabled", "on2": "required"})
        self.assertEqual([x["name"] for x in result["required_dependency_failures"]], ["on", "on2"])

    def test_disabled_sources_not_traversed_and_conditional_paths_not_promoted(self):
        result = self.audit('if (false) require("off"); if (flag) require("later");',
                            {"off": b'require("not_reached");', "later": b'require("conditional_gap");'})
        self.assertEqual(result["reachable_source_candidates"], 2)
        self.assertEqual(result["required_dependency_failures"], [])
        gap = next(x for x in result["imports"] if x["name"] == "conditional_gap")
        self.assertEqual(gap["requirement"], "required")
        self.assertEqual(gap["effective_requirements"], ["conditional"])

    def test_required_path_wins_if_same_module_also_loaded_optionally(self):
        result = self.audit('try { require("shared"); } catch(e) {} require("shared");',
                            {"shared": b'require("gap");'})
        self.assertEqual([x["name"] for x in result["required_dependency_failures"]], ["gap"])
        self.assertEqual(result["required_dependency_failures"][0]["effective_requirements"], ["optional", "required"])

    def test_function_bodies_and_unmodelled_controls_keep_unknown_state(self):
        result = self.audit('''function deferred() { require("function_gap"); }
        while (flag) require("loop_gap");
        local callback = function() { require("callback_gap"); };''')
        self.assertEqual([x["requirement"] for x in result["imports"]], ["unknown"] * 3)
        self.assertEqual(result["required_dependency_failures"], [])

    def test_short_circuit_and_member_methods_are_not_required_loader_calls(self):
        result = self.audit('flag && require("maybe"); object.require("method");')
        self.assertEqual([(x["name"], x["requirement"]) for x in result["imports"]], [("maybe", "conditional")])

    def test_unbalanced_source_is_rejected(self):
        with self.assertRaises(gr.PortError):
            self.audit('if (flag) { require("gap");')

    def test_nested_function_fallback_and_semicolon_free_else_retain_states(self):
        result = self.audit('''function later() { try { require("optional"); } catch(e) {} }
        if (true) require("on") else require("off");
        local deferred = @(arg) require("lambda_gap");''')
        self.assertEqual([(x["name"], x["requirement"]) for x in result["imports"]],
                         [("optional", "optional"), ("on", "required"), ("off", "disabled"), ("lambda_gap", "unknown")])

    def run_cli(self, root, text):
        bundle = root / "source.json"
        data = text.encode()
        bundle.write_text(json.dumps({"schema": "dlva-feature-source-bundle/1", "files": {"main": {
            "source_relative_path": "script/main.nut", "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data), "encoding": "gzip+base64", "payload": base64.b64encode(gzip.compress(data)).decode()}}}))
        output = root / "report.json"
        result = subprocess.run([sys.executable, "-B", str(TOOLS / "audit_gr_feature_graph.py"),
            "--bundle", str(bundle), "--entry", "script/main.nut", "--baseline-commit", "baseline", "--output", str(output)],
            capture_output=True, text=True)
        return result, output

    def test_cli_exits_nonzero_and_keeps_report_for_required_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, output = self.run_cli(Path(tmp), 'require("required");')
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(json.loads(output.read_text())["static_validation"], "failed_required_dependencies")

    def test_cli_optional_missing_exits_success_without_claiming_runtime_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, output = self.run_cli(Path(tmp), 'try { require("optional"); } catch(e) {}')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(json.loads(output.read_text())["runtime_tested"])

    def test_cli_rejects_metadata_passed_as_source_bundle_without_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundle = root / "metadata.json"
            bundle.write_text(json.dumps({"schema": "dlva-gr-portable-dependencies/1", "requires": []}))
            output = root / "report.json"
            result = subprocess.run([sys.executable, "-B", str(TOOLS / "audit_gr_feature_graph.py"),
                "--bundle", str(bundle), "--entry", "main.nut", "--baseline-commit", "baseline", "--output", str(output)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Unsupported source bundle", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
