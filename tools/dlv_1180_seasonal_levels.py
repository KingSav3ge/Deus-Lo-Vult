"""Offline 1180 phase-level reconciliation; no engine calls, clock or persistence.

Input observations/inventories are caller assertions. Proposed assignments are
inert review data using source-observed native script commands. No loader is
emitted and native activation stays false on every path.
"""
import copy

OWNER = 'dlva-1180-seasonal-levels'
LEVELS = {'season_counter', 'kivals_summer', 'kivals_winter'}
OWNED = {('counter','season_counter'), ('event','kivals_summer'), ('event','kivals_winter')}
CONFLICTS = OWNED | {('counter','change_season_counter')}


def _result():
    return {'schema':'dlva-1180-seasonal-level-plan/1', 'status':'disabled',
            'issues':[], 'desired_levels':None, 'proposed_assignments':[],
            'proposed_native_commands':[], 'write_operations':[],
            'native_activation_allowed':False, 'native_season_written':False,
            'one_shot_effects':[], 'requires_consumer_barrier':False,
            'scope':'offline caller-supplied observations; no readback, writer or save API authenticated'}


def desired_for_phase(clock, phase):
    if type(phase) is not str or phase not in {'summer','winter'}:
        raise ValueError('Use a logical legacy phase name, never a numeric native season code')
    rows=[row for row in clock['contract']['phase_policy']['rows'] if row['legacy_phase']==phase]
    if not rows:
        raise ValueError('Phase absent from selected Campaigns contract')
    desired={key:rows[0][key] for key in LEVELS}
    if (any(type(value) is not int or value not in {0,1} for value in desired.values()) or
        desired['kivals_summer']+desired['kivals_winter']!=1 or
        desired['season_counter']!=desired['kivals_summer'] or
        any({key:row[key] for key in LEVELS}!=desired for row in rows)):
        raise ValueError('Inconsistent selected phase policy')
    return desired


def _inventory_issues(records, seasonal_producers):
    issues=[]
    if seasonal_producers is None:
        issues.append('selected_stage_seasonal_producer_inventory_missing')
    elif (type(seasonal_producers) is not list or
          any(type(value) is not str or not value for value in seasonal_producers)):
        raise ValueError('Explicit seasonal producer identity list required')
    else:
        if len(seasonal_producers)!=len(set(seasonal_producers)):
            issues.append('duplicate_seasonal_producer')
        if any(value!=OWNER for value in seasonal_producers):
            issues.append('parallel_seasonal_producer')
    if records is None:
        return issues+['selected_stage_writer_inventory_missing']
    if type(records) is not list:
        raise ValueError('Explicit writer inventory list required')
    seen=set()
    for record in records:
        if (type(record) is not dict or set(record)!={'namespace','name','owner'} or
            record['namespace'] not in {'counter','event'} or
            any(type(record[key]) is not str or not record[key] for key in ['name','owner'])):
            raise ValueError('Malformed writer inventory record')
        key=(record['namespace'],record['name'])
        if key in seen:
            issues.append('duplicate_writer_record:'+':'.join(key))
        seen.add(key)
        if key in CONFLICTS and (record['owner']!=OWNER or key not in OWNED):
            issues.append('competing_writer:'+':'.join(key))
    return issues


def reconcile_phase(clock, phase, observed, *, review_opt_in=False, writer_inventory=None, seasonal_producers=None):
    """Plan idempotent level assignments; never execute them or advance time."""
    out=_result()
    if type(review_opt_in) is not bool:
        raise ValueError('Review opt-in must be an explicit boolean')
    if not review_opt_in:
        return out
    desired=desired_for_phase(clock,phase)
    if type(observed) is not dict or set(observed)!=LEVELS:
        raise ValueError('Readback of exactly three phase levels is required; no zero defaults')
    if any(type(value) is not int or value not in {0,1} for value in observed.values()):
        raise ValueError('Observed phase levels must be known integer zero/one values')
    out['desired_levels']=dict(desired)
    out['observed_levels']=dict(observed)
    out['issues']=_inventory_issues(writer_inventory,seasonal_producers)
    if out['issues']:
        out['status']='blocked';return out
    active='kivals_summer' if phase=='summer' else 'kivals_winter'
    opposite='kivals_winter' if phase=='summer' else 'kivals_summer'
    # Clear the opposite event before enabling the target; consumers still need
    # a qualified barrier until all three values form the requested phase.
    for name,value in [(opposite,0),(active,1),('season_counter',desired['season_counter'])]:
        if observed[name]!=value:
            command='set_counter' if name=='season_counter' else 'set_event_counter'
            out['proposed_assignments'].append({'command':command,'name':name,'value':value})
            out['proposed_native_commands'].append(f'{command} {name} {value}')
    out['status']='aligned' if not out['proposed_assignments'] else 'reconciliation_review_only'
    out['requires_consumer_barrier']=bool(out['proposed_assignments'])
    out['observed_consistent']=(observed['kivals_summer']+observed['kivals_winter']==1 and
                                observed['season_counter']==observed['kivals_summer'])
    return out


def plan_1180_initial(clock, native_start_label, observed, *, review_opt_in=False, writer_inventory=None, seasonal_producers=None):
    """Initial warm-phase proposal, without selecting a civil quarter or date."""
    if native_start_label!='1180 summer':
        raise ValueError('This increment is bound to the actual 1180 summer source label')
    out=reconcile_phase(clock,'summer',observed,review_opt_in=review_opt_in,writer_inventory=writer_inventory,seasonal_producers=seasonal_producers)
    out.update(native_start_label=native_start_label, initial_phase_is_context=True,
               initial_civil_quarter_candidates=[row['civil_quarter'] for row in
                   clock['contract']['phase_policy']['rows'] if row['legacy_phase']=='summer'],
               exact_historical_start=None, measured_global_origin=None,
               advancement_blockers=['Campaigns_epoch_or_quarter_anchor_unresolved','global_turn_origin_unmeasured'],
               initial_phase_basis='1180 summer label interpreted under authored warm/cold policy; not native observation')
    return out


def plan_from_projection(clock, projection, observed, *, review_opt_in=False, writer_inventory=None, seasonal_producers=None):
    """Consume the existing Campaigns/Features snapshot; duplicate callbacks do not toggle."""
    if type(review_opt_in) is not bool:
        raise ValueError('Review opt-in must be boolean')
    if not review_opt_in:
        return _result()
    if type(projection) is not dict:
        raise ValueError('Explicit calendar projection required')
    if projection.get('status') not in {'initial_context_only','quarter_review_only','duplicate_observation'}:
        out=_result();out.update(status='blocked',issues=['calendar_projection_not_resolved']);return out
    state=projection.get('proposed_review_state')
    if (type(state) is not dict or state.get('schema')!='dlva-quarter-review-state/1' or
        state.get('last_applied_effect_turn') is not None):
        raise ValueError('Unqualified calendar review state')
    bindings=state.get('bindings',{})
    if (bindings.get('dependency_pins')!=clock['pins'] or
        bindings.get('calendar_contract')!=clock['policy']['id'] or
        bindings.get('phase_policy')!=clock['policy']['phase_policy'] or
        type(bindings.get('historical_start')) is not str or not bindings['historical_start'].startswith('1180-')):
        raise ValueError('1180 calendar dependency/epoch binding mismatch')
    expected=clock['model'].snapshot_from_global_turn(bindings['historical_start'],
        state['last_observed_global_turn'],bindings['global_turn_origin'],'quarterly_4tpy')
    if clock['model'].phase_snapshot(bindings['historical_start'],0,'quarterly_4tpy')['legacy_phase']!='summer':
        raise ValueError('Proposed initial logical phase conflicts with the 1180 summer label')
    if projection.get('snapshot')!=expected or state.get('last_phase')!=expected['legacy_phase']:
        raise ValueError('Calendar snapshot differs from the authoritative owner model')
    out=reconcile_phase(clock,expected['legacy_phase'],observed,review_opt_in=True,writer_inventory=writer_inventory,seasonal_producers=seasonal_producers)
    out.update(calendar_observation=copy.deepcopy(state), historical_start=expected['historical_start'],
               calendar_projection_status=projection['status'], initial_phase_is_context=expected['initial_phase_is_context'])
    return out
