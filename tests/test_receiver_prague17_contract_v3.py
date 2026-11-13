"""Exact Prague17 draft source controls; semantic API remains pending."""
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import receiver_prague_contract_v3 as api
ARGS=None
BASELINE='7b02538bc09df8cfa0f101d2ae77b183cbf6a31f'


class PragueConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context=api.tuple_context(ARGS.after_root,BASELINE,api.SOURCE_EPOCH)
        cls.report=api.review_root(ARGS.after_root,BASELINE,api.SOURCE_EPOCH,ARGS.prague_evidence_directory);cls.contract=cls.context['contract']
        cls.owner_api,cls.owner_report,cls.actual_locators=api.evidence_context(cls.context,ARGS.prague_evidence_directory)
        cls.interface=json.loads((ARGS.prague_evidence_directory/'CONSUMER-INTERFACE.json').read_bytes())
        cls.before=(ARGS.before_root/api.SCENE).read_bytes();cls.after=(ARGS.after_root/api.SCENE).read_bytes()
        cls.cw=cls.context['base'].unique_json(cls.context['inputs']['RUNTIME-REGION-CROSSWALK.json'])

    def cli(self,root,*flags):
        return subprocess.run([sys.executable,'-B',str(root/'tools/review_1180_faction_acceptance.py'),
            '--root',str(root),'--baseline-commit',BASELINE,*flags],capture_output=True,text=True)

    def test_actual25_preflight1628_records_and1616_headers_pending(self):
        r=self.report;self.assertEqual(len(r['actual_source_readset']),25)
        self.assertEqual((r['counts']['character_headers'],r['counts']['unit_records'],r['counts']['settlements']),(1616,1628,1613))
        self.assertTrue(r['source_semantic_placement_evidence_accepted_for_observation_only']);self.assertEqual(r['definition_ownership_queries'],116)
        self.assertEqual(r['finite_Prague_placement_queries'],5);self.assertFalse(r['beta_qualified'])
        self.assertEqual(sum(len(x['typed_refs']) for x in r['historical_reference_projections']),298)

    def test_exact_three_scene_pins_and_tier_prerequisite(self):
        c=self.contract['scene_chain']
        self.assertEqual(c['before'],api.pin(self.before))
        self.assertEqual(c['tier'],api.pin((ARGS.tier_root/api.SCENE).read_bytes()))
        self.assertEqual(c['after'],api.pin(self.after))
        self.assertTrue(self.report['scene_proof']['strict_tier_then_garrison'])

    def test_garrison_without_tier_and_repeat_components_reject(self):
        tier,garrison=[x['component']['targets'][0] for x in self.contract['scene_chain']['ordered_components']]
        with self.assertRaisesRegex(ValueError,'prerequisite'):api.transform(self.before,garrison)
        with self.assertRaisesRegex(ValueError,'prerequisite'):api.transform(self.after,garrison)
        with self.assertRaisesRegex(ValueError,'prerequisite'):api.transform((ARGS.tier_root/api.SCENE).read_bytes(),tier)

    def test_component_order_swap_rejects(self):
        c=copy.deepcopy(self.contract);c['scene_chain']['ordered_components'].reverse()
        with self.assertRaisesRegex(ValueError,'order or tier prerequisite'):api.verify_scene_chain(self.after,c,self.cw)

    def test_unit_order_and_other92_factions_population_treasury_retained(self):
        p=self.report['scene_proof'];self.assertEqual(p['original_unit_records_preserved'],1624)
        self.assertTrue(p['other92_faction_bytes_exact'] and p['all_populations_and_treasuries_exact'])
        self.assertEqual(p['Prague_population'],400)
        self.assertEqual((p['Prague_level'],p['Prague_core']),('large_town','wooden_wall'))

    def test_exact_retained_guard_then_two_Peasants_then_two_mail(self):
        force=self.report['scene_proof']['Prague_force_records']
        self.assertEqual([x.split('\t',1)[0] for x in force],['NE Bodyguard','Peasants','Peasants',api.UNIT,api.UNIT])
        self.assertIn('exp 1 armour 0 weapon_lvl 0',force[0])
        self.assertTrue(all('exp 0 armour 0 weapon_lvl 0' in row for row in force[1:]))

    def test_given_name_is_not_global_actor_identity(self):
        all_adolfs=re.findall(rb'(?m)^character[ \t]+Adolf,[^\r\n]+',self.before);self.assertEqual(len(all_adolfs),3)
        actual=bytes.fromhex(self.contract['Prague']['retained_character_header_hex'])
        wrong=next(h for h in all_adolfs if h!=actual);c=copy.deepcopy(self.contract);c['Prague']['retained_character_header_hex']=wrong.hex()
        with self.assertRaises(ValueError):api.verify_scene_chain(self.after,c,self.cw)

    def test_wrong_local_force_contract_rejects(self):
        c=copy.deepcopy(self.contract);c['Prague']['expected_force_records'][0]=c['Prague']['expected_force_records'][0].replace('exp 1','exp 0')
        with self.assertRaisesRegex(ValueError,'force order'):api.verify_scene_chain(self.after,c,self.cw)

    def test_all25_source_inputs_are_strictly_pinned(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'root';shutil.copytree(ARGS.after_root,root)
            for path in self.contract['actual_source_inputs']:
                p=root/path;raw=p.read_bytes();p.write_bytes(raw+b'\n')
                with self.subTest(path=path):
                    with self.assertRaisesRegex(ValueError,'Wrong Prague17 source cohort'):api.inspect_tuple(root,BASELINE,api.SOURCE_EPOCH)
                p.write_bytes(raw)

    def test_missing_private_UI_provider_bodies_each_reject(self):
        paths=[p for p in self.contract['actual_source_inputs'] if p.endswith('.mesh') or p.endswith('.tga')];self.assertEqual(len(paths),10)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'root';shutil.copytree(ARGS.after_root,root)
            for path in paths:
                p=root/path;raw=p.read_bytes();p.unlink()
                with self.assertRaises(FileNotFoundError):api.inspect_tuple(root,BASELINE,api.SOURCE_EPOCH)
                p.write_bytes(raw)

    def test_before_and_tier_cannot_be_accepted_as_final(self):
        for root in (ARGS.before_root,ARGS.tier_root):
            with self.assertRaisesRegex(ValueError,'Wrong Prague17 source cohort'):api.inspect_tuple(root,BASELINE,api.SOURCE_EPOCH)

    def test_old_military_BETA_HELD_and_both_scene_mismatch_refusals(self):
        flags=['--military-source-epoch','standard_1180_v2_three_owner_mail_private_v1','--military-evidence-directory',str(ARGS.military_evidence_directory)]
        r=self.cli(ARGS.before_root,*flags);self.assertEqual(r.returncode,2,r.stderr)
        self.assertEqual(json.loads(r.stdout)['result'],'SOURCE_AND_DEFINITION_EVIDENCE_VALID_BETA_HELD')
        for root in (ARGS.tier_root,ARGS.after_root):
            r=self.cli(root,*flags);self.assertEqual(r.returncode,1)
            self.assertIn('Wrong three-owner source cohort or changed input: '+api.SCENE,r.stderr)

    def test_unchanged_Assets_API_refuses_new_scene(self):
        directory=ARGS.military_evidence_directory;spec=importlib.util.spec_from_file_location('old_military_owner',directory/'successor.py');owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
        report=json.loads((directory/'SUCCESSOR-EVIDENCE.json').read_bytes());data=dict(self.context['inputs'])
        with self.assertRaisesRegex(ValueError,'mixed or changed successor input: '+api.SCENE):owner.verify_successor_inputs(report,owner.SOURCE_EPOCH,owner.NATIVE_EPOCH,data)
        data[api.SCENE]=self.before;owner.verify_successor_inputs(report,owner.SOURCE_EPOCH,owner.NATIVE_EPOCH,data)

    def test_actual_receiving_CLI_exits2_and_refuses_output_reuse(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'result.json'
            flags=['--prague-source-epoch',api.SOURCE_EPOCH,'--prague-evidence-directory',str(ARGS.prague_evidence_directory),'--report-new',str(output)]
            r=self.cli(ARGS.after_root,*flags);self.assertEqual(r.returncode,2,r.stderr)
            self.assertEqual(json.loads(output.read_bytes())['result'],'SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD')
            original=output.read_bytes();r=self.cli(ARGS.after_root,*flags);self.assertEqual(r.returncode,1);self.assertEqual(output.read_bytes(),original)

    def test_old_contracts_and_self_repin_cannot_be_changed(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'root';shutil.copytree(ARGS.after_root,root)
            for path in [api.CONTRACT_PATH]+[v for k,v in self.contract['predecessor'].items() if k.endswith('_path')]:
                p=root/path;raw=p.read_bytes();p.write_bytes(raw+b'\n')
                with self.assertRaises(ValueError):api.inspect_tuple(root,BASELINE,api.SOURCE_EPOCH)
                p.write_bytes(raw)

    def test_explicit_native_collision_map_unchanged(self):
        f=self.context['forward'];self.assertEqual({k:f[k] for k in ['spain','dlva_spain_formed','russia','dlva_russia_formed','timurids','dlva_timurid_empire']},
            {'spain':'castile','dlva_spain_formed':'spain','russia':'novgorod','dlva_russia_formed':'russia','timurids':'georgia','dlva_timurid_empire':'timurids'})

    def test_optional_multiplayer_era_is_not_a_campaign_placement_rule(self):
        self.assertFalse(self.report['optional_multiplayer_era_is_campaign_placement_rule'])
        self.assertFalse(self.report['new_named_actor_added'] or self.report['TRAINED_quality_history_recruitment_or_native_admission'])
        self.assertEqual(self.contract['Assets_evidence']['owner_source_epoch'],api.OWNER_SOURCE_EPOCH)

    def test_cli_modes_classifications_and_unpaired_flags_reject(self):
        flags=['--prague-source-epoch',api.SOURCE_EPOCH,'--prague-evidence-directory','unused']
        for extra in (['--military-source-epoch','standard_1180_v2_three_owner_mail_private_v1','--military-evidence-directory','unused'],['--classifications','unused']):
            r=self.cli(ARGS.after_root,*flags,*extra);self.assertEqual(r.returncode,1);self.assertEqual(r.stdout,'')
        r=self.cli(ARGS.after_root,'--prague-source-epoch',api.SOURCE_EPOCH);self.assertEqual(r.returncode,1)

    def definition(self,**changes):
        values=dict(source_epoch=api.OWNER_SOURCE_EPOCH,native_faction_epoch=api.NATIVE_EPOCH,receiving_bytes=self.context['inputs'],
            actor_type='native_faction',actor_id='bohemia',unit=api.UNIT,purpose='definition_ownership');values.update(changes)
        return self.owner_api.definition_query(self.owner_report,**values)

    def placement(self,row,**changes):
        values=dict(source_epoch=api.OWNER_SOURCE_EPOCH,native_faction_epoch=api.NATIVE_EPOCH,receiving_bytes=self.context['inputs'],
            actor_type='native_faction',actor_id='bohemia',region=row['region'],commander_header_sha256=row['commander_header_sha256'],
            record_offset=row['record_ref']['byte_offset'],unit=row['unit'],purpose='source_placement');values.update(changes)
        return self.owner_api.placement_query(self.owner_report,**values)

    def test_exact_epoch_relationship_and_wrong_source_native_roles_reject(self):
        api.validate_epoch_relationship(self.contract,self.interface,self.owner_report)
        self.assertNotEqual(api.SOURCE_EPOCH,api.OWNER_SOURCE_EPOCH)
        for field,value in [('consumer_source_epoch',api.OWNER_SOURCE_EPOCH),('owner_source_epoch',api.SOURCE_EPOCH),('native_faction_epoch',api.SOURCE_EPOCH)]:
            c=copy.deepcopy(self.contract);c['epoch_relationship'][field]['value']=value
            with self.assertRaises(ValueError):api.validate_epoch_relationship(c,self.interface,self.owner_report)
        for change in ({'source_epoch':api.SOURCE_EPOCH},{'native_faction_epoch':api.OWNER_SOURCE_EPOCH}):
            with self.assertRaises(ValueError):self.definition(**change)

    def test_five_actual_scene_qualified_locators_and_duplicate_bodies(self):
        raw=self.context['inputs'][api.SCENE];locators=self.actual_locators
        self.assertEqual([r['record_ref']['byte_offset'] for r in locators],[527016,527066,527110,527154,527219])
        self.assertEqual(locators[1]['record_ref']['sha256'],locators[2]['record_ref']['sha256'])
        self.assertNotEqual(locators[1]['record_ref']['byte_offset'],locators[2]['record_ref']['byte_offset'])
        for row in locators:
            ref=row['record_ref'];body=raw[ref['byte_offset']:ref['byte_offset']+ref['bytes']]
            self.assertEqual(api.pin(body),{k:ref[k] for k in ('bytes','sha256')});self.assertEqual(ref['scene_sha256'],api.pin(raw)['sha256'])
            q=self.placement(row);self.assertTrue(q['observed_in_exact_source']);self.assertFalse(q['placement_or_quality_history_recruitment_native_admission'])

    def test_wrong_owner_region_header_offset_unit_and_offset_type_reject(self):
        row=self.actual_locators[0]
        for changes in ({'actor_id':'holy_roman_empire'},{'region':'Plzen_Province'},{'commander_header_sha256':'0'*64},
            {'record_offset':row['record_ref']['byte_offset']+1},{'record_offset':True},{'record_offset':1.0},{'unit':'Peasants'}):
            with self.assertRaises(ValueError):self.placement(row,**changes)

    def test_source_records_not_ordinals_and_duplicate_scene_locator_rejects(self):
        report=copy.deepcopy(self.owner_report);interface=copy.deepcopy(self.interface)
        report['Prague_placements'].reverse();interface['Prague_source_placement_locators'].reverse()
        api.validate_source_context(self.context,interface,report)
        report=copy.deepcopy(self.owner_report);report['Prague_placements'][1]['record_ref']=copy.deepcopy(report['Prague_placements'][0]['record_ref'])
        with self.assertRaises(ValueError):api.validate_source_context(self.context,self.interface,report)
        report=copy.deepcopy(self.owner_report);report['Prague_placements'][0]['record_ref']['scene_sha256']=self.contract['scene_chain']['before']['sha256']
        with self.assertRaises(ValueError):api.validate_source_context(self.context,self.interface,report)

    def test_Peasants_era0_false_is_not_a_campaign_placement_gate(self):
        q=self.definition(unit='Peasants');self.assertFalse(q['era0_declared_in_EDU']);self.assertFalse(q['era_fields_are_campaign_placement_gate'])
        for row in self.actual_locators:
            if row['unit']=='Peasants':self.assertTrue(self.placement(row)['observed_in_exact_source'])

    def test_role_history_recruitment_native_and_wrong_alias_requests_reject(self):
        row=self.actual_locators[0]
        for purpose in ('TRAINED','ELITE','historical_1180','recruitable','native_qualified'):
            with self.assertRaises(ValueError):self.definition(purpose=purpose)
            with self.assertRaises(ValueError):self.placement(row,purpose=purpose)
        for change in ({'actor_type':'campaign_character'},{'actor_id':'hre'},{'actor_id':'spain'}):
            with self.assertRaises(ValueError):self.definition(**change)

    def test_owner_API_requires_missing_and_changed_body_checks_for_both_queries(self):
        row=self.actual_locators[0]
        for path in [p for p in self.context['inputs'] if p.endswith('.mesh') or p.endswith('.tga')]:
            values=dict(self.context['inputs']);values.pop(path)
            with self.assertRaises(ValueError):self.definition(receiving_bytes=values)
            with self.assertRaises(ValueError):self.placement(row,receiving_bytes=values)
        for root in (ARGS.before_root,ARGS.tier_root):
            values=dict(self.context['inputs']);values[api.SCENE]=(root/api.SCENE).read_bytes()
            with self.assertRaises(ValueError):self.definition(receiving_bytes=values)

    def test_pinned_reader_report_interface_and_seal_are_mandatory(self):
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)/'evidence';shutil.copytree(ARGS.prague_evidence_directory,directory)
            for path in ('prague_context.py','PRAGUE-CONTEXT.json','CONSUMER-INTERFACE.json','SOURCE-SEAL.json'):
                p=directory/path;p.chmod(0o644);raw=p.read_bytes();p.write_bytes(raw+b'\n')
                with self.assertRaises(ValueError):api.review_root(ARGS.after_root,BASELINE,api.SOURCE_EPOCH,directory)
                p.write_bytes(raw)

    def test_nominal_cost_wage_and_all_source_counts_remain_separate(self):
        self.assertEqual(self.report['nominal_force'],{'companies':5,'nominal_men':320,'replacement_value':4285,'nominal_upkeep':428})
        self.assertEqual(self.report['existing_wage_base_separate'],200);self.assertIsNone(self.report['measured_engine_charge_or_economics'])
        report=copy.deepcopy(self.owner_report);report['Prague_placements'][0]['nominal_upkeep']+=1
        with self.assertRaises(ValueError):api.validate_source_context(self.context,self.interface,report)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('before-root','tier-root','after-root','military-evidence-directory','prague-evidence-directory'):p.add_argument('--'+key,type=Path,required=True)
    ARGS,rest=p.parse_known_args();unittest.main(argv=[sys.argv[0]]+rest,verbosity=2)
