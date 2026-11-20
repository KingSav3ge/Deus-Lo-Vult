import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import intake as verifier

REVIEW = 'reports/sample/LANE.md'
BACKUP = 'CampaignEditor/archive/one.bak'
GAME = 'data/text/sample.txt'
RAW = b'Original-authored review.\n'


def json_bytes(value):
    return (json.dumps(value,sort_keys=True)+'\n').encode()


def receipts(has_backup=True):
    operation = 'a' * 64
    receiver = 'b' * 64
    stable = {GAME: verifier.pin(b'expected playable content')}
    backups = {BACKUP: verifier.pin(b'separately accepted backup')} if has_backup else {}
    expected = json_bytes({'schema':verifier.EXPECTED,'receiver_sha256':receiver,
                           'operation_id':operation,'payload':stable,'backups':backups})
    plan = {'operation_id':operation,'receiver_sha256':receiver,
            'expected_receipt_sha256':verifier.sha(expected)}
    observed = {**plan,'schema':verifier.READBACK,'files':stable | backups}
    return plan, expected,observed


class IntakeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.workspace.cleanup)
        cls.root = Path(cls.workspace.name)
        cls.repo = cls.root/'fixture'
        cls.scratch = cls.root/'verified-scratch'
        cls.scratch.mkdir()
        cls.env = verifier.git_environment()
        cls.git('init','--template=','--object-format=sha1',str(cls.repo),inside=False)
        cls.git('config','user.name','Intake Fixture')
        cls.git('config','user.email','fixture@example.invalid')
        (cls.repo/'notes.txt').write_bytes(b'Base bytes\n')
        (cls.repo/'reports/Existing').mkdir(parents=True)
        (cls.repo/'reports/Existing/known.md').write_bytes(b'Existing path witness.\n')
        cls.git('add','.')
        cls.git('commit','-m','Base')
        cls.base = cls.identity('HEAD')
        path = cls.repo/REVIEW
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(RAW)
        cls.git('add','--',REVIEW)
        cls.git('commit','-m','Source-only candidate')
        cls.candidate = cls.identity('HEAD')
        cls.patch = cls.git('diff','--no-ext-diff','--full-index',cls.base['commit'],cls.candidate['commit'])
        cls.commit = cls.git('cat-file','commit',cls.candidate['commit'])
        cls.blob = cls.git('rev-parse',cls.candidate['commit']+':'+REVIEW).decode().strip()

    @classmethod
    def git(cls,*args,inside=True):
        scope = ('-C',str(cls.repo)) if inside else ()
        return subprocess.check_output(['git',*scope,*args],env=cls.env,stderr=subprocess.DEVNULL)

    @classmethod
    def identity(cls,ref):
        return dict(zip(('commit','tree'),cls.git('rev-parse',ref,ref+'^{tree}').decode().split()))

    def setUp(self):
        self.plan, self.expected, self.observed = receipts()
        self.intake = {
            'schema':verifier.SCHEMA,'base':self.base,'candidate':self.candidate,
            'patch':verifier.pin(self.patch),'commit_body':verifier.pin(self.commit),
            'owners':{'integration':{REVIEW:{**verifier.pin(RAW),'blob':self.blob}}},
            'runtime':self.plan,
        }
        self.intake = copy.deepcopy(self.intake)

    def run_check(self,expected=None,observed=None,raw_commit=None,patch=None,scratch=None):
        return verifier.verify(self.repo,scratch or self.scratch,self.intake,
                               self.patch if patch is None else patch,
                               self.commit if raw_commit is None else raw_commit,
                               self.expected if expected is None else expected,
                               self.observed if observed is None else observed)

    def test_exact_forward_and_inverse_preserve_real_git_receiver(self):
        refs_before = self.git('show-ref')
        result = self.run_check()
        self.assertTrue(result['exact_inverse'])
        self.assertEqual(self.base,result['base'])
        self.assertEqual(self.candidate,result['candidate'])
        self.assertEqual((1,1),(result['payload_files_compared'],result['preexisting_backups_compared']))
        self.assertEqual('NOT_RUN',result['native'])
        self.assertFalse(result['execution_authorized'])
        self.assertEqual(refs_before,self.git('show-ref'))
        self.assertEqual(b'',self.git('status','--porcelain'))
        self.assertEqual([],list(self.scratch.iterdir()))

    def test_candidate_objects_need_not_exist_in_receiving_base(self):
        with tempfile.TemporaryDirectory(dir=self.root) as temp:
            base_only = Path(temp)/'base-only.git'
            self.git('init','--bare','--template=',str(base_only),inside=False)
            self.git('-C',str(base_only),'fetch','--no-tags',str(self.repo),
                     self.base['commit']+':refs/heads/base',inside=False)
            missing = subprocess.run(['git','-C',str(base_only),'cat-file','-e',self.candidate['tree']],
                                     env=self.env,capture_output=True)
            self.assertNotEqual(0,missing.returncode)
            result = verifier.verify(base_only,self.scratch,self.intake,self.patch,self.commit,
                                     self.expected,self.observed)
            self.assertTrue(result['exact_inverse'])
            self.assertEqual(self.candidate,result['candidate'])

    def test_live_drift_refuses(self):
        self.observed['files'][GAME] = verifier.pin(b'not the accepted bytes')
        with self.assertRaisesRegex(ValueError,'Live payload drift'):
            self.run_check()

    def test_missing_payload_path_refuses(self):
        del self.observed['files'][GAME]
        with self.assertRaisesRegex(ValueError,'Missing live payload path'):
            self.run_check()

    def test_same_count_changed_backup_set_refuses(self):
        self.observed['files']['CampaignEditor/archive/two.bak'] = self.observed['files'].pop(BACKUP)
        with self.assertRaisesRegex(ValueError,'Backup path set differs'):
            self.run_check()

    def test_backup_body_drift_refuses(self):
        self.observed['files'][BACKUP] = verifier.pin(b'different')
        with self.assertRaisesRegex(ValueError,'Backup body drift'):
            self.run_check()

    def test_no_backups_is_valid_only_when_receipt_says_so(self):
        p,e,o = receipts(has_backup=False)
        self.intake['runtime'] = p
        result = self.run_check(expected=e,observed=o)
        self.assertEqual(0,result['preexisting_backups_compared'])
        o['files']['unreviewed/extra.txt'] = verifier.pin(b'extra')
        with self.assertRaisesRegex(ValueError,'Backup path set differs'):
            self.run_check(expected=e,observed=o)

    def test_stale_operation_or_different_receiver_refuses(self):
        for key in ('operation_id','receiver_sha256','expected_receipt_sha256'):
            changed = dict(self.observed,**{key:'c' * 64})
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'Different operation'):
                self.run_check(observed=changed)

    def test_unpinned_expected_inventory_refuses(self):
        with self.assertRaisesRegex(ValueError,'Expected inventory receipt pin differs'):
            self.run_check(expected=self.expected+b' ')

    def test_duplicate_exact_or_case_alias_across_owners_refuses(self):
        entry = self.intake['owners']['integration'][REVIEW]
        for path in (REVIEW,REVIEW.upper().replace('REPORTS/','reports/'),REVIEW+'/child.md'):
            self.intake['owners']['other'] = {path:entry}
            with self.subTest(path=path),self.assertRaisesRegex(ValueError,'Overlap|collision'):
                self.run_check()

    def test_base_casefold_directory_collision_refuses(self):
        entry = self.intake['owners']['integration'].pop(REVIEW)
        self.intake['owners']['integration']['reports/existing/new.md'] = entry
        with self.assertRaisesRegex(ValueError,'aliases or replaces a base entry'):
            self.run_check()

    def test_allowlist_disagrees_with_applied_patch(self):
        entry = self.intake['owners']['integration'].pop(REVIEW)
        self.intake['owners']['integration']['reports/sample/OTHER.md'] = entry
        with self.assertRaisesRegex(ValueError,'not exactly the add-only allowlist'):
            self.run_check()

    def test_raw_commit_and_patch_must_match_external_intake(self):
        with self.assertRaisesRegex(ValueError,'Pinned commit_body differs'):
            self.run_check(raw_commit=self.commit+b'\n')
        with self.assertRaisesRegex(ValueError,'Pinned patch differs'):
            self.run_check(patch=self.patch+b'\n')

    def test_wrong_commit_id_and_wrong_candidate_tree_refuse(self):
        self.intake['candidate']['commit'] = 'a' * 40
        with self.assertRaisesRegex(ValueError,'Exact candidate commit ID differs'):
            self.run_check()
        self.intake['candidate']['commit'] = self.candidate['commit']
        self.intake['candidate']['tree'] = 'a' * 40
        with self.assertRaisesRegex(ValueError,'Candidate tree or direct parent differs'):
            self.run_check()

    def test_rejected_scratch_inside_checkout(self):
        with self.assertRaisesRegex(ValueError,'Scratch must be outside'):
            self.run_check(scratch=self.repo)

    def test_cli_checks_external_observation_bytes_before_any_git_write(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            top = Path(directory)
            inputs = {'intake':json_bytes(self.intake),'observed':json_bytes(self.observed),
                      'expected':self.expected,'patch':self.patch,'commit-body':self.commit}
            command = [sys.executable,'-I','-S','-B',str(Path(verifier.__file__).resolve()),
                       '--repo',str(self.repo),'--scratch',str(self.scratch)]
            for name,raw in inputs.items():
                dest = top/name
                dest.write_bytes(raw)
                command.extend(['--'+name,str(dest)])
            command.extend(['--intake-sha256',verifier.sha(inputs['intake']),
                            '--observed-sha256',verifier.sha(inputs['observed'])])
            passed = subprocess.run(command,capture_output=True,check=True)
            self.assertEqual('PASS_SOURCE_ONLY_INTAKE',json.loads(passed.stdout)['status'])
            (top/'observed').write_bytes(inputs['observed']+b' ')
            held = subprocess.run(command,capture_output=True)
            self.assertEqual(2,held.returncode)
            self.assertIn('Receipt SHA-256 differs',json.loads(held.stdout)['reason'])


if __name__ == '__main__':
    unittest.main()
