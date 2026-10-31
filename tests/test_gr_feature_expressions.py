"""Expression continuation and closure-scope regressions; synthetic sources only."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_gr_feature_context import cli, graph


class GRExpressionTests(unittest.TestCase):
    def test_exact_twenty_one_coordinator_expression_fixtures(self):
        fixture = json.loads((Path(__file__).parent / 'fixtures/gr-expression-coordinator.json').read_text())
        self.assertEqual(len(fixture['cases']), 21)
        for case in fixture['cases']:
            with self.subTest(case=case['id']), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                entries = {}
                for index, (path, text) in enumerate(case['sources'].items()):
                    raw = text.encode()
                    entries[str(index)] = {'source_relative_path': path, 'bytes': len(raw),
                        'sha256': hashlib.sha256(raw).hexdigest(), 'encoding': 'gzip+base64',
                        'payload': base64.b64encode(gzip.compress(raw, mtime=0)).decode()}
                bundle, output = folder / 'bundle.json', folder / 'report.json'
                bundle.write_text(json.dumps({'schema': 'dlva-feature-source-bundle/1', 'files': entries}))
                result = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve().parents[1] / 'tools/audit_gr_feature_graph.py'),
                    '--bundle', str(bundle), '--entry', 'script/main.nut', '--baseline-commit', 'cb45f9f', '--output', str(output)],
                    capture_output=True, text=True)
                self.assertEqual(result.returncode, case['expected_exit'], result.stderr)
                report = json.loads(output.read_text())
                gap = next((edge for edge in report['imports'] if edge['name'] == 'gap'), None)
                self.assertEqual(gap['requirement'] if gap else None, case['expected_gap_requirement'])
                if case['id'] == 'root_required_ambiguous':
                    self.assertEqual(gap['status'], 'ambiguous')
                    self.assertEqual(len(gap['candidate_paths']), 2)
                self.assertEqual(report['runtime_api_compatibility'], 'untested')
                self.assertFalse(report['runtime_tested'])
                self.assertFalse(report['donor_code_executed'])

    def check(self, text, expected_exit, expected_states):
        with tempfile.TemporaryDirectory() as tmp:
            result, report = cli(Path(tmp), text)
            self.assertEqual(result.returncode, expected_exit, result.stderr)
            self.assertEqual([(x['name'], x['requirement']) for x in report['imports']], expected_states)
            self.assertEqual(report['runtime_api_compatibility'], 'untested')
            self.assertFalse(report['runtime_tested'])
            self.assertFalse(report['donor_code_executed'])

    def test_grouped_loader_callees_remain_required(self):
        for text in ['(require)("gap");', '(::require)("gap");', '((::require))("gap");',
                     '( /* comment */ ::require /* comment */ )("gap");']:
            with self.subTest(text=text):
                self.check(text, 1, [('gap', 'required')])

    def test_grouped_calls_preserve_optional_disabled_and_unknown_contexts(self):
        cases = [
            ('try { (::require)("gap"); } catch(e) {}', 'optional'),
            ('if(false) (::require)("gap");', 'disabled'),
            ('if(flag) (::require)("gap");', 'conditional'),
            ('function later() { (::require)("gap"); }', 'unknown'),
        ]
        for text, state in cases:
            with self.subTest(state=state):
                self.check(text, 0, [('gap', state)])

    def test_grouping_does_not_turn_members_or_aliases_into_loader_calls(self):
        self.check('(object.require)("gap"); (::object.require)("other"); local load=require; (load)("alias");', 0, [])

    def test_named_and_anonymous_default_headers_are_eager(self):
        for text in ['function later(x=require("gap")) {}',
                     'local function later(x=require("gap")) {}',
                     'local later=function(x=require("gap")) {};']:
            with self.subTest(text=text):
                self.check(text, 1, [('gap', 'required')])

    def test_bound_environment_and_default_headers_are_distinct_from_body(self):
        for prefix in ['function later', 'local later=function']:
            text = prefix + '[makeEnv(require("env"))](x=require("default")) { require("body"); };'
            with self.subTest(prefix=prefix):
                self.check(text, 1, [('env', 'required'), ('default', 'required'), ('body', 'unknown')])

    def test_eager_headers_inherit_their_enclosing_guard_or_handler(self):
        self.check('if(false) function later[require("env")](x=require("default")) {} require("gap");',
                   1, [('env', 'disabled'), ('default', 'disabled'), ('gap', 'required')])
        self.check('try function later(x=require("default")) {} catch(e) {}', 0, [('default', 'optional')])

    def test_anonymous_unbraced_bodies_are_deferred_and_bounded(self):
        self.check('local later=function() require("body"); require("gap");', 1,
                   [('body', 'unknown'), ('gap', 'required')])
        self.check('local later=function() if(false) ::require("body"); require("gap");', 1,
                   [('body', 'disabled'), ('gap', 'required')])
        self.check('local later=function() try { require("body"); } catch(e) {} require("gap");', 1,
                   [('body', 'optional'), ('gap', 'required')])

    def test_unbraced_closures_inside_argument_lists_are_bounded(self):
        self.check('register(function() require("body")); require("gap");', 1,
                   [('body', 'unknown'), ('gap', 'required')])
        self.check('register(function() if(false) (::require)("body")); require("gap");', 1,
                   [('body', 'disabled'), ('gap', 'required')])

    def test_multiline_operator_continuations_retain_disabled_scope(self):
        for expression in ['"prefix" +\nrequire("gap")', 'amount *\nrequire("gap")',
                           'amount /\nrequire("gap")', 'amount -\nrequire("gap")',
                           'flag &&\nrequire("gap")', 'flag ||\nrequire("gap")',
                           'flag ?\nrequire("gap") : "other"', 'flag ? "other" :\nrequire("gap")']:
            with self.subTest(expression=expression):
                self.check('if(false) local value = '+expression+';', 0, [('gap', 'disabled')])

    def test_multiline_lambda_header_and_body_retain_deferred_scope(self):
        for text in ['local later=@()\n require("body"); require("gap");',
                     'local later=@() "prefix" +\n require("body"); require("gap");']:
            with self.subTest(text=text):
                self.check(text, 1, [('body', 'unknown'), ('gap', 'required')])

    def test_lambda_does_not_hide_other_argument_or_default_imports(self):
        self.check('register(@() require("body"), require("eager"));', 1,
                   [('body', 'unknown'), ('eager', 'required')])
        self.check('local later=@(x=require("default")) require("body");', 1,
                   [('default', 'required'), ('body', 'unknown')])

    def test_unbraced_try_multiline_expression_keeps_caught_scope(self):
        self.check('try local value="prefix" +\n require("optional"); catch(e) {} require("gap");',
                   1, [('optional', 'optional'), ('gap', 'required')])

    def test_postfix_increment_does_not_continue_into_next_statement(self):
        for operator in ['++', '--']:
            with self.subTest(operator=operator):
                self.check('if(false) local value=counter'+operator+'\n require("gap");', 1,
                           [('gap', 'required')])

    def test_parenthesized_arguments_and_concatenation_remain_dynamic_review(self):
        report = graph('require(("gap")); (::require)("ga"+"p");')
        self.assertEqual(report['imports'], [])
        self.assertEqual(len(report['dynamic_requires']), 2)
        self.assertEqual(report['required_dependency_failures'], [])

    def test_alias_member_and_invocation_limits_are_explicit(self):
        report = graph('local load=require; load("alias"); object.require("member"); require("ga"+"p");')
        self.assertFalse(report['dependency_closure_verified'])
        for field in ['alias_and_binding_resolution', 'member_loader_resolution', 'constant_folding', 'function_invocation_analysis']:
            self.assertEqual(report['analysis_limits'][field], 'not_performed')
        self.assertEqual(report['required_dependency_failures'], [])


if __name__ == '__main__':
    unittest.main()
