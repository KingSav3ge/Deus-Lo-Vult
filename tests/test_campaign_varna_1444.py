from pathlib import Path
import json,unittest
import test_campaign_candidates as base
b=base.b
class Varna1444Tests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1444-varna-diplomacy.json')
    def test_document_request_is_not_ratification_interval(self):
        for c in self.packet()['claims'][:2]:
            self.assertEqual(c['date_mode'],'point');self.assertEqual(b.research_status(c,'1444-06-12'),'dated_fact_day_review');self.assertEqual(b.research_status(c,'1444-08-01'),'past_context')
        self.assertIn('not performed oath',self.packet()['claims'][1]['limits'])
    def test_primary_excerpt_and_critical_argument_remain_separate(self):
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        self.assertEqual(s['CES-044']['kind'],'primary_excerpt_in_scholarly_edition');self.assertIn('Right column is1489',s['CES-044']['limits']);self.assertEqual(s['CES-045']['kind'],'critical_document_analysis');self.assertIn('uninspected',s['CES-045']['limits'])
    def test_battle_context_has_verified_location_not_fixture_owner(self):
        e=next(x for x in b.read(self.root,'campaigns/events/catalogue.json') if x['id']=='CE-1444-VARNA-CONTEXT');self.assertEqual(e['region_ids'],['Varna_Province']);self.assertEqual(e['actor_ids'],[]);self.assertEqual(e['kind'],'historical_context');self.assertEqual(e['execution']['effects'],[])
        self.assertIn('Fixture owner is not1444',e['summary']);self.assertIn('no scripted killing',self.packet()['claims'][2]['limits'])
    def test_invalid_varna_location_join_rejects(self):
        path=self.root/'campaigns/events/catalogue.json';d=b.read(self.root,str(path.relative_to(self.root)));next(x for x in d if x['id']=='CE-1444-VARNA-CONTEXT')['region_ids']=['Invented_Varna_Province'];path.write_text(json.dumps(d))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_bundle_keeps_uncertain_start_and_no_native_transition(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,17));d=b.read(out,'campaign_1444/scenario-inputs.json');self.assertEqual(d['historical_research'][0]['packet']['id'],self.packet()['id']);self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()))
        for c in self.packet()['claims']:self.assertFalse(c['automatic_assignment']);self.assertIsNone(c['native_actor_id'])
        for x in d['timeline']:self.assertEqual(x['event']['execution']['effects'],[]);self.assertIsNone(x['event']['execution']['adapter'])
if __name__=='__main__':unittest.main()
