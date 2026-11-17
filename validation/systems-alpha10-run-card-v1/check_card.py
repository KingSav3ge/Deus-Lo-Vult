"""Validate blank source data only; never execute or certify a native run."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat

BASE = '2d20676e20f20d507ce82625e42cc7b79613b60a'
TREE = '213e8d80dbca9ca111170e2c86c791e9b7d77b31'
INPUT_BINDING = '545477ebee6bf045de5aa2f8a50a70b62b5d9674e52786665cd97b074c4e75f9'
STEPS = ('launch', 'fresh_england', 'save_requested_name', 'end_turn', 'reload_requested_save')
TARGETS = {
    'data/text/imperial_campaign_regions_and_settlement_names.txt': {
        'before': {'bytes': 488708, 'sha256': '73acc459a574a790c1495e9a11230dedbad598c76b9c20bcb6efc6ba1aa018bd'},
        'after': {'bytes': 488750, 'sha256': '041722ba2f5180ff623d2aa45241bfaddc43f3073bfc8f414d0990356dfbae37'}},
    'data/text/english/imperial_campaign_regions_and_settlement_names.txt': {
        'before': {'bytes': 488120, 'sha256': 'f4129d4b8a0b01ab1cac2ee5b4e3be327e794ac3241e5e99b9bac33cb6faec0e'},
        'after': {'bytes': 488162, 'sha256': '337ee8d41b944c7f2d7d692107545eb3c22705db0ce3f74a467415f98e253080'}}}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def exact(a, b):
    return json.dumps(a, sort_keys=True, separators=(',', ':')) == json.dumps(b, sort_keys=True, separators=(',', ':'))


def fields(value, names, label):
    need(type(value) is dict and set(value) == set(names.split()), label + ' fields')


def blank(value, names, label):
    fields(value, names, label)
    need(all(v is None for v in value.values()), label + ' is blank source data only')


def parse(raw):
    def unique(pairs):
        value = {}
        for k, v in pairs:
            need(k not in value, 'duplicate JSON key: ' + k)
            value[k] = v
        return value
    need(len(raw) <= 32768, 'card size limit')
    def nonfinite(_):
        raise ValueError('nonfinite JSON number')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=nonfinite)


def check(value, source_root=None):
    fields(value, 'schema document_kind source_reference source_inputs runtime clock steps requested_save same_build protections normal_exit warnings native_result executes_native_actions accepts_native_evidence', 'card')
    need(value['schema'] == 'dlva-alpha10-five-capability-source-card/1', 'schema')
    need(value['document_kind'] == 'BLANK_CARD_NOT_NATIVE_EVIDENCE', 'blank card only')
    need(exact(value['source_reference'], {'commit': BASE, 'tree': TREE, 'branch': 'codex/alpha09-source-sync-20261117'}), 'source reference')
    need(value['native_result'] == 'NOT_RUN' and value['executes_native_actions'] is False
         and value['accepts_native_evidence'] is False, 'no native execution or acceptance')
    runtime = value['runtime']
    fields(runtime, 'selected_native_epoch targets append_bytes_each append_sha256 net_bytes other_native_changes', 'runtime')
    need(runtime['selected_native_epoch'] == 'Alpha 0.6' and exact(runtime['targets'], TARGETS), 'distinct two-table pins')
    need(type(runtime['append_bytes_each']) is int and runtime['append_bytes_each'] == 42
         and type(runtime['net_bytes']) is int and runtime['net_bytes'] == 84
         and runtime['append_sha256'] == '00229ce3144ff97cc14548185aaaf6d87ba528ec94e0987c8914583c4c61f9b0'
         and runtime['other_native_changes'] is False, 'Wasteland-only delta')
    need(exact(value['clock'], {'start_date': '1180 summer', 'timescale': '0.50',
         'april_preview_selected': False, 'native_turn_rate_qualified': False}), 'unchanged clock; no rate claim')
    need(type(value['steps']) is list and len(value['steps']) == 5, 'exactly five capabilities')
    need(tuple(x.get('id') for x in value['steps'] if type(x) is dict) == STEPS, 'five-step order')
    for step in value['steps']:
        fields(step, 'id outcome observation evidence_refs', 'step')
        need(step['outcome'] == 'NOT_RUN' and step['observation'] is None
             and step['evidence_refs'] == [], 'unfilled capability')
    save = value['requested_save']
    fields(save, 'manual_saves_required additional_post_turn_save_required save_stage restoration_target name absolute_path bytes sha256 collision_check_ref completed_write_ref saved_state_ref loaded_state_ref identity_before_reload_ref identity_after_reload_ref', 'requested save')
    need(type(save['manual_saves_required']) is int and save['manual_saves_required'] == 1
         and save['additional_post_turn_save_required'] is False, 'one requested save; no S1 requirement')
    need(save['save_stage'] == 'before_end_turn' and save['restoration_target'] == 'saved_pre_turn_state', 'restore the actual named saved state')
    need(all(save[k] is None for k in save if k not in ('manual_saves_required', 'additional_post_turn_save_required', 'save_stage', 'restoration_target')), 'unfilled named-save evidence')
    blank(value['same_build'], 'run_id candidate_commit candidate_tree artifact_readback_ref engine_identity_ref dependencies_ref launcher_config_mod_root_ref first_process_ref reload_process_ref same_build_recheck_ref release_handover_ref evidence_budget_ref', 'same-build identities')
    blank(value['protections'], 'complete_local_scope_ref before_ref after_ref target_default_and_named_streams_ref approved_save_and_auto_routes_ref permitted_other_outputs_ref current_game_exit_ref', 'protections')
    blank(value['normal_exit'], 'before_reload_exit_and_termination_ref final_exit_and_termination_ref closure_reconciliation_ref', 'normal exits')
    warning = value['warnings']
    fields(warning, 'current_findings same_run_nonblocking_policy_ref', 'warnings')
    need(warning['current_findings'] == [] and warning['same_run_nonblocking_policy_ref'] is None, 'no inherited warning waiver or observation')
    inputs = value['source_inputs']
    need(type(inputs) is dict, 'source inputs')
    binding = hashlib.sha256(json.dumps(inputs, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    need(binding == INPUT_BINDING, 'exact source input set/pins')
    checked = 0
    if source_root is not None:
        root = Path(source_root).absolute()
        need(root.is_dir() and not root.is_symlink(), 'regular source root')
        for relative, pin in sorted(inputs.items()):
            path = PurePosixPath(relative)
            need(not path.is_absolute() and '..' not in path.parts and '\\' not in relative, 'source path')
            target = root / relative
            for p in (target, *target.parents):
                need(not p.is_symlink(), 'source symlink refused')
                if p == root:
                    break
            s = target.stat()
            need(stat.S_ISREG(s.st_mode) and s.st_size == pin['bytes'], 'source size/type: ' + relative)
            raw = target.read_bytes()
            need(not raw.startswith(b'version https://git-lfs.github.com/spec/v1\n')
                 and hashlib.sha256(raw).hexdigest() == pin['sha256'], 'source body: ' + relative)
            checked += 1
    return {'status': 'PASS_BLANK_SOURCE_RUN_CARD_ONLY', 'capabilities': 5,
            'manual_saves_required': 1, 'source_inputs_checked': checked,
            'native_result': 'NOT_RUN', 'native_steps_executed': 0,
            'filled_receipt_evaluated': False, 'source_or_save_files_written': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--card', type=Path, default=Path(__file__).with_name('CARD.json'))
    parser.add_argument('--source-root', type=Path, help='Existing source only; no installed/save/log path')
    args = parser.parse_args()
    try:
        s = args.card.lstat()
        need(stat.S_ISREG(s.st_mode) and s.st_size <= 32768, 'regular bounded card file')
        result = check(parse(args.card.read_bytes()), args.source_root)
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(json.dumps({'status': 'REFUSED_SOURCE_CARD', 'reason': str(error), 'native_result': 'NOT_RUN'}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
