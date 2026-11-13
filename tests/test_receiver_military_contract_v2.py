"""Actual military source tuple, explicit epoch relationship and refusal checks."""
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import receiver_military_contract_v2 as api
BASELINE='7b02538bc09df8cfa0f101d2ae77b183cbf6a31f'
ARGS=None


class MilitaryConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=ARGS.before_root;cls.after=ARGS.after_root;cls.assets=ARGS.assets_directory
        cls.context=api._tuple_context(cls.after,BASELINE,api.SOURCE_EPOCH)
        cls.contract=cls.context['contract'];cls.inputs=cls.context['inputs']
        cls.interface=json.loads((cls.assets/'CONSUMER-INTERFACE.json').read_bytes())
        cls.owner_api,cls.owner_report,cls.actors=api.evidence_context(cls.context,cls.assets)
        cls.review=api.review_root(cls.after,BASELINE,api.SOURCE_EPOCH,cls.assets)

    def cli(self,root,*extra):
        return subprocess.run([sys.executable,'-B',str(root/'tools/review_1180_faction_acceptance.py'),
            '--root',str(root),'--baseline-commit',BASELINE,*extra],capture_output=True,text=True)

    def verify(self,inputs):
        return self.owner_api.verify_successor_inputs(self.owner_report,api.OWNER_SOURCE_EPOCH,api.NATIVE_EPOCH,inputs)

    def query(self,actor='bohemia',**extra):
        values=dict(source_epoch=api.OWNER_SOURCE_EPOCH,native_faction_epoch=api.NATIVE_EPOCH,
            receiving_bytes=self.inputs,actor_type='native_faction',actor_id=actor,unit=api.UNIT,purpose='definition_ownership')
        values.update(extra);return self.owner_api.definition_query(self.owner_report,**values)

    def test_actual25_semantic_source_acceptance_remains_BETA_HELD(self):
        r=self.review;self.assertTrue(r['source_contract_valid'])
        self.assertEqual(r['result'],'SOURCE_AND_DEFINITION_EVIDENCE_VALID_BETA_HELD')
        self.assertEqual((len(r['actual_source_readset']),len(r['actor_rows'])),(25,93))
        self.assertEqual((r['counts']['EDU_definitions'],r['counts']['BMDB_source_models']),(504,996))
        self.assertEqual((r['counts']['character_headers'],r['counts']['unit_records'],r['counts']['settlements']),(1616,1624,1613))
        self.assertEqual((r['starting_definition_queries'],r['definition_ownership_queries']),(115,118))
        self.assertFalse(r['beta_qualified'] or r['TRAINED_history_encoding_recruitment_prose_or_native_admission'])

    def test_actual_receiving_CLI_reports_exit2_and_refuses_output_reuse(self):
        with tempfile.TemporaryDirectory() as temp:
            report=Path(temp)/'report.json';md=Path(temp)/'report.md'
            flags=['--military-source-epoch',api.SOURCE_EPOCH,'--military-evidence-directory',str(self.assets),'--report-new',str(report),'--markdown-new',str(md)]
            result=self.cli(self.after,*flags);self.assertEqual(result.returncode,2,result.stderr)
            self.assertEqual(json.loads(report.read_bytes())['definition_ownership_queries'],118)
            before=report.read_bytes();result=self.cli(self.after,*flags)
            self.assertEqual(result.returncode,1);self.assertEqual(report.read_bytes(),before)

    def test_epoch_roles_are_explicit_distinct_and_actual25_equal(self):
        self.assertNotEqual(api.SOURCE_EPOCH,api.OWNER_SOURCE_EPOCH)
        api.validate_epoch_relationship(self.contract,self.interface,self.owner_report)
        self.assertEqual(self.review['source_epoch'],api.SOURCE_EPOCH)
        self.assertEqual(self.review['Assets_source_epoch'],api.OWNER_SOURCE_EPOCH)
        self.assertEqual(self.review['native_identity_epoch'],api.NATIVE_EPOCH)

    def test_each_epoch_role_or_relationship_misjoin_rejects(self):
        for key,value in [('consumer_source_epoch',api.OWNER_SOURCE_EPOCH),('owner_source_epoch',api.SOURCE_EPOCH),('native_faction_epoch',api.SOURCE_EPOCH)]:
            c=copy.deepcopy(self.contract);c['epoch_relationship'][key]['value']=value
            with self.assertRaises(ValueError):api.validate_epoch_relationship(c,self.interface,self.owner_report)
        c=copy.deepcopy(self.contract);c['epoch_relationship']['same_exact_after_readset'].pop('data/export_descr_unit.txt')
        with self.assertRaisesRegex(ValueError,'readsets differ'):api.validate_epoch_relationship(c,self.interface,self.owner_report)

    def test_owner_API_does_not_alias_consumer_or_native_source_epochs(self):
        for changes in ({'source_epoch':api.SOURCE_EPOCH},{'source_epoch':api.NATIVE_EPOCH},{'native_faction_epoch':api.OWNER_SOURCE_EPOCH}):
            with self.assertRaises(ValueError):self.query(**changes)

    def test_every_source_body_is_coupled_in_the_receiving_consumer(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'root';shutil.copytree(self.after,root)
            for path in self.contract['actual_source_inputs']:
                f=root/path;raw=f.read_bytes();f.write_bytes(raw+b'\n')
                with self.subTest(path=path):
                    with self.assertRaisesRegex(ValueError,'Wrong three-owner source cohort'):api.review_root(root,BASELINE,api.SOURCE_EPOCH,self.assets)
                f.write_bytes(raw)

    def test_owner_API_requires_each_actual_UI_and_provider_body(self):
        paths=[p for p in self.inputs if p.endswith('.mesh') or p.endswith('.tga')]
        self.assertEqual(len(paths),10)
        for path in paths:
            with self.subTest(path=path):
                missing=dict(self.inputs);missing.pop(path)
                with self.assertRaisesRegex(ValueError,'exact25'):self.verify(missing)
                changed=dict(self.inputs);changed[path]+=b'\0'
                with self.assertRaisesRegex(ValueError,'mixed or changed'):self.verify(changed)

    def test_old_EDU_or_BMDB_mixed_with_new_tuple_rejects(self):
        for path in ('data/export_descr_unit.txt','data/unit_models/battle_models.modeldb'):
            data=dict(self.inputs);data[path]=(self.before/path).read_bytes()
            with self.assertRaisesRegex(ValueError,'mixed or changed successor input'):self.verify(data)

    def test_new_mode_does_not_accept_old_tuple(self):
        with self.assertRaisesRegex(ValueError,'Wrong three-owner source cohort'):api.review_root(self.before,BASELINE,api.SOURCE_EPOCH,self.assets)

    def test_old_exact_contract_still_accepts_old_and_refuses_new_EDU(self):
        flags=['--receiver-source-epoch','standard_1180_v2','--receiver-evidence-directory',str(ARGS.old_assets_directory)]
        before=self.cli(self.before,*flags);self.assertEqual(before.returncode,2,before.stderr)
        self.assertEqual(json.loads(before.stdout)['result'],'SOURCE_AND_DEFINITION_EVIDENCE_VALID_BETA_HELD')
        after=self.cli(self.after,*flags);self.assertEqual(after.returncode,1)
        self.assertIn('Wrong source cohort or changed input: data/export_descr_unit.txt',after.stderr)

    def test_three_proxy_owners_keep_era1_asymmetry_and_declared_values_only(self):
        for owner in ('holy_roman_empire','jerusalem','bohemia'):
            q=self.query(owner);self.assertTrue(q['era0_declared']);self.assertEqual(q['era1_declared'],owner!='bohemia')
            self.assertEqual(q['declared_stat_mental'],'11, normal, trained')
            self.assertEqual(q['declared_stat_cost'],'1, 720, 72, 85, 65, 330, 4, 100')
            self.assertFalse(q['TRAINED_role_admitted'] or q['historical_or_recruitment_or_native_admission'])

    def test_no_alias_political_type_or_wrong_owner_admission(self):
        for change in ({'actor_type':'campaign_character'},{'actor_id':'hre'},{'actor_id':'spain'},{'actor_id':'castile'},{'actor_id':'england'}):
            with self.assertRaises(ValueError):self.query(**change)

    def test_TRAINED_history_recruitment_and_native_queries_reject(self):
        for purpose in ('TRAINED','historical_1180','recruitable','native_qualified'):
            with self.assertRaisesRegex(ValueError,'unsupported eligibility'):self.query(purpose=purpose)

    def test_actor_order_and_ordinals_do_not_supply_identity(self):
        report=copy.deepcopy(self.owner_report);report['actors'].reverse();report['actor_definition_deltas'].reverse()
        for row in report['actors']:row['slot_ordinal']=999
        indexed=api.validate_actor_rows(report,self.context)
        self.assertEqual(set(indexed),set(self.actors));self.assertEqual(len(indexed),93)

    def test_duplicate_wrong_epoch_and_collision_actor_records_reject(self):
        for kind in ('duplicate','epoch','collision'):
            report=copy.deepcopy(self.owner_report)
            if kind=='duplicate':report['actors'].append(copy.deepcopy(report['actors'][0]))
            elif kind=='epoch':report['actors'][0]['actor_ref']['epoch']=api.OWNER_SOURCE_EPOCH
            else:
                by={r['actor_ref']['value']:r for r in report['actors']}
                by['spain']['actor_ref']['value'],by['castile']['actor_ref']['value']='castile','spain'
            with self.assertRaises(ValueError):api.validate_actor_rows(report,self.context)

    def test_faction_culture_and_non_ID_descriptor_drift_rejects(self):
        report=copy.deepcopy(self.owner_report);report['actors'][0]['descriptor']['culture']='bogus'
        with self.assertRaisesRegex(ValueError,'non-ID descriptor'):api.validate_actor_rows(report,self.context)
        report=copy.deepcopy(self.owner_report);row=report['actors'][0]
        unit=next(iter(row['owned_definitions']));row['owned_definitions'][unit]['ownership_basis']=[{'type':'native_faction','value':'hre'}]
        with self.assertRaisesRegex(ValueError,'ownership basis'):api.validate_actor_rows(report,self.context)

    def test_pinned_owner_reader_interface_report_and_seal_required(self):
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)/'evidence';shutil.copytree(self.assets,directory)
            for path in ('successor.py','CONSUMER-INTERFACE.json','SUCCESSOR-EVIDENCE.json','SOURCE-SEAL.json'):
                f=directory/path;f.chmod(0o644);raw=f.read_bytes();f.write_bytes(raw+b'\n')
                with self.assertRaises(ValueError):api.review_root(self.after,BASELINE,api.SOURCE_EPOCH,directory)
                f.write_bytes(raw)

    def test_consumer_contract_and_predecessor_cannot_self_repin(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'root';shutil.copytree(self.after,root)
            for path in (api.CONTRACT_PATH,self.contract['predecessor']['helper_path'],self.contract['predecessor']['contract_path']):
                f=root/path;raw=f.read_bytes();f.write_bytes(raw+b'\n')
                with self.assertRaises(ValueError):api.review_root(root,BASELINE,api.SOURCE_EPOCH,self.assets)
                f.write_bytes(raw)

    def test_Menaulatoi_exact_four_byte_rejoin_reproduces_without_normalization(self):
        path=ARGS.old_assets_directory/'rejoin.py';spec=importlib.util.spec_from_file_location('old_pinned_unit_reader',path)
        old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
        before=(self.before/'data/export_descr_unit.txt').read_bytes();after=self.inputs['data/export_descr_unit.txt']
        actual=self.owner_api.edu_transition(before,after,old)
        self.assertEqual(actual,self.owner_report['EDU_semantic_transition'])
        self.assertEqual(actual['separator_rejoin']['separator_hex'],'0d0a0d0a')
        at=len(before);changed=after[:at]+b'\n\n'+after[at+4:]
        with self.assertRaises(ValueError):self.owner_api.edu_transition(before,changed,old)

    def test_no_placement_recruitment_actor_or_encoding_admission(self):
        r=self.review;self.assertEqual((r['proxy_scene_records'],r['proxy_recruitment_routes']),(0,0))
        self.assertFalse(r['EDB_changed']);self.assertEqual(r['source_or_runtime_writes'],[])
        self.assertTrue(all(not x['beta_qualified'] for x in r['actor_rows']))

    def test_CLI_epoch_modes_and_classifications_do_not_mix(self):
        flags=['--military-source-epoch',api.SOURCE_EPOCH,'--military-evidence-directory',str(self.assets)]
        for extra in (['--receiver-source-epoch',api.NATIVE_EPOCH,'--receiver-evidence-directory',str(ARGS.old_assets_directory)],['--classifications','unused']):
            r=self.cli(self.after,*flags,*extra);self.assertEqual(r.returncode,1);self.assertEqual(r.stdout,'')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('before-root','after-root','assets-directory','old-assets-directory'):parser.add_argument('--'+key,type=Path,required=True)
    ARGS,rest=parser.parse_known_args();unittest.main(argv=[sys.argv[0]]+rest,verbosity=2)
