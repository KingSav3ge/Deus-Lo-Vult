import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import dlva_economy_calendar as core


def config(mode='quarterly_4tpy',actors=('england',)):
    # Explicit illustrative epoch/rates; not an official historical start or balance.
    return {'schema':core.CONFIG_SCHEMA,'campaign_id':'SYNTHETIC-1180-ECON',
        'historical_start':'1180-07-31','global_turn_origin':17,'calendar_mode':mode,
        'rates':{a:{'income':{'amount':1001,'basis':'annual','direction':'credit'},
                    'upkeep':{'amount':503,'basis':'annual','direction':'debit'}} for a in actors},
        'inflation_factions':['england'] if 'england' in actors else [],
        'cost_baselines':{'unit':100,'building':51,'disabled':-1,'free':0,'unknown':None}}


class EconomyCalendarTests(unittest.TestCase):
    def start(self,c=None):
        c=c or config();state=core.new_state(c)
        for a in c['rates']:state,_=core.observe(state,a,17,30000)
        return state

    def test_initial_context_has_no_extra_economic_charge(self):
        original=core.new_state(config());before=core.checkpoint(original)
        state,result=core.observe(original,'england',17,30000)
        self.assertEqual(core.checkpoint(original),before)
        self.assertEqual(result['status'],'initial_context');self.assertEqual(result['flows'],[])
        self.assertEqual(result['calendar']['historical_start'],'1180-07-31')
        self.assertEqual(result['calendar']['desired_dlv_values'],{'season_counter':1,'kivals_summer':1,'kivals_winter':0})
        self.assertFalse(result['native_apply_allowed'])

    def test_four_quarters_equal_exact_annual_totals(self):
        state=self.start();net=0;income=[];upkeep=[]
        for turn in range(18,22):
            state,result=core.observe(state,'england',turn,30000);net+=result['net']
            rows={f['id']:f['amount'] for f in result['flows']};income.append(rows['income']);upkeep.append(rows['upkeep'])
        self.assertEqual(income,[250,250,250,251]);self.assertEqual(upkeep,[125,126,126,126])
        self.assertEqual(net,498)
        self.assertEqual(state['factions']['england']['carry'],{'income':0,'upkeep':0})
        self.assertEqual(result['calendar']['historical_start'],'1181-07-31')

    def test_annual_value_is_unchanged_between_two_and_four_turns(self):
        totals=[]
        for mode,n in [('legacy_2tpy',2),('quarterly_4tpy',4),('annual_1tpy',1)]:
            state=self.start(config(mode));net=0
            for t in range(18,18+n):state,r=core.observe(state,'england',t,0);net+=r['net']
            totals.append(net)
        self.assertEqual(totals,[498,498,498])

    def test_per_turn_flow_stays_per_turn_instead_of_silent_annualization(self):
        c=config();c['rates']['england']['turn_fee']={'amount':7,'basis':'per_turn','direction':'debit'}
        state=self.start(c);net=0
        for t in range(18,22):state,r=core.observe(state,'england',t,0);net+=r['net']
        self.assertEqual(net,470);self.assertEqual(state['factions']['england']['totals']['turn_fee'],28)

    def test_small_annual_rates_preserve_remainders(self):
        c=config();c['rates']['england']={'small':{'amount':1,'basis':'annual','direction':'credit'}}
        state=self.start(c);amounts=[]
        for t in range(18,22):state,r=core.observe(state,'england',t,0);amounts.append(r['net'])
        self.assertEqual(amounts,[0,0,0,1])

    def test_multiple_year_totals_no_rounding_drift(self):
        state=self.start()
        for t in range(18,58):state,_=core.observe(state,'england',t,0)
        self.assertEqual(state['factions']['england']['totals'],{'income':10010,'upkeep':5030})

    def test_duplicate_does_not_charge_or_recapture_treasury(self):
        state=self.start();state,first=core.observe(state,'england',18,60000);before=core.checkpoint(state)
        duplicate,r=core.observe(state,'england',18,100)
        self.assertEqual(r['status'],'duplicate');self.assertEqual(r['net'],0);self.assertEqual(r['flows'],[])
        self.assertEqual(core.checkpoint(duplicate),before);self.assertEqual(r['treasury_snapshot']['treasury'],60000)
        self.assertEqual(r['token'],first['token']);self.assertFalse(r['calendar_boundary_advanced'])

    def test_faction_callbacks_share_one_calendar_boundary(self):
        c=config(actors=('england','byzantium'));s=core.new_state(c)
        s,a=core.observe(s,'england',17,0);s,b=core.observe(s,'byzantium',17,0)
        self.assertTrue(a['calendar_boundary_advanced']);self.assertFalse(b['calendar_boundary_advanced'])
        s,a=core.observe(s,'england',18,0);s,b=core.observe(s,'byzantium',18,0)
        self.assertTrue(a['calendar_boundary_advanced']);self.assertFalse(b['calendar_boundary_advanced'])
        self.assertEqual(a['net'],b['net']);self.assertNotEqual(a['token'],b['token'])

    def test_incomplete_faction_round_cannot_advance_clock(self):
        s=core.new_state(config(actors=('england','byzantium')));s,_=core.observe(s,'england',17,0)
        before=core.checkpoint(s)
        with self.assertRaisesRegex(ValueError,'Complete the declared faction round'):core.observe(s,'england',18,0)
        self.assertEqual(core.checkpoint(s),before)

    def test_skipped_intervals_are_not_silently_replayed(self):
        s=self.start();before=core.checkpoint(s)
        with self.assertRaisesRegex(ValueError,'Skipped economic intervals'):core.observe(s,'england',19,0)
        self.assertEqual(core.checkpoint(s),before)

    def test_backwards_and_stale_callbacks_refused(self):
        s=self.start();s,_=core.observe(s,'england',18,0)
        with self.assertRaisesRegex(ValueError,'Stale/backward'):core.observe(s,'england',17,0)

    def test_first_observation_requires_measured_origin(self):
        with self.assertRaisesRegex(ValueError,'measured origin'):core.observe(core.new_state(config()),'england',18,0)

    def test_quotes_are_not_compounded_or_booked_as_recurring_flow(self):
        s=self.start();before=core.checkpoint(s)
        for _ in range(5):self.assertEqual(core.prices(s,'england',17)['unit'],115)
        self.assertEqual(core.checkpoint(s),before)
        with self.assertRaisesRegex(ValueError,'bound baseline cost IDs'):core.prices(s,'england',17,{'unit':115})

    def test_spending_does_not_drop_band_until_next_round(self):
        s=self.start();s,_=core.observe(s,'england',17,0)
        self.assertEqual(core.prices(s,'england',17)['unit'],115)
        s,_=core.observe(s,'england',18,9999)
        self.assertEqual(core.prices(s,'england',18)['unit'],100)

    def test_ai_prices_remain_baseline_without_explicit_inflation_selection(self):
        s=core.new_state(config(actors=('england','byzantium')))
        for a in s['config']['rates']:s,_=core.observe(s,a,17,60000)
        self.assertEqual(core.prices(s,'england',17)['unit'],130)
        self.assertEqual(core.prices(s,'byzantium',17)['unit'],100)

    def test_null_zero_negative_costs_preserved(self):
        values=core.prices(self.start(),'england',17)
        self.assertIsNone(values['unknown']);self.assertEqual(values['free'],0);self.assertEqual(values['disabled'],-1)

    def test_quote_requires_current_observed_faction_turn(self):
        s=core.new_state(config())
        with self.assertRaisesRegex(ValueError,'turn-start quote'):core.prices(s,'england',17)

    def test_checkpoint_continuation_matches_uninterrupted_run(self):
        c=config();continuous=self.start(c);continued=continuous
        for t in range(18,26):
            continuous,a=core.observe(continuous,'england',t,10000+t)
            continued=core.restore(core.checkpoint(continued),c)
            continued,b=core.observe(continued,'england',t,10000+t)
            self.assertEqual(a,b);self.assertEqual(core.checkpoint(continuous),core.checkpoint(continued))

    def test_restore_rejects_changed_epoch_origin_cadence_or_rates(self):
        s=self.start();raw=core.checkpoint(s)
        for key,value in [('campaign_id','OTHER'),('historical_start','1180-08-01'),('global_turn_origin',18),('calendar_mode','legacy_2tpy')]:
            c=config();c[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):core.restore(raw,c)
        c=config();c['rates']['england']['income']['amount']=2000
        with self.assertRaises(ValueError):core.restore(raw,c)

    def test_corrupt_carry_totals_or_band_rejected(self):
        s=self.start();s,_=core.observe(s,'england',18,30000)
        for field,key,value in [('carry','income',3),('totals','upkeep',999),('quote','band_percent',30)]:
            changed=copy.deepcopy(s);changed['factions']['england'][field][key]=value
            with self.subTest(field=field),self.assertRaises(ValueError):core.restore(json.dumps(changed),config())

    def test_checkpoint_dependency_mismatch_rejected(self):
        s=self.start();s['binding']['dependencies']['calendar']='0'*64
        with self.assertRaisesRegex(ValueError,'binding changed'):core.restore(json.dumps(s),config())

    def test_duplicate_json_fields_rejected(self):
        with self.assertRaisesRegex(ValueError,'Duplicate checkpoint'):core.restore('{"schema":1,"schema":2}',config())

    def test_bound_cost_baselines_are_copied_from_configuration(self):
        c=config();s=self.start(c);c['cost_baselines']['unit']=9000
        self.assertEqual(core.prices(s,'england',17)['unit'],115)

    def test_overflow_is_atomic(self):
        c=config();c['rates']['england']={n:{'amount':core.MAX,'basis':'per_turn','direction':'credit'} for n in ['a','b']}
        s=self.start(c);before=core.checkpoint(s)
        with self.assertRaises(ValueError):core.observe(s,'england',18,0)
        self.assertEqual(core.checkpoint(s),before)

    def test_prices_overflow_refused(self):
        c=config();c['cost_baselines']['huge']=core.MAX;s=self.start(c)
        with self.assertRaisesRegex(ValueError,'Inflated cost exceeds'):core.prices(s,'england',17)

    def test_invalid_rate_basis_float_boolean_and_missing_date_refused(self):
        for value in [True,1.25,-1]:
            c=config();c['rates']['england']['income']['amount']=value
            with self.subTest(value=value),self.assertRaises(ValueError):core.new_state(c)
        c=config();c['rates']['england']['income']['basis']='one_off'
        with self.assertRaises(ValueError):core.new_state(c)
        c=config();c['historical_start']=None
        with self.assertRaises(ValueError):core.new_state(c)

    def test_quarter_phase_matches_authoritative_clock_and_month_end_anchor(self):
        s=self.start();dates=[];phases=[];transitions=[]
        for t in range(18,22):
            s,r=core.observe(s,'england',t,0);dates.append(r['calendar']['historical_start']);phases.append(r['calendar']['legacy_phase']);transitions.append(r['seasonal_transition'])
        self.assertEqual(dates,['1180-10-31','1181-01-31','1181-04-30','1181-07-31'])
        self.assertEqual(phases,['winter','winter','summer','summer'])
        self.assertEqual(transitions,[True,False,True,False])

    def test_calendar_transition_not_repeated_for_later_faction_callback(self):
        s=self.start(config(actors=('england','byzantium')))
        s,a=core.observe(s,'england',18,0);s,b=core.observe(s,'byzantium',18,0)
        self.assertTrue(a['seasonal_transition']);self.assertFalse(b['seasonal_transition'])

    def test_checkpoint_cannot_skip_an_unobserved_faction(self):
        c=config(actors=('england','byzantium'));s=self.start(c)
        s,_=core.observe(s,'england',18,0)
        s['factions']['byzantium']={'last_turn':None,'carry':{'income':0,'upkeep':0},'totals':{'income':0,'upkeep':0},'quote':None}
        with self.assertRaisesRegex(ValueError,'incomplete or skipped'):core.restore(json.dumps(s),c)

    def test_arbitrary_callback_order_does_not_change_closed_round_checkpoint(self):
        c=config(actors=('england','byzantium'));a=self.start(c);b=core.restore(core.checkpoint(a),c)
        for actor in ['england','byzantium']:a,_=core.observe(a,actor,18,10000)
        for actor in ['byzantium','england']:b,_=core.observe(b,actor,18,10000)
        self.assertEqual(core.checkpoint(a),core.checkpoint(b))


if __name__=='__main__':unittest.main()
