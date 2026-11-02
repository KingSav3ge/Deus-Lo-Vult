"""Offline Features projection using Campaigns' pinned calendar; no engine adapter.

Returned values are review data. No callback, native write, phase mutation,
effect ledger commit or save compatibility is implemented by this module.
"""
import copy
import hashlib
import json
from pathlib import Path
import types

PINS = {
    'tools/campaign_calendar.py': 'ad08f51cf1cfa265e74e7e5b1dcdd9c5fb443ff14fd959afe0d1615a426ac8fb',
    'config/campaign-calendar.json': '60a12ed721907c38bec72c5fc51287eb4ff419ea8fce0091509b27e56b13c088',
    'config/campaign-calendar-features-contract.json': 'dd77d16f605f2d9c806446b61337c644d915408e07b151f330591a6a781e341a',
}
FRAGMENT_SHA256 = '59fa953e5c25688069fcf2e7c4b2024ce5d3ee52567a343dc13ebb8ba6d4fa5a'
EPOCH_KEYS = {'epoch_id', 'bookmark_id', 'historical_start', 'date_origin', 'global_turn_origin'}
STATE_KEYS = {'schema', 'bindings', 'last_observed_global_turn', 'last_phase', 'last_applied_effect_turn'}


def load_calendar(source_root):
    """Read and pin the separately reviewed owner module; never modify it."""
    root = Path(source_root).resolve()
    data = {}
    for relative, expected in PINS.items():
        raw = (root/relative).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('Calendar dependency changed: '+relative)
        data[relative] = raw
    path = root/'tools/campaign_calendar.py'
    # Execute the bytes just verified, avoiding a second source read or an
    # importlib bytecode-cache substitution after the SHA gate.
    module = types.ModuleType('dlva_pinned_campaign_calendar')
    module.__file__ = str(path)
    exec(compile(data['tools/campaign_calendar.py'], str(path), 'exec'), module.__dict__)
    policy = module.validate_policy(json.loads(data['config/campaign-calendar.json']))
    contract = json.loads(data['config/campaign-calendar-features-contract.json'])
    if (policy['selected_mode'] != 'quarterly_4tpy' or
        contract['existing_fragment_binding']['sha256'] != FRAGMENT_SHA256 or
        contract['native_gate']['activation_allowed'] is not False):
        raise ValueError('Unexpected calendar/fragment/native contract')
    return {'model': module, 'policy': policy, 'contract': contract, 'pins': dict(PINS)}


def project(clock, epoch, observed_global_turn, previous_review_state=None):
    """Project one measured global observation, without advancing the owner clock.

    All observations and prior state are caller assertions, not authenticated
    native receipts. State tracks review observations; applied effects stay null.
    """
    if type(epoch) is not dict or set(epoch) != EPOCH_KEYS:
        raise ValueError('Explicit epoch fields required')
    for key in ['epoch_id', 'bookmark_id']:
        if type(epoch[key]) is not str or not epoch[key] or len(epoch[key]) > 160:
            raise ValueError('Explicit epoch/bookmark identity required')
    origin = epoch['global_turn_origin']
    if any(type(x) is not int or x < 0 for x in [origin, observed_global_turn]):
        raise ValueError('Measured global turn/origin must be nonnegative integers')
    if observed_global_turn < origin:
        raise ValueError('Observation precedes measured origin')
    if epoch['date_origin'] not in {'official_start', 'explicit_review_proposal', 'official_unresolved'}:
        raise ValueError('Explicit date provenance required')
    start = epoch['historical_start']
    if (start is None) != (epoch['date_origin'] == 'official_unresolved'):
        raise ValueError('Unresolved date/provenance mismatch')
    out = {'schema': 'dlva-quarter-projection/1', 'status': 'blocked', 'issues': [],
           'snapshot': None, 'phase_transition_for_review': False,
           'proposed_review_state': copy.deepcopy(previous_review_state),
           'native_activation_allowed': False, 'native_season_written': False,
           'write_operations': [], 'effect_execution_allowed': False,
           'fixture_matches_selected_calendar': clock['model'].fixture_matches_selected(clock['policy']),
           'scope': 'offline phase review; no native state/effect application or persistence proof'}
    if start is None:
        if previous_review_state is not None:
            raise ValueError('Unresolved epoch cannot reuse a dated review state')
        out['status'] = 'start_unresolved'
        return out
    clock['model'].date_label(start)
    bindings = dict(epoch, calendar_contract=clock['policy']['id'],
                    phase_policy=clock['policy']['phase_policy'], dependency_pins=clock['pins'])
    if previous_review_state is None:
        if observed_global_turn != origin:
            out['issues'].append('initial_observation_not_at_origin')
            return out
        status = 'initial_context_only'
    else:
        previous = previous_review_state
        if type(previous) is not dict or set(previous) != STATE_KEYS or previous['schema'] != 'dlva-quarter-review-state/1':
            raise ValueError('Invalid review checkpoint')
        if previous['bindings'] != bindings:
            raise ValueError('Epoch/origin/calendar binding changed; select a matching checkpoint')
        last = previous['last_observed_global_turn']
        if type(last) is not int or last < origin or previous['last_applied_effect_turn'] is not None:
            raise ValueError('Invalid review checkpoint turn or unsupported applied-effect claim')
        expected = clock['model'].snapshot_from_global_turn(start, last, origin, 'quarterly_4tpy')
        if previous['last_phase'] != expected['legacy_phase']:
            raise ValueError('Checkpoint phase disagrees with the pinned calendar')
        if observed_global_turn < last:
            out['issues'].append('backward_observation_requires_matching_saved_checkpoint')
            return out
        if observed_global_turn > last + 1:
            out['issues'].append('skipped_observations_require_explicit_recovery_review')
            return out
        status = 'duplicate_observation' if observed_global_turn == last else 'quarter_review_only'
    snapshot = clock['model'].snapshot_from_global_turn(start, observed_global_turn, origin, 'quarterly_4tpy')
    out.update(status=status, snapshot=snapshot,
               phase_transition_for_review=status == 'quarter_review_only' and
                   snapshot['legacy_phase'] != previous_review_state['last_phase'])
    out['proposed_review_state'] = {
        'schema': 'dlva-quarter-review-state/1', 'bindings': copy.deepcopy(bindings),
        'last_observed_global_turn': observed_global_turn, 'last_phase': snapshot['legacy_phase'],
        'last_applied_effect_turn': None}
    return out
