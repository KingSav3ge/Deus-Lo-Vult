import unittest
import test_campaign_candidates as base
b=base.b
class AcreEditionTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1185-acre-charter.json')
    def test_subscription_date_is_document_attestation_only(self):
        for c in self.packet()['claims']:
            self.assertEqual(c['date_mode'],'point')
            self.assertEqual(c['date']['earliest'],'1185-06-01');self.assertEqual(c['date']['latest'],'1185-06-01')
            for day,want in [('1185-05-31','future_context'),('1185-06-01','dated_fact_day_review'),('1185-06-02','past_context')]:
                self.assertEqual(b.research_status(c,day),want)
            self.assertEqual(b.research_status(c,None),'start_unresolved')
            self.assertIn('no accession',c['limits']);self.assertIsNone(c['native_actor_id'])
    def test_edition_access_limit_and_exact_locator_retained(self):
        sources={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        self.assertEqual(sources['CES-022']['access'],'full_text_OCR_only_scan_timeout')
        self.assertIn('p17, no18',sources['CES-022']['locator']);self.assertIn('kal. iunii',sources['CES-022']['locator'])
        self.assertEqual(sources['CES-021']['kind'],'editorial_header')
        for c in self.packet()['claims']:
            self.assertEqual(set(c['source_locators']),set(c['source_ids']))
    def test_succession_remains_uncertain_despite_document_day(self):
        p=b.read(self.root,'campaigns/research/1185-jerusalem-succession.json')
        for c in p['claims']:
            if c['date']['earliest'].startswith('1185'):
                self.assertEqual(c['date']['precision'],'year')
                self.assertEqual(b.research_status(c,'1185-06-01'),'uncertain_occurrence_within_window')
    def test_no_documentary_date_becomes_calendar_event_or_start(self):
        catalog=b.read(self.root,'campaigns/events/catalogue.json')
        self.assertFalse(any('ACRE' in e['id'] for e in catalog))
        s=b.read(self.root,'campaigns/scenarios/campaign_1185.json')
        self.assertIsNone(s['exact_start_date']);self.assertTrue(all(v is None for v in s['starting_state'].values()))
if __name__=='__main__':unittest.main()
