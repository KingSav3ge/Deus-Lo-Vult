import importlib.util
from pathlib import Path
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
spec = importlib.util.spec_from_file_location("gr_graph", TOOLS / "audit_gr_feature_graph.py")
gr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gr)


class GRGraphTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
