"""Adversarial statement-boundary and root-loader regressions from integration QA."""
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
import audit_gr_feature_graph as gr


POST_STATEMENT_PROBES = {
    "while": 'while (false) {} require("gap");',
    "for": 'for (local i=0; i<0; i++) {} require("gap");',
    "foreach": 'foreach (item in []) {} require("gap");',
    "do_while": 'do {} while (false); require("gap");',
    "while_nested_body": 'while (false) { if (flag) { require("body"); } } require("gap");',
    "loop_in_block": '{ while (false) {} require("gap"); }',
    "loop_in_true_if": 'if (true) { while (false) {} require("gap"); }',
    "loop_in_disabled_if": 'if (false) { while (false) {} require("off"); } require("gap");',
    "nested_loops": 'while (false) { for (;;) {} } require("gap");',
    "switch": 'switch (0) { case 1: require("branch"); break; } require("gap");',
    "class": 'class Deferred { function member() { require("body"); } } require("gap");',
    "function_control": 'function later() { local gate=flag && true; } require("gap");',
    "function_lambda": 'function later() { local callback=@(x) x; } require("gap");',
    "for_empty_statement": 'for (;false;); require("gap");',
    "foreach_single_statement": 'foreach (x in []) require("body"); require("gap");',
    "while_single_if_else": 'while (false) if (flag) require("body"); else require("other"); require("gap");',
}


def graph(text, additional=None):
    files = {"main": text.encode(), **(additional or {})}
    metadata = {sid: {"source_relative_path": "script/" + sid + ".nut"} for sid in files}
    return gr.graph(files, metadata, "script/main.nut", "baseline", "sha")


def cli(root, text, additional=None):
    sources = {"main": text.encode(), **(additional or {})}
    files = {sid: {"source_relative_path": "script/" + sid + ".nut", "bytes": len(data),
                  "sha256": hashlib.sha256(data).hexdigest(), "encoding": "gzip+base64",
                  "payload": base64.b64encode(gzip.compress(data)).decode()} for sid, data in sources.items()}
    path = root / "source.json"
    path.write_text(json.dumps({"schema": "dlva-feature-source-bundle/1", "files": files}))
    report = root / "report.json"
    result = subprocess.run([sys.executable, "-B", str(TOOLS / "audit_gr_feature_graph.py"),
        "--bundle", str(path), "--entry", "script/main.nut", "--baseline-commit", "baseline", "--output", str(report)],
        capture_output=True, text=True)
    return result, json.loads(report.read_text()) if report.exists() else None


class GRContextTests(unittest.TestCase):
    def test_all_six_coordinator_regressions_and_four_formatting_controls(self):
        cases = [
            ('while_scope_leak', 'while (false) {} require("gap");', {}, 1),
            ('for_scope_leak', 'for (local i=0; i<0; ++i) {} require("gap");', {}, 1),
            ('foreach_scope_leak', 'foreach (x in []) {} require("gap");', {}, 1),
            ('disabled_function_scope_leak', 'if (false) function unused() {} require("gap");', {}, 1),
            ('root_qualified_require_omitted', '::require("gap");', {}, 1),
            ('root_qualified_transitive_omitted', 'require("shared");', {'shared': b'::require("gap");'}, 1),
            ('direct_control', 'require("gap");', {}, 1),
            ('newline_control', 'while (false) {}\nrequire("gap");', {}, 1),
            ('semicolon_control', 'while (false) {}; require("gap");', {}, 1),
            ('member_method_control', 'object.require("gap");', {}, 0),
        ]
        for name, source, extra, expected in cases:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as tmp:
                result, report = cli(Path(tmp), source, extra)
                self.assertEqual(result.returncode, expected, result.stderr)
                failures = [edge for edge in report['required_dependency_failures'] if edge['name'] == 'gap']
                self.assertEqual(len(failures), int(expected == 1))
                self.assertEqual(report['runtime_api_compatibility'], 'untested')
                self.assertFalse(report['runtime_tested'])
                self.assertFalse(report['donor_code_executed'])

    def test_exact_root_qualified_repro_is_required_and_cli_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, report = cli(Path(tmp), '::require("gap");')
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual([x["name"] for x in report["required_dependency_failures"]], ["gap"])
            self.assertEqual(report["imports"][0]["call_form"], "root_qualified")

    def test_post_statement_imports_restore_outer_requirement_in_inventory_and_cli(self):
        for name, source in POST_STATEMENT_PROBES.items():
            for qualification in ("", "::"):
                text = source.replace('require("gap")', qualification + 'require("gap")')
                with self.subTest(probe=name, qualification=qualification), tempfile.TemporaryDirectory() as tmp:
                    result, report = cli(Path(tmp), text)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    failures = [x["name"] for x in report["required_dependency_failures"]]
                    self.assertEqual(failures, ["gap"])
                    gap = next(x for x in report["imports"] if x["name"] == "gap")
                    self.assertEqual(gap["requirement"], "required")
                    expected_evidence = ([{"kind": "guard", "value": True, "expression": "true", "line": 1}]
                                         if name == "loop_in_true_if" else
                                         [{"kind": "top_level", "reason": "uncaught literal load-context call"}])
                    self.assertEqual(gap["evidence"], expected_evidence)

    def test_root_qualified_calls_are_traced_in_required_transitive_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, report = cli(Path(tmp), '::require("second");', {"second": b'::require("gap");'})
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(report["reachable_source_candidates"], 2)
            self.assertEqual([x["name"] for x in report["required_dependency_failures"]], ["gap"])

    def test_qualified_calls_retain_optional_conditional_disabled_and_unknown_contexts(self):
        sources = {
            "optional": 'try { while(false) {} ::require("gap"); } catch(e) {}',
            "conditional": 'if (flag) { while(false) {} ::require("gap"); }',
            "disabled": 'if (false) { while(false) {} ::require("gap"); }',
            "unknown": 'function later() { while(false) {} ::require("gap"); }',
        }
        for state, source in sources.items():
            with self.subTest(state=state), tempfile.TemporaryDirectory() as tmp:
                result, report = cli(Path(tmp), source)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(report["imports"][0]["requirement"], state)
                self.assertEqual(report["required_dependency_failures"], [])

    def test_caught_loop_does_not_leak_optionality_to_following_root_call(self):
        report = graph('try { while(false) {} ::require("optional"); } catch(e) {} ::require("gap");')
        self.assertEqual([(x["name"], x["requirement"]) for x in report["imports"]], [("optional", "optional"), ("gap", "required")])
        self.assertEqual([x["name"] for x in report["required_dependency_failures"]], ["gap"])

    def test_root_call_in_expression_and_member_calls_are_distinguished(self):
        report = graph('local module=::require("gap"); object.require("member"); ::object.require("root_member");')
        self.assertEqual([x["name"] for x in report["imports"]], ["gap"])
        self.assertEqual(report["imports"][0]["call_form"], "root_qualified")

    def test_root_dynamic_calls_remain_inventory_unknowns_without_invented_names(self):
        report = graph('::require(moduleName); ::require("prefix" + suffix);')
        self.assertEqual(report["imports"], [])
        self.assertEqual(len(report["dynamic_requires"]), 2)
        self.assertTrue(all(x["status"] == "dynamic_or_nonliteral_require_needs_review" for x in report["dynamic_requires"]))
        self.assertTrue(all(x["call_form"] == "root_qualified" for x in report["dynamic_requires"]))

    def test_named_function_declarations_are_not_loader_calls(self):
        report = graph('function require(x) {} function namespaced::require(x) {} ::require("gap");')
        self.assertEqual([x["name"] for x in report["imports"]], ["gap"])
        self.assertEqual(report["dynamic_requires"], [])

    def test_unbraced_try_catch_preserves_fallback_and_ends_before_next_statement(self):
        report = graph('try ::require("optional"); catch(e) local fallback=true; ::require("gap");')
        self.assertEqual([(x["name"], x["requirement"]) for x in report["imports"]], [("optional", "optional"), ("gap", "required")])

    def test_post_loop_gap_fails_inside_required_transitive_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, report = cli(Path(tmp), 'require("second");',
                                 {"second": b'while (false) {} ::require("gap");'})
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual([x["name"] for x in report["required_dependency_failures"]], ["gap"])
            self.assertEqual(report["required_dependency_failures"][0]["effective_requirements"], ["required"])

    def test_incomplete_compound_statements_are_rejected(self):
        for source in ('while (flag)', 'for(;;)', 'do {}', 'try {}', 'class Missing'):
            with self.subTest(source=source), self.assertRaises(gr.PortError):
                graph(source)


if __name__ == "__main__":
    unittest.main()
