from pathlib import Path
import unittest
import test_campaign_candidates as base
b=base.b
class RegencyAttestationTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1185-regency-attestation.json')
    def test_reported_evidence_has_no_primary_collation_claim(self):
        for c in self.packet()['claims']:
            self.assertEqual(c['source_ids'],['CES-023']);self.assertIn('uninspected',c['limits'])
            self.assertEqual(c['review'],'critical_study_report_not_primary_charter_collation')
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        self.assertEqual(s['CES-023']['kind'],'critical_documentary_chronology')
    def test_point_review_never_becomes_continuous_office(self):
        for c in self.packet()['claims']:
            for d,v in [('1185-05-15','future_context'),('1185-05-16','dated_fact_day_review'),('1185-05-17','past_context')]:self.assertEqual(b.research_status(c,d),v)
            self.assertEqual(b.research_status(c,None),'start_unresolved')
            self.assertIsNone(c['native_actor_id']);self.assertFalse(c['automatic_assignment'])
    def test_may_report_does_not_narrow_succession_or_acre_dates(self):
        s=b.read(self.root,'campaigns/research/1185-jerusalem-succession.json')
        for c in s['claims']:
            if c['date']['earliest'].startswith('1185'):self.assertEqual(c['date']['precision'],'year')
        for c in b.read(self.root,'campaigns/research/1185-acre-charter.json')['claims']:self.assertEqual(c['date']['earliest'],'1185-06-01')
    def test_research_join_and_all_bundle_states_stay_blocked(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,18))
        d=b.read(out,'campaign_1185/scenario-inputs.json')
        self.assertEqual(d['historical_research'][-1]['packet']['id'],self.packet()['id'])
        for f in out.glob('*/scenario-inputs.json'):
            v=b.read(out,str(f.relative_to(out)))
            self.assertIsNone(v['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in v['scenario']['starting_state'].values()))
        self.assertTrue(self.packet()['native_adapter_blocked'])
    def test_missing_new_source_rejects_without_output(self):
        p=self.root/'campaigns/events/sources.json';import json
        p.write_text(json.dumps([x for x in b.read(self.root,str(p.relative_to(self.root))) if x['id']!='CES-023']))
        out=Path(self.tmp.name)/'out'
        with self.assertRaises(ValueError):b.build(self.root,out)
        self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()
