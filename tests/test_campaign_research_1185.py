"""Protect source-layer attribution and unresolved1185 succession dates."""
import json
from pathlib import Path
import unittest
import test_campaign_candidates as base
b=base.b
class JerusalemResearchTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def packet(self):return b.read(self.root,'campaigns/research/1185-jerusalem-succession.json')
    def test_death_is_not_misattributed_to_translated_primary(self):
        sources={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        c=self.packet()['claims'][0]
        self.assertEqual(sources['CES-016']['kind'],'modern_editorial_commentary')
        self.assertNotIn('CES-017',c['source_ids'])
        self.assertEqual(set(c['source_ids']),{'CES-016','CES-018'})
    def test_earlier_delegation_is_separate_primary_context(self):
        c=self.packet()['claims'][3]
        self.assertEqual(c['source_ids'],['CES-017'])
        self.assertEqual((c['date']['earliest'],c['date']['latest']),('1183-01-01','1184-12-31'))
    def test_no_day_or_month_is_selected_for1185_transitions(self):
        for c in self.packet()['claims'][:3]:
            self.assertEqual(c['date']['precision'],'year')
            self.assertEqual(c['date_mode'],'possible_occurrence')
            for day in ['1185-01-01','1185-03-16','1185-05-16','1185-12-31']:
                self.assertEqual(b.research_status(c,day),'uncertain_occurrence_within_window')
    def test_inaccessible_critical_note_not_promoted(self):
        p=self.packet();sources={x['id']:x for x in b.read(self.root,'campaigns/events/sources.json')}
        self.assertEqual(sources['CES-019']['access'],'search_excerpt_only_fulltext_403')
        self.assertTrue(all('CES-019' not in c['source_ids'] for c in p['claims']))
    def test_bundle_adds_no_native_starting_state_or_event(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,18))
        d=b.read(out,'campaign_1185/scenario-inputs.json')
        self.assertIsNone(d['scenario']['exact_start_date']);self.assertTrue(all(x is None for x in d['scenario']['starting_state'].values()))
        self.assertEqual(len(d['historical_research'][0]['packet']['claims']),4)
        self.assertEqual([x['event']['id'] for x in d['timeline']],['CE-1185-THESSALONICA-LEAD'])
    def test_regent_not_joined_as_native_king(self):
        c=self.packet()['claims'][2]
        self.assertIsNone(c['native_actor_id']);self.assertFalse(c['automatic_assignment'])
        self.assertEqual(c['role'],'regency_attestation')
if __name__=='__main__':unittest.main()
