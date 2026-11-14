"""Public proof reconstruction and receiving-boundary controls; no engine is used."""
from pathlib import Path
import importlib.util,json,os,sys,tempfile,unittest
from unittest import mock

ROOT=Path(os.environ.get('DLVA_CURRENT_ROOT',Path(__file__).resolve().parents[1]))
s=importlib.util.spec_from_file_location('public_owner_rebuild_tests',ROOT/'tools/rebuild_public_owner_proof.py')
p=importlib.util.module_from_spec(s);s.loader.exec_module(p)

class PublicOwnerProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.generated=p.build_files(ROOT)
        cls.api=p.load_api(ROOT);cls.spec=cls.api.contract()
    def test_exact_reproduction_from_public_objects(self):
        self.assertEqual(set(self.generated),{'INPUTS.json','OWNER-CONTEXT.json','INTERFACE.json','SOURCE-SEAL.json'})
        for n,raw in self.generated.items():self.assertEqual(raw,(ROOT/p.EVIDENCE/n).read_bytes())
    def test_no_private_producer_proof_inputs(self):
        for raw in self.generated.values():
            for forbidden in [b'lib'+b'file_',b'/work'+b'space/',b'chatgpt.com/'+b'c/',b'file_'+b'00000000']:
                self.assertNotIn(forbidden,raw)
        self.assertNotIn('outer_archive',self.spec)
        self.assertNotIn('request_pin',self.spec)
    def test_public_baseline_identity_is_explicit(self):
        self.assertEqual(self.spec['baseline'],'5f8056a797512476a7f3072f6a153f4356fb8b42')
        self.assertEqual(self.spec['tree'],'defbe22fb5a6b3ec57efe5a503e67054ce458f40')
        self.assertEqual(len(self.spec['repository_inputs']['before']),25)
    def test_wrong_baseline_tree_refuses_before_output(self):
        with mock.patch.object(p,'git',return_value=b'0'*40):
            with self.assertRaisesRegex(ValueError,'baseline tree'):p.build_files(ROOT)
    def test_wrong_baseline_blob_refuses(self):
        with mock.patch.object(p,'git',return_value=b'0'*40):
            with self.assertRaisesRegex(ValueError,'Git blob'):p.baseline_body(ROOT,'x','README.md',{},'1'*40)
    def test_unsafe_repository_paths_refuse(self):
        for name in ['', '../escape','/absolute','C:/absolute','C:relative','\\\\server\\share','a\\b']:
            with self.subTest(path=name),self.assertRaises(ValueError):p.path(ROOT,name)
    def test_repository_symlink_refuses(self):
        with tempfile.TemporaryDirectory()as d:
            r=Path(d);(r/'alias').symlink_to(r,target_is_directory=True)
            with self.assertRaisesRegex(ValueError,'symlink'):p.path(r,'alias/file')
    def test_existing_output_refuses_without_changes(self):
        with tempfile.TemporaryDirectory()as d:
            out=Path(d);marker=out/'marker';marker.write_bytes(b'unchanged')
            with self.assertRaisesRegex(ValueError,'fresh proof'):p.write_new(ROOT,out)
            self.assertEqual(list(out.iterdir()),[marker]);self.assertEqual(marker.read_bytes(),b'unchanged')
    def test_in_source_output_refuses(self):
        out=ROOT/'must-not-create-public-proof-test'
        self.assertFalse(out.exists())
        with self.assertRaisesRegex(ValueError,'outside source'):p.write_new(ROOT,out)
        self.assertFalse(out.exists())
    def test_lfs_pointer_is_not_resolved_body(self):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);expected=p.pin(b'body');pointer=('version https://git-lfs.github.com/spec/v1\noid sha256:'+expected['sha256']+'\nsize 4\n').encode();(root/'asset').write_bytes(pointer)
            with mock.patch.object(p,'git',side_effect=[b'blob',pointer]):
                with self.assertRaisesRegex(ValueError,'body differs'):p.baseline_body(root,'base','asset',expected,'blob')
    def test_lfs_expected_oid_mismatch_refuses(self):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);(root/'asset').write_bytes(b'body');pointer=b'version https://git-lfs.github.com/spec/v1\noid sha256:'+b'0'*64+b'\nsize 4\n'
            with mock.patch.object(p,'git',side_effect=[b'blob',pointer]):
                with self.assertRaisesRegex(ValueError,'pointer/body'):p.baseline_body(root,'base','asset',p.pin(b'body'),'blob')
    def test_definition_reuse_requires_complete_exact_bodies(self):
        for n in ['data/export_descr_unit.txt','data/descr_sm_factions.txt','config/faction-native-standard-v2.json']:
            self.assertEqual(self.spec['before'][n],self.spec['after'][n])
        report=json.loads(self.generated['OWNER-CONTEXT.json'])
        self.assertEqual(len(report['units']),504);self.assertEqual(len(report['actor_contexts']),93)
        self.assertEqual(report['cohort'],self.spec['after'])
    def test_reparsed_field_mutations_refuse_without_outer_pin_guard(self):
        edu=(ROOT/'authoring/current-source36/data/export_descr_unit.txt').read_bytes()
        sm=(ROOT/'authoring/current-source36/data/descr_sm_factions.txt').read_bytes()
        catalogue=json.loads((ROOT/'config/faction-native-standard-v2.json').read_bytes())
        _,published=self.api.references()
        altered=edu.replace(b'1, 590, 59, 65, 50, 100, 4, 20',b'1, 591, 59, 65, 50, 100, 4, 20',1)
        self.assertNotEqual(altered,edu)
        with self.assertRaisesRegex(ValueError,'definition projection'):self.api.verify_field_projection(altered,sm,catalogue,published)
        damaged=json.loads(json.dumps(catalogue));damaged['factions'][0]['native_id']=damaged['factions'][1]['native_id']
        with self.assertRaisesRegex(ValueError,'mapping collision'):self.api.verify_field_projection(edu,sm,damaged,published)
    def test_duplicate_source_era_refuses(self):
        edu=(ROOT/'authoring/current-source36/data/export_descr_unit.txt').read_bytes()
        sm=(ROOT/'authoring/current-source36/data/descr_sm_factions.txt').read_bytes()
        catalogue=json.loads((ROOT/'config/faction-native-standard-v2.json').read_bytes());_,published=self.api.references()
        marker=b'era 0            almohads, ayyubids, rum, mongols\r\n'
        self.assertIn(marker,edu)
        with self.assertRaisesRegex(ValueError,'duplicate source era'):
            self.api.verify_field_projection(edu.replace(marker,marker*2,1),sm,catalogue,published)

if __name__=='__main__':unittest.main()
