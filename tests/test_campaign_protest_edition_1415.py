from pathlib import Path
import json,unittest
import test_campaign_candidates as base
b=base.b
class ProtestEdition1415Tests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1415-service-reception.json')
    def test_subscription_corrobates_document_without_selecting_start(self):
        c=self.packet()['claims'][2];self.assertIn('CES-058',c['source_ids']);self.assertIn('subscription',c['source_locators']['CES-058'])
        self.assertEqual([b.research_status(c,x) for x in ['1415-09-01','1415-09-02','1415-09-03']],['future_context','dated_fact_day_review','past_context'])
        self.assertIsNone(b.read(self.root,'campaigns/scenarios/campaign_1415.json')['exact_start_date'])
    def test_obedience_is_conditional_future_intent_not_performance(self):
        c=self.packet()['claims'][3];self.assertIn('future uncontested',c['statement']);self.assertIn('lawful',c['statement']);self.assertIn('not observed obedience',c['limits']);self.assertFalse(c['automatic_assignment']);self.assertIsNone(c['native_actor_id'])
    def test_qualified_jerome_report_is_not_death_attestation(self):
        c=self.packet()['claims'][4];self.assertEqual(c['person_id'],'CP-JEROME-PRAGUE');self.assertIn('may also',c['statement']);self.assertIn('not Jerome’s death date',c['limits']);self.assertEqual(c['date_mode'],'point');self.assertIsNone(c['native_actor_id'])
    def test_copy_dates_and_access_layers_remain_separate(self):
        sources={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        self.assertEqual(sources['CES-056']['kind'],'translated_primary_excerpt_in_scholarship');self.assertEqual(sources['CES-058']['kind'],'primary_document_in_printed_edition')
        self.assertIn('OCR damage',sources['CES-058']['limits']);self.assertIn('Sternberg28September',sources['CES-059']['locator']);self.assertIn('not direct inspection',sources['CES-059']['limits'])
    def test_missing_primary_edition_join_is_rejected(self):
        path='campaigns/events/sources.json';p=self.root/path;p.write_text(json.dumps([x for x in b.read(self.root,path) if x['id']!='CES-058']))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_bundle_keeps_single_notice_and_no_native_state(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,22));d=b.read(out,'campaign_1415/scenario-inputs.json');ids=[x['event']['id'] for x in d['timeline']];self.assertEqual(ids.count('CE-1415-BOHEMIAN-PROTEST'),1)
        packet=next(x['packet'] for x in d['historical_research'] if x['packet']['id']=='CR-1415-SERVICE-RECEPTION');self.assertEqual(len(packet['claims']),5)
        self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()));self.assertTrue(d['engine_audit']['native_adapter_blocked']);self.assertTrue(packet['native_adapter_blocked'])
        for x in d['timeline']:self.assertEqual(x['event']['execution']['effects'],[]);self.assertIsNone(x['event']['execution']['adapter'])
if __name__=='__main__':unittest.main()
