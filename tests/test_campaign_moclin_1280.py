from pathlib import Path
import unittest,json
import test_campaign_candidates as base
b=base.b
class MoclinTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1280-moclin.json')
    def test_disputed_days_remain_uncertain_not_point_dates(self):
        for c in self.packet()['claims']:
            for day in ['1280-06-21','1280-06-22','1280-06-23']:self.assertEqual(b.research_status(c,day),'uncertain_occurrence_within_window')
            self.assertEqual(b.research_status(c,'1280-05-31'),'before_possible_window');self.assertEqual(b.research_status(c,'1280-07-01'),'after_possible_window')
    def test_primary_quotation_and_editorial_date_layers_stay_distinct(self):
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        self.assertEqual(s['CES-028']['kind'],'primary_quotation_in_scholarly_work');self.assertEqual(s['CES-029']['kind'],'scholarly_editorial_chronology')
        self.assertIn('22June',s['CES-029']['limits']);self.assertIn('23June',s['CES-029']['limits'])
    def test_no_substituted_map_join_or_native_effect(self):
        e=next(x for x in b.read(self.root,'campaigns/events/catalogue.json') if x['id']=='CE-1280-MOCLIN')
        self.assertEqual(e['region_ids'],[]);self.assertEqual(e['execution']['effects'],[]);self.assertIsNone(e['execution']['adapter'])
        self.assertEqual(e['kind'],'historical_context');self.assertIn('No same-day death',self.packet()['claims'][1]['limits'])
    def test_missing_moclin_source_rejects_without_output(self):
        p=self.root/'campaigns/events/sources.json';p.write_text(json.dumps([x for x in b.read(self.root,str(p.relative_to(self.root))) if x['id']!='CES-028']));out=Path(self.tmp.name)/'out'
        with self.assertRaises(ValueError):b.build(self.root,out)
        self.assertFalse(out.exists())
    def test_1280_bundle_preserves_unknown_start_and_six_other_windows(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,11));d=b.read(out,'campaign_1280/scenario-inputs.json')
        self.assertEqual(d['historical_research'][0]['packet']['id'],'CR-1280-MOCLIN')
        self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(v is None for v in d['scenario']['starting_state'].values()))
        self.assertTrue(self.packet()['native_adapter_blocked']);self.assertTrue(all(c['native_actor_id'] is None for c in self.packet()['claims']))
if __name__=='__main__':unittest.main()
