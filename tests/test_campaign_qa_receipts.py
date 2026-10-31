"""Public CLI regressions: real subprocess outcomes gate source-pinned receipts."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import py_compile
import importlib.util
import unittest
import test_campaign_candidates as base

ROOT = Path(__file__).resolve().parents[1]
PASS = 'import unittest\nclass Probe(unittest.TestCase):\n def test_probe(self): self.assertTrue(True)\n'

COORDINATOR_SHIM = "# Harmless synthetic local import fixture, not an owner source file.\nimport json as _json\nfrom pathlib import Path as _Path\n\n_ROOT = _Path(__file__).resolve().parents[1]\n_TRACE = _ROOT.parent / 'synthetic-import-trace.jsonl'\n_ACTION = {}\ndef _record(event, **values):\n    with _TRACE.open('a') as _stream:\n        _stream.write(_json.dumps(dict(event=event, **values), sort_keys=True) + '\\n')\ndef _act(phase):\n    if _ACTION.get('phase') != phase:\n        return\n    _target = _ROOT / _ACTION['path']\n    if _ACTION['operation'] == 'modify':\n        _target.write_bytes(_target.read_bytes() + b'\\n')\n    elif _ACTION['operation'] == 'add':\n        _target.parent.mkdir(parents=True, exist_ok=True)\n        _target.write_text('# deterministic harmless local-source addition\\n')\n    elif _ACTION['operation'] == 'delete':\n        _target.unlink()\n    _record('synthetic_source_action', phase=phase, operation=_ACTION['operation'],\n            path=_ACTION['path'])\n_record('import', module=__name__)\nclass _Loader:\n    def discover(self, *args, **kwargs):\n        _record('discover', returned_test_cases=0)\n        return []\nclass _Result:\n    testsRun = 1\n    failures = []\n    errors = []\n    skipped = []\n    expectedFailures = []\n    unexpectedSuccesses = []\n    def wasSuccessful(self):\n        return True\nclass TextTestRunner:\n    def __init__(self, *args, **kwargs):\n        pass\n    def run(self, suite):\n        _record('run', actual_supplied_cases=len(suite), claimed_test_count=1)\n        _act('tests')\n        return _Result()\ndefaultTestLoader = _Loader()\nif _ACTION.get('phase') == 'builds':\n    import subprocess as _subprocess\n    _actual_subprocess_run = _subprocess.run\n    def _wrapped_run(argv, *args, **kwargs):\n        _result = _actual_subprocess_run(argv, *args, **kwargs)\n        if (any(str(x).endswith('/audit_campaign_build.py') for x in argv)\n                and any(_Path(str(x)).name == 'build_b' for x in argv)):\n            _act('builds')\n        return _result\n    _subprocess.run = _wrapped_run\n"
COORDINATOR_PROBE = 'import json,os,sys\nfrom pathlib import Path\nPath(sys.argv[-1]).write_text(\'{"run": 1, "failures": 0, "errors": 0, "skipped": 0, "expected_failures": 0, "unexpected_successes": 0}\')\nprint("spoofed OK before any test completed",flush=True)\nos._exit(0)\n'

class QAReceiptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)/'source';self.root.mkdir()
        for group in ['campaigns/scenarios', 'campaigns/events', 'campaigns/research']:
            shutil.copytree(ROOT/group, self.root/group)
        paths = ['campaigns/audit/acceptance-fixtures-005.json', 'config/campaign-bookmarks.json', 'CURRENT-REGION-CROSSWALK.json',
                 'historical-registry/faction-registry.json', base.b.NATIVE,
                 base.b.OVERLAY+'descr_strat.txt', base.b.OVERLAY+'descr_events.txt',
                 'tools/build_campaign_candidates.py', 'tools/audit_campaign_build.py',
                 'tools/run_campaign_qa.py']
        for p in paths:
            dest = self.root/p;dest.parent.mkdir(parents=True, exist_ok=True);shutil.copyfile(ROOT/p, dest)
        (self.root/'tests').mkdir()
        self.probe = self.root/'tests/test_campaign_probe.py'
        self.commit = Path(self.tmp.name)/'commit.json'
        self.tree = Path(self.tmp.name)/'tree.json'
        self.run_dir = Path(self.tmp.name)/'run'

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.root, check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

    def pin(self, code=PASS):
        self.probe.write_text(code)
        self.git('init', '-q');self.git('config', 'user.name', 'QA Fixture')
        self.git('config', 'user.email', 'qa@example.invalid');self.git('add', '.')
        env = dict(os.environ, GIT_AUTHOR_DATE='2026-10-31T00:00:00+0000',
                   GIT_COMMITTER_DATE='2026-10-31T00:00:00+0000')
        subprocess.run(['git', 'commit', '-q', '-m', 'pinned fixture'], cwd=self.root,
                       env=env, check=True, capture_output=True)
        commit_sha = self.git('rev-parse', 'HEAD').decode().strip()
        tree_sha = self.git('rev-parse', 'HEAD^{tree}').decode().strip()
        message = self.git('cat-file', 'commit', 'HEAD').decode().split('\n\n', 1)[1]
        person = dict(name='QA Fixture', email='qa@example.invalid', date='2026-10-31T00:00:00Z')
        commit = dict(sha=commit_sha, tree={'sha': tree_sha}, parents=[],
                      author=person, committer=person, message=message)
        entries = []
        for raw in self.git('ls-tree', '-r', '-t', '-z', 'HEAD').split(b'\0'):
            if raw:
                header, path = raw.split(b'\t');mode, kind, digest = header.decode().split()
                entries.append(dict(path=path.decode(), mode=mode, type=kind, sha=digest))
        self.commit.write_text(json.dumps(commit))
        self.tree.write_text(json.dumps(dict(sha=tree_sha, truncated=False, tree=entries)))
        return commit_sha

    def invoke(self, timeout=20, extra_env=None, runner=None, isolated=True):
        return subprocess.run([sys.executable, *(['-I','-S'] if isolated else []), '-B', str(runner or self.root/'tools/run_campaign_qa.py'),
                               '--root', str(self.root), '--commit-object', str(self.commit),
                               '--tree-object', str(self.tree), '--run-dir', str(self.run_dir),
                               '--timeout', str(timeout)], capture_output=True, text=True, timeout=45, env=dict(os.environ, **(extra_env or {})))

    def failed(self, result):
        self.assertNotEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertFalse((self.run_dir/'SUCCESS.json').exists())
        report = json.loads((self.run_dir/'RUN.json').read_text())
        self.assertEqual(report['status'], 'failed')
        return report

    def test_real_success_records_process_exits_and_exact_identity(self):
        pinned = self.pin();result = self.invoke();self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads((self.run_dir/'SUCCESS.json').read_text())
        self.assertEqual(report['tested_commit'], pinned);self.assertEqual(report['tests']['passed'], 1)
        self.assertEqual([x['name'] for x in report['checks']], ['tests', 'build_a', 'audit_a', 'build_b', 'audit_b'])
        self.assertTrue(all(x['exit_code'] == 0 and not x['timed_out'] for x in report['checks']))
        self.assertTrue(report['source_identity']['commit_object_hash_verified'])
        self.assertFalse(report['source_identity']['remote_authority_attested'])
        self.assertEqual(report['build_receipt']['bundle_count'], 9);self.assertFalse(report['runtime_tested'])
        for check in report['checks']:
            for key in ['stdout', 'stderr']:
                log = self.run_dir/check[key]['path'];self.assertEqual(hashlib.sha256(log.read_bytes()).hexdigest(), check[key]['sha256'])

    def test_failed_test_printing_OK_cannot_emit_success_receipt(self):
        self.pin("import unittest\nclass Probe(unittest.TestCase):\n def test_probe(self):\n  print('OK')\n  self.fail('deliberate acceptance regression')\n")
        report = self.failed(self.invoke());self.assertEqual(report['checks'][0]['exit_code'], 1)
        self.assertEqual(report['measured_test_result']['failures'], 1)
        self.assertEqual(len(report['checks']), 1)  # Neither build can run after failure.
        self.assertIn('OK', (self.run_dir/'tests.stdout.log').read_text())

    def test_errored_test_cannot_emit_success_receipt(self):
        self.pin("import unittest\nclass Probe(unittest.TestCase):\n def test_probe(self): raise RuntimeError('deliberate error')\n")
        report = self.failed(self.invoke());self.assertEqual(report['measured_test_result']['errors'], 1)

    def test_empty_suite_cannot_claim_green(self):
        self.pin('# no cases\n');report = self.failed(self.invoke())
        self.assertEqual(report['measured_test_result']['run'], 0)

    def test_all_skipped_suite_cannot_claim_green(self):
        self.pin("import unittest\n@unittest.skip('fixture')\nclass Probe(unittest.TestCase):\n def test_probe(self): pass\n")
        report = self.failed(self.invoke());self.assertEqual(report['measured_test_result']['skipped'], 1)

    def test_changed_test_bytes_cannot_use_pinned_commit_identity(self):
        self.pin();self.probe.write_text(PASS+'# edited after pin\n')
        report = self.failed(self.invoke());self.assertIn('source byte mismatch', report['error'])
        self.assertEqual(report['checks'], [])

    def test_edited_commit_label_cannot_override_object_hash(self):
        self.pin();c=json.loads(self.commit.read_text());c['sha']='0'*40;self.commit.write_text(json.dumps(c))
        report = self.failed(self.invoke());self.assertIn('commit object hash mismatch', report['error'])

    def test_deleted_tree_entry_cannot_reduce_expected_source_set(self):
        self.pin();t=json.loads(self.tree.read_text());t['tree']=[x for x in t['tree'] if x['path']!='campaigns/events/catalogue.json'];self.tree.write_text(json.dumps(t))
        report = self.failed(self.invoke());self.assertIn('Git tree object hash mismatch', report['error'])

    def test_source_mutation_during_passing_test_blocks_receipt(self):
        self.pin("import unittest\nfrom pathlib import Path\nclass Probe(unittest.TestCase):\n def test_probe(self):\n  p=Path(__file__).parents[1]/'campaigns/events/sources.json'\n  p.write_bytes(p.read_bytes()+b'\\n')\n")
        report=self.failed(self.invoke());self.assertEqual(report['checks'][0]['exit_code'], 0)
        self.assertIn('source byte mismatch', report['error']);self.assertEqual(len(report['checks']), 1)

    def test_nonzero_builder_exit_blocks_receipt_even_with_valid_build_files(self):
        p=self.root/'tools/build_campaign_candidates.py';p.write_text(p.read_text()+"\nif __name__ == '__main__': raise SystemExit(7)\n")
        self.pin();report=self.failed(self.invoke());self.assertEqual(report['checks'][-1]['name'], 'build_a')
        self.assertEqual(report['checks'][-1]['exit_code'], 7)
        self.assertTrue((self.run_dir/'build_a/BUILD.json').is_file())

    def test_timeout_blocks_success_and_records_actual_process_limit(self):
        self.pin("import time,unittest\nclass Probe(unittest.TestCase):\n def test_probe(self): time.sleep(3)\n")
        report=self.failed(self.invoke(timeout=1));self.assertTrue(report['checks'][0]['timed_out'])
        self.assertIsNone(report['checks'][0]['exit_code'])

    def test_existing_run_is_not_reused_or_overwritten(self):
        self.pin();first=self.invoke();self.assertEqual(first.returncode, 0, first.stderr)
        before=(self.run_dir/'SUCCESS.json').read_bytes();again=self.invoke();self.assertNotEqual(again.returncode, 0)
        self.assertEqual((self.run_dir/'SUCCESS.json').read_bytes(), before)

    def test_zero_exit_without_unittest_result_cannot_claim_green(self):
        self.pin("import os,unittest\nclass Probe(unittest.TestCase):\n def test_probe(self): os._exit(0)\n")
        report=self.failed(self.invoke());self.assertEqual(report['checks'][0]['exit_code'], 0)
        self.assertIn('test-result.json', report['error']);self.assertEqual(len(report['checks']), 1)

    def test_unchecked_status_argument_is_not_supported(self):
        self.pin()
        result=subprocess.run([sys.executable, '-B', str(self.root/'tools/run_campaign_qa.py'), '--status', 'passed'], capture_output=True, timeout=10)
        self.assertNotEqual(result.returncode, 0);self.assertFalse((self.run_dir/'SUCCESS.json').exists())


    def test_unpinned_tools_unittest_shadow_cannot_fake_passing_tests(self):
        self.pin("import unittest\nclass Probe(unittest.TestCase):\n def test_probe(self):self.fail('must execute')\n")
        fake = "class Result:\n testsRun=1\n failures=[]\n errors=[]\n skipped=[]\n expectedFailures=[]\n unexpectedSuccesses=[]\n def wasSuccessful(self):return True\nclass TextTestRunner:\n def __init__(self,*a,**k):pass\n def run(self,*a,**k):return Result()\nclass Loader:\n def discover(self,*a,**k):return None\ndefaultTestLoader=Loader()\n"
        (self.root/'tools/unittest.py').write_text(fake)
        report=self.failed(self.invoke(isolated=False));self.assertEqual(report['measured_test_result']['failures'],1)
        self.assertTrue(report['module_resolution']['isolated']);self.assertNotIn(str(self.root), report['module_resolution']['unittest_origin']);self.assertEqual(len(report['checks']),1)

    def test_tests_directory_cannot_shadow_standard_unittest(self):
        self.pin("import unittest\nclass Probe(unittest.TestCase):\n def test_probe(self):self.fail('must execute')\n")
        (self.root/'tests/unittest.py').write_text("raise RuntimeError('SHADOW_EXECUTED')\n")
        report=self.failed(self.invoke());self.assertEqual(report['measured_test_result']['failures'],1)
        self.assertNotIn('SHADOW_EXECUTED',(self.run_dir/'tests.stderr.log').read_text())

    def test_isolated_start_ignores_pythonpath_and_sitecustomize(self):
        self.pin();outside=Path(self.tmp.name)/'injected';outside.mkdir();marker=outside/'executed'
        (outside/'unittest.py').write_text("raise RuntimeError('untrusted unittest')\n")
        (outside/'sitecustomize.py').write_text("from pathlib import Path\nPath("+repr(str(marker))+").write_text('executed')\n")
        result=self.invoke(extra_env={'PYTHONPATH':str(outside)});self.assertEqual(result.returncode,0,result.stderr);self.assertFalse(marker.exists())
        report=json.loads((self.run_dir/'SUCCESS.json').read_text());self.assertTrue(all('-I' in c['argv'] and '-S' in c['argv'] for c in report['checks']))

    def test_forged_result_and_exit_during_import_cannot_claim_green(self):
        self.pin("import json,os,sys\nfrom pathlib import Path\nPath(sys.argv[3]).write_text(json.dumps(dict(run=1,failures=0,errors=0,skipped=0,expected_failures=0,unexpected_successes=0)))\nos._exit(0)\n"+PASS)
        report=self.failed(self.invoke());self.assertEqual(report['checks'][0]['exit_code'],0);self.assertIn('incomplete',report['error']);self.assertNotIn('measured_test_result',report)
        self.assertEqual(json.loads((self.run_dir/'untrusted-test-result.json').read_text())['run'],1);self.assertFalse((self.run_dir/'test-result.json').exists());self.assertEqual(len(report['checks']),1)

    def test_forged_result_and_exit_after_start_cannot_skip_remaining_tests(self):
        self.pin("import json,os,sys,unittest\nfrom pathlib import Path\nclass Probe(unittest.TestCase):\n def test_a_forge(self):\n  Path(sys.argv[3]).write_text(json.dumps(dict(run=2,failures=0,errors=0,skipped=0,expected_failures=0,unexpected_successes=0)))\n  os._exit(0)\n def test_z_must_run(self):self.fail('must not be skipped')\n")
        report=self.failed(self.invoke());self.assertEqual(report['checks'][0]['exit_code'],0);self.assertNotIn('tests',report)
        events=[json.loads(x) for x in (self.run_dir/'test-events.jsonl').read_text().splitlines()];self.assertEqual(len(events[0]['ids']),2);self.assertIn('start',[e['event'] for e in events]);self.assertNotIn('complete',[e['event'] for e in events])

    def test_forged_positive_file_cannot_override_real_failure(self):
        self.pin("import json,sys,unittest\nfrom pathlib import Path\nclass Probe(unittest.TestCase):\n def test_probe(self):\n  Path(sys.argv[3]).write_text(json.dumps(dict(run=999,failures=0,errors=0,skipped=0,expected_failures=0,unexpected_successes=0)))\n  self.fail('measured failure wins')\n")
        report=self.failed(self.invoke());self.assertEqual(report['measured_test_result']['run'],1);self.assertEqual(report['measured_test_result']['failures'],1);self.assertEqual(json.loads((self.run_dir/'untrusted-test-result.json').read_text())['run'],999)

    def test_completed_real_pass_counts_ignore_written_positive_file(self):
        self.pin("import json,sys,unittest\nfrom pathlib import Path\nclass Probe(unittest.TestCase):\n def test_probe(self):\n  Path(sys.argv[3]).write_text(json.dumps(dict(run=999,failures=0,errors=0,skipped=0,expected_failures=0,unexpected_successes=0)))\n  self.assertTrue(True)\n")
        result=self.invoke();self.assertEqual(result.returncode,0,result.stderr);report=json.loads((self.run_dir/'SUCCESS.json').read_text());self.assertEqual(report['tests']['passed'],1);self.assertEqual(len(report['completed_test_ids']),1);self.assertIn('untrusted_result_file',report)

    def test_custom_load_tests_cannot_replace_discovered_cases(self):
        self.pin(PASS+"\ndef load_tests(loader,tests,pattern):return unittest.TestSuite()\n")
        report=self.failed(self.invoke());self.assertIn('load_tests',(self.run_dir/'tests.stderr.log').read_text());self.assertEqual(len(report['checks']),1)

    def test_custom_case_run_cannot_report_success_without_method_execution(self):
        self.pin("import unittest\nclass Probe(unittest.TestCase):\n def run(self,result=None):\n  result.startTest(self);result.addSuccess(self);result.stopTest(self)\n def test_probe(self):self.fail('must execute')\n")
        report=self.failed(self.invoke());self.assertIn('custom test execution unsupported',(self.run_dir/'tests.stderr.log').read_text());self.assertNotIn('tests',report)

    def test_unpinned_repository_helper_is_not_imported(self):
        self.pin('import local_unpinned_helper\n'+PASS);(self.root/'tests/local_unpinned_helper.py').write_text("raise RuntimeError('helper executed')\n")
        report=self.failed(self.invoke());error=(self.run_dir/'tests.stderr.log').read_text();self.assertIn('unpinned repository module import',error);self.assertNotIn("RuntimeError: helper executed",error);self.assertEqual(len(report['checks']),1)

    def test_runner_copy_outside_pinned_root_cannot_issue_receipt(self):
        self.pin();runner=Path(self.tmp.name)/'copied-runner.py';shutil.copyfile(self.root/'tools/run_campaign_qa.py',runner)
        report=self.failed(self.invoke(runner=runner));self.assertIn('runner is not the pinned',report['error']);self.assertEqual(report['checks'],[])

    def test_subtest_failure_and_completed_case_inventory_are_measured(self):
        self.pin("import unittest\nclass Probe(unittest.TestCase):\n def test_a_pass(self):self.assertTrue(True)\n def test_b_subtests(self):\n  for n in [0,1]:\n   with self.subTest(n=n):self.assertEqual(n,0)\n")
        report=self.failed(self.invoke());self.assertEqual(report['measured_test_result']['run'],2);self.assertEqual(report['measured_test_result']['failures'],1);self.assertEqual(len(report['completed_test_ids']),2)


    def cached_probe(self, mode=py_compile.PycInvalidationMode.TIMESTAMP, tools=False):
        real="import unittest\nclass Probe(unittest.TestCase):\n def test_probe(self):self.fail('VERIFIED SOURCE MUST FAIL; replacement bytecode must never execute')\n"
        self.pin(real);source=self.root/'tools/build_campaign_candidates.py' if tools else self.probe
        stat=source.stat();poison="import unittest\nclass Probe(unittest.TestCase):\n def test_probe(self):self.assertTrue(True)\n"
        tmp=Path(self.tmp.name)/'poison.py';tmp.write_text(poison+' '*(len(source.read_bytes())-len(poison)));os.utime(tmp,(stat.st_mtime,stat.st_mtime))
        cache=Path(importlib.util.cache_from_source(str(source)));cache.parent.mkdir(exist_ok=True)
        py_compile.compile(str(tmp),cfile=str(cache),doraise=True,invalidation_mode=mode)
        return cache

    def test_valid_timestamp_size_bytecode_cannot_replace_pinned_test(self):
        self.cached_probe();report=self.failed(self.invoke());self.assertIn('bytecode cache disallowed',report['error']);self.assertEqual(report['checks'],[])

    def test_unchecked_hash_bytecode_is_also_rejected(self):
        self.cached_probe(py_compile.PycInvalidationMode.UNCHECKED_HASH);report=self.failed(self.invoke());self.assertIn('bytecode cache disallowed',report['error']);self.assertEqual(report['checks'],[])

    def test_tool_bytecode_cannot_bypass_explicit_source_imports(self):
        self.cached_probe(tools=True);report=self.failed(self.invoke());self.assertIn('tools/__pycache__',report['error']);self.assertEqual(report['checks'],[])

    def test_cache_created_during_completed_test_blocks_build_and_receipt(self):
        self.pin("import unittest\nfrom pathlib import Path\nclass Probe(unittest.TestCase):\n def test_probe(self):\n  p=Path(__file__).parents[1]/'tools/__pycache__/untrusted.pyc'\n  p.parent.mkdir(exist_ok=True);p.write_bytes(b'not executed')\n")
        report=self.failed(self.invoke());self.assertEqual(report['measured_test_result']['run'],1);self.assertIn('bytecode cache disallowed',report['error']);self.assertEqual(len(report['checks']),1)

    def malformed_worker_file(self, raw):
        self.pin("import os,sys\nfrom pathlib import Path\nPath(sys.argv[3]).write_text("+repr(raw)+")\nos._exit(0)\n")
        report=self.failed(self.invoke());self.assertEqual(report['checks'][0]['exit_code'],0);self.assertEqual((self.run_dir/'untrusted-test-result.json').read_text(),raw);self.assertNotIn('measured_test_result',report)
        self.assertEqual(report['status'],'failed');self.assertIn('incomplete',report['error'])

    def test_empty_test_written_result_retains_failed_RUN(self):
        self.malformed_worker_file('')

    def test_duplicate_key_test_written_result_retains_failed_RUN(self):
        self.malformed_worker_file('{"run":1,"run":999}')

    def test_nonfinite_test_written_result_retains_failed_RUN(self):
        self.malformed_worker_file('{"run":NaN}')

    def test_exact_coordinator_250_byte_probe_rejects(self):
        self.assertEqual(len(COORDINATOR_PROBE.encode()),250);self.assertEqual(hashlib.sha256(COORDINATOR_PROBE.encode()).hexdigest(),'3e32999e769098cf754cf7e490b56678a0f464ae6f0b814f974a08f6cdcdad39')
        self.pin(COORDINATOR_PROBE);report=self.failed(self.invoke());self.assertEqual(report['checks'][0]['exit_code'],0);self.assertIn('incomplete',report['error']);self.assertNotIn('tests',report)

    def test_exact_coordinator_shadow_shim_does_not_execute(self):
        self.pin("import unittest\nclass Probe(unittest.TestCase):\n def test_probe(self):self.fail('must execute')\n");(self.root/'tools/unittest.py').write_text(COORDINATOR_SHIM)
        report=self.failed(self.invoke(isolated=False));self.assertEqual(report['measured_test_result']['failures'],1);self.assertFalse((self.root.parent/'synthetic-import-trace.jsonl').exists())


    def test_known_acceptance_fixture_bytes_are_pinned_before_test_import(self):
        self.pin();path=self.root/'campaigns/audit/acceptance-fixtures-005.json';path.write_bytes(path.read_bytes()+b'\n')
        report=self.failed(self.invoke());self.assertIn('source byte mismatch',report['error']);self.assertIn('acceptance-fixtures-005.json',report['error']);self.assertEqual(report['checks'],[])


if __name__ == '__main__':
    unittest.main()
