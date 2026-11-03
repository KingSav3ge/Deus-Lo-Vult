"""Explicit selection migration preserves historical source and unknown setup."""
import copy,json
from pathlib import Path
import unittest
import test_campaign_candidates as base
b=base.b
EXPECTED=[1060,1100,1180,1225,1280,1330,1380,1428,1444]

class ScheduleMigrationTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    mutate=base.CampaignTests.mutate
    rejected=base.CampaignTests.rejected
    def config(self):return b.read(self.root,'config/campaign-bookmarks.json')
    def test_exact_latest_nine_and_groups(self):
        c=self.config();self.assertEqual(c['schema_version'],2)
        self.assertEqual([r['year'] for r in c['selected_bookmarks']],EXPECTED)
        self.assertEqual([g['years'] for g in c['selected_campaign_groups']],[EXPECTED[:3],EXPECTED[3:6],EXPECTED[6:]])
    def test_1180_is_selected_development_campaign_in_summer(self):
        c=self.config();s=b.read(self.root,'campaigns/scenarios/campaign_1180.json')
        self.assertEqual(c['installed_editor_baseline']['campaign_role'],'selected_1180_campaign_under_development')
        self.assertEqual(s['development_season'],'summer');self.assertIsNone(s['exact_start_date'])
        self.assertFalse(c['installed_editor_baseline']['historical_placeholders_certified'])
    def test_all_54_selected_state_fields_remain_unknown(self):
        scenarios,_,_=b.load_validate(self.root)
        self.assertEqual(sum(v is None for s in scenarios for v in s['starting_state'].values()),54)
    def test_references_are_seven_historical_scenarios_not_extra_starts(self):
        refs=b.reference_scenarios(self.root)
        self.assertEqual(set(refs),{f'campaign_{y}' for y in b.SUPERSEDED})
        self.assertEqual(len(list((self.root/'campaigns/scenarios').glob('*.json'))),16)
    def test_no_old_events_or_packets_retimed_to_new_starts(self):
        for year in b.SUPERSEDED.values():
            s=b.read(self.root,f'campaigns/scenarios/campaign_{year}.json')
            self.assertEqual(s['event_ids'],['CE-1180-GELNHAUSEN','CE-1180-FRENCH-CROWN','CE-1180-IMPERIAL-SUCCESSION'] if year==1180 else []);self.assertEqual(s['research_packet_ids'],[])
    def test_1415_evidence_stays_1415_not_1428(self):
        old=b.reference_review(self.root,'campaign_1415')
        self.assertEqual(old['status'],'superseded_research_reference_not_selected_start')
        self.assertEqual(old['replacement_id'],'campaign_1428')
        self.assertEqual(len(old['timeline']),4)
        self.assertTrue(all(x['event']['date']['earliest'].startswith('1415-') for x in old['timeline']))
        self.assertEqual(len(old['historical_research']),2)
    def test_only_nine_selected_output_folders(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,25))
        self.assertEqual({p.name for p in out.iterdir() if p.is_dir()},{f'campaign_{y}' for y in EXPECTED})
        self.assertFalse((out/'campaign_1415').exists());self.assertFalse((out/'campaign_1066').exists())
    def test_missing_reference_inventory_rejected(self):
        self.mutate(lambda c:c.pop('superseded_bookmarks'),'config/campaign-bookmarks.json');self.rejected()
    def test_duplicate_reference_or_new_reference_start_rejected(self):
        self.mutate(lambda c:c['superseded_bookmarks'].__setitem__(1,copy.deepcopy(c['superseded_bookmarks'][0])),'config/campaign-bookmarks.json');self.rejected()
    def test_reference_replacement_cannot_be_fabricated(self):
        self.mutate(lambda c:c['superseded_bookmarks'][0].update(replacement_id='campaign_1444'),'config/campaign-bookmarks.json');self.rejected()
    def test_reference_scenario_bytes_are_pinned(self):
        p=self.root/'campaigns/scenarios/campaign_1415.json';p.write_bytes(p.read_bytes()+b'\n');self.rejected()
    def test_reference_hash_cannot_be_disabled(self):
        self.mutate(lambda c:c['superseded_bookmarks'][0].update(scenario_sha256=None),'config/campaign-bookmarks.json');self.rejected()
    def test_reference_path_cannot_escape(self):
        self.mutate(lambda c:c['superseded_bookmarks'][0].update(scenario_file='../outside.json'),'config/campaign-bookmarks.json');self.rejected()
    def test_earlier_1743_schedule_rejected(self):
        self.mutate(lambda c:c['selected_bookmarks'][0].update(id='campaign_1066',year=1066),'config/campaign-bookmarks.json');self.rejected()
    def test_historical_reference_is_not_valid_selected_calendar(self):
        # Pure date math remains usable for historical data; selected preview is strict.
        for year in b.SUPERSEDED:
            with self.assertRaises(ValueError):b.calendar_preview(self.root,f'campaign_{year}')
    def test_selected_1180_calendar_does_not_invent_january_date(self):
        # Base test source has no policy; add only the two unchanged calendar inputs.
        import shutil
        for name in ['config/campaign-calendar.json','tools/campaign_calendar.py']:
            shutil.copyfile(base.ROOT/name,self.root/name)
        report=b.calendar_preview(self.root,'campaign_1180')
        self.assertIsNone(report['official_start_date']);self.assertIsNone(report['calendar']['historical_start'])
        self.assertEqual(report['calendar']['first_year_windows'],[])
        self.assertEqual(report['engine_audit']['observed_timescale'],'0.50')
    def test_1180_placeholders_cannot_gain_historical_certification(self):
        self.mutate(lambda c:c['installed_editor_baseline'].update(historical_placeholders_certified=True),'config/campaign-bookmarks.json');self.rejected()
    def test_development_season_cannot_change_silently(self):
        self.mutate(lambda s:s.update(development_season='winter'),'campaigns/scenarios/campaign_1180.json');self.rejected()
    def test_one_known_research_field_cannot_be_inherited(self):
        self.mutate(lambda s:s['starting_state'].update(holdings=[]),'campaigns/scenarios/campaign_1180.json');self.rejected()
    def test_catalogue_distinguishes_active_and_historical_applicability(self):
        selected,events,_=b.load_validate(self.root)
        self.assertEqual(sum(len(s['event_ids']) for s in selected),8)
        self.assertEqual(len(events),25)
        self.assertEqual(sum(len(s['event_ids']) for s in b.reference_scenarios(self.root).values()),17)
    def test_1180_desk_identities_resolve_without_native_allocation(self):
        review=b.read(base.ROOT,'campaigns/research-requests/1180-owner-evidence-crosswalk.json')
        registry={r['id'] for r in b.read(self.root,'historical-registry/faction-registry.json')['records']}
        sources={r['id'] for r in review['sources']}
        self.assertEqual(len(review['authority_candidates']),10)
        self.assertEqual(len(sources),8)
        for row in review['authority_candidates']:
            self.assertIn(row['entity_id'],registry)
            self.assertTrue(set(row['source_ids'])<=sources)
            self.assertIsNone(row['native_actor_id']);self.assertIsNone(row['native_person_id'])
            self.assertEqual(row['assigned_provinces'],[])
            self.assertIsNone(row['capital']);self.assertIsNone(row['army'])
            self.assertFalse(row['automatic_assignment'])
        self.assertEqual(review['official_start_state_fields_filled'],0)

if __name__=='__main__':unittest.main()
