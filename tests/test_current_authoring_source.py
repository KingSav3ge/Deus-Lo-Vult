"""Current source routing and portability refusal controls; no game is used."""
from pathlib import Path
import copy,hashlib,importlib.util,json,os,subprocess,sys,tempfile,unittest

ROOT=Path(os.environ.get('DLVA_CURRENT_ROOT',Path(__file__).resolve().parents[1]))
spec=importlib.util.spec_from_file_location('current_source_test_api',ROOT/'tools/current_authoring.py')
api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)

class CurrentSourceTests(unittest.TestCase):
    def test_current_metadata_agrees(self):
        _,m,_=api.load(ROOT);self.assertEqual(m['active_native_authoring_root'],'authoring/current-source36');self.assertFalse(m['native_qualified'])
    def test_actual_current_data_and_scene_exact(self):
        _,_,_,c=api.inspect(ROOT);self.assertEqual(c,{'character_headers':1616,'unit_records':1628,'settlements':1613})
    def test_no_fallback_when_profile_body_absent(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);(r/'data').mkdir();(r/'data/test.txt').write_bytes(b'right legacy body')
            with self.assertRaises(FileNotFoundError):api.resolve(r,'data/test.txt',{'repository_path':'authoring/current-source36/data/test.txt',**api.pin(b'right legacy body')})
    def test_mixed_root_mapping_refused_even_if_body_hash_equal(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);(r/'data').mkdir();(r/'data/test.txt').write_bytes(b'exact')
            with self.assertRaises(ValueError):api.resolve(r,'data/test.txt',{'repository_path':'data/test.txt',**api.pin(b'exact')})
    def test_unresolved_required_LFS_pointer_refused(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);p=r/'authoring/current-source36/data/test.tga';p.parent.mkdir(parents=True);b=b'version https://git-lfs.github.com/spec/v1\noid sha256:'+b'0'*64+b'\nsize 100\n';p.write_bytes(b)
            with self.assertRaises(ValueError):api.resolve(r,'data/test.tga',{'repository_path':'authoring/current-source36/data/test.tga',**api.pin(b)})
    def test_mutated_current_body_refused(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);p=r/'authoring/current-source36/data/test.txt';p.parent.mkdir(parents=True);p.write_bytes(b'changed')
            with self.assertRaises(ValueError):api.resolve(r,'data/test.txt',{'repository_path':'authoring/current-source36/data/test.txt',**api.pin(b'accepted')})
    def test_traversal_and_symlink_refused(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d)
            with self.assertRaises(ValueError):api.path(r,'../outside')
            (r/'alias').symlink_to(r,target_is_directory=True)
            with self.assertRaises(ValueError):api.path(r,'alias/file')
    def test_source38_not_selected(self):
        m=json.loads((ROOT/'CURRENT-SOURCE-BASELINE.json').read_bytes());self.assertIn('unadmitted',m['source38_role'])
        self.assertNotIn(b'Manouil Komnenos',(ROOT/'authoring/current-source36'/api.SCENE).read_bytes())
    def test_public_contracts_keep_same25_native_pins(self):
        current=json.loads((ROOT/'config/1180-prague17-receiver-source-contract-v3.json').read_bytes())
        m=json.loads((ROOT/api.MANIFEST).read_bytes())
        _,metadata,_=api.load(ROOT)
        if api.owner_dispatch(metadata):
            successor=json.loads((ROOT/'config/1180-owner-context-public-v1.json').read_bytes())
            self.assertEqual(current['actual_source_inputs'],successor['before_source_inputs'])
            current=successor
        if api.reserved_dispatch(metadata):current=json.loads((ROOT/'config/1180-reserved-native-current-owner-v2.json').read_bytes())
        for n,p in current['actual_source_inputs'].items():self.assertEqual({k:m['files'][n][k] for k in ['bytes','sha256']},p)
    def test_public_opening_date_has_no_private_locator_or_native_binding(self):
        v=json.loads((ROOT/'config/dlva-1180-opening-reference.json').read_bytes());self.assertEqual(v['historical_opening_reference'],'1180-06-14');self.assertNotIn('chatgpt.com',v['decision_source']);self.assertIsNone(v['native_binding']['global_turn_origin'])
    def test_public_consumer_evidence_retains_old_quality_holds(self):
        v=json.loads((ROOT/'validation/current-source36/prague-owner-context/CONSUMER-INTERFACE.json').read_bytes());self.assertFalse(v['all_quality_history_recruitment_native_approval']);self.assertTrue(v['other_placement_holds_unchanged'])
    def test_portability_proof_does_not_publish_private_before_values(self):
        v=json.loads((ROOT/'reports/source36-sync/PORTABILITY-DERIVATIVES.json').read_bytes());raw=json.dumps(v);self.assertNotIn('libfile_',raw);self.assertNotIn('chatgpt.com/c/',raw);self.assertTrue(v['native_source_bodies_and_all25_current_inputs_unchanged'])
    def test_portable_contract_transport_fields_contain_no_access_identity(self):
        for n in ['config/1180-receiver-source-contract-v1.json','config/1180-military-three-owner-source-contract-v2.json','config/1180-prague17-receiver-source-contract-v3.json']:
            raw=(ROOT/n).read_text();self.assertNotIn('libfile_',raw);self.assertNotIn('file_00000000',raw)
    def test_portable_report_corruption_refused(self):
        spec=importlib.util.spec_from_file_location('current_portable_report_reader',ROOT/'validation/current-source36/prague-owner-context/prague_context.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
        contract=json.loads((ROOT/'config/1180-prague17-receiver-source-contract-v3.json').read_bytes());pin=contract['Assets_evidence']['report_pin']
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'report.json';f.write_bytes((ROOT/'validation/current-source36/prague-owner-context/PRAGUE-CONTEXT.json').read_bytes()+b'\n')
            with self.assertRaises(ValueError):reader.read_verified_report(f,pin)
    def test_selected_profile_has_no_unselected_source38_scene(self):
        m=json.loads((ROOT/'reports/source36-sync/AUTHORING-INPUTS.json').read_bytes());scene=m['files'][api.SCENE]
        _,metadata,_=api.load(ROOT)
        expected='9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5' if api.owner_dispatch(metadata) else '4315f0e9a3292c289f0e7c5e7b001eb4cc9487e956cafdcadb5c0a24e41437d7'
        if api.reserved_dispatch(metadata):expected=json.loads((ROOT/'config/1180-reserved-native-current-owner-v2.json').read_bytes())['actual_source_inputs'][api.SCENE]['sha256']
        self.assertEqual(scene['sha256'],expected)
    def test_build_entrypoint_is_source_only(self):
        m=json.loads((ROOT/'CURRENT-SOURCE-BASELINE.json').read_bytes());self.assertIn('export_current_authoring_source.py',m['current_source_build_entrypoint']);self.assertFalse(m['full_engine_runtime_verified'])
    def test_old_named_current_builder_cannot_default_to_legacy_profile(self):
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/'must-not-exist'
            r=subprocess.run([sys.executable,'-B',str(ROOT/'tools/build_current_1180.py'),'--repo-root',str(ROOT),'--output-new',str(output)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)['status'],'REFUSED_LEGACY_DEFAULT_FOR_CURRENT_AUTHORING');self.assertFalse(output.exists())

if __name__=='__main__':unittest.main()
