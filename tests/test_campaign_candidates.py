import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('campaign_builder',ROOT/'tools/build_campaign_candidates.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'source';self.root.mkdir()
        for p in ['campaigns/scenarios','campaigns/events']: shutil.copytree(ROOT/p,self.root/p)
        for p in ['config/campaign-bookmarks.json','historical-registry/faction-registry.json','CURRENT-REGION-CROSSWALK.json','tools/build_campaign_candidates.py',b.NATIVE,b.OVERLAY+'descr_strat.txt',b.OVERLAY+'descr_events.txt']:
            dest=self.root/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,dest)
    def tearDown(self): self.tmp.cleanup()
    def mutate(self,fn,path='campaigns/events/catalogue.json'):
        p=self.root/path;data=json.loads(p.read_text());fn(data);p.write_text(json.dumps(data))
    def rejected(self):
        with self.assertRaises(ValueError): b.load_validate(self.root)
    def test_valid_nine_three(self):
        s,e,_=b.load_validate(self.root);self.assertEqual((len(s),len(e)),(9,3))
    def test_duplicate_id(self):
        self.mutate(lambda d:d.append(copy.deepcopy(d[0])));self.rejected()
    def test_invalid_day(self):
        self.mutate(lambda d:d[0]['date'].update(earliest='1066-02-30'));self.rejected()
    def test_julian_century(self): self.assertEqual(b.date_label('1100-02-29'),'1100-02-29')
    def test_missing_actor(self):
        self.mutate(lambda d:d[0]['actor_ids'].append('normandy_invented'));self.rejected()
    def test_missing_region(self):
        self.mutate(lambda d:d[0]['region_ids'].append('invented_Province'));self.rejected()
    def test_missing_source(self):
        self.mutate(lambda d:d[0]['source_ids'].append('missing'));self.rejected()
    def test_missing_entity(self):
        self.mutate(lambda d:d[0]['entity_ids'].append('DLVA-9999'));self.rejected()
    def test_forced_effect(self):
        self.mutate(lambda d:d[0]['execution']['effects'].append('transfer England'));self.rejected()
    def test_dependency_cycle(self):
        self.mutate(lambda d:d[0]['dependencies'].append(d[0]['id']));self.rejected()
    def test_false_precision(self):
        self.mutate(lambda d:d[2]['date'].update(precision='day'));self.rejected()
    def test_reciprocal_join(self):
        self.mutate(lambda d:d[0]['bookmark_ids'].append('campaign_1096'));self.rejected()
    def test_no_1282(self):
        self.mutate(lambda d:d['selected_bookmarks'][4].update(year=1282),'config/campaign-bookmarks.json');self.rejected()
    def test_duplicate_execution(self):
        self.mutate(lambda d:d['event_ids'].append(d['event_ids'][0]),'campaigns/scenarios/campaign_1066.json');self.rejected()
    def test_boundaries(self):
        e=b.read(self.root,'campaigns/events/catalogue.json')[0]
        self.assertEqual([b.temporal_class(e,d) for d in [None,'1066-01-01','1066-10-14','1066-10-15']],['start_unresolved','after_start','at_start','pre_start_context'])
        e=b.read(self.root,'campaigns/events/catalogue.json')[2]
        self.assertEqual(b.temporal_class(e,'1185-07-01'),'overlaps_start_uncertain')
    def test_reproducible_build_no_overwrite(self):
        a=Path(self.tmp.name)/'a';c=Path(self.tmp.name)/'c'
        self.assertEqual(b.build(self.root,a),(9,3));b.build(self.root,c)
        self.assertEqual((a/'BUILD.json').read_bytes(),(c/'BUILD.json').read_bytes())
        with self.assertRaises(ValueError): b.build(self.root,a)
    def test_fixture_calendar_drift(self):
        p=self.root/b.NATIVE;p.write_text(p.read_text().replace('timescale 0.50','timescale 1.00'));self.rejected()
    def test_engine_adapter_rejected(self):
        self.mutate(lambda d:d[0]['execution'].update(adapter='invented.lua'));self.rejected()
    def test_protected_output(self):
        with self.assertRaises(ValueError): b.build(self.root,self.root/'data'/'candidate')
if __name__=='__main__': unittest.main()
