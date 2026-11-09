import copy
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import dlv_quarter_projection as adapter


class QuarterProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ.get('DLVA_QUARTERLY_SOURCE', Path(__file__).resolve().parents[1]))
        cls.clock = adapter.load_calendar(cls.root)

    def setUp(self):
        self.epoch = {'epoch_id':'1066-review-proposal-A', 'bookmark_id':'campaign_1066',
                      'historical_start':'1066-01-07', 'date_origin':'explicit_review_proposal',
                      'global_turn_origin':17}

    def call(self, tick, previous=None, epoch=None):
        row = adapter.project(self.clock, self.epoch if epoch is None else epoch, tick, previous)
        self.assertFalse(row['native_activation_allowed'])
        self.assertFalse(row['native_season_written'])
        self.assertFalse(row['effect_execution_allowed'])
        self.assertEqual(row['write_operations'], [])
        if row['proposed_review_state']:
            self.assertIsNone(row['proposed_review_state']['last_applied_effect_turn'])
        return row

    def sequence(self, count=8, epoch=None):
        rows=[];state=None;epoch=self.epoch if epoch is None else epoch
        for tick in range(epoch['global_turn_origin'], epoch['global_turn_origin']+count):
            row=self.call(tick,state,epoch);rows.append(row);state=row['proposed_review_state']
        return rows

    def test_initial_winter_is_context_not_transition(self):
        row=self.call(17)
        self.assertEqual(row['status'],'initial_context_only')
        self.assertEqual(row['snapshot']['legacy_phase'],'winter')
        self.assertFalse(row['phase_transition_for_review'])

    def test_quarterly_phase_holds_and_year_boundary(self):
        rows=self.sequence(9)
        self.assertEqual([r['snapshot']['desired_dlv_values']['season_counter'] for r in rows], [0,1,1,0,0,1,1,0,0])
        self.assertEqual([r['phase_transition_for_review'] for r in rows], [False,True,False,True,False,True,False,True,False])

    def test_legacy_seeding_cannot_repair_quarterly_cadence(self):
        desired=[r['snapshot']['desired_dlv_values']['season_counter'] for r in self.sequence(4)]
        for seed in [0,1]:
            # Source equations for the exact fragment under ordered monitor processing.
            # This is an offline counter model, not native execution.
            source=[1-((seed+n)%2) for n in range(4)]
            self.assertNotEqual(source,desired)
            self.assertEqual(sum(a!=b for a,b in zip(source,desired)),2)

    def test_repeated_global_tick_is_idempotent(self):
        first=self.call(17);state=first['proposed_review_state']
        repeated=self.call(17,state)
        self.assertEqual(repeated['status'],'duplicate_observation')
        self.assertEqual(repeated['proposed_review_state'],state)
        self.assertFalse(repeated['phase_transition_for_review'])

    def test_repeated_transition_tick_does_not_repeat_transition(self):
        rows=self.sequence(2);state=rows[-1]['proposed_review_state']
        self.assertTrue(rows[-1]['phase_transition_for_review'])
        self.assertFalse(self.call(18,state)['phase_transition_for_review'])

    def test_first_late_tick_requires_origin_context(self):
        row=self.call(18)
        self.assertEqual(row['status'],'blocked');self.assertIsNone(row['snapshot'])

    def test_skipped_tick_blocked_even_if_phase_would_match(self):
        state=self.call(17)['proposed_review_state']
        row=self.call(21,state)
        self.assertEqual(row['status'],'blocked');self.assertEqual(row['proposed_review_state'],state)

    def test_backward_within_epoch_requires_matching_checkpoint(self):
        rows=self.sequence(3)
        row=self.call(18,rows[-1]['proposed_review_state'])
        self.assertEqual(row['status'],'blocked');self.assertIsNone(row['snapshot'])

    def test_supplied_matching_older_checkpoint_can_be_reviewed(self):
        rows=self.sequence(3)
        older=json.loads(json.dumps(rows[1]['proposed_review_state']))
        self.assertEqual(self.call(18,older)['status'],'duplicate_observation')

    def test_turn_before_measured_origin_rejected(self):
        with self.assertRaises(ValueError):self.call(16)

    def test_unresolved_date_has_no_synthetic_january_epoch(self):
        epoch=dict(self.epoch,historical_start=None,date_origin='official_unresolved')
        row=self.call(17,epoch=epoch)
        self.assertEqual(row['status'],'start_unresolved');self.assertIsNone(row['snapshot'])
        self.assertIsNone(row['proposed_review_state'])

    def test_unresolved_epoch_cannot_reuse_dated_state(self):
        epoch=dict(self.epoch,historical_start=None,date_origin='official_unresolved')
        with self.assertRaises(ValueError):self.call(17,self.call(17)['proposed_review_state'],epoch)

    def test_changed_epoch_bookmark_date_origin_or_origin_rejected(self):
        state=self.call(17)['proposed_review_state']
        for key,value in [('epoch_id','another'),('bookmark_id','campaign_1096'),
                          ('historical_start','1066-01-08'),('date_origin','official_start'),('global_turn_origin',16)]:
            with self.subTest(key=key),self.assertRaises(ValueError):self.call(18,state,dict(self.epoch,**{key:value}))

    def test_invalid_epoch_shape_or_missing_measurement_rejected(self):
        for value in [None,{},dict(self.epoch,global_turn_origin=None),dict(self.epoch,extra='callback')]:
            with self.subTest(value=value),self.assertRaises(ValueError):self.call(17,epoch=value if value is not None else {})

    def test_boolean_fractional_or_negative_tick_rejected(self):
        for tick in [True,17.0,-1]:
            with self.subTest(tick=tick),self.assertRaises(ValueError):self.call(tick)

    def test_unknown_date_provenance_rejected(self):
        with self.assertRaises(ValueError):self.call(17,epoch=dict(self.epoch,date_origin='guessed'))

    def test_anchor_month_end_uses_owner_model_without_drift(self):
        rows=self.sequence(3,dict(self.epoch,historical_start='1066-01-31'))
        self.assertEqual([r['snapshot']['historical_start'] for r in rows],['1066-01-31','1066-04-30','1066-07-31'])

    def test_julian_leap_date_delegates_to_owner(self):
        row=self.call(17,epoch=dict(self.epoch,historical_start='1100-02-29'))
        self.assertEqual(row['snapshot']['historical_start'],'1100-02-29')

    def test_july_anchor_samples_civil_quarters(self):
        rows=self.sequence(5,dict(self.epoch,historical_start='1066-07-07'))
        self.assertEqual([r['snapshot']['legacy_phase'] for r in rows],['summer','winter','winter','summer','summer'])

    def test_dlv_and_comparison_native_codes_never_interchanged(self):
        for row in self.sequence(4):
            snap=row['snapshot'];dlv=snap['desired_dlv_values']
            self.assertEqual(dlv['season_counter'],1-snap['native_season_reference_code'])
            self.assertEqual(dlv['kivals_summer']+dlv['kivals_winter'],1)
            self.assertNotIn('change_season_counter',dlv)

    def test_fixture_mismatch_is_retained(self):
        self.assertFalse(self.call(17)['fixture_matches_selected_calendar'])

    def test_tampered_checkpoint_phase_rejected(self):
        state=self.call(17)['proposed_review_state'];state['last_phase']='summer'
        with self.assertRaises(ValueError):self.call(18,state)

    def test_applied_effect_claim_is_not_accepted_by_review_adapter(self):
        state=self.call(17)['proposed_review_state'];state['last_applied_effect_turn']=17
        with self.assertRaises(ValueError):self.call(18,state)

    def test_mutated_or_boolean_checkpoint_turn_rejected(self):
        for value in [True,16,'17']:
            state=self.call(17)['proposed_review_state'];state['last_observed_global_turn']=value
            with self.subTest(value=value),self.assertRaises(ValueError):self.call(18,state)

    def test_inputs_remain_unchanged(self):
        state=self.call(17)['proposed_review_state'];before=copy.deepcopy((self.epoch,state))
        self.call(18,state)
        self.assertEqual((self.epoch,state),before)

    def test_modified_calendar_dependency_rejected_before_import(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for relative in adapter.PINS:
                target=root/relative;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(self.root/relative,target)
            with (root/'tools/campaign_calendar.py').open('ab') as stream:stream.write(b'\n')
            with self.assertRaisesRegex(ValueError,'dependency changed'):adapter.load_calendar(root)


if __name__=='__main__':unittest.main()
