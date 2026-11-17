import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from witness import verify, load_contract, changed_native, comparable_before

ROOT=Path(os.environ['DLVA_ALPHA10_CAMPAIGNS_ROOT'])
CONTRACT=Path(__file__).with_name('CONTRACT.json').read_bytes()

class WitnessTests(unittest.TestCase):
    def test_exact_source_and_visible_expectation(self):
        r=verify(ROOT)
        self.assertEqual(r['status'],'PASS_OFFLINE_EXPECTATION_ONLY')
        self.assertEqual(r['expected_start']['visible_date_expectation'],'Summer 1180')
        self.assertEqual(r['expected_start']['source_timescale'],'0.50')
        self.assertFalse(r['expected_start']['april_previews_selected'])
        self.assertFalse(r['expected_start']['native_observed'])

    def test_roster_and_separate_accounting(self):
        r=verify(ROOT)
        self.assertEqual((r['holdings'],r['actors'],r['totals']['companies']),(21,21,29))
        self.assertEqual(r['company_counts'],{'Peasants':24,'Spear Militia':2,'Archer Militia':2,'NE Bodyguard':1})
        self.assertEqual([r['totals'][k] for k in ['nominal_men','nominal_value','nominal_upkeep','character_wage_base_exposure_separate']],[2208,18535,1852,200])
        self.assertIsNone(r['totals']['actual_engine_charges'])
        self.assertIn('Henry of_Normandy',r['london_source_witness']['actor_header'])
        self.assertEqual(len(r['london_source_witness']['units']),7)

    def test_declared_scope_and_no_native_claim(self):
        r=verify(ROOT)
        self.assertEqual((r['native_metadata_rows_compared'],r['provider_routes_checked'],r['net_bytes']),(414,40,84))
        self.assertEqual(len(r['only_native_delta']),2)
        self.assertFalse(r['native_bodies_exhaustively_read'])
        self.assertEqual(r['native_stages'],'ALL_NOT_RUN')
        self.assertFalse(r['execute'])

    def test_contract_tampering(self):
        c=json.loads(CONTRACT)
        for field,value in [('base_commit','0'*40),('execute',True)]:
            d=copy.deepcopy(c);d[field]=value
            with self.assertRaises(ValueError):load_contract(json.dumps(d).encode())

    def test_april_selected_refuses(self):
        c=json.loads(CONTRACT);c['expected_start']['april_previews_selected']=True
        with self.assertRaises(ValueError):load_contract(json.dumps(c).encode())

    def test_missing_input_refuses(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):verify(Path(d))

    def test_wrong_scene_or_prose_or_control_refuses(self):
        # Overlay one actual byte drift at a time; all other reads use exact inputs.
        from unittest.mock import patch
        original=Path.read_bytes
        targets=['authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt',
                 'authoring/current-source36/data/text/campaign_descriptions.txt',
                 'CURRENT-SOURCE-BASELINE.json']
        for name in targets:
            def read(p, name=name):
                data=original(p)
                return data+b'\n' if p==ROOT/name else data
            with patch.object(Path,'read_bytes',read):
                with self.assertRaises(ValueError):verify(ROOT)

    def mappings(self):
        old={str(i):{'bytes':1,'sha256':'a'*64} for i in range(414)}
        new=copy.deepcopy(old)
        for n in ['0','1']:new[n]={'bytes':43,'sha256':'b'*64}
        return old,new

    def test_baseline_provenance_refuses_overlap(self):
        authored={str(i):{} for i in range(412)}
        self.assertEqual(len(comparable_before(authored, {'x':{},'y':{}})),414)
        with self.assertRaises(ValueError):comparable_before(authored, {'0':{},'y':{}})

    def test_two_row_synthetic_positive(self):
        a,b=self.mappings();self.assertEqual(changed_native(a,b,{'0','1'}),['0','1'])

    def test_extra_native_or_unchanged_pair_refuses(self):
        a,b=self.mappings();b['2']={'bytes':7,'sha256':'c'*64}
        with self.assertRaises(ValueError):changed_native(a,b,{'0','1'})
        with self.assertRaises(ValueError):changed_native(a,a,{'0','1'})

    def test_native_membership_refuses(self):
        a,b=self.mappings();b.pop('2')
        with self.assertRaises(ValueError):changed_native(a,b,{'0','1'})

    def test_wrong_two_paths_refuses(self):
        a,b=self.mappings()
        with self.assertRaises(ValueError):changed_native(a,b,{'0','2'})

    def test_repeatable_and_read_only(self):
        pins=json.loads(CONTRACT)['inputs'];before={p:(ROOT/p).read_bytes() for p in pins}
        self.assertEqual(verify(ROOT),verify(ROOT))
        self.assertEqual(before,{p:(ROOT/p).read_bytes() for p in pins})

    def test_exact_successor_dispatch_only_preserves_historical_pin(self):
        from witness import successor_metadata, pin
        before=(ROOT/'CURRENT-SOURCE-BASELINE.json').read_bytes()
        value=json.loads(before)
        value['review_iteration']={'schema':'dlva-source-review-iteration/4',
            'label':'Alpha 1.0 candidate','base':json.loads(CONTRACT)['base_commit'],
            'base_tree':json.loads(CONTRACT)['base_tree'],'index':'CURRENT-REVIEW-ITERATION.json',
            'source_only':True,'selected_native_epoch':'Alpha 0.6'}
        raw=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
        args=(before,pin(before),json.loads(CONTRACT)['base_commit'],json.loads(CONTRACT)['base_tree'])
        successor_metadata(raw,*args)
        with self.assertRaises(ValueError):successor_metadata(raw+b'\n',*args)
        value['native_qualified']=True
        with self.assertRaises(ValueError):successor_metadata((json.dumps(value,sort_keys=True,indent=2)+'\n').encode(),*args)

if __name__=='__main__':unittest.main()
