import copy
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import dlva_1180_opening_reference as selected


class OpeningReferenceTests(unittest.TestCase):
    def setUp(self):
        self.reference=json.loads((ROOT/'config/dlva-1180-opening-reference.json').read_text())

    def initialize(self,origin=17):
        # Synthetic observation/rates; accepted date is the only actual design input.
        return selected.initialize(self.reference,campaign_id='SYNTHETIC-DATE-JOIN',measured_global_turn_origin=origin,
            rates={'test_account':{'income':{'amount':1001,'basis':'annual','direction':'credit'},
                                  'upkeep':{'amount':503,'basis':'annual','direction':'debit'}}},
            cost_baselines={'test_purchase':100},inflation_factions=[])

    def test_adopted_date_yields_four_month_anchored_windows(self):
        p=selected.preview(self.reference)
        self.assertEqual([w['start'] for w in p['first_year_windows']],['1180-06-14','1180-09-14','1180-12-14','1181-03-14'])
        self.assertEqual(p['first_year_windows'][-1]['end'],'1181-06-14')
        self.assertEqual(p['accepted_opening_label'],'Summer 1180')

    def test_reference_does_not_invent_native_day_origin_or_conversion(self):
        p=selected.preview(self.reference)
        self.assertIsNone(p['native_engine_day_setting']);self.assertIsNone(p['native_origin'])
        self.assertFalse(p['solstice_or_gregorian_conversion_implemented']);self.assertFalse(p['native_activation'])
        self.assertFalse(p['native_timer_conversion_applied'])

    def test_inherited_civil_quarter_labels_are_not_native_seasons(self):
        p=selected.preview(self.reference)
        self.assertEqual(p['model_phase_snapshots'][0]['civil_quarter'],2)
        self.assertEqual(p['model_phase_snapshots'][0]['legacy_phase'],'summer')
        self.assertEqual([x['legacy_phase'] for x in p['model_phase_snapshots']],['summer','summer','winter','winter','summer'])
        self.assertFalse(p['civil_quarter_label_is_native_season'])

    def test_selected_reference_binds_existing_economy_without_extra_opening_charge(self):
        state=self.initialize();state,r=selected.core.observe(state,'test_account',17,0)
        self.assertEqual(r['flows'],[]);self.assertEqual(r['calendar']['historical_start'],'1180-06-14')
        net=0
        for t in range(18,22):state,r=selected.core.observe(state,'test_account',t,0);net+=r['net']
        self.assertEqual(net,498);self.assertEqual(r['calendar']['historical_start'],'1181-06-14')

    def test_unknown_native_origin_is_not_defaulted_to_zero(self):
        with self.assertRaises(ValueError):self.initialize(None)

    def test_unadopted_july_or_converted_day_rejected(self):
        for date in ['1180-07-01','1180-06-21']:
            reference=copy.deepcopy(self.reference);reference['historical_opening_reference']=date
            with self.subTest(date=date),self.assertRaises(ValueError):selected.preview(reference)

    def test_historical_decision_cannot_certify_native_timing(self):
        reference=copy.deepcopy(self.reference);reference['native_binding']['aging_verified']=True
        with self.assertRaises(ValueError):selected.preview(reference)

    def test_previous_synthetic_anchor_checkpoint_cannot_be_reused(self):
        current=self.initialize();old_config=copy.deepcopy(current['config']);old_config['historical_start']='1180-07-31'
        old=selected.core.new_state(old_config)
        with self.assertRaises(ValueError):selected.core.restore(selected.core.checkpoint(old),current['config'])


if __name__=='__main__':unittest.main()
