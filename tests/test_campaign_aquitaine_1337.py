from pathlib import Path
import json,unittest
import test_campaign_candidates as base
b=base.b
class AquitaineTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1337-aquitaine.json')
    def test_document_dates_are_separate_and_query_only(self):
        a,c,_=self.packet()['claims'];self.assertEqual(a['date']['earliest'],'1337-02-03');self.assertEqual(c['date']['earliest'],'1337-03-03')
        self.assertEqual(b.research_status(a,'1337-02-02'),'future_context');self.assertEqual(b.research_status(a,'1337-02-03'),'dated_fact_day_review');self.assertEqual(b.research_status(a,'1337-02-04'),'past_context')
    def test_order_not_sailing_and_appointment_not_continuous_tenure(self):
        a,c,_=self.packet()['claims'];self.assertIn('no fleet completion',a['limits']);self.assertIn('no continuous tenure',c['limits'])
        self.assertEqual(c['date_mode'],'point');self.assertTrue(all(x['native_actor_id'] is None and not x['automatic_assignment'] for x in self.packet()['claims']))
    def test_primary_calendar_distinct_from_editorial_introduction(self):
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        self.assertEqual(s['CES-032']['kind'],'primary_roll_calendar');self.assertEqual(s['CES-033']['kind'],'scholarly_editorial_introduction')
    def test_confiscation_retains_uncertainty_without_effects(self):
        c=self.packet()['claims'][-1];self.assertEqual(c['date']['precision'],'year');self.assertEqual(b.research_status(c,'1337-05-24'),'uncertain_occurrence_within_window')
        e=next(x for x in b.read(self.root,'campaigns/events/catalogue.json') if x['id']=='CE-1337-AQUITAINE-CONFISCATION');self.assertEqual(e['execution']['effects'],[]);self.assertIsNone(e['execution']['adapter'])
    def test_new_packet_bundled_with_null_start_and_missing_source_rejects(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,13));d=b.read(out,'campaign_1337/scenario-inputs.json');self.assertEqual(d['historical_research'][0]['packet']['id'],self.packet()['id'])
        self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()))
        p=self.root/'campaigns/events/sources.json';p.write_text(json.dumps([x for x in b.read(self.root,str(p.relative_to(self.root))) if x['id']!='CES-032']))
        with self.assertRaises(ValueError):b.load_validate(self.root)
if __name__=='__main__':unittest.main()
