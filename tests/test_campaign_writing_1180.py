"""1180 text, event scope and existing localization format checks."""
import copy,csv,hashlib,importlib.util,json,re,tempfile
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
class CampaignWritingTests(unittest.TestCase):
    def renderer(self):
        path=ROOT/'tools/render_campaign_description_bodies.py'
        spec=importlib.util.spec_from_file_location('prepared_description_renderer',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module
    def prepared_descriptions(self):
        source=ROOT/'data/text/campaign_descriptions.txt'
        before=source.read_bytes()
        with tempfile.TemporaryDirectory(prefix='dlva-writing-render-') as folder:
            output=Path(folder)/'campaign_descriptions.txt'
            report=self.renderer().render(source,ROOT/'campaigns/writing/1180-first-batch.json',output)
            candidate=output.read_bytes()
        self.assertEqual(source.read_bytes(),before)
        self.assertEqual(report['descriptions'],12)
        self.assertTrue(report['all_other_bytes_preserved'])
        self.assertFalse(report['native_activated'])
        return candidate
    def test_active_native_receipt_stays_exact_and_prepared_candidate_is_separate(self):
        raw=(ROOT/'data/text/campaign_descriptions.txt').read_bytes()
        entry=read('CURRENT-BUILD.json')['native_data']['text/campaign_descriptions.txt']
        self.assertEqual(entry,{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
        self.assertNotEqual(self.prepared_descriptions(),raw)
    def test_description_keys_resolve_once_in_prepared_utf16_candidate(self):
        raw=self.prepared_descriptions()
        self.assertTrue(raw.startswith(b'\xff\xfe'))
        text=raw[2:].decode('utf-16-le')
        packet=read('campaigns/writing/1180-first-batch.json')
        self.assertEqual(len(packet['descriptions']),12)
        for row in packet['descriptions']:
            values=re.findall(r'(?m)^\{'+re.escape(row['localization_key'])+r'\}[ \t]*([^\r\n]*)',text)
            self.assertEqual(len(values),1)
            self.assertEqual(values[0].replace(r'\n','\n'),row['body'])
            self.assertNotRegex(row['body'],r'[{}\x00]')
            self.assertLess(len(row['body']),32767)
    def test_actor_and_source_joins_resolve_without_renaming(self):
        with (ROOT/'FACTION-ROSTER.csv').open(encoding='utf-8-sig',newline='') as f:
            actors={r['canonical_id'] for r in csv.DictReader(f)}
        sources={s['id'] for s in read('campaigns/events/sources.json')}
        for row in read('campaigns/writing/1180-first-batch.json')['descriptions']:
            self.assertIn(row['actor_id'],actors)
            self.assertTrue(set(row['source_ids'])<=sources)
    def test_scenario_contains_the_written_opening_and_six_decision_drafts(self):
        s=read('campaigns/scenarios/campaign_1180.json')
        self.assertEqual(s['opening_message']['title'],'A World of Contested Rights')
        self.assertGreater(len(s['opening_message']['body'].split()),100)
        self.assertEqual(len(s['campaign_event_proposals']),6)
        for draft in [s['opening_message'],*s['campaign_event_proposals']]:
            self.assertIsNone(draft['native_adapter']);self.assertEqual(draft['effects'],[])
    def test_drafts_do_not_write_family_or_force_state(self):
        drafts=read('campaigns/scenarios/campaign_1180.json')['campaign_event_proposals']
        for row in drafts:
            self.assertTrue(row['body'].strip());self.assertEqual(len(row['choices']),3)
            self.assertFalse(set(row)&{'birth','death','heir','marriage','person_id','native_actor_id','army_spawn'})
        succession=next(r for r in drafts if r['id']=='CW-1180-NEW-REIGN')
        self.assertIn('supplied by the family-tree/leadership owner',succession['condition_intent'])
    def test_chronicle_notices_are_not_unconditional_live_news(self):
        events={r['id']:r for r in read('campaigns/events/catalogue.json')}
        scenario=read('campaigns/scenarios/campaign_1180.json')
        self.assertEqual(len(scenario['event_ids']),3)
        for eid in scenario['event_ids']:
            row=events[eid]
            self.assertEqual(row['kind'],'historical_context')
            self.assertEqual(row['bookmark_ids'],['campaign_1180'])
            self.assertEqual(row['player_text']['presentation'],'optional_historical_chronicle_not_unconditional_world_state_news')
            self.assertIsNone(row['execution']['adapter']);self.assertEqual(row['execution']['effects'],[])
    def test_source_precision_and_access_limits_survive(self):
        events={r['id']:r for r in read('campaigns/events/catalogue.json')}
        france=events['CE-1180-FRENCH-CROWN']
        self.assertEqual(france['date']['precision'],'month')
        self.assertEqual((france['date']['earliest'],france['date']['latest']),('1180-09-01','1180-09-30'))
        sources={r['id']:r for r in read('campaigns/events/sources.json')}
        self.assertEqual(sources['CW-S-LOUIS-CHRONICLE']['kind'],'tertiary_chronology')
        self.assertIn('collation remains open',sources['CW-S-LOUIS-CHRONICLE']['limits'])
        self.assertIn('indexed',sources['CW-S-MANUEL-TRANSITION']['access'])
    def test_writing_does_not_choose_official_dates_or_starting_state(self):
        c=read('config/campaign-bookmarks.json')
        self.assertTrue(all(r['exact_start_date'] is None for r in c['selected_bookmarks']))
        selected=[read(f"campaigns/scenarios/{r['id']}.json") for r in c['selected_bookmarks']]
        self.assertEqual(sum(v is None for s in selected for v in s['starting_state'].values()),54)
    def test_explicit_quarter_review_leaves_chronicles_inert(self):
        path=ROOT/'tools/build_campaign_candidates.py'
        spec=importlib.util.spec_from_file_location('writing_calendar_review',path)
        b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
        review=b.calendar_preview(ROOT,'campaign_1180','1180-07-01')
        self.assertIsNone(review['official_start_date'])
        self.assertEqual(len(review['calendar']['event_windows']),3)
        self.assertTrue(all(r['execute'] is False for r in review['calendar']['event_windows']))

    def test_renderer_preserves_newer_title_values(self):
        original=(ROOT/'data/text/campaign_descriptions.txt').read_bytes()
        title=r'(?m)(^\{IMPERIAL_CAMPAIGN_ENGLAND_TITLE\}[^\r\n]*)'
        text,count=re.subn(title,'{IMPERIAL_CAMPAIGN_ENGLAND_TITLE}Kingdom of England',original[2:].decode('utf-16-le'))
        self.assertEqual(count,1)
        prepared=b'\xff\xfe'+text.encode('utf-16-le')
        with tempfile.TemporaryDirectory(prefix='dlva-writing-title-') as folder:
            source=Path(folder)/'input.txt';source.write_bytes(prepared)
            output=Path(folder)/'output.txt'
            self.renderer().render(source,ROOT/'campaigns/writing/1180-first-batch.json',output)
            self.assertIn('{IMPERIAL_CAMPAIGN_ENGLAND_TITLE}Kingdom of England',output.read_bytes()[2:].decode('utf-16-le'))
            self.assertEqual(source.read_bytes(),prepared)
    def test_renderer_rejects_existing_output_or_input_overwrite(self):
        source=ROOT/'data/text/campaign_descriptions.txt';packet=ROOT/'campaigns/writing/1180-first-batch.json'
        with tempfile.TemporaryDirectory(prefix='dlva-writing-existing-') as folder:
            output=Path(folder)/'exists.txt';output.write_bytes(b'preserve')
            for target in [output,source,packet]:
                with self.subTest(target=target.name),self.assertRaisesRegex(ValueError,'new output'):
                    self.renderer().render(source,packet,target)
            self.assertEqual(output.read_bytes(),b'preserve')
    def test_renderer_rejects_duplicate_or_missing_description_keys(self):
        original=read('campaigns/writing/1180-first-batch.json')
        for kind in ['duplicate','missing']:
            packet=copy.deepcopy(original)
            if kind=='duplicate':packet['descriptions'].append(copy.deepcopy(packet['descriptions'][0]))
            else:packet['descriptions'][0]['localization_key']='IMPERIAL_CAMPAIGN_UNKNOWN_DESCR'
            with tempfile.TemporaryDirectory(prefix='dlva-writing-invalid-') as folder:
                path=Path(folder)/'packet.json';path.write_text(json.dumps(packet),encoding='utf-8')
                output=Path(folder)/'output.txt'
                with self.subTest(kind=kind),self.assertRaises(ValueError):
                    self.renderer().render(ROOT/'data/text/campaign_descriptions.txt',path,output)
                self.assertFalse(output.exists())

if __name__=='__main__':unittest.main()
