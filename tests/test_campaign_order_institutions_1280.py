from pathlib import Path
import json,unittest
import test_campaign_candidates as base
b=base.b
class OrderInstitutions1280Tests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1280-order-institutions.json')
    def test_earlier_directive_does_not_become_permanent_exemption(self):
        c=self.packet()['claims'][0];self.assertIn('retaining stated exceptions',c['statement']);self.assertIn('not a blanket exemption',c['limits']);self.assertIn('invented expiry',c['limits']);self.assertEqual(c['date']['precision'],'year')
    def test_later_attestation_does_not_fill_starting_office(self):
        c=self.packet()['claims'][1];self.assertIn('Later title attestation,not accession',c['limits']);self.assertIn('1280starting office',c['limits']);self.assertEqual(c['date']['earliest'],'1281-04-01');self.assertEqual(c['date']['latest'],'1281-04-30');self.assertIsNone(c['native_actor_id'])
    def test_before_and_after_context_have_no_continuous_office_status(self):
        a,z=self.packet()['claims'];self.assertEqual(b.research_status(a,'1280-06-01'),'after_possible_window');self.assertEqual(b.research_status(z,'1280-06-01'),'before_possible_window');self.assertEqual(b.research_status(z,'1281-04-24'),'uncertain_occurrence_within_window');self.assertFalse(a['automatic_assignment']);self.assertFalse(z['automatic_assignment'])
    def test_primary_transcript_is_distinct_from_reported_charter(self):
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')};self.assertEqual(s['CES-062']['kind'],'primary_transcript_in_scholarship');self.assertEqual(s['CES-063']['kind'],'scholarly_documentary_attestation_report');self.assertIn('damaged parchment',s['CES-062']['limits']);self.assertIn('not directly consulted',s['CES-063']['limits'])
    def test_missing_reciprocal_packet_reference_rejects(self):
        path='campaigns/scenarios/campaign_1280.json';p=self.root/path;s=b.read(self.root,path);s['research_packet_ids'].remove(self.packet()['id']);p.write_text(json.dumps(s))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_bundle_preserves_prior_moclin_and_exact_nine_starts(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,22));d=b.read(out,'campaign_1280/scenario-inputs.json');self.assertEqual(d['historical_research'][0]['packet']['id'],'CR-1280-MOCLIN');self.assertEqual(len(d['timeline']),1);self.assertEqual(d['historical_research'][1]['packet']['id'],self.packet()['id']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()));self.assertIsNone(d['scenario']['exact_start_date']);self.assertEqual(d['timeline'][0]['event']['date']['precision'],'range')
if __name__=='__main__':unittest.main()
