import json
from pathlib import Path
import unittest
import test_campaign_candidates as base
b=base.b
class AcreCharterTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1185-acre-charter.json')
    def test_day_precision_now_cites_latin_subscription_not_header_alone(self):
        for c in self.packet()['claims']:
            self.assertEqual(c['date']['precision'],'day');self.assertIn('CES-022',c['source_ids']);self.assertNotIn('CES-021',c['source_ids'])
            self.assertEqual(b.research_status(c,'1185-06-01'),'dated_fact_day_review')
    def test_primary_and_editorial_layers_are_explicit(self):
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        self.assertEqual(s['CES-020']['kind'],'translated_primary_charter');self.assertEqual(s['CES-021']['kind'],'editorial_header')
    def test_new_packet_preserves_earlier_succession_packet(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,11))
        d=b.read(out,'campaign_1185/scenario-inputs.json');self.assertEqual([x['packet']['id'] for x in d['historical_research']],['CR-1185-JERUSALEM-SUCCESSION','CR-1185-ACRE-CHARTER','CR-1185-REGENCY-ATTESTATION'])
        self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()));self.assertIsNone(d['scenario']['exact_start_date'])
    def test_regent_and_chancellor_not_native_king_or_guardian(self):
        c=self.packet()['claims'];self.assertEqual([x['role'] for x in c],['royal_document_attestation','regency_document_attestation','chancellery_attestation'])
        self.assertTrue(all(x['native_actor_id'] is None and x['automatic_assignment'] is False for x in c))
if __name__=='__main__':unittest.main()
