"""Actual projected-source and refusal diagnostics. No engine or runtime is used."""
from pathlib import Path
import copy,importlib.util,json,os,re,sys,tempfile,unittest

ROOT=Path(os.environ.get('DLVA_CURRENT_ROOT',Path(__file__).resolve().parents[1]))
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
current=module('reserved_current_source_tests',ROOT/'tools/current_authoring.py')

class ReservedSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='dlva-reserved-tests-');cls.view=current.materialize_view(ROOT,Path(cls.tmp.name)/'view')
        cls.api=module('reserved_native_actual_tests',cls.view/'tools/reserved_native_current_owner_v2.py')
        cls.c=cls.api.contract(cls.view);cls.comp=cls.api.component(cls.view,cls.c)
        cls.after={t['path']:(cls.view/t['path']).read_bytes()for t in cls.comp['targets']}
        cls.before={t['path']:cls.api.transform(cls.after[t['path']],t,True)for t in cls.comp['targets']}
        cls.result=cls.api.review(cls.view)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def proof(self,after=None,before=None,c=None,comp=None):return self.api.prove_native(self.before if before is None else before,self.after if after is None else after,self.c if c is None else c,self.comp if comp is None else comp,self.view)
    def test_01_held_result(self):self.assertEqual(self.result['result'],'RESERVED_NATIVE_OWNER_CONTEXT_VALID_BETA_HELD');self.assertFalse(self.result['beta_qualified'])
    def test_02_counts(self):self.assertEqual({k:self.result['counts'][k]for k in ('native_slots','settlements','character_headers','unit_records')},{'native_slots':93,'settlements':1613,'character_headers':1616,'unit_records':1628})
    def test_03_exact_twenty_and_1747_atoms(self):self.assertEqual(len(self.comp['targets']),20);self.assertEqual(sum(len(t['spans'])for t in self.comp['targets']),1747)
    def test_04_materialized_native_literal_slot(self):
        raw=(self.view/'data/descr_sm_factions.txt').read_bytes();self.assertEqual(self.api.pin(raw),next(t['after']for t in self.comp['targets']if t['path']=='data/descr_sm_factions.txt'))
        declared=re.findall(rb'(?m)^faction[ \t]+([a-z][a-z0-9_]*)',raw)
        self.assertEqual(declared.count(b'slave'),1);self.assertNotIn(b'independents',declared)
    def test_05_explicit_bijection(self):
        rows=self.c['ordered_public_to_engine'];self.assertEqual(len(rows),93);self.assertEqual(len({r['engine']for r in rows}),93);self.assertEqual([r for r in rows if r['public']!=r['engine']],[{'public':'independents','engine':'slave'}])
    def test_06_original_Prague_before_result(self):self.assertEqual(self.result['old_Prague_before_result'],'SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD')
    def test_07_old_public_guard_refuses(self):self.assertTrue(self.result['historical_authoring_guard_refusals']['selected_public_binding'])
    def test_08_old_legacy_guard_refuses(self):self.assertTrue(self.result['historical_authoring_guard_refusals']['legacy_binding'])
    def test_09_old_Prague_post_refuses(self):self.assertTrue(self.result['old_Prague_projected_tuple_refused'])
    def test_10_forward_each_target(self):
        for t in self.comp['targets']:
            with self.subTest(path=t['path']):self.assertEqual(self.api.transform(self.before[t['path']],t),self.after[t['path']])
    def test_11_inverse_each_target(self):
        for t in self.comp['targets']:
            with self.subTest(path=t['path']):self.assertEqual(self.api.transform(self.after[t['path']],t,True),self.before[t['path']])
    def test_12_changed_before_refuses(self):
        t=self.comp['targets'][0]
        with self.assertRaises(ValueError):self.api.transform(self.before[t['path']]+b'\0',t)
    def test_13_partial_post_refuses(self):
        t=self.comp['targets'][0]
        with self.assertRaises(ValueError):self.api.transform(self.after[t['path']]+b'\0',t,True)
    def test_14_overlapping_atom_refuses(self):
        t=copy.deepcopy(self.comp['targets'][0]);t['spans'][1]['offset']=t['spans'][0]['offset']
        with self.assertRaisesRegex(ValueError,'overlapping'):self.api.transform(self.before[t['path']],t)
    def test_15_atom_check_survives_test_only_input_repin(self):
        t=copy.deepcopy(self.comp['targets'][0]);raw=bytearray(self.before[t['path']]);raw[t['spans'][0]['offset']]^=1;t['before']=self.api.pin(bytes(raw))
        with self.assertRaisesRegex(ValueError,'atom differs'):self.api.transform(bytes(raw),t)
    def test_16_duplicate_JSON_refuses(self):
        with self.assertRaises(ValueError):self.api.unique(b'{"x":1,"x":2}')
    def test_17_unsafe_paths_refuse(self):
        for n in ['../escape','/absolute','C:/drive','a\\b']:
            with self.subTest(path=n),self.assertRaises(ValueError):self.api.checked(self.view,n,{'bytes':0,'sha256':'0'*64})
    def test_18_unresolved_pointer_refuses(self):
        with tempfile.TemporaryDirectory()as d:
            raw=b'version https://git-lfs.github.com/spec/v1\noid sha256:'+b'0'*64+b'\nsize 1\n';(Path(d)/'asset').write_bytes(raw)
            with self.assertRaisesRegex(ValueError,'pointer'):self.api.checked(Path(d),'asset',self.api.pin(raw))
    def test_19_wrong_map_refuses(self):
        c=copy.deepcopy(self.c);c['ordered_public_to_engine'][0]['engine']='slave'
        with self.assertRaises(ValueError):self.proof(c=c)
    def test_20_wrong_reserved_case_refuses(self):
        after=dict(self.after);n='data/descr_sm_factions.txt';match=re.search(rb'(?m)^faction[ \t]+(slave)\b',after[n]);self.assertIsNotNone(match);at=match.start(1);raw=after[n];after[n]=raw[:at]+b'Slave'+raw[at+5:];self.assertNotEqual(after[n],raw)
        with self.assertRaises(ValueError):self.proof(after=after)
    def test_21_changed_visible_label_refuses(self):
        after=dict(self.after);n='data/text/expanded.txt';after[n]=after[n].replace('Independent Sovereignties'.encode('utf-16le'),'Rebels'.encode('utf-16le'))
        with self.assertRaises(ValueError):self.proof(after=after)
    def test_22_unrelated_dictionary_change_refuses(self):
        after=dict(self.after);n='data/text/english/expanded.txt';after[n]+=b'\0\0'
        with self.assertRaises(ValueError):self.proof(after=after)
    def test_23_unknown_typed_actor_refuses(self):
        c=copy.deepcopy(self.c);c['typed_repairs'][0]['actor']='invented'
        with self.assertRaisesRegex(ValueError,'unknown public actor'):self.proof(c=c)
    def test_24_wrong_collision_actor_refuses(self):
        c=copy.deepcopy(self.c);c['collision_witnesses'][0]['public_actor']='russia'
        with self.assertRaises(ValueError):self.proof(c=c)
    def test_25_missing_collision_refuses(self):
        c=copy.deepcopy(self.c);c['collision_witnesses'].pop()
        with self.assertRaisesRegex(ValueError,'collision witness scope'):self.proof(c=c)
    def test_26_wrong_dispatch_epoch_refuses(self):
        _,m,_=current.load(ROOT);m['reserved_native_projection']['source_epoch']='wrong'
        with self.assertRaisesRegex(ValueError,'dispatch'):current.reserved_dispatch(m)
    def test_27_missing_dispatch_refuses_fallback(self):
        _,m,_=current.load(ROOT);m.pop('reserved_native_projection')
        with self.assertRaisesRegex(ValueError,'Missing explicit'):current.reserved_dispatch(m)
    def test_28_wrong_dispatch_baseline_refuses(self):
        _,m,_=current.load(ROOT);m['reserved_native_projection']['baseline']='4b5f95f705064a3b85a27a4c1a52e9ce2f2b3b3e'
        with self.assertRaises(ValueError):current.reserved_dispatch(m)
    def test_29_result_cannot_promote(self):
        _,m,_=current.load(ROOT);m['native_source_result']='NATIVE_PASS'
        with self.assertRaises(ValueError):current.reserved_dispatch(m)
    def protected_drift(self,which):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d)
            for n,p in self.c['protected_main'].items():
                logical=n[len('authoring/current-source36/'):]if n.startswith('authoring/current-source36/')else n
                raw=(self.view/logical).read_bytes();dest=root/logical;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw+(b'\0'if n==which else b''))
            with self.assertRaises(ValueError):self.api.protected_main(root,self.c)
    def test_30_importer_drift_refuses(self):self.protected_drift('tools/import_registry.py')
    def test_31_description_drift_refuses(self):self.protected_drift('authoring/current-source36/data/text/campaign_descriptions.txt')
    def test_32_missing_native_body_refuses(self):
        after=dict(self.after);after.pop('data/descr_sm_factions.txt')
        with self.assertRaisesRegex(ValueError,'twenty'):self.proof(after=after)
    def test_33_public_proof_reproduces(self):
        build=module('public_rebuild_actual67',ROOT/'tools/rebuild_reserved_current_owner_proof.py').build(ROOT)
        self.assertEqual(build,json.loads((ROOT/'validation/current-source36/reserved-native-current-owner-v2/PROOF.json').read_bytes()))
    def test_34_published_owner_retained_no_new_placements(self):
        self.assertFalse(self.c['limits']['new_ownership_changes']);self.assertTrue(self.result['published_two_city_context_retained']);self.assertEqual(self.result['counts']['typed_character_subfaction_refs'],1154)
        self.assertNotIn(b'Manouil Komnenos',self.after[self.api.SCENE])
    def test_35_no_private_transport_or_native_qualification(self):
        raw=(ROOT/'validation/current-source36/reserved-native-current-owner-v2/PROOF.json').read_bytes()
        for token in [b'lib'+b'file_',b'file_'+b'00000000',b'/work'+b'space/',b'chatgpt.com/'+b'c/']:self.assertNotIn(token,raw)
        self.assertEqual(self.result['native_tests'],'NOT_RUN');self.assertFalse(self.result['full_runtime_verified'])

    def test_36_reserved_case_refuses_even_test_only_post_pin_rebound(self):
        after=dict(self.after);n='data/descr_sm_factions.txt';raw=after[n];m=re.search(rb'(?m)^faction[ \t]+(slave)\b',raw);self.assertIsNotNone(m);at=m.start(1);after[n]=raw[:at]+b'Slave'+raw[at+5:]
        comp=copy.deepcopy(self.comp);next(t for t in comp['targets']if t['path']==n)['after']=self.api.pin(after[n])
        with self.assertRaisesRegex(ValueError,'literal engine reserved'):self.proof(after=after,comp=comp)
    def test_37_old_owner_direct_projected_readset_refused(self):
        old=module('frozen_owner_rejects_projection',self.view/'tools/receiver_owner_context_public_v1.py')
        c=json.loads((self.view/'config/1180-owner-context-public-v1.json').read_bytes())
        with self.assertRaises(ValueError):old.readset(self.view,c['actual_source_inputs'])
        self.assertTrue(self.result['old_owner_projected_tuple_refused'])
    def test_38_current_crosswalk_unchanged(self):
        raw=(self.view/'RUNTIME-REGION-CROSSWALK.json').read_bytes();self.assertEqual(self.api.pin(raw),self.c['before_source_inputs']['RUNTIME-REGION-CROSSWALK.json']);self.assertNotIn('RUNTIME-REGION-CROSSWALK.json',{t['path']for t in self.comp['targets']})
    def test_39_strict_predecessor_failures_remain_scoped(self):
        old=self.result['current_owner_proof'];self.assertEqual(old['predecessor_Prague_result'],'SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD');self.assertEqual(set(old['old_API_refusals']),{'scene_only','CW_only','coupled'});self.assertTrue(old['old_strict_Prague_proof_refusal'])
    def test_40_inverse_control_cannot_be_current_source(self):
        with tempfile.TemporaryDirectory()as d:
            control=current.reserved_owner_canonical_control(ROOT,self.view,Path(d)/'control')
            with self.assertRaises((ValueError,OSError,KeyError)):current.verify(control)
    def test_41_public_owner_rebuild_direct_projected_root_refused(self):
        p=module('old_public_proof_projection_refusal',ROOT/'tools/rebuild_public_owner_proof.py')
        with self.assertRaises(ValueError):p.build_files(ROOT)
    def test_42_owner_counts_and_accounting_preserved(self):
        c=json.loads((ROOT/'config/1180-owner-context-public-v1.json').read_bytes());r=self.result['current_owner_proof'];self.assertEqual(r['owner_counts'],c['expected_owner_counts']);self.assertEqual(r['nominal_accounting'],c['nominal_accounting']);self.assertFalse(self.result['new_ownership_changes'])

if __name__=='__main__':unittest.main()
