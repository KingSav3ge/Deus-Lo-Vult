import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('campaign_builder',ROOT/'tools/build_campaign_candidates.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'source';self.root.mkdir()
        for p in ['campaigns/scenarios','campaigns/events','campaigns/research']: shutil.copytree(ROOT/p,self.root/p)
        for p in ['config/campaign-bookmarks.json','historical-registry/faction-registry.json','CURRENT-REGION-CROSSWALK.json','tools/build_campaign_candidates.py',b.NATIVE,b.OVERLAY+'descr_strat.txt',b.OVERLAY+'descr_events.txt']:
            dest=self.root/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,dest)
    def tearDown(self): self.tmp.cleanup()
    def mutate(self,fn,path='campaigns/events/catalogue.json'):
        p=self.root/path;data=json.loads(p.read_text());fn(data);p.write_text(json.dumps(data))
    def rejected(self):
        with self.assertRaises(ValueError): b.load_validate(self.root)
    def test_valid_nine_three(self):
        s,e,_=b.load_validate(self.root);self.assertEqual((len(s),len(e)),(9,11))
    def test_duplicate_id(self):
        self.mutate(lambda d:d.append(copy.deepcopy(d[0])));self.rejected()
    def test_invalid_day(self):
        self.mutate(lambda d:d[0]['date'].update(earliest='1066-02-30'));self.rejected()
    def test_julian_century(self): self.assertEqual(b.date_label('1100-02-29'),'1100-02-29')
    def test_missing_actor(self):
        self.mutate(lambda d:d[0]['actor_ids'].append('normandy_invented'));self.rejected()
    def test_missing_region(self):
        self.mutate(lambda d:d[0]['region_ids'].append('invented_Province'));self.rejected()
    def test_missing_source(self):
        self.mutate(lambda d:d[0]['source_ids'].append('missing'));self.rejected()
    def test_missing_entity(self):
        self.mutate(lambda d:d[0]['entity_ids'].append('DLVA-9999'));self.rejected()
    def test_forced_effect(self):
        self.mutate(lambda d:d[0]['execution']['effects'].append('transfer England'));self.rejected()
    def test_dependency_cycle(self):
        self.mutate(lambda d:d[0]['dependencies'].append(d[0]['id']));self.rejected()
    def test_false_precision(self):
        self.mutate(lambda d:d[2]['date'].update(precision='day'));self.rejected()
    def test_reciprocal_join(self):
        self.mutate(lambda d:d[0]['bookmark_ids'].append('campaign_1096'));self.rejected()
    def test_no_1282(self):
        self.mutate(lambda d:d['selected_bookmarks'][4].update(year=1282),'config/campaign-bookmarks.json');self.rejected()
    def test_duplicate_execution(self):
        self.mutate(lambda d:d['event_ids'].append(d['event_ids'][0]),'campaigns/scenarios/campaign_1066.json');self.rejected()
    def test_boundaries(self):
        e=b.read(self.root,'campaigns/events/catalogue.json')[0]
        self.assertEqual([b.temporal_class(e,d) for d in [None,'1066-01-01','1066-10-14','1066-10-15']],['start_unresolved','after_start','at_start','pre_start_context'])
        e=b.read(self.root,'campaigns/events/catalogue.json')[2]
        self.assertEqual(b.temporal_class(e,'1185-07-01'),'overlaps_start_uncertain')
    def test_reproducible_build_no_overwrite(self):
        a=Path(self.tmp.name)/'a';c=Path(self.tmp.name)/'c'
        self.assertEqual(b.build(self.root,a),(9,11));b.build(self.root,c)
        self.assertEqual((a/'BUILD.json').read_bytes(),(c/'BUILD.json').read_bytes())
        with self.assertRaises(ValueError): b.build(self.root,a)
    def test_fixture_calendar_drift(self):
        p=self.root/b.NATIVE;p.write_text(p.read_text().replace('timescale 0.50','timescale 1.00'));self.rejected()
    def test_engine_adapter_rejected(self):
        self.mutate(lambda d:d[0]['execution'].update(adapter='invented.lua'));self.rejected()
    def test_protected_output(self):
        with self.assertRaises(ValueError): b.build(self.root,self.root/'data'/'candidate')
    def research_mutate(self, fn):
        self.mutate(fn,'campaigns/research/1066-succession.json')
    def test_research_missing_person(self):
        self.research_mutate(lambda d:d['claims'][0].update(person_id='missing'));self.rejected()
    def test_research_missing_source(self):
        self.research_mutate(lambda d:d['claims'][0]['source_ids'].append('missing'));self.rejected()
    def test_research_duplicate_claim(self):
        self.research_mutate(lambda d:d['claims'].append(copy.deepcopy(d['claims'][0])));self.rejected()
    def test_research_mapping_cannot_invent_normandy_actor(self):
        self.research_mutate(lambda d:d['claims'][3].update(native_actor_id='england'));self.rejected()
    def test_research_native_promotion(self):
        self.research_mutate(lambda d:d.update(native_starting_state_applied=True));self.rejected()
    def test_research_wrong_bookmark(self):
        self.research_mutate(lambda d:d['bookmark_ids'].append('campaign_1096'));self.rejected()
    def test_research_point_false_precision(self):
        self.research_mutate(lambda d:d['claims'][0]['date'].update(latest='1066-01-06'));self.rejected()
    def test_research_missing_limits(self):
        self.research_mutate(lambda d:d['claims'][0].update(limits=''));self.rejected()
    def test_research_exclusive_role_overlap(self):
        def corrupt(d):
            c=copy.deepcopy(d['claims'][2]);c.update(id='CONFLICT',person_id='CP-WILLIAM-NORMANDY');d['claims'].append(c)
        self.research_mutate(corrupt);self.rejected()
    def test_research_role_transition_days(self):
        c=b.read(self.root,'campaigns/research/1066-succession.json')['claims'][2]
        self.assertEqual([b.research_status(c,d) for d in [None,'1066-01-05','1066-01-06','1066-07-01','1066-10-14','1066-10-15']],['start_unresolved','outside_recorded_interval','transition_day_review','supported_role_interval','transition_day_review','outside_recorded_interval'])
    def test_research_edgar_window_stays_uncertain(self):
        c=b.read(self.root,'campaigns/research/1066-succession.json')['claims'][5]
        self.assertEqual([b.research_status(c,d) for d in ['1066-10-14','1066-10-15','1066-11-01','1066-12-24','1066-12-25']],['before_possible_window','uncertain_occurrence_within_window','uncertain_occurrence_within_window','uncertain_occurrence_within_window','after_possible_window'])
    def test_research_bundle_preserves_unknown_ruler(self):
        out=Path(self.tmp.name)/'out';b.build(self.root,out)
        d=b.read(out,'campaign_1066/scenario-inputs.json')
        self.assertIsNone(d['scenario']['starting_state']['rulers'])
        self.assertEqual(len(d['historical_research'][0]['packet']['claims']),7)
        self.assertTrue(all(c['status']=='start_unresolved' for c in d['historical_research'][0]['date_review']))
    def b3_mutate(self, fn):
        self.mutate(fn,'campaigns/research/1066-norman-norwegian.json')
    def test_tenure_uncertain_start_not_exact_accession(self):
        c=b.read(self.root,'campaigns/research/1066-norman-norwegian.json')['claims'][0]
        self.assertEqual([b.research_status(c,d) for d in ['1030-12-31','1031-01-01','1032-06-01','1035-12-31','1036-01-01','1066-01-01','1087-09-09','1087-09-10']],['outside_recorded_interval','uncertain_start_boundary','uncertain_start_boundary','uncertain_start_boundary','supported_title_interval_chronology_open','supported_title_interval_chronology_open','transition_day_review','outside_recorded_interval'])
    def test_tenure_cannot_choose_preferred_year(self):
        self.b3_mutate(lambda d:d['claims'][0]['tenure_endpoints'].update(preferred_start_year=1035));self.rejected()
    def test_tenure_cannot_drop_conflicting_source(self):
        self.b3_mutate(lambda d:d['claims'][0]['tenure_endpoints']['start_alternatives'].pop());self.rejected()
    def test_tenure_alternative_envelope(self):
        self.b3_mutate(lambda d:d['claims'][0]['tenure_endpoints']['start'].update(earliest='1032-01-01'));self.rejected()
    def test_tenure_reverse_end(self):
        self.b3_mutate(lambda d:d['claims'][0]['tenure_endpoints']['end'].update(earliest='1030-01-01',latest='1030-01-01'));self.rejected()
    def test_research_coverage_cannot_hide_endpoint(self):
        self.b3_mutate(lambda d:d['research_coverage'].update(earliest='1066-01-01'));self.rejected()
    def test_claim_cannot_become_verified_legal_right(self):
        self.b3_mutate(lambda d:d['claims'][1].update(claim_authority='verified'));self.rejected()
    def test_claim_cannot_become_contemporary(self):
        self.b3_mutate(lambda d:d['claims'][1].update(evidence_basis='contemporary_treaty'));self.rejected()
    def test_new_claim_locators_required(self):
        self.b3_mutate(lambda d:d['claims'][1]['source_locators'].pop('CES-012'));self.rejected()
    def test_norway_title_not_england_actor(self):
        self.b3_mutate(lambda d:d['claims'][5].update(native_actor_id='england'));self.rejected()
    def test_old_schema_cannot_escape_its_anchor_year(self):
        self.research_mutate(lambda d:d['claims'][0]['date'].update(earliest='1035-01-05',latest='1035-01-05'));self.rejected()
    def test_b3_bundle_is_evidence_not_native_state(self):
        out=Path(self.tmp.name)/'out';b.build(self.root,out)
        d=b.read(out,'campaign_1066/scenario-inputs.json')
        self.assertEqual(sum(len(x['packet']['claims']) for x in d['historical_research']),13)
        self.assertTrue(d['engine_audit']['native_adapter_blocked'])
        self.assertTrue(all(v is None for v in d['scenario']['starting_state'].values()))
        self.assertTrue(all(not c['automatic_assignment'] for x in d['historical_research'] for c in x['packet']['claims']))
    def b4_mutate(self, fn):
        self.mutate(fn,'campaigns/research/1096-papal-institutions.json')
    def test_office_tenure_boundaries_not_ownership(self):
        c=b.read(self.root,'campaigns/research/1096-papal-institutions.json')['claims'][0]
        self.assertEqual([b.research_status(c,d) for d in ['1088-03-11','1088-03-12','1096-01-01','1099-07-29','1099-07-30']],['outside_recorded_interval','transition_day_review','supported_office_interval','transition_day_review','outside_recorded_interval'])
    def test_pontificate_not_native_leadership(self):
        self.b4_mutate(lambda d:d['claims'][0].update(native_actor_id='papal_states'));self.rejected()
    def test_policy_cannot_claim_observed_compliance(self):
        self.b4_mutate(lambda d:d['claims'][2].update(compliance='observed'));self.rejected()
    def test_policy_cannot_be_universal(self):
        self.b4_mutate(lambda d:d['claims'][2].update(policy_scope='all_factions'));self.rejected()
    def test_policy_cannot_be_enforced_in_game(self):
        self.b4_mutate(lambda d:d['claims'][2].update(enforced_in_game=True));self.rejected()
    def test_bologna_notice_temporal_boundaries(self):
        e=next(x for x in b.read(self.root,'campaigns/events/catalogue.json') if x['id']=='CE-1096-BOLOGNA-LETTER')
        self.assertEqual([b.temporal_class(e,d) for d in ['1096-09-18','1096-09-19','1096-09-20']],['after_start','at_start','pre_start_context'])
    def test_bologna_region_must_exist(self):
        self.mutate(lambda d:next(x for x in d if x['id']=='CE-1096-BOLOGNA-LETTER').update(region_ids=['Bologna_Invented_Province']));self.rejected()
    def test_b4_packet_applies_only_to1096(self):
        out=Path(self.tmp.name)/'out';b.build(self.root,out)
        a=b.read(out,'campaign_1066/scenario-inputs.json');c=b.read(out,'campaign_1096/scenario-inputs.json')
        self.assertEqual(len(a['historical_research']),2)
        self.assertEqual([x['packet']['id'] for x in c['historical_research']],['CR-1096-PAPAL-INSTITUTIONS'])
        self.assertTrue(all(v is None for v in c['scenario']['starting_state'].values()))
if __name__=='__main__': unittest.main()
