from pathlib import Path
import unittest
import test_campaign_candidates as base
b=base.b
class Documents1415Tests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1415-constance-indenture.json')
    def test_decree_day_and_preliminary_version_are_distinct(self):
        c=self.packet()['claims'][0]
        self.assertEqual(b.research_status(c,'1415-03-30'),'future_context')
        self.assertEqual(b.research_status(c,'1415-04-06'),'dated_fact_day_review')
        self.assertIn('earlier30March version distinct',c['source_locators']['CES-040'])
        self.assertIn('not universal acceptance',c['limits'])
    def test_contract_date_does_not_create_service_interval(self):
        for c in self.packet()['claims'][1:]:
            self.assertEqual(c['date_mode'],'point')
            self.assertEqual(b.research_status(c,'1415-04-29'),'dated_fact_day_review')
            self.assertEqual(b.research_status(c,'1415-10-25'),'past_context')
        self.assertIn('not evidence that redirection occurred',self.packet()['claims'][2]['limits'])
    def test_access_limit_survives_build_and_notices_have_no_effects(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,22));d=b.read(out,'campaign_1415/scenario-inputs.json')
        self.assertEqual(d['historical_research'][0]['packet']['id'],self.packet()['id'])
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        self.assertEqual(s['CES-041']['access'],'search_indexed_excerpt_direct_timeout')
        for x in d['timeline']:
            
            if x['event']['id'] in ['CE-1415-CONSTANCE-DECLARATION','CE-1415-TUNSTALL-INDENTURE']:self.assertEqual(x['event']['kind'],'dated_notice')
            self.assertEqual(x['event']['execution']['effects'],[]);self.assertIsNone(x['event']['execution']['adapter'])
        self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()))
    def test_new_packet_cannot_lose_reciprocal_scenario_join(self):
        p=self.root/'campaigns/scenarios/campaign_1415.json';d=b.read(self.root,str(p.relative_to(self.root)));d['research_packet_ids']=[];p.write_text(__import__('json').dumps(d))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_no_native_person_assignment_or_unreferenced_sources(self):
        packet=self.packet();sources={x['id'] for x in b.read(self.root,'campaigns/events/sources.json')}
        for c in packet['claims']:
            self.assertIsNone(c['native_actor_id']);self.assertFalse(c['automatic_assignment']);self.assertEqual(set(c['source_ids']),set(c['source_locators']));self.assertTrue(set(c['source_ids'])<=sources)
        self.assertEqual([x['entity_id'] for x in packet['claims']],['DLVA-0085','DLVA-0021','DLVA-0021'])
if __name__=='__main__':unittest.main()
