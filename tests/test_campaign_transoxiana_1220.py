import json
from pathlib import Path
import unittest
import test_campaign_candidates as base
b=base.b
class TransoxianaTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1220-transoxiana.json')
    def test_month_stage_disagreement_stays_year_only(self):
        c=self.packet()['claims'][1]
        self.assertEqual(c['date']['precision'],'year');self.assertIn('February',c['limits']);self.assertIn('March',c['limits'])
        for d in ['1220-02-01','1220-03-01']:self.assertEqual(b.research_status(c,d),'uncertain_occurrence_within_window')
    def test_prior_institution_context_not1220_rule(self):
        c=self.packet()['claims'][0];self.assertEqual(b.research_status(c,'1220-01-01'),'after_possible_window')
        self.assertIsNone(c['native_actor_id']);self.assertFalse(c['automatic_assignment'])
    def test_active_crosswalk_locations_not_fixture_owners(self):
        regions={x['region']:x for x in b.read(self.root,'CURRENT-REGION-CROSSWALK.json')}
        ev=[e for e in b.read(self.root,'campaigns/events/catalogue.json') if e['bookmark_ids']==['campaign_1220']]
        self.assertEqual([e['region_ids'] for e in ev],[['Bukhara_Province'],['DLVA9_East_Samarkand_Region']])
        for e in ev:
            self.assertTrue(regions[e['region_ids'][0]]['active']);self.assertEqual(e['kind'],'historical_context')
            self.assertEqual(e['execution']['effects'],[]);self.assertIsNone(e['execution']['adapter'])
    def test_new_duplicate_execution_key_rejects(self):
        p=self.root/'campaigns/events/catalogue.json';e=b.read(self.root,str(p.relative_to(self.root)));next(x for x in e if x['id']=='CE-1220-SAMARKAND')['execution']['state_key']=next(x for x in e if x['id']=='CE-1220-BUKHARA')['execution']['state_key'];p.write_text(json.dumps(e))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_new_missing_region_rejects_without_bundle(self):
        p=self.root/'campaigns/events/catalogue.json';e=b.read(self.root,str(p.relative_to(self.root)));next(x for x in e if x['id']=='CE-1220-SAMARKAND')['region_ids']=['Unknown_Samarkand'];p.write_text(json.dumps(e));out=Path(self.tmp.name)/'out'
        with self.assertRaises(ValueError):b.build(self.root,out)
        self.assertFalse(out.exists())
    def test_build_preserves_nine_starts_and_new_research(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,13))
        d=b.read(out,'campaign_1220/scenario-inputs.json');self.assertEqual(d['historical_research'][0]['packet']['id'],self.packet()['id'])
        self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()))
        self.assertTrue(self.packet()['native_adapter_blocked'])
if __name__=='__main__':unittest.main()
