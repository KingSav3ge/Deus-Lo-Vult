from pathlib import Path
import json,unittest
import test_campaign_candidates as base
b=base.b
class Diplomacy1337Tests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1337-local-diplomacy.json')
    def test_authorities_are_point_documents_not_completed_states(self):
        for c in self.packet()['claims'][:2]:
            self.assertEqual(c['date_mode'],'point');self.assertEqual(b.research_status(c,'1337-06-25'),'dated_fact_day_review');self.assertEqual(b.research_status(c,'1337-06-26'),'past_context');self.assertFalse(c['automatic_assignment'])
        self.assertIn('not a completed pardon',self.packet()['claims'][0]['limits']);self.assertIn('not concluded alliance',self.packet()['claims'][1]['limits'])
    def test_inherited_date_not_replaced_by_other_colom_letter(self):
        c=self.packet()['claims'][2];self.assertEqual(c['date']['earliest'],'1337-06-27');self.assertEqual(b.research_status(c,'1337-06-25'),'future_context');self.assertIn('separate letter',c['limits']);self.assertIn('emptylist',c['source_locators']['CES-046'])
    def test_1338_roll_entry_cannot_leak_into1337_coverage(self):
        path=self.root/'campaigns/research/1337-local-diplomacy.json';d=self.packet();d['claims'][0]['date'].update(earliest='1338-01-05',latest='1338-01-05');path.write_text(json.dumps(d))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_new_source_join_must_exist(self):
        path=self.root/'campaigns/events/sources.json';s=[x for x in b.read(self.root,str(path.relative_to(self.root))) if x['id']!='CES-046'];path.write_text(json.dumps(s))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_prior_aquitaine_claims_and_null_start_survive_bundle(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,18));d=b.read(out,'campaign_1337/scenario-inputs.json');self.assertEqual([x['packet']['id'] for x in d['historical_research']],['CR-1337-AQUITAINE','CR-1337-LOCAL-DIPLOMACY','CR-1337-CONFISCATION-DOSSIER']);self.assertEqual(len(d['historical_research'][0]['packet']['claims']),3);self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()))
    def test_once_keys_and_order_do_not_enable_execution(self):
        e=[x for x in b.read(self.root,'campaigns/events/catalogue.json') if x['id'] in ['CE-1337-DELEGATED-DIPLOMACY','CE-1337-COLOM-LETTER']];self.assertEqual([x['ordering'] for x in e],[30,40]);self.assertEqual(len({x['execution']['state_key'] for x in e}),2)
        for x in e:self.assertEqual(x['execution']['frequency'],'once_per_campaign');self.assertEqual(x['execution']['persistent_state'],'requires_verified_save_reload_adapter');self.assertEqual(x['execution']['effects'],[]);self.assertIsNone(x['execution']['adapter'])
if __name__=='__main__':unittest.main()
