from pathlib import Path
import json,unittest
import test_campaign_candidates as base
b=base.b
class Confiscation1337Tests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1337-confiscation-dossier.json')
    def test_three_reported_stages_are_distinct(self):
        c=self.packet()['claims'];self.assertEqual([x['date']['earliest'] for x in c],['1337-05-24','1337-06-03','1337-06-13']);self.assertEqual(len({x['role'] for x in c}),3)
        self.assertEqual(b.research_status(c[2],'1337-05-24'),'future_context')
    def test_original_year_only_assertion_is_not_silently_promoted(self):
        p=b.read(self.root,'campaigns/research/1337-aquitaine.json');c=next(x for x in p['claims'] if x['id']=='CR1337-AQUITAINE-CONFISCATION');self.assertEqual(c['date_mode'],'possible_occurrence');self.assertEqual(c['date']['precision'],'year');self.assertIn('1338variant',self.packet()['claims'][0]['limits'])
    def test_unnamed_respondent_is_not_assigned_known_ruler(self):
        c=self.packet()['claims'][2];self.assertEqual(c['person_id'],'CP-GASCON-SENESCHAL-DOSSIER');self.assertIsNone(c['native_actor_id']);self.assertFalse(c['automatic_assignment']);self.assertIn('unnamed',self.packet()['people'][1]['name'])
    def test_accessible_inventory_not_claimed_as_original(self):
        s={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')};self.assertEqual(s['CES-047']['kind'],'archival_inventory_transcription');self.assertEqual(s['CES-049']['access'],'indexed_excerpt_only_PDF_oversize');self.assertIn('Collection identity only',s['CES-048']['limits'])
    def test_removed_dossier_source_rejects(self):
        path=self.root/'campaigns/events/sources.json';path.write_text(json.dumps([x for x in b.read(self.root,str(path.relative_to(self.root))) if x['id']!='CES-047']))
        with self.assertRaises(ValueError):b.load_validate(self.root)
    def test_bundle_preserves_inert_event_and_null_start(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,18));d=b.read(out,'campaign_1337/scenario-inputs.json');self.assertEqual(d['historical_research'][-1]['packet']['id'],self.packet()['id']);e=next(x['event'] for x in d['timeline'] if x['event']['id']=='CE-1337-CONFISCATION-DOSSIER');self.assertEqual(e['execution']['effects'],[]);self.assertIsNone(e['execution']['adapter']);self.assertEqual(e['actor_ids'],[]);self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()))
if __name__=='__main__':unittest.main()
