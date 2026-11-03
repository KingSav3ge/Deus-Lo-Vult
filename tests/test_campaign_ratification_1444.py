from pathlib import Path
import json,unittest
import test_campaign_candidates as base
b=base.b
class Ratification1444Tests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1444-ratification-review.json')
    def test_annal_day_does_not_narrow_disputed_ratification_window(self):
        annal,context,_=self.packet()['claims'];self.assertEqual(annal['date_mode'],'point');self.assertEqual(annal['date']['earliest'],'1444-08-15')
        for day in ['1444-08-04','1444-08-15']:self.assertEqual(b.research_status(context,day),'uncertain_occurrence_within_window')
        self.assertEqual(b.research_status(context,'1444-07-31'),'before_possible_window');self.assertEqual(b.research_status(context,'1444-09-01'),'after_possible_window')
    def test_prior_document_request_remains_not_performed_oath(self):
        p=b.read(self.root,'campaigns/research/1444-varna-diplomacy.json');self.assertEqual(p['claims'][1]['date']['earliest'],'1444-06-12');self.assertIn('not performed oath',p['claims'][1]['limits'])
    def test_royal_allegation_not_neutral_performance_fact(self):
        c=self.packet()['claims'][2];self.assertEqual(c['role'],'royal_letter_noncompliance_allegation');self.assertIn('Self-justifying',c['limits']);self.assertEqual(b.research_status(c,'1444-09-22'),'dated_fact_day_review');self.assertFalse(c['automatic_assignment'])
    def test_primary_excerpts_and_restricted_critical_abstract_separate(self):
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')};self.assertEqual(s['CES-050']['kind'],'primary_annal_excerpt_in_scholarship');self.assertEqual(s['CES-051']['kind'],'primary_letter_excerpt_in_scholarship');self.assertEqual(s['CES-053']['access'],'abstract_only_repository_restricted');self.assertIn('Full text restricted',s['CES-053']['limits'])
    def test_missing_research_join_rejects(self):
        path=self.root/'campaigns/scenarios/campaign_1444.json';d=b.read(self.root,str(path.relative_to(self.root)));d['research_packet_ids'].remove(self.packet()['id']);path.write_text(json.dumps(d))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_bundle_keeps_context_inert_and_start_null(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,25));d=b.read(out,'campaign_1444/scenario-inputs.json');self.assertEqual(d['historical_research'][-1]['packet']['id'],self.packet()['id']);self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()))
        for x in d['timeline']:self.assertEqual(x['event']['execution']['effects'],[]);self.assertIsNone(x['event']['execution']['adapter'])
if __name__=='__main__':unittest.main()
