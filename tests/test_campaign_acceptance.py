"""Adversarial acceptance cases; coordinator fixture provenance is recorded separately."""
import copy
import json
from pathlib import Path
import unittest
from unittest import mock
import test_campaign_candidates as base
b=base.b

class AcceptanceTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    mutate=base.CampaignTests.mutate
    rejected=base.CampaignTests.rejected
    research_mutate=base.CampaignTests.research_mutate
    b3_mutate=base.CampaignTests.b3_mutate
    b4_mutate=base.CampaignTests.b4_mutate
    def paired_start(self, value):
        self.mutate(lambda d:d['selected_bookmarks'][3].update(exact_start_date=value),'config/campaign-bookmarks.json')
        self.mutate(lambda d:d.update(exact_start_date=value),'campaigns/scenarios/campaign_1220.json')
    def paired_id(self, value):
        self.mutate(lambda d:d['selected_bookmarks'][3].update(id=value),'config/campaign-bookmarks.json')
        self.mutate(lambda d:d.update(id=value),'campaigns/scenarios/campaign_1220.json')
    def test_duplicate_conflicting_calendar_start(self):
        p=self.root/b.NATIVE;p.write_text(p.read_text()+'\nstart_date 1066 winter\n');self.rejected()
    def test_duplicate_conflicting_calendar_scale(self):
        p=self.root/(b.OVERLAY+'descr_strat.txt');p.write_text(p.read_text()+'\ntimescale 1.00\n');self.rejected()
    def test_duplicate_matching_calendar_is_ambiguous(self):
        p=self.root/b.NATIVE;p.write_text(p.read_text()+'\nend_date 9999 winter\n');self.rejected()
    def test_commented_calendar_is_inert(self):
        p=self.root/b.NATIVE;p.write_text(p.read_text()+'\n; start_date 1066 winter\n');b.load_validate(self.root)
    def test_eventless_invalid_julian_day(self):
        self.paired_start('1220-02-30');self.rejected()
    def test_eventless_wrong_year(self):
        self.paired_start('1221-01-01');self.rejected()
    def test_eventless_wrong_date_type(self):
        self.paired_start(1220);self.rejected()
    def test_eventless_valid_configured_date(self):
        self.paired_start('1220-02-29');b.load_validate(self.root)
    def test_absolute_id_cannot_escape_or_report_nine_for_eight(self):
        escaped=Path(self.tmp.name)/'escaped';out=Path(self.tmp.name)/'out';self.paired_id(str(escaped))
        with self.assertRaises(ValueError):b.build(self.root,out)
        self.assertFalse(escaped.exists());self.assertFalse(out.exists())
    def test_relative_id_is_rejected_before_staging(self):
        self.paired_id('../escaped');self.rejected()
    def test_wrong_canonical_id_for_year(self):
        self.paired_id('campaign_1220_alias');self.rejected()
    def test_builder_path_guard_survives_validation_bypass(self):
        scenarios,events,audit=b.load_validate(self.root);scenarios[3]['id']=str(Path(self.tmp.name)/'escaped')
        with mock.patch.object(b,'load_validate',return_value=(scenarios,events,audit)):
            with self.assertRaises(ValueError):b.build(self.root,Path(self.tmp.name)/'out')
        self.assertFalse((Path(self.tmp.name)/'escaped').exists())
    def test_manifest_has_exactly_nine_canonical_bundles(self):
        out=Path(self.tmp.name)/'out';self.assertEqual(b.build(self.root,out),(9,13))
        expected={f'campaign_{y}/scenario-inputs.json' for y in b.YEARS}
        self.assertEqual(set(b.read(out,'BUILD.json')['outputs']),expected)
        self.assertEqual({p.name for p in out.iterdir() if p.is_dir()},{f'campaign_{y}' for y in b.YEARS})
    def test_build_cannot_write_into_input_tree(self):
        with self.assertRaises(ValueError):b.build(self.root,self.root/'campaigns'/'generated')
    def test_research_boolean_not_integer(self):
        self.research_mutate(lambda d:d.update(native_adapter_blocked=1));self.rejected()
    def test_research_boolean_not_string(self):
        self.research_mutate(lambda d:d.update(native_adapter_blocked='false'));self.rejected()
    def test_research_assignment_boolean_not_zero(self):
        self.research_mutate(lambda d:d['claims'][0].update(automatic_assignment=0));self.rejected()
    def test_research_schema_version_not_boolean(self):
        self.research_mutate(lambda d:d.update(schema_version=True));self.rejected()
    def test_research_statement_is_text(self):
        self.research_mutate(lambda d:d['claims'][0].update(statement={'fake':'text'}));self.rejected()
    def test_research_person_name_is_text(self):
        self.research_mutate(lambda d:d['people'][0].update(name=7));self.rejected()
    def test_research_locators_are_text(self):
        self.b3_mutate(lambda d:d['claims'][0]['source_locators'].update({'CES-004':42}));self.rejected()
    def test_research_unresearched_fields_are_list(self):
        self.research_mutate(lambda d:d.update(unresearched_fields='rulers'));self.rejected()
    def test_research_duplicate_source_references(self):
        self.research_mutate(lambda d:d['claims'][0]['source_ids'].append(d['claims'][0]['source_ids'][0]));self.rejected()
    def test_event_effects_empty_object_is_not_list(self):
        self.mutate(lambda d:d[0]['execution'].update(effects={}));self.rejected()
    def test_event_ordering_not_float(self):
        self.mutate(lambda d:d[0].update(ordering=1.5));self.rejected()
    def test_scenario_native_ready_not_zero(self):
        self.mutate(lambda d:d.update(native_ready=0),'campaigns/scenarios/campaign_1220.json');self.rejected()
    def test_year_not_float(self):
        self.mutate(lambda d:d['selected_bookmarks'][3].update(year=1220.0),'config/campaign-bookmarks.json')
        self.mutate(lambda d:d.update(year=1220.0),'campaigns/scenarios/campaign_1220.json');self.rejected()
    def test_nonfinite_in_unused_field_is_rejected_globally(self):
        p=self.root/'campaigns/scenarios/campaign_1280.json'
        p.write_text(p.read_text().replace('"schema_version": 1','"ignored": Infinity, "schema_version": 1'))
        self.rejected()
    def test_overflowing_json_float_is_rejected_globally(self):
        p=self.root/'campaigns/scenarios/campaign_1280.json'
        p.write_text(p.read_text().replace('"schema_version": 1','"ignored": 1e400, "schema_version": 1'))
        self.rejected()
    def test_postflight_detects_missing_bundle(self):
        original=Path.write_text
        def lose_one(path,text,*args,**kwargs):
            if path.name=='scenario-inputs.json' and path.parent.name=='campaign_1444':return 0
            return original(path,text,*args,**kwargs)
        out=Path(self.tmp.name)/'out'
        with mock.patch.object(Path,'write_text',lose_one):
            with self.assertRaises(ValueError):b.build(self.root,out)
        self.assertFalse(out.exists())
    def test_duplicate_builder_identity_rejected_independently(self):
        scenarios,events,audit=b.load_validate(self.root);scenarios[3]['id']=scenarios[4]['id']
        with mock.patch.object(b,'load_validate',return_value=(scenarios,events,audit)):
            with self.assertRaises(ValueError):b.build(self.root,Path(self.tmp.name)/'out')
    def test_group_years_match_accepted_selection(self):
        self.mutate(lambda d:d['selected_campaign_groups'][1].update(years=[1220,1282,1337]),'config/campaign-bookmarks.json');self.rejected()


# Exact coordinator cases, each with a fresh setUp copy and both API/CLI checks.
import subprocess
import sys
FIXTURES=json.loads((base.ROOT/'campaigns/audit/acceptance-fixtures-005.json').read_text())
def apply_fixture(root,case):
    for mutation in case['mutations']:
        path=root/mutation['file'];op=mutation['op']
        if op=='append_text':path.write_text(path.read_text()+mutation['text']);continue
        if op=='replace_raw':
            text=path.read_text()
            if text.count(mutation['old']) != 1:raise AssertionError('fixture replacement mismatch')
            path.write_text(text.replace(mutation['old'],mutation['new']));continue
        data=json.loads(path.read_text());target=data
        for key in mutation['path'][:-1]:target=target[key]
        target[mutation['path'][-1]]=float('nan') if op=='set_nonfinite' else mutation['value']
        path.write_text(json.dumps(data,indent=2)+'\n')

def coordinator_case(case):
    def check(self):
        apply_fixture(self.root,case)
        self.rejected()
        out=Path(self.tmp.name)/'out'
        with self.assertRaises(ValueError):b.build(self.root,out)
        self.assertFalse(out.exists())
        cli=subprocess.run([sys.executable,'-B',str(self.root/'tools/build_campaign_candidates.py'),'--root',str(self.root),'--output',str(out)],capture_output=True,text=True,timeout=20)
        self.assertNotEqual(cli.returncode,0,cli.stdout)
        self.assertFalse(out.exists())
    return check
for case in FIXTURES['cases']:
    setattr(AcceptanceTests,f"test_coordinator_case_{case['number']:02d}",coordinator_case(case))

if __name__=='__main__':unittest.main()
