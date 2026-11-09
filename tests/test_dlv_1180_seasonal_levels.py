import copy
import itertools
import os
from pathlib import Path
import sys
import unittest

SOURCE=Path(os.environ.get('DLVA_QUARTERLY_SOURCE', Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(SOURCE/'tools'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import dlv_quarter_projection as calendar
import dlv_1180_seasonal_levels as levels


class Seasonal1180Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.clock=calendar.load_calendar(SOURCE)

    def setUp(self):
        self.epoch={'epoch_id':'1180-synthetic-July-proposal','bookmark_id':'campaign_1180',
                    'historical_start':'1180-07-01','date_origin':'explicit_review_proposal','global_turn_origin':23}

    def reconcile(self,phase,observed,inventory=None):
        result=levels.reconcile_phase(self.clock,phase,observed,review_opt_in=True,
                   writer_inventory=[] if inventory is None else inventory,seasonal_producers=[])
        self.assertFalse(result['native_activation_allowed']);self.assertFalse(result['native_season_written'])
        self.assertEqual(result['write_operations'],[]);self.assertEqual(result['one_shot_effects'],[])
        return result

    def apply_model(self,observed,plan):
        after=dict(observed)
        for operation in plan['proposed_assignments']:
            self.assertIn(operation['command'],{'set_counter','set_event_counter'})
            self.assertIn(operation['name'],levels.LEVELS)
            self.assertNotEqual(operation['name'],'change_season_counter')
            after[operation['name']]=operation['value']
        return after

    def test_disabled_by_default_even_without_observations(self):
        row=levels.reconcile_phase(self.clock,None,None)
        self.assertEqual(row['status'],'disabled');self.assertEqual(row['proposed_native_commands'],[])

    def test_opt_in_requires_boolean(self):
        for value in [1,'true',None]:
            with self.assertRaises(ValueError):levels.reconcile_phase(self.clock,'summer',{},review_opt_in=value)

    def test_1180_initial_has_known_warm_phase_but_no_invented_date(self):
        row=levels.plan_1180_initial(self.clock,'1180 summer',{'season_counter':0,'kivals_summer':0,'kivals_winter':0},review_opt_in=True,writer_inventory=[],seasonal_producers=[])
        self.assertEqual(row['desired_levels'],{'season_counter':1,'kivals_summer':1,'kivals_winter':0})
        self.assertEqual(row['initial_civil_quarter_candidates'],[2,3])
        self.assertIsNone(row['exact_historical_start']);self.assertIsNone(row['measured_global_origin'])
        self.assertEqual(row['one_shot_effects'],[]);self.assertFalse(row['native_activation_allowed'])

    def test_1180_initial_disabled_profile_emits_no_assignments(self):
        row=levels.plan_1180_initial(self.clock,'1180 summer',None)
        self.assertEqual(row['status'],'disabled');self.assertEqual(row['proposed_assignments'],[])

    def test_wrong_source_start_label_rejected(self):
        for label in ['1180 winter','1185 summer','1066 summer']:
            with self.assertRaises(ValueError):levels.plan_1180_initial(self.clock,label,None)

    def test_all_binary_readbacks_reconcile_to_each_phase_and_are_idempotent(self):
        for phase in ['summer','winter']:
            for bits in itertools.product([0,1],repeat=3):
                observed=dict(zip(['season_counter','kivals_summer','kivals_winter'],bits))
                with self.subTest(phase=phase,observed=observed):
                    plan=self.reconcile(phase,observed);after=self.apply_model(observed,plan)
                    self.assertEqual(after,levels.desired_for_phase(self.clock,phase))
                    repeat=self.reconcile(phase,after)
                    self.assertEqual(repeat['status'],'aligned');self.assertEqual(repeat['proposed_assignments'],[])

    def test_clear_opposite_flag_before_enabling_new_phase(self):
        plan=self.reconcile('summer',{'season_counter':0,'kivals_summer':0,'kivals_winter':1})
        self.assertEqual(plan['proposed_native_commands'],['set_event_counter kivals_winter 0','set_event_counter kivals_summer 1','set_counter season_counter 1'])
        self.assertTrue(plan['requires_consumer_barrier'])

    def test_partial_state_after_interrupted_assignment_is_only_a_review_plan(self):
        row=self.reconcile('winter',{'season_counter':1,'kivals_summer':0,'kivals_winter':0})
        self.assertFalse(row['observed_consistent'])
        self.assertEqual(row['proposed_native_commands'],['set_event_counter kivals_winter 1','set_counter season_counter 0'])
        self.assertFalse(row['native_activation_allowed'])

    def test_conflicting_both_on_flags_can_be_described_without_native_execution(self):
        row=self.reconcile('summer',{'season_counter':1,'kivals_summer':1,'kivals_winter':1})
        self.assertEqual(row['proposed_native_commands'],['set_event_counter kivals_winter 0'])
        self.assertFalse(row['observed_consistent'])

    def test_only_changed_fields_are_proposed(self):
        row=self.reconcile('summer',{'season_counter':0,'kivals_summer':1,'kivals_winter':0})
        self.assertEqual(len(row['proposed_assignments']),1)
        self.assertEqual(row['proposed_native_commands'],['set_counter season_counter 1'])

    def test_unknown_or_missing_readbacks_are_not_assumed_zero(self):
        for value in [None,{}, {'season_counter':None,'kivals_summer':0,'kivals_winter':0},
                      {'season_counter':True,'kivals_summer':1,'kivals_winter':0},
                      {'season_counter':2,'kivals_summer':0,'kivals_winter':1}]:
            with self.assertRaises(ValueError):self.reconcile('summer',value)

    def test_unreviewed_extra_latch_or_injected_field_rejected(self):
        observed={'season_counter':1,'kivals_summer':1,'kivals_winter':0,'change_season_counter':0}
        with self.assertRaises(ValueError):self.reconcile('summer',observed)

    def test_numeric_native_season_codes_are_not_accepted_as_logical_phase(self):
        for phase in [0,1,'0','set_counter injected 1']:
            with self.assertRaises(ValueError):self.reconcile(phase,{'season_counter':0,'kivals_summer':0,'kivals_winter':1})

    def test_missing_selected_stage_inventory_blocks_even_review_commands(self):
        row=levels.reconcile_phase(self.clock,'summer',{'season_counter':0,'kivals_summer':0,'kivals_winter':1},review_opt_in=True)
        self.assertEqual(row['status'],'blocked');self.assertEqual(row['proposed_assignments'],[])

    def test_old_dlv_latch_writer_blocks_parallel_calendar(self):
        row=self.reconcile('summer',{'season_counter':0,'kivals_summer':0,'kivals_winter':1},
                           [{'namespace':'counter','name':'change_season_counter','owner':'dlv-seasonal-core'}])
        self.assertEqual(row['status'],'blocked');self.assertEqual(row['proposed_native_commands'],[])

    def test_bb_or_gr_event_writer_conflict_blocks(self):
        for owner in ['bb-calendar','gr-climate']:
            row=self.reconcile('summer',{'season_counter':0,'kivals_summer':0,'kivals_winter':1},
                [{'namespace':'event','name':'kivals_summer','owner':owner}])
            self.assertEqual(row['status'],'blocked')

    def test_duplicate_writer_records_and_latch_owned_by_new_module_are_rejected(self):
        record={'namespace':'counter','name':'season_counter','owner':levels.OWNER}
        for inventory in [[record,dict(record)],[{'namespace':'counter','name':'change_season_counter','owner':levels.OWNER}]]:
            self.assertEqual(self.reconcile('summer',{'season_counter':1,'kivals_summer':1,'kivals_winter':0},inventory)['status'],'blocked')

    def test_this_writer_and_unrelated_namespaces_can_be_listed(self):
        inventory=[{'namespace':'counter','name':'season_counter','owner':levels.OWNER},
                   {'namespace':'counter','name':'kivals_summer','owner':'unrelated'}]
        self.assertEqual(self.reconcile('summer',{'season_counter':1,'kivals_summer':1,'kivals_winter':0},inventory)['status'],'aligned')

    def test_malformed_inventory_rejected(self):
        for inventory in ['unknown',[{}],[{'namespace':'script','name':'season_counter','owner':'x'}]]:
            with self.assertRaises(ValueError):self.reconcile('summer',{'season_counter':1,'kivals_summer':1,'kivals_winter':0},inventory)

    def test_four_turns_and_year_boundary_follow_campaigns_without_new_date_math(self):
        state=None;observed={'season_counter':0,'kivals_summer':0,'kivals_winter':0};phases=[]
        for tick in range(23,32):
            projection=calendar.project(self.clock,self.epoch,tick,state);state=projection['proposed_review_state']
            plan=levels.plan_from_projection(self.clock,projection,observed,review_opt_in=True,writer_inventory=[],seasonal_producers=[])
            observed=self.apply_model(observed,plan);phases.append(observed['season_counter'])
        self.assertEqual(phases,[1,0,0,1,1,0,0,1,1])

    def test_duplicate_callback_with_aligned_native_readback_does_nothing(self):
        first=calendar.project(self.clock,self.epoch,23)
        duplicate=calendar.project(self.clock,self.epoch,23,first['proposed_review_state'])
        row=levels.plan_from_projection(self.clock,duplicate,{'season_counter':1,'kivals_summer':1,'kivals_winter':0},review_opt_in=True,writer_inventory=[],seasonal_producers=[])
        self.assertEqual(row['status'],'aligned');self.assertEqual(row['proposed_assignments'],[])

    def test_reload_counter_drift_can_propose_reassertion_without_transition_effect(self):
        first=calendar.project(self.clock,self.epoch,23)
        duplicate=calendar.project(self.clock,self.epoch,23,first['proposed_review_state'])
        row=levels.plan_from_projection(self.clock,duplicate,{'season_counter':0,'kivals_summer':0,'kivals_winter':0},review_opt_in=True,writer_inventory=[],seasonal_producers=[])
        self.assertEqual(row['status'],'reconciliation_review_only');self.assertEqual(row['one_shot_effects'],[])
        self.assertIsNone(row['calendar_observation']['last_applied_effect_turn'])

    def test_two_possible_warm_quarter_anchors_are_not_silently_conflated(self):
        trajectories=[]
        for date in ['1180-04-01','1180-07-01']:
            epoch=dict(self.epoch,historical_start=date);state=None;trajectory=[]
            for tick in range(23,27):
                row=calendar.project(self.clock,epoch,tick,state);state=row['proposed_review_state']
                trajectory.append(row['snapshot']['legacy_phase'])
            trajectories.append(trajectory)
        self.assertEqual(trajectories,[['summer','summer','winter','winter'],['summer','winter','winter','summer']])

    def test_blocked_or_unresolved_calendar_never_emits_commands(self):
        for projection in [{'status':'blocked'},{'status':'start_unresolved'}]:
            row=levels.plan_from_projection(self.clock,projection,{},review_opt_in=True,writer_inventory=[],seasonal_producers=[])
            self.assertEqual(row['status'],'blocked');self.assertEqual(row['proposed_native_commands'],[])

    def test_tampered_calendar_snapshot_is_rejected(self):
        row=calendar.project(self.clock,self.epoch,23);row['snapshot']['desired_dlv_values']['season_counter']=0
        with self.assertRaises(ValueError):levels.plan_from_projection(self.clock,row,{},review_opt_in=True,writer_inventory=[],seasonal_producers=[])

    def test_wrong_epoch_year_and_changed_dependency_pins_rejected(self):
        original=calendar.project(self.clock,self.epoch,23)
        for key,value in [('historical_start','1185-07-01'),('dependency_pins',{})]:
            row=copy.deepcopy(original);row['proposed_review_state']['bindings'][key]=value
            with self.assertRaises(ValueError):levels.plan_from_projection(self.clock,row,{},review_opt_in=True,writer_inventory=[],seasonal_producers=[])

    def test_inconsistent_contract_rows_rejected(self):
        clock=dict(self.clock,contract=copy.deepcopy(self.clock['contract']))
        clock['contract']['phase_policy']['rows'][1]['season_counter']=0
        with self.assertRaises(ValueError):levels.desired_for_phase(clock,'summer')

    def test_inputs_are_preserved(self):
        observed={'season_counter':0,'kivals_summer':0,'kivals_winter':1}
        before=dict(observed);self.reconcile('summer',observed)
        self.assertEqual(observed,before)

    def test_parallel_calendar_using_different_counter_names_still_blocks(self):
        observed={'season_counter':1,'kivals_summer':1,'kivals_winter':0}
        row=levels.reconcile_phase(self.clock,'summer',observed,review_opt_in=True,
            writer_inventory=[{'namespace':'event','name':'summer','owner':'bb-calendar'}],
            seasonal_producers=['bb-calendar'])
        self.assertEqual(row['status'],'blocked');self.assertEqual(row['proposed_native_commands'],[])

    def test_missing_seasonal_producer_census_blocks(self):
        row=levels.reconcile_phase(self.clock,'summer',{'season_counter':1,'kivals_summer':1,'kivals_winter':0},
            review_opt_in=True,writer_inventory=[])
        self.assertEqual(row['status'],'blocked')
        self.assertIn('selected_stage_seasonal_producer_inventory_missing',row['issues'])

    def test_cold_initial_date_cannot_override_actual_summer_start(self):
        row=calendar.project(self.clock,dict(self.epoch,historical_start='1180-01-01'),23)
        with self.assertRaisesRegex(ValueError,'1180 summer'):
            levels.plan_from_projection(self.clock,row,{'season_counter':0,'kivals_summer':0,'kivals_winter':1},
                                        review_opt_in=True,writer_inventory=[],seasonal_producers=[])


if __name__=='__main__':unittest.main()
