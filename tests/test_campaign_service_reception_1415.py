from pathlib import Path
import json,unittest
import test_campaign_candidates as base
b=base.b
class ServiceReception1415Tests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1415-service-reception.json')
    def test_retinue_summary_has_no_invented_muster_day(self):
        c=self.packet()['claims'][0];self.assertEqual(c['date_mode'],'possible_occurrence');self.assertEqual(c['date']['precision'],'year');self.assertIn('only apparent',c['statement'])
        for day in ['1415-04-29','1415-08-11','1415-10-25']:self.assertEqual(b.research_status(c,day),'uncertain_occurrence_within_window')
    def test_separate_company_not_added_to_retinue(self):
        c=self.packet()['claims'][1];self.assertIn('unknown strength/overlap',c['limits']);self.assertIn('not an addition to24',c['limits']);self.assertIsNone(c['native_actor_id']);self.assertFalse(c['automatic_assignment'])
    def test_protest_subject_is_not_an_alive_ruler_assignment(self):
        c=self.packet()['claims'][2];self.assertEqual(c['role'],'remembered_subject_of_noble_protest');self.assertIn('not Hus alive then',c['limits']);self.assertEqual(b.research_status(c,'1415-09-02'),'dated_fact_day_review');self.assertIsNone(c['native_actor_id'])
    def test_copy_counts_and_later_translation_not_collapsed(self):
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')};self.assertIn('survivingcopy100seals',s['CES-055']['locator']);self.assertIn('54sealcopydistinct',s['CES-057']['locator']);self.assertEqual(s['CES-056']['kind'],'translated_primary_excerpt_in_scholarship');self.assertIn('not collation',s['CES-056']['limits'])
    def test_no_missing_protest_source_join(self):
        p=self.root/'campaigns/events/sources.json';p.write_text(json.dumps([x for x in b.read(self.root,str(p.relative_to(self.root))) if x['id']!='CES-056']))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_bundle_preserves_contract_packet_and_null_armies(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,22));d=b.read(out,'campaign_1415/scenario-inputs.json');self.assertEqual([x['packet']['id'] for x in d['historical_research']],['CR-1415-CONSTANCE-INDENTURE','CR-1415-SERVICE-RECEPTION']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()));self.assertIsNone(d['scenario']['exact_start_date'])
        for x in d['timeline']:self.assertEqual(x['event']['execution']['effects'],[]);self.assertIsNone(x['event']['execution']['adapter'])
if __name__=='__main__':unittest.main()
