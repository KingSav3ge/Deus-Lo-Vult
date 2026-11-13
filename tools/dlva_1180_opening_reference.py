"""Join Ian's adopted historical opening reference to the existing source core.

No astronomical computation, calendar conversion, native date field or timer
conversion is implemented. Campaigns' date model remains authoritative.
"""
import copy
import dlva_economy_calendar as core


def validate(reference):
    core.require(type(reference) is dict and set(reference)=={
        'schema','historical_opening_reference','accepted_opening_label','decision_source','decision_basis',
        'calendar_mode','inherited_model_convention','user_solstice_or_calendar_conversion_independently_certified','native_binding'},'Opening reference fields differ')
    core.require(reference['schema']=='dlva-1180-opening-reference/1'
        and reference['historical_opening_reference']=='1180-06-14'
        and reference['accepted_opening_label']=='Summer 1180','Wrong adopted historical opening reference')
    core.require(reference['calendar_mode']=='quarterly_4tpy'
        and reference['inherited_model_convention']==core.calendar.CALENDAR,'Opening reference model differs')
    core.require(reference['user_solstice_or_calendar_conversion_independently_certified'] is False,'Unverified astronomical/conversion claim')
    binding={'global_turn_origin':None,'engine_day_setting':None,'clock_mechanism':None,
        'day_resolution_verified':False,'seasons_verified':False,'aging_verified':False,
        'save_persistence_verified':False,'recruitment_build_timing_verified':False}
    core.require(reference['native_binding']==binding,'Historical reference cannot assert native integration')
    core.require(all(type(reference[k]) is str and reference[k].strip() for k in ['decision_source','decision_basis']),'Decision provenance missing')


def preview(reference):
    validate(reference)
    start=reference['historical_opening_reference'];mode=reference['calendar_mode']
    windows=[{'start':core.calendar.turn_date(start,i,mode),'end':core.calendar.turn_date(start,i+1,mode)} for i in range(4)]
    states=[core.calendar.phase_snapshot(start,i,mode) for i in range(5)]
    return {'historical_opening_reference':start,'accepted_opening_label':reference['accepted_opening_label'],
        'inherited_model_convention':reference['inherited_model_convention'],
        'first_year_windows':windows,'model_phase_snapshots':states,
        'civil_quarter_label_is_native_season':False,
        'native_engine_day_setting':None,'native_origin':None,'native_timer_conversion_applied':False,
        'solstice_or_gregorian_conversion_implemented':False,'native_activation':False,
        'season_label_note':'Source model civil-quarter labels are distinct from the accepted Summer opening and unqualified engine season mapping.'}


def initialize(reference, *, campaign_id, measured_global_turn_origin, rates, cost_baselines, inflation_factions):
    """Require an explicit origin and economic policy; never infer them from a day."""
    validate(reference)
    config={'schema':core.CONFIG_SCHEMA,'campaign_id':campaign_id,
        'historical_start':reference['historical_opening_reference'],
        'global_turn_origin':measured_global_turn_origin,'calendar_mode':reference['calendar_mode'],
        'rates':copy.deepcopy(rates),'cost_baselines':copy.deepcopy(cost_baselines),
        'inflation_factions':list(inflation_factions)}
    return core.new_state(config)
