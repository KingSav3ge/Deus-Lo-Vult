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
import unittest
import test_campaign_candidates as base

ROOT = Path(__file__).resolve().parents[1]
PASS = 'import unittest\nclass Probe(unittest.TestCase):\n def test_probe(self): self.assertTrue(True)\n'


class QAReceiptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)/'source';self.root.mkdir()
        for group in ['campaigns/scenarios', 'campaigns/events', 'campaigns/research']:
            shutil.copytree(ROOT/group, self.root/group)
        paths = ['config/campaign-bookmarks.json', 'CURRENT-REGION-CROSSWALK.json',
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

    def invoke(self, timeout=20):
        return subprocess.run([sys.executable, '-B', str(self.root/'tools/run_campaign_qa.py'),
                               '--root', str(self.root), '--commit-object', str(self.commit),
                               '--tree-object', str(self.tree), '--run-dir', str(self.run_dir),
                               '--timeout', str(timeout)], capture_output=True, text=True, timeout=45)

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


if __name__ == '__main__':
    unittest.main()
