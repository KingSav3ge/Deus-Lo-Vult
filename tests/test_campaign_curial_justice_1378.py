from pathlib import Path
import json,unittest
import test_campaign_candidates as base
b=base.b
class CurialJustice1378Tests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1378-curial-justice.json')
    def test_petition_is_not_tax_exemption_or_arrest_day(self):
        c=self.packet()['claims'][0];self.assertIn('alleges',c['statement']);self.assertIn('not established exemption',c['limits']);self.assertIn('certified arrest day',c['limits'])
    def test_relief_is_conditional_and_title_is_not_tenure(self):
        c=self.packet()['claims'][1];self.assertIn('if the recited facts are true',c['statement']);self.assertIn('not actual release',c['limits']);self.assertIn('not a researched tenure',c['limits']);self.assertIsNone(c['native_actor_id'])
    def test_hearing_is_not_fractional_or_whole_region_transfer(self):
        c=self.packet()['claims'][2];self.assertIn('hearing the parties',c['statement']);self.assertIn('not a final title judgment',c['limits']);self.assertIn('whole campaign region',c['limits']);self.assertFalse(c['automatic_assignment'])
    def test_dates_are_document_labels_with_production_limit(self):
        p=self.packet();self.assertEqual([c['date']['earliest'] for c in p['claims']],['1378-06-17','1378-06-17','1378-06-09'])
        c=p['claims'][1];self.assertEqual([b.research_status(c,d) for d in ['1378-06-16','1378-06-17','1378-06-18']],['future_context','dated_fact_day_review','past_context'])
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')};self.assertIn('12June',s['CES-061']['limits']);self.assertIn('17June',s['CES-061']['limits']);self.assertIn('Backdating',s['CES-061']['limits'])
    def test_new_packet_cannot_lose_required_source(self):
        path='campaigns/events/sources.json';(self.root/path).write_text(json.dumps([x for x in b.read(self.root,path) if x['id']!='CES-060']))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_bundle_has_packet_without_extra_execution_or_state(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,22));d=b.read(out,'campaign_1378/scenario-inputs.json');self.assertEqual(len(d['timeline']),2);self.assertEqual(len(d['historical_research']),2)
        self.assertEqual(d['historical_research'][1]['packet']['id'],self.packet()['id']);self.assertTrue(d['engine_audit']['native_adapter_blocked']);self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()))
        self.assertTrue(all(c['native_actor_id'] is None and not c['automatic_assignment'] for c in self.packet()['claims']))
if __name__=='__main__':unittest.main()
