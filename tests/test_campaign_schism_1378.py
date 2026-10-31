from pathlib import Path
import unittest
import test_campaign_candidates as base
b=base.b
class SchismTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1378-papal-claims.json')
    def test_august_readings_remain_uncertain(self):
        c=self.packet()['claims'][1]
        for d in ['1378-08-02','1378-08-05','1378-08-09']:self.assertEqual(b.research_status(c,d),'uncertain_occurrence_within_window')
        self.assertIn('not silently collapsed',c['limits'])
    def test_election_is_not_coronation_or_territorial_tenure(self):
        c=self.packet()['claims'][0];self.assertEqual(c['date_mode'],'point');self.assertEqual(b.research_status(c,'1378-04-08'),'dated_fact_day_review')
        self.assertTrue(all(x['native_actor_id'] is None and not x['automatic_assignment'] for x in self.packet()['claims']))
    def test_september_claim_is_not_forced_obedience(self):
        c=self.packet()['claims'][2];self.assertEqual(c['person_id'],'CP-CLEMENT-VII-GENEVA-1378');self.assertEqual(b.research_status(c,'1378-09-20'),'uncertain_occurrence_within_window')
        for e in b.read(self.root,'campaigns/events/catalogue.json'):
            if e['bookmark_ids']==['campaign_1378']:self.assertEqual(e['actor_ids'],[]);self.assertEqual(e['execution']['effects'],[]);self.assertIsNone(e['execution']['adapter'])
    def test_primary_and_editorial_source_layers_remain_distinct(self):
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        self.assertEqual(s['CES-036']['kind'],'primary_transcription');self.assertEqual(s['CES-037']['kind'],'translated_primary_excerpt');self.assertEqual(s['CES-038']['kind'],'critical_editorial_chronology')
    def test_bundle_preserves_null_start_and_no_native_state(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,20));d=b.read(out,'campaign_1378/scenario-inputs.json')
        self.assertEqual(d['historical_research'][0]['packet']['id'],self.packet()['id']);self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()))
if __name__=='__main__':unittest.main()
