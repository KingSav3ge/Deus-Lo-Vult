"""Finalize only the pinned, failed e219 source assembly after case-target repair.

Never copies payloads, installs, executes a game, deletes files or falls back to
donor access. The original failure status/evidence remains unchanged. Fresh
assembly requires canonical receiving-directory spelling in its addition plan;
this finalizer does not weaken the ordinary builder's exact-name tree check.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import types

COPY_COMMIT = 'e2195cd339613d918118ecff9aab596e7573dba7'
WRAPPER_SHA = 'ada85b5f4bc1a6781feb5d410615c9feb327acf8f00b2b2e2f421a09d2d26a31'
SELECTION_SHA = 'bd849dbfbf051e6d1e226da3a313f8b0f54e7b858df4334649814a96c940ad0b'
OLD_PLAN_SHA = '08cadb2ce9222e6b915cfdc0f2c9746e15547191f8ffdfdc3d957f3caca6a182'
NEW_PLAN_SHA = '60fef8c373249565fd5b5e5c885b95b366187a085205c279f8463f468329e3f2'
ATTESTATION_SHA = '1842be096f5520f1ea02e7cc8ffbae18ef86d9a3cc583e1a70bc0ffaf59c844c'
FAILED_STATUS_SHA = '0ba277349887ae406d67d8e30683b50be33ca7d97cd26566581e0dea37385ed8'
MERGE_PROOF_SHA = 'b88b87552eb468a73c1ee169d2272b550881841604fa6dacc3b3c0aac22f95a2'
DIAGNOSIS_SHA = 'e5182f79b83da996991f6f883fa84d6e1673137f4ac49ec403ce136aa1441c82'
CASE_PROOF_SHA = '1628dd0dd8390df910d46d42a74b8b2839030f9caa28ae01d620fdd40355f63b'
FAILED_ERROR = 'Owned/source-image file set differs from complete manifest'
SELECT_REL = 'integration/beta-1180-20261109/beta-selection.json'
PLAN_REL = 'integration/beta-1180-20261109/beta-external-additions.json'
ATTEST_REL = 'integration/beta-1180-20261109/case-target-normalization.json'
FINAL_DIR = 'RETAINED-FINALIZATION-01'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_wrapper(repo):
    path = Path(repo) / 'tools/build_1180_beta_candidate.py'
    # Resolve only after checking every ancestor, as the frozen wrapper does.
    for item in (path.absolute(), *path.absolute().parents):
        if item.exists() or item.is_symlink():
            require(not item.is_symlink() and not (getattr(item.lstat(), 'st_file_attributes', 0) & 0x400),
                    'Wrapper symlink/reparse path forbidden')
    raw = path.read_bytes()
    import hashlib
    require(hashlib.sha256(raw).hexdigest() == WRAPPER_SHA, 'Frozen R4 wrapper differs')
    module = types.ModuleType('retained_beta_frozen_wrapper'); module.__file__ = str(path.resolve())
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module, path.resolve(), raw


def git_blob(repo, relative):
    result = subprocess.run(['git', '-C', str(repo), 'show', COPY_COMMIT + ':' + relative],
                            capture_output=True, env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
    require(result.returncode == 0, 'Pinned original source blob unavailable: ' + relative)
    return result.stdout


def normalized_plan(old, new, attestation, old_raw, new_raw, merger, count=48):
    """Only target spelling may change; provenance and payload pins stay exact."""
    merger.keys(attestation, ('schema', 'old_plan', 'new_plan', 'changes'), 'case attestation')
    require(attestation['schema'] == 'dlva-beta-case-target-normalization/1', 'Wrong case attestation schema')
    require(attestation['old_plan'] == merger.fingerprint(old_raw)
            and attestation['new_plan'] == merger.fingerprint(new_raw), 'Attested plan fingerprints differ')
    for value in (old, new):
        merger.keys(value, ('schema', 'files'), 'external plan')
        require(value['schema'] == 'dlva-beta-external-additions/1' and type(value['files']) is list,
                'Wrong external plan')
    require(len(old['files']) == len(new['files']), 'Addition count changed')
    def index(rows):
        result = {}
        for row in rows:
            merger.keys(row, ('provider', 'source', 'target', 'fingerprint'), 'addition row')
            name = merger.relative_path(row['target'])
            require(name.casefold() not in result, 'Case-aliased addition rows')
            result[name.casefold()] = row
        return result
    before, after = index(old['files']), index(new['files'])
    require(before.keys() == after.keys(), 'Addition target identity changed')
    changes = []
    for key, row in before.items():
        successor = after[key]
        require({k: v for k, v in row.items() if k != 'target'} ==
                {k: v for k, v in successor.items() if k != 'target'},
                'Provider/source/payload changed during spelling repair')
        if row['target'] != successor['target']:
            changes.append({'old_target': row['target'], 'new_target': successor['target']})
    require(type(attestation['changes']) is list and len(changes) == count
            and len(attestation['changes']) == count, 'Exact case-change count required')
    for row in attestation['changes']:
        merger.keys(row, ('old_target', 'new_target'), 'case change')
        require(row['old_target'] != row['new_target']
                and row['old_target'].casefold() == row['new_target'].casefold(), 'Not a case-only target change')
    key = lambda row: (row['old_target'], row['new_target'])
    require(sorted(changes, key=key) == sorted(attestation['changes'], key=key), 'Case-change ledger differs')
    return changes


def source_clean(identity):
    require(type(identity) is dict and set(identity) == {'head', 'status_porcelain'}
            and type(identity['head']) is str and re.fullmatch('[0-9a-f]{40}', identity['head'])
            and type(identity['status_porcelain']) is str and identity['status_porcelain'] == '',
            'A fresh clean source Git identity is required')


def failure_state(value):
    require(value == {'error': FAILED_ERROR, 'foundation_mode': 'source_image',
        'native_activation': 'HELD', 'native_tests': 'UNRUN',
        'source_execution': {'head': COPY_COMMIT, 'status_porcelain': ''},
        'status': 'FAILED_PARTIAL_OUTPUT_RETAINED'}, 'Wrong retained failure state')


def inventory(root, wrapper, merger):
    """Exact names only; explicitly not a payload-byte verification."""
    root = wrapper.plain(root); names = set()
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            p = wrapper.plain(Path(directory) / name); rel = p.relative_to(root).as_posix()
            require(rel.casefold() != 'saves' and not rel.casefold().startswith('saves/'), 'Save path forbidden')
            if p.is_file():
                merger.relative_path(rel)
                require(not rel.casefold().endswith(('.sav', '.cache')) and p.name.casefold() != 'map.rwm',
                        'Runtime cache/save forbidden')
                require(p.suffix.casefold() != '.exe' or rel == wrapper.INERT_EXE, 'Unadmitted executable')
                require(rel != wrapper.RECEIPT, 'A success receipt already exists')
                names.add(rel)
    return names


def diagnosis_matches(diagnosis, changes, old_names, actual_names):
    require(diagnosis.get('expected') == diagnosis.get('actual') == 18821
            and diagnosis.get('success_receipt_present') is False, 'Wrong failed file-set diagnosis')
    pairs = [{'expected': row['old_target'], 'actual': row['new_target']} for row in changes]
    require(sorted(diagnosis['case_only_candidates'], key=lambda x: x['expected']) ==
            sorted(pairs, key=lambda x: x['expected']), 'Diagnosis differs from case-only attestation')
    require(set(diagnosis['missing']) == old_names - actual_names
            and set(diagnosis['extra']) == actual_names - old_names
            and len(diagnosis['missing']) == len(diagnosis['extra']) == 48,
            'Actual names differ from the single recorded case-only failure')


def disjoint_owned(output, protected, wrapper):
    output = wrapper.plain(output); wrapper.no_game_ancestor(output)
    require(output.is_dir() and output.name == '1180-beta-20261109-02', 'Only the named retained output is admitted')
    for root in protected:
        root = wrapper.plain(root)
        require(output != root and root not in output.parents and output not in root.parents,
                'Retained output overlaps input/provider/source')
    require({p.name for p in output.iterdir()} == {'BETA-STATUS.json', 'evidence', 'payload'},
            'Retained outer output contains unexpected entries or a prior finalization')
    require({p.name for p in (output / 'evidence').iterdir()} ==
            {'BASE-BUILD-RECEIPT.json', 'BASE-BUILD-RECEIPT.original.json', 'COMPONENT-MERGE-PROOF.json'},
            'Retained evidence set differs')
    return output


def prepare(args):
    own_path = Path(__file__).absolute(); own_raw = own_path.read_bytes()
    wrapper, wrapper_path, wrapper_raw = load_wrapper(args.repo_root)
    repo = wrapper.plain(args.repo_root); image = wrapper.plain(args.source_image)
    merger, merge_path, merge_raw = wrapper.load_merger(repo / 'tools/merge_1180_beta_components.py')
    base_game = wrapper.plain(args.base_game); projection = wrapper.plain(args.asset_projection)
    require(base_game != projection and base_game not in projection.parents and projection not in base_game.parents,
            'Provider roots must be disjoint')
    wrapper.no_game_ancestor(image)
    run = wrapper.plain(args.failed_run_evidence)
    output = disjoint_owned(args.retained_output, [repo, image, base_game, projection, run,
        Path(__file__).resolve().parent.parent], wrapper)
    readset = {}
    def read(path, pin=None):
        path, raw = merger.checked_read(path)
        require(pin is None or wrapper.digest(raw) == pin, 'Pinned evidence/source differs: ' + str(path))
        readset[path] = raw; return raw
    status_raw = read(output / 'BETA-STATUS.json', FAILED_STATUS_SHA)
    state = merger.parse_json(status_raw); failure_state(state)
    require(not (output / 'payload' / wrapper.RECEIPT).exists(), 'Success receipt must be absent')
    base_raw = read(output / 'evidence/BASE-BUILD-RECEIPT.json', wrapper.SOURCE_IMAGE_RECEIPT_SHA)
    require(read(output / 'evidence/BASE-BUILD-RECEIPT.original.json') == base_raw, 'Original foundation receipt differs')
    require(read(image / wrapper.RECEIPT) == base_raw, 'Current source image is not exact preserved foundation')
    base = wrapper.validate_base_receipt(base_raw, merger, source_image=True)
    command = merger.parse_json(read(run / 'COMMAND.json')); result = merger.parse_json(read(run / 'RESULT.json'))
    require(command['source_commit'] == COPY_COMMIT and command['source_clean'] is True
            and command['orchestrator_sha256'] == WRAPPER_SHA and command['native_execution'] is False,
            'Original copy execution declaration differs')
    require(result['returncode'] == 2 and result['source_after'] == {'head': COPY_COMMIT, 'status': ''}
            and all(result.get(key) == value for key, value in command.items()), 'Original failed execution differs')
    argv = command['command']
    expected_flags = {'--repo-root': repo, '--source-image': image,
        '--selection': repo / SELECT_REL, '--external-additions': repo / PLAN_REL,
        '--base-game': base_game, '--asset-projection': projection, '--output-new': output}
    require(len(argv) == 21 and argv[1] == '-B' and wrapper.plain(argv[2]) == wrapper_path,
            'Original command shape differs')
    for flag, path in expected_flags.items():
        require(argv.count(flag) == 1 and wrapper.plain(argv[argv.index(flag) + 1]) == path,
                'Original command input/output scope differs: ' + flag)
    require(argv[argv.index('--selection-sha256') + 1] == SELECTION_SHA
            and argv[argv.index('--external-additions-sha256') + 1] == OLD_PLAN_SHA,
            'Original command pins differ')
    require(read(run / 'STDOUT.txt') == b'' and read(run / 'STDERR.txt').strip() == FAILED_ERROR.encode(),
            'Original failure diagnostics differ')
    diagnosis = merger.parse_json(read(run / 'FILESET-DIAGNOSIS.json', DIAGNOSIS_SHA))
    require(git_blob(repo, 'tools/build_1180_beta_candidate.py') == wrapper_raw,
            'Original copy tool is not the preserved R4 producer')
    selection_path, components, selected = merger.load_components(repo / SELECT_REL, SELECTION_SHA)
    require(git_blob(repo, SELECT_REL) == selected[selection_path], 'Selection changed since failed copy')
    for component, record in components:
        require(git_blob(repo, str(Path(SELECT_REL).parent / record['path']).replace('\\', '/')) ==
                selected[selection_path.parent / record['path']], 'Component changed since failed copy')
    readset.update(selected)
    old_raw = git_blob(repo, PLAN_REL); require(wrapper.digest(old_raw) == OLD_PLAN_SHA, 'Old additions blob differs')
    new_raw = read(repo / PLAN_REL, NEW_PLAN_SHA)
    attest_raw = read(repo / ATTEST_REL, ATTESTATION_SHA)
    changes = normalized_plan(merger.parse_json(old_raw), merger.parse_json(new_raw),
                              merger.parse_json(attest_raw), old_raw, new_raw, merger)
    case_proof_raw = read(run / 'CASE-ALIAS-REPAIR-PROOF.json', CASE_PROOF_SHA)
    case_proof = merger.parse_json(case_proof_raw)
    require(case_proof.get('schema') == 'dlva-owned-case-repair-proof/1'
            and case_proof.get('base_receipt_sha256') == wrapper.SOURCE_IMAGE_RECEIPT_SHA
            and case_proof.get('checked_files') == 48 and len(case_proof.get('checks', [])) == 48,
            'Original case-repair proof declaration differs')
    old_rows = {row['target']: row for row in merger.parse_json(old_raw)['files']}
    require({(row['old_target'], row['new_target']) for row in case_proof['checks']} ==
            {(row['old_target'], row['new_target']) for row in changes}, 'Case-repair proof aliases differ')
    for row in case_proof['checks']:
        old_row = old_rows[row['old_target']]
        require(row['bytes_unchanged'] is True and all(row[key] == old_row[key]
                for key in ('provider', 'source', 'fingerprint')), 'Case-repair proof payload/provenance differs')
    additions, addition_inputs = wrapper.additions_metadata(repo / PLAN_REL, NEW_PLAN_SHA, base_game, merger, projection)
    readset.update(addition_inputs)
    require(len(additions) == 126, 'Exact126additions required')
    component_targets = wrapper.component_metadata(components, merger)
    wrapper.validate_target_union(base['final_manifest'], component_targets, additions, merger)
    merged, proof = merger.compose(image, components)
    require(len(merged) == 12 and merger.parse_json(read(output / 'evidence/COMPONENT-MERGE-PROOF.json', MERGE_PROOF_SHA)) == proof,
            'Preserved merge proof differs from exact current composition')
    expected = dict(base['final_manifest']); expected.update({n: merger.fingerprint(b) for n, b in merged.items()})
    old_expected = dict(expected)
    for row in merger.parse_json(old_raw)['files']: old_expected[row['target']] = row['fingerprint']
    for row in additions: expected[row['target']] = row['fingerprint']
    require(len(expected) == 18821, 'Complete18821file managed manifest required')
    actual = inventory(output / 'payload', wrapper, merger)
    diagnosis_matches(diagnosis, changes, set(old_expected), actual)
    require(actual == set(expected), 'Normalized manifest still differs from actual exact names')
    builder_path = repo / 'tools/build_current_1180.py'; builder_raw = read(builder_path, wrapper.BUILDER_SHA)
    plan_path = repo / 'profiles/1180-observed/BUILD-INPUTS.json'; plan_raw = read(plan_path)
    require(merger.parse_json(plan_raw)['engine'] == wrapper.ENGINE, 'Exact source-plan engine declaration missing')
    identity = wrapper.source_identity(repo); source_clean(identity)
    readset[wrapper_path] = wrapper_raw; readset[merge_path] = merge_raw
    own_path = wrapper.plain(own_path)
    require(read(own_path) == own_raw, 'Finalizer source changed during preparation')
    return locals()


def make_receipt(c):
    w, m = c['wrapper'], c['merger']; cfg = 'dlva.cfg' in c['merged']
    return {'schema': 'dlva-beta-source-build-receipt/1', 'status': 'SOURCE_CANDIDATE',
        'source_execution': c['identity'], 'executed_tools': {
            'cold_builder': {'path': str(c['builder_path']), 'sha256': w.BUILDER_SHA, 'executed': False},
            'byte_merger': {'path': str(c['merge_path']), 'sha256': w.MERGER_SHA, 'executed': True},
            'orchestrator': {'path': str(c['wrapper_path']), **m.fingerprint(c['wrapper_raw']), 'executed': True,
                             'role': 'imported frozen R4 verifier functions only; build CLI not rerun'},
            'retained_output_finalizer': {'path': str(c['own_path']), **m.fingerprint(c['own_raw']), 'executed': True}},
        'engine': dict(w.ENGINE), 'source_repository_commit': w.PROVENANCE_COMMIT,
        'source_repository_commit_role': 'historical observed-profile provenance; not execution pin',
        'foundation': {'mode': 'verified_admitted_source_image', 'receipt_sha256': w.SOURCE_IMAGE_RECEIPT_SHA,
            'source_image': str(c['image']), 'fresh_original_provider_replay': False,
            'base_receipt': m.fingerprint(c['base_raw']), 'complete_base_binding': w.BASE_BINDING},
        'selection_manifest': m.fingerprint(c['selected'][c['selection_path']]), 'component_merge': c['proof'],
        'external_additions': {'selected': c['additions'], 'provider_roots': {
            'base_game': str(c['base_game']), 'assets_owner_projection': str(c['projection'])},
            'manifests': [{'path': str(c['repo'] / PLAN_REL), **m.fingerprint(c['new_raw'])}]},
        'retained_output_finalization': {'original_copy_execution': c['state']['source_execution'],
            'original_copy_orchestrator_sha256': WRAPPER_SHA, 'original_failed_run_evidence': str(c['run']),
            'original_failure_status': m.fingerprint(c['status_raw']), 'original_error': FAILED_ERROR,
            'original_status_preserved_unchanged': True, 'case_attestation': m.fingerprint(c['attest_raw']),
            'prior_case_repair_proof': m.fingerprint(c['case_proof_raw']),
            'old_additions': m.fingerprint(c['old_raw']), 'new_additions': m.fingerprint(c['new_raw']),
            'case_only_target_changes': c['changes'], 'payload_recopy_or_repair_performed': False},
        'input_scopes': {'named_component_manifests': len(c['selected']), 'external_asset_files': len(c['additions']),
            'foundation_files': w.BASE_BINDING['files'], 'source_plan_engine_declaration': {
                'path': str(c['plan_path']), **m.fingerprint(c['plan_raw'])}, 'global_consumer_inventory': 'NOT_CLAIMED'},
        'controls': 'observed_inert_launcher_with_explicit_candidate_cfg' if cfg else 'observed',
        'derived_controls': {'dlva.cfg': {'component': w.BETA_CFG_ID, 'before': w.CONTROLS['dlva.cfg'],
            'after': w.BETA_CFG_PIN, 'fields': ['mod', 'auto_save'],
            'scope': 'new owned source candidate only; no live/global setting or activation'}} if cfg else {},
        'final_manifest': c['expected'], 'final_manifest_binding': w.binding(c['expected'], m),
        'receipt_excluded_from_manifest': w.RECEIPT, 'inert_declared_executable': {w.INERT_EXE: w.INERT_EXE_PIN},
        'native_tests': 'UNRUN', 'native_activation': 'HELD_NOT_RUNNABLE',
        'native_or_history_or_mechanics_gates_resolved_by_merge': False, 'prior_native_results_transfer': False,
        'complete_final_readback_required': True}


def reread(c):
    w, m = c['wrapper'], c['merger']
    for path, raw in c['readset'].items():
        require(m.checked_read(path)[1] == raw, 'Bounded input changed: ' + str(path))
    require(w.source_identity(c['repo']) == c['identity'], 'Source identity/status changed')


def verify_payloads(c, receipt_present):
    w, m = c['wrapper'], c['merger']
    w.verify_tree(c['image'], c['base']['final_manifest'], m)
    w.verify_additions(c['additions'], c['base_game'], c['projection'])
    w.verify_tree(c['output'] / 'payload', c['expected'], m, receipt_present=receipt_present)
    reread(c)


def finalize(args):
    c = prepare(args); w, m = c['wrapper'], c['merger']
    if args.metadata_only:
        return {'status': 'METADATA_AND_NAMED_COMPONENT_PROOF_ONLY', 'payloads_verified': False,
                'files': len(c['expected']), 'case_target_changes': len(c['changes']), 'writes': 0,
                'source_execution': c['identity'], 'original_copy_execution': c['state']['source_execution'],
                'selection_sha256': SELECTION_SHA, 'normalized_plan_sha256': NEW_PLAN_SHA,
                'expected_final_manifest_binding': w.binding(c['expected'], m),
                'named_component_payloads_verified': True, 'full_source_provider_or_output_bytes_verified': False,
                'native_tests': 'UNRUN', 'native_activation': 'HELD'}
    # No mutation until complete source-image/provider/retained-payload readback.
    verify_payloads(c, receipt_present=False)
    evidence = c['output'] / 'evidence' / FINAL_DIR; evidence.mkdir()
    state_path = evidence / 'FINALIZATION-STATUS.json'; success = c['output'] / 'payload' / w.RECEIPT
    state = {'status': 'IN_PROGRESS_SOURCE_ONLY_FINALIZATION', 'source_execution': c['identity'],
             'original_copy_execution': c['state']['source_execution'], 'native_tests': 'UNRUN', 'native_activation': 'HELD'}
    try:
        w.checked_write(state_path, w.json_bytes(state), m)
        w.checked_write(evidence / 'ORIGINAL-FAILED-STATUS.json', c['status_raw'], m)
        receipt = make_receipt(c); serialized = w.json_bytes(receipt)
        pending = evidence / 'BETA-BUILD-RECEIPT.pending.json'
        w.checked_write(pending, serialized, m)
        verify_payloads(c, receipt_present=False)
        require(not success.exists(), 'A success receipt appeared during finalization')
        pending.rename(success)
        m.verify_written(success, serialized, 'Final retained beta receipt')
        verify_payloads(c, receipt_present=True)
        m.verify_written(success, serialized, 'Final retained beta receipt after all late checks')
        state.update(status='PASS_SOURCE_ONLY', beta_receipt_sha256=w.digest(serialized),
                     final_manifest_binding=receipt['final_manifest_binding'])
        w.checked_write(state_path, w.json_bytes(state), m, exclusive=False)
        return {'status': state['status'], 'files': len(c['expected']), 'receipt_sha256': w.digest(serialized),
                'output': str(success.parent), 'native_tests': 'UNRUN', 'native_activation': 'HELD_NOT_RUNNABLE'}
    except Exception as error:
        if success.exists(): success.rename(evidence / 'FAILED-BUILD-RECEIPT.json')
        state.update(status='FAILED_PARTIAL_OUTPUT_RETAINED', error=str(error))
        w.checked_write(state_path, w.json_bytes(state), m, exclusive=False)
        raise


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('repo-root', 'source-image', 'retained-output', 'failed-run-evidence', 'base-game', 'asset-projection'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--metadata-only', action='store_true')
    return p


def main(argv=None):
    try: result = finalize(parser().parse_args(argv))
    except (OSError, ValueError, KeyError, TypeError) as error: parser().exit(2, str(error) + '\n')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__': main()
