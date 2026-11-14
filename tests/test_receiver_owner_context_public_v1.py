"""Finite actual-byte and independent semantic refusal tests for the new consumer."""
import argparse,copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import receiver_owner_context_public_v1 as p
FIXTURES=None
EVIDENCE=None
class OwnerConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=p.contract();cls.before=p.readset(FIXTURES/'before',cls.c['before_source_inputs']);cls.after=p.readset(FIXTURES/'after',cls.c['actual_source_inputs']);cls.protected=p.readset(FIXTURES/'main',cls.c['protected_main'])
        cls.api,cls.interface,cls.report=p.evidence(EVIDENCE,cls.c)
        cls.result=p.review_root(FIXTURES/'after',p.BASELINE,p.SOURCE_EPOCH,EVIDENCE,FIXTURES/'before',FIXTURES/'main')
        cls.old=p.load_module(FIXTURES/'before',cls.c['predecessor']['helper_path'],cls.c['predecessor']['helper_pin'],'test_frozen_prague')
    def proof(self,scene=None,cw=None,c=None):return p.semantic_owner_proof(self.before[p.SCENE],self.after[p.SCENE] if scene is None else scene,self.before[p.CW],self.after[p.CW] if cw is None else cw,c or self.c)
    def reject_relation(self,mutate):
        c=copy.deepcopy(self.c);mutate(c)
        with self.assertRaises(ValueError):p.validate_relationship(c,self.interface,self.report)
    def test_actual_held_result(self):
        self.assertEqual(self.result['result'],'SOURCE_AND_OWNER_PLACEMENT_CONTEXT_VALID_BETA_HELD');self.assertFalse(self.result['beta_qualified']);self.assertEqual(self.result['definition_ownership_queries'],116);self.assertEqual(self.result['finite_source_placement_queries'],7)
    def test_exact_counts(self):
        self.assertEqual({k:self.result['counts'][k] for k in ['native_slots','settlements','character_headers','unit_records']},{'native_slots':93,'settlements':1613,'character_headers':1616,'unit_records':1628})
        self.assertEqual(self.result['owner_counts']['after']['almohads'],{'settlements':30,'actors':30,'units':30});self.assertEqual(self.result['owner_counts']['after']['independents'],{'settlements':1152,'actors':1152,'units':1152})
    def test_exact_two_changed_paths(self):self.assertEqual(sorted(n for n in self.before if self.before[n]!=self.after[n]),sorted([p.SCENE,p.CW]))
    def test_owner_report_replay(self):self.assertEqual(self.api.build(self.before,self.after,self.protected),self.report)
    def test_wrong_consumer_epoch(self):self.reject_relation(lambda c:c.update(source_epoch=self.c['predecessor']['source_epoch']))
    def test_wrong_native_epoch(self):self.reject_relation(lambda c:c['epoch_relationship'].update(native_faction_epoch={'type':'native_faction_epoch','value':'slave_diagnostic'}))
    def test_guessed_owner_epoch_alias(self):self.reject_relation(lambda c:c['epoch_relationship'].update(owner_source_epoch={'type':'source_epoch','value':'owner60_alias'}))
    def test_wrong_reference_commit(self):self.reject_relation(lambda c:c.update(source_reference_commit='4b5f95f705064a3b85a27a4c1a52e9ce2f2b3b3e'))
    def test_missing_provider(self):
        d=dict(self.after);d.pop('data/unit_models/dlva_1180_mail_spear_proxy/sergeant_spearmen_ug2_lod0.mesh')
        with self.assertRaisesRegex(ValueError,'exact path'):p.exact_readset(d,self.c['actual_source_inputs'],'receiving')
    def test_missing_UI(self):
        d=dict(self.after);d.pop(next(n for n in d if '/ui/' in n))
        with self.assertRaises(ValueError):p.exact_readset(d,self.c['actual_source_inputs'],'receiving')
    def test_widened_readset(self):
        with self.assertRaisesRegex(ValueError,'exact path'):p.exact_readset(dict(self.after,extra=b''),self.c['actual_source_inputs'],'receiving')
    def test_stale_scene(self):
        d=dict(self.after);d[p.SCENE]=self.before[p.SCENE]
        with self.assertRaisesRegex(ValueError,'mixed/stale'):p.exact_readset(d,self.c['actual_source_inputs'],'receiving')
    def test_stale_CW(self):
        d=dict(self.after);d[p.CW]=self.before[p.CW]
        with self.assertRaisesRegex(ValueError,'mixed/stale'):p.exact_readset(d,self.c['actual_source_inputs'],'receiving')
    def test_UI_body_drift(self):
        d=dict(self.after);n=next(n for n in d if '/ui/' in n);d[n]+=b'x'
        with self.assertRaises(ValueError):p.exact_readset(d,self.c['actual_source_inputs'],'receiving')
    def test_each_protected_main_body(self):
        for n in self.protected:
            d=dict(self.protected);d[n]+=b'\0'
            with self.subTest(path=n),self.assertRaises(ValueError):p.exact_readset(d,self.c['protected_main'],'protected')
    def test_source_admission_promotion(self):self.reject_relation(lambda c:c['authority_limits'].update(source_admitted=True))
    def test_component_forward_inverse(self):
        c=json.loads((p.ROOT/self.c['coupled_component']['path']).read_bytes())
        for t in c['targets']:
            self.assertEqual(self.old.transform(self.before[t['path']],t),self.after[t['path']]);self.assertEqual(self.old.transform(self.after[t['path']],t,True),self.before[t['path']])
    def test_old_Prague_result_and_refusals(self):
        self.assertEqual(self.result['predecessor_Prague_result'],'SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD');self.assertEqual(set(self.result['old_API_refusals']),{'scene_only','CW_only','coupled'});self.assertTrue(self.result['old_strict_Prague_proof_refusal'])
    def test_old_consumer_changed_scene_refuses(self):
        with self.assertRaisesRegex(ValueError,'source cohort|changed input'):self.old.tuple_context(FIXTURES/'after',self.c['predecessor']['reference_commit'],self.c['predecessor']['source_epoch'])
    def test_independent_two_transfer_proof(self):
        v,_=self.proof();self.assertEqual([x['site_id'] for x in v['exact_two_transfers']],[620,622]);self.assertTrue(v['other1614_actors_body_owner_relative_order_exact'])
    def test_actor_age_drift_without_hash_guard(self):
        b=self.after[p.SCENE].replace(b'sub_faction almohads, Asad, general, male, age 20',b'sub_faction almohads, Asad, general, male, age 21');self.assertNotEqual(b,self.after[p.SCENE])
        with self.assertRaises(ValueError):self.proof(scene=b)
    def test_other_same_named_actor_preserved(self):
        b=self.after[p.SCENE].replace(b'character\tAsad, general, male, age 20, x 2320',b'character\tAsad, general, male, age 21, x 2320');self.assertNotEqual(b,self.after[p.SCENE])
        with self.assertRaisesRegex(ValueError,'outside four'):self.proof(scene=b)
    def test_population_drift_without_hash_guard(self):
        b=self.after[p.SCENE].replace(b'region Kairouan_Province\n\tyear_founded 0\n\tpopulation 400',b'region Kairouan_Province\n\tyear_founded 0\n\tpopulation 401');self.assertNotEqual(b,self.after[p.SCENE])
        with self.assertRaises(ValueError):self.proof(scene=b)
    def test_unit_drift_without_hash_guard(self):
        s=p.snapshot(self.after[p.SCENE]);h=(self.c['transfers'][0]['commander_header']+'\n').encode();u=s['forces'][('almohads',h)]['units'][0];at=u['offset'];raw=self.after[p.SCENE];b=raw[:at]+u['raw'].replace(b'exp 0',b'exp 1')+raw[at+len(u['raw']):]
        with self.assertRaises(ValueError):self.proof(scene=b)
    def test_resident_order_without_hash_guard(self):
        s=p.snapshot(self.after[p.SCENE]);records=[s['forces'][('almohads',(t['commander_header']+'\n').encode())]['raw'] for t in self.c['transfers']];a,b=records;raw=self.after[p.SCENE];self.assertIn(a+b,raw)
        with self.assertRaisesRegex(ValueError,'insertion order'):self.proof(scene=raw.replace(a+b,b+a,1))
    def test_town_order_without_hash_guard(self):
        s=p.snapshot(self.after[p.SCENE]);a,b=[s['sites'][t['region']]['raw']+b'\n\n' for t in self.c['transfers']];raw=self.after[p.SCENE];self.assertIn(a+b,raw)
        with self.assertRaisesRegex(ValueError,'insertion order'):self.proof(scene=raw.replace(a+b,b+a,1))
    def test_CW_partial_transfer(self):
        rows=json.loads(self.after[p.CW]);next(x for x in rows if x['index']==620)['owner']=''
        with self.assertRaisesRegex(ValueError,'CW widened'):self.proof(cw=json.dumps(rows).encode())
    def test_CW_third_site_widening(self):
        rows=json.loads(self.after[p.CW]);next(x for x in rows if x['index']==623)['owner']='almohads'
        with self.assertRaisesRegex(ValueError,'CW widened'):self.proof(cw=json.dumps(rows).encode())
    def test_CW_port_preservation(self):
        rows=json.loads(self.after[p.CW]);next(x for x in rows if x['index']==620)['ports_game_xy'][0][0]+=1
        with self.assertRaisesRegex(ValueError,'CW widened'):self.proof(cw=json.dumps(rows).encode())
    def test_CW_row_order_not_identity(self):
        rows=json.loads(self.after[p.CW]);rows[0],rows[1]=rows[1],rows[0]
        with self.assertRaisesRegex(ValueError,'CW order'):self.proof(cw=json.dumps(rows).encode())
    def test_count_contract_mismatch(self):
        c=copy.deepcopy(self.c);c['expected_owner_counts']['after']['almohads']['actors']=31
        with self.assertRaisesRegex(ValueError,'owner counts'):self.proof(c=c)
    def test_collision_mapping_preserved(self):
        cat=json.loads(self.after['config/faction-native-standard-v2.json']);f={x['legacy_native_id']:x['native_id'] for x in cat['factions']}
        self.assertEqual(len(f),93);self.assertEqual(sum(k!=v for k,v in f.items()),44)
        self.assertEqual([f[x] for x in ['spain','russia','timurids']],['castile','novgorod','georgia']);self.assertEqual([f[x] for x in ['dlva_spain_formed','dlva_russia_formed','dlva_timurid_empire']],['spain','russia','timurids'])
    def test_nominal_costs_not_measurement(self):
        v=self.result['nominal_accounting'];self.assertEqual(v['global_before'],v['global_after']);self.assertIsNone(v['wages_measured_engine_charge_or_native_billing']);self.assertFalse(self.result['new_historical_person_or_quality_or_recruitment_admission'])
    def test_duplicate_JSON_refuses(self):
        with self.assertRaises(ValueError):p.unique_json(b'{"owner":"almohads","owner":"independents"}')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--fixtures',required=True,type=Path);a.add_argument('--owner-evidence',required=True,type=Path);v=a.parse_args();FIXTURES=v.fixtures.resolve();EVIDENCE=v.owner_evidence.resolve()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(OwnerConsumerTests));sys.exit(not result.wasSuccessful())
