"""Assemble a new inert 1180 beta source from a pinned foundation and components.

No installation, native launch, control override, plan override or automatic
fallback is provided. Source-image assembly is distinct from donor cold replay.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import types

BUILDER_SHA = '0c0cc544fad8ba267d586f7b547ae12ee068b803f036f61fe71c1f3913dc72a2'
MERGER_SHA = '8a9fcd91a55a0abcde33881f6c813a6e37d679d3cbf367e959c3245149628716'
BASE_BINDING = {'files': 18694, 'bytes': 5994291291,
                'sha256': '208ad30962daae7bac07df967839df2028d911d4a4cb37301d7014a3f6da9d62'}
SOURCE_IMAGE_RECEIPT_SHA = 'f68466a898a38039d4e1220da4d51bda02cf48c539fc5b8e79590c99836cb4cb'
PROVENANCE_COMMIT = '60d5ff5c4ebddfc9ae97b0ae175149ee7f60b0d4'
ENGINE = {'path': 'M2EX.exe', 'bytes': 43486720,
          'sha256': '4a4e204658a80067be9af737e4357a67b9109dc284f0c8df78acc12163cd408d'}
RECEIPT = 'BUILD-RECEIPT.json'
CONTROLS = {
    'Launch-DLVA.cmd': {'bytes': 176, 'sha256': '3832131a21c362f74917df8e4b1aa48f5c4efe38e10c97e642c48ab27b7f9cc5'},
    'dlva.cfg': {'bytes': 275, 'sha256': '4ae50539b1129a7de306f8760f54d8f3e91334eacc1b56699bd76ce584f65a2c'},
    'Verify-DLVA.ps1': {'bytes': 489, 'sha256': '9416273084af14487573e79ca94e14b8bdd5e70008572882bc901d48844f52fc'}}
INERT_EXE = 'data/text/name_verifier.exe'
INERT_EXE_PIN = {'bytes': 34495, 'sha256': '7b0cb6c292bfb325b0aa582a5c590e100d77b768aeed57fbf06b1312dfc3efd2'}
BETA_CFG_ID = 'beta-local-routing-and-autosave'
BETA_CFG_PIN = {'bytes': 288, 'sha256': 'd961bb9e63abb4f41fb57714614a2ce5d53a2aee6710aaf24a2c620656a7cc71'}
BETA_CFG_SPANS = [
    {'offset': 47, 'old_hex': b'mods/DLVA_R9_RuntimeTest'.hex(),
     'new_hex': b'mods/Deus_Lo_Vult_Ascendance_Beta_1180'.hex()},
    {'offset': 233, 'old_hex': b'false'.hex(), 'new_hex': b'true'.hex()}]
ASSET_EXTENSIONS = {'.cas', '.dds', '.tga', '.texture', '.mesh', '.spr', '.wav', '.mp3', '.ogg', '.bik', '.wmv'}
CODE_EXTENSIONS = {'.exe', '.dll', '.com', '.cmd', '.bat', '.ps1', '.py', '.sh'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def plain(path):
    path = Path(path).absolute()
    for item in (path, *path.parents):
        if item.exists() or item.is_symlink():
            info = item.lstat()
            require(not stat.S_ISLNK(info.st_mode) and not (getattr(info, 'st_file_attributes', 0) & 0x400),
                    'Symlink/junction/reparse path is not admitted: ' + str(item))
    return path.resolve()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fingerprint_file(path):
    path = plain(path)
    require(path.is_file(), 'Required regular file absent: ' + str(path))
    h, size = hashlib.sha256(), 0
    with path.open('rb') as stream:
        first = stream.read(1048576)
        require(not first.removeprefix(b'\xef\xbb\xbf').startswith(
            b'version https://git-lfs.github.com/spec/v1'), 'LFS pointer is not payload')
        for block in (first,):
            h.update(block); size += len(block)
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block); size += len(block)
    return {'bytes': size, 'sha256': h.hexdigest()}


def load_merger(path):
    path = plain(path)
    raw = path.read_bytes()
    require(digest(raw) == MERGER_SHA, 'Reviewed merge tool hash differs')
    module = types.ModuleType('dlva_beta_byte_merger')
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module, path, raw


def no_game_ancestor(path):
    path = plain(path)
    require(not any((parent / name).is_file() for parent in (path, *path.parents)
                    for name in ('M2EX.exe', 'medieval2.exe')),
            'Named game-installation ancestry is forbidden')


def binding(manifest, merger):
    require(type(manifest) is dict and manifest, 'Complete base manifest required')
    result, seen = {}, set()
    for name, value in manifest.items():
        merger.relative_path(name)
        merger.checked_fingerprint(value)
        require(name.casefold() not in seen, 'Case-aliased manifest target')
        seen.add(name.casefold()); result[name] = value
    encoded = json.dumps(result, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return {'files': len(result), 'bytes': sum(row['bytes'] for row in result.values()), 'sha256': digest(encoded)}


def validate_base_receipt(raw, merger, source_image=False):
    if source_image:
        require(digest(raw) == SOURCE_IMAGE_RECEIPT_SHA, 'Source-image receipt differs from admitted f68466')
    receipt = merger.parse_json(raw)
    require(receipt.get('schema') == 'dlva-current-1180-build-receipt/1', 'Wrong foundation receipt schema')
    require(receipt.get('engine') == ENGINE, 'Exact foundation engine declaration is required')
    require(binding(receipt.get('final_manifest'), merger) == BASE_BINDING,
            'Complete optimized foundation manifest binding differs')
    require(receipt.get('source_repository_commit') == PROVENANCE_COMMIT,
            'Historical foundation provenance differs')
    require(receipt.get('controls') == 'observed' and receipt.get('derived_controls') == {}
            and receipt.get('native_tests') == 'UNRUN' and receipt.get('native_activation') == 'HELD',
            'Inert observed foundation is required')
    for field, selected in [('repairs', ['host5', 'ireland-model-case']),
                            ('terrain', ['etna', 'eryri']), ('map_components', ['ometepe-rincon']),
                            ('region_optimization', ['americas']), ('site_repairs', [])]:
        require(receipt.get(field, {}).get('selected') == selected, 'Foundation selection differs: ' + field)
    require(receipt.get('saved_user_edits', {}).get('selected') is False,
            'Saved-user foundation must remain unselected')
    for name, pin in CONTROLS.items():
        require(receipt['final_manifest'].get(name) == pin, 'Observed control fingerprint differs')
    require(receipt['final_manifest'].get(INERT_EXE) == INERT_EXE_PIN,
            'Declared inert name_verifier executable fingerprint differs')
    return receipt


def verify_tree(root, manifest, merger, receipt_present=True):
    root = plain(root)
    actual = set()
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            path = Path(directory) / name
            plain(path)
            rel = path.relative_to(root).as_posix()
            require(rel.casefold() != 'saves' and not rel.casefold().startswith('saves/'),
                    'Save directories are not source input')
            if path.is_file():
                merger.relative_path(rel)
                if receipt_present and rel == RECEIPT:
                    continue
                require(not rel.casefold().startswith('saves/') and not rel.casefold().endswith(
                    ('.sav', '.cache')) and Path(rel).name.casefold() != 'map.rwm',
                    'Cache/save data is not source input')
                require(Path(rel).suffix.casefold() != '.exe' or rel == INERT_EXE,
                        'Unadmitted executable in source payload')
                actual.add(rel)
    require(actual == set(manifest), 'Owned/source-image file set differs from complete manifest')
    for name, pin in manifest.items():
        require(fingerprint_file(root / name) == pin, 'Payload fingerprint differs: ' + name)


def protected_target(name):
    folded = name.casefold()
    require(folded not in {RECEIPT.casefold(), *(key.casefold() for key in CONTROLS)}
            and not folded.startswith(('saves/', 'preferences/'))
            and not folded.endswith(('.sav', '.cache')) and Path(name).name.casefold() != 'map.rwm'
            and Path(name).suffix.casefold() not in CODE_EXTENSIONS,
            'Components cannot amend controls, executable/code, receipt or runtime output: ' + name)


def component_metadata(components, merger):
    targets = {}
    for component, _ in components:
        for row in component['targets']:
            merger.keys(row, ('path', 'before', 'after', 'spans'), 'target')
            name = merger.relative_path(row['path'])
            if name == 'dlva.cfg':
                require(component['id'] == BETA_CFG_ID and len(component['targets']) == 1
                        and row['before'] == CONTROLS['dlva.cfg'] and row['after'] == BETA_CFG_PIN
                        and row['spans'] == BETA_CFG_SPANS,
                        'Only the exact reviewed owned-candidate cfg amendment is admitted')
            else:
                protected_target(name)
            if row['before'] is not None:
                merger.checked_fingerprint(row['before'])
            merger.checked_fingerprint(row['after'])
            require(type(row['spans']) is list and row['spans'], 'Nonempty component spans required')
            size = row['before']['bytes'] if row['before'] is not None else 0
            for value in row['spans']:
                offset, old, _ = merger.span(value)
                require(offset + len(old) <= size, 'Declared component span exceeds baseline')
            if name in targets:
                require(targets[name] == row['before'], 'Components declare different original baselines')
            targets[name] = row['before']
    return targets


def addition_provider(provider, base_game, asset_projection):
    if provider == 'base_game':
        require(base_game is not None, 'Explicit --base-game root required for base_game additions')
        root = plain(base_game)
    elif provider == 'assets_owner_projection':
        require(asset_projection is not None, 'Explicit --asset-projection root required for owner additions')
        root = plain(asset_projection)
    else:
        raise ValueError('Undeclared external asset provider: ' + str(provider))
    require(root.is_dir(), 'Selected external asset provider root must exist')
    return root


def additions_metadata(path, expected_sha, base_game, merger, asset_projection=None):
    require((path is None) == (expected_sha is None), 'Additions path and pin must be supplied together')
    if path is None:
        return [], {}
    path, raw = merger.checked_read(path)
    require(digest(raw) == expected_sha, 'External-additions manifest hash differs')
    value = merger.parse_json(raw)
    merger.keys(value, ('schema', 'files'), 'external additions')
    require(value['schema'] == 'dlva-beta-external-additions/1' and type(value['files']) is list,
            'Wrong external-additions schema')
    rows, seen = [], set()
    for row in value['files']:
        merger.keys(row, ('provider', 'source', 'target', 'fingerprint'), 'external addition')
        addition_provider(row['provider'], base_game, asset_projection)
        source, target = merger.relative_path(row['source']), merger.relative_path(row['target'])
        require((row['provider'] != 'base_game' or source.startswith('data/')) and target.startswith('data/')
                and Path(source).suffix.casefold() in ASSET_EXTENSIONS
                and Path(target).suffix.casefold() in ASSET_EXTENSIONS,
                'External additions must be finite reviewed data assets, not code/definitions')
        protected_target(target); merger.checked_fingerprint(row['fingerprint'])
        require(target.casefold() not in seen, 'Duplicate/case-aliased external target')
        seen.add(target.casefold()); rows.append(dict(row))
    return sorted(rows, key=lambda row: row['target']), {path: raw}


def validate_target_union(manifest, component_targets, additions, merger):
    names = {name.casefold(): name for name in manifest}
    for name, before in component_targets.items():
        require(name.casefold() not in names or names[name.casefold()] == name,
                'Component target aliases a foundation filename')
        require((name not in manifest and before is None)
                or (name in manifest and before == manifest[name]),
                'Component baseline declaration differs from complete foundation: ' + name)
        names[name.casefold()] = name
    for row in additions:
        name = row['target']
        require(name.casefold() not in names, 'External addition must be absent from base and byte components: ' + name)
        names[name.casefold()] = name
    for name in names:
        parts = name.split('/')
        require(all('/'.join(parts[:index]) not in names for index in range(1, len(parts))),
                'Target file/directory prefix collision')


def verify_additions(rows, base_game, asset_projection=None):
    for row in rows:
        root = addition_provider(row['provider'], base_game, asset_projection)
        require(fingerprint_file(root / row['source']) == row['fingerprint'],
                'External asset fingerprint differs: ' + row['source'])


def source_identity(repo):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    def git(*args):
        result = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True, env=env)
        require(result.returncode == 0, 'Cannot read selected source Git identity: ' + result.stderr)
        return result.stdout.strip()
    return {'head': git('rev-parse', 'HEAD'), 'status_porcelain': git('status', '--porcelain=v1', '--untracked-files=all')}


def cold_command(repo, donor, output):
    return [sys.executable, '-B', str(repo / 'tools/build_current_1180.py'), '--repo-root', str(repo),
            '--donor-backup', str(donor), '--repair', 'host5', '--repair', 'ireland-model-case',
            '--terrain', 'etna', '--terrain', 'eryri', '--map-component', 'ometepe-rincon',
            '--region-optimization', 'americas', '--controls', 'observed', '--output-new', str(output)]


def checked_write(path, raw, merger, exclusive=True):
    with path.open('xb' if exclusive else 'wb') as stream:
        stream.write(raw)
    merger.verify_written(path, raw, 'Owned output')


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode('utf-8')


def copy_pinned(source, target, pin):
    source, target = plain(source), plain(target)
    require(fingerprint_file(source) == pin, 'Copy source changed before emission')
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as reader, target.open('xb') as writer:
        for block in iter(lambda: reader.read(1048576), b''):
            writer.write(block)
    require(fingerprint_file(target) == pin and fingerprint_file(source) == pin,
            'Copied payload/source readback differs')


def run_cold(command, repo, evidence):
    with (evidence / 'COLD-BUILD.stdout.txt').open('xb') as stdout, (evidence / 'COLD-BUILD.stderr.txt').open('xb') as stderr:
        result = subprocess.run(command, cwd=repo, stdout=stdout, stderr=stderr)
    require(result.returncode == 0, 'Pinned donor cold builder failed; partial output retained; no fallback')


def build(args):
    repo = plain(args.repo_root)
    merger, merge_path, merge_raw = load_merger(args.merge_tool or repo / 'tools/merge_1180_beta_components.py')
    require((args.source_image is None) != (args.donor_backup is None),
            'Choose exactly one explicit foundation: --source-image or --donor-backup')
    foundation = plain(args.source_image or args.donor_backup)
    protected = [repo, foundation, merge_path.parent.parent, Path(__file__).resolve().parent.parent,
                 Path(args.selection).absolute().parent]
    if args.base_game is not None:
        args.base_game = plain(args.base_game); protected.append(args.base_game)
    if args.asset_projection is not None:
        args.asset_projection = plain(args.asset_projection); protected.append(args.asset_projection)
        if args.base_game is not None:
            require(args.asset_projection != args.base_game and args.asset_projection not in args.base_game.parents
                    and args.base_game not in args.asset_projection.parents,
                    'Owner projection and base_game roots must be disjoint; provenance cannot be relabelled')
    if args.external_additions is not None:
        protected.append(Path(args.external_additions).absolute().parent)
    require(args.metadata_only == (args.output_new is None),
            'Use --metadata-only without output, or explicit --output-new for assembly')
    output = None if args.metadata_only else merger.output_guard(args.output_new, protected)
    require(repo.is_dir() and foundation.is_dir(), 'Existing source/foundation directory required')
    if args.source_image is not None:
        no_game_ancestor(foundation)
    builder = plain(repo / 'tools/build_current_1180.py'); builder_raw = builder.read_bytes()
    orchestrator_raw = Path(__file__).read_bytes()
    require(digest(builder_raw) == BUILDER_SHA, 'Pinned current1180 builder hash differs')
    # Cold replay emits a receipt only after output exists, so also check its
    # fixed source-plan declaration before either foundation mode can write.
    plan_path, plan_raw = merger.checked_read(repo / 'profiles/1180-observed/BUILD-INPUTS.json')
    require(merger.parse_json(plan_raw).get('engine') == ENGINE,
            'Exact source-plan engine declaration is required before output')
    selection_path, components, component_inputs = merger.load_components(args.selection, args.selection_sha256)
    component_targets = component_metadata(components, merger)
    additions, addition_inputs = additions_metadata(args.external_additions, args.external_additions_sha256,
                                                   args.base_game, merger, args.asset_projection)
    inputs = {**component_inputs, **addition_inputs}
    image_raw, image_receipt = None, None
    if args.source_image is not None:
        image_raw = merger.checked_read(foundation / RECEIPT)[1]
        image_receipt = validate_base_receipt(image_raw, merger, source_image=True)
        validate_target_union(image_receipt['final_manifest'], component_targets, additions, merger)
    if args.metadata_only:
        return {'status': 'METADATA_ONLY_NOT_PAYLOAD_VERIFIED', 'payloads_verified': False,
                'source_image_receipt_metadata_verified': image_receipt is not None,
                'builder_sha256': BUILDER_SHA, 'merger_sha256': MERGER_SHA,
                'engine_declaration_verified': True,
                'component_targets': len(component_targets), 'external_additions': len(additions),
                'explicit_owned_candidate_cfg': 'dlva.cfg' in component_targets,
                'writes': 0, 'native_tests': 'UNRUN', 'native_activation': 'HELD'}
    # All external asset bytes and, for image mode, every foundation byte are
    # checked before even the outer output directory is created.
    verify_additions(additions, args.base_game, args.asset_projection)
    if image_receipt is not None:
        verify_tree(foundation, image_receipt['final_manifest'], merger)
    identity = source_identity(repo)
    output.mkdir(); evidence = output / 'evidence'; evidence.mkdir()
    state_path = output / 'BETA-STATUS.json'
    state = {'status': 'IN_PROGRESS', 'foundation_mode': 'source_image' if image_receipt else 'original_donor_cold',
             'source_execution': identity, 'native_tests': 'UNRUN', 'native_activation': 'HELD'}
    checked_write(state_path, json_bytes(state), merger)
    payload_root = output / 'payload'
    success_receipt = payload_root / RECEIPT
    try:
        if image_receipt is not None:
            payload_root.mkdir()
            for name, pin in image_receipt['final_manifest'].items():
                copy_pinned(foundation / name, payload_root / name, pin)
            checked_write(success_receipt, image_raw, merger)
            base_raw = image_raw
            foundation_evidence = {'mode': 'verified_admitted_source_image', 'receipt_sha256': digest(image_raw),
                'source_image': str(foundation), 'fresh_original_provider_replay': False,
                'original_provider_cold_replay': 'NOT_RUN_ACCESS_BLOCKED_ROUTE_NOT_RETRIED'}
        else:
            command = cold_command(repo, foundation, payload_root)
            run_cold(command, repo, evidence)
            base_raw = merger.checked_read(success_receipt)[1]
            foundation_evidence = {'mode': 'fresh_pinned_original_donor_cold_replay', 'command': command,
                                   'fresh_original_provider_replay': True}
        base_receipt = validate_base_receipt(base_raw, merger)
        base_manifest = base_receipt['final_manifest']
        verify_tree(payload_root, base_manifest, merger)
        validate_target_union(base_manifest, component_targets, additions, merger)
        merged, merge_report = merger.compose(payload_root, components)
        merger.verify_inputs(payload_root, merge_report, inputs)
        # Preserve and remove the old success-named receipt BEFORE amendments.
        checked_write(evidence / 'BASE-BUILD-RECEIPT.json', base_raw, merger)
        success_receipt.rename(evidence / 'BASE-BUILD-RECEIPT.original.json')
        require(not success_receipt.exists(), 'Old foundation receipt remains under changed payload')
        final_manifest = dict(base_manifest)
        for name, raw in merged.items():
            target = plain(payload_root / name)
            target.parent.mkdir(parents=True, exist_ok=True)
            checked_write(target, raw, merger, exclusive=merge_report['targets'][name]['before'] is None)
            final_manifest[name] = merger.fingerprint(raw)
        for row in additions:
            target = plain(payload_root / row['target'])
            require(not target.exists(), 'External addition target already exists')
            provider = addition_provider(row['provider'], args.base_game, args.asset_projection)
            copy_pinned(provider / row['source'], target, row['fingerprint'])
            final_manifest[row['target']] = row['fingerprint']
        selected_cfg = 'dlva.cfg' in merged
        expected_controls = dict(CONTROLS)
        if selected_cfg:
            expected_controls['dlva.cfg'] = BETA_CFG_PIN
        for name, pin in expected_controls.items():
            require(final_manifest.get(name) == pin, 'Observed inert control changed')
        checked_write(evidence / 'COMPONENT-MERGE-PROOF.json', json_bytes(merge_report), merger)
        verify_tree(payload_root, final_manifest, merger, receipt_present=False)
        receipt = {'schema': 'dlva-beta-source-build-receipt/1', 'status': 'SOURCE_CANDIDATE',
            'source_execution': identity, 'executed_tools': {
                'cold_builder': {'path': str(builder), 'sha256': BUILDER_SHA, 'executed': image_receipt is None},
                'byte_merger': {'path': str(merge_path), 'sha256': MERGER_SHA, 'executed': True},
                'orchestrator': {'path': str(Path(__file__).resolve()),
                                 **merger.fingerprint(orchestrator_raw), 'executed': True}},
            'engine': dict(base_receipt['engine']),
            'source_repository_commit': PROVENANCE_COMMIT,
            'source_repository_commit_role': 'historical observed-profile provenance; not execution pin',
            'foundation': {**foundation_evidence, 'base_receipt': merger.fingerprint(base_raw),
                           'complete_base_binding': BASE_BINDING},
            'selection_manifest': merger.fingerprint(component_inputs[selection_path]),
            'component_merge': merge_report,
            'external_additions': {'selected': additions,
                'provider_roots': {provider: str(addition_provider(provider, args.base_game, args.asset_projection))
                                   for provider in sorted({row['provider'] for row in additions})},
                'manifests': [{'path': str(path), **merger.fingerprint(raw)} for path, raw in addition_inputs.items()]},
            'input_scopes': {'named_component_manifests': len(component_inputs),
                'external_asset_files': len(additions), 'foundation_files': BASE_BINDING['files'],
                'source_plan_engine_declaration': {'path': str(plan_path), **merger.fingerprint(plan_raw)},
                'global_consumer_inventory': 'NOT_CLAIMED'},
            'controls': 'observed_inert_launcher_with_explicit_candidate_cfg' if selected_cfg else 'observed',
            'derived_controls': {'dlva.cfg': {'component': BETA_CFG_ID, 'before': CONTROLS['dlva.cfg'],
                'after': BETA_CFG_PIN, 'fields': ['mod', 'auto_save'],
                'scope': 'new owned source candidate only; no live/global setting or activation'}} if selected_cfg else {},
            'final_manifest': final_manifest,
            'final_manifest_binding': binding(final_manifest, merger), 'receipt_excluded_from_manifest': RECEIPT,
            'inert_declared_executable': {INERT_EXE: INERT_EXE_PIN},
            'native_tests': 'UNRUN', 'native_activation': 'HELD_NOT_RUNNABLE',
            'native_or_history_or_mechanics_gates_resolved_by_merge': False,
            'prior_native_results_transfer': False, 'complete_final_readback_required': True}
        serialized = json_bytes(receipt)
        pending = evidence / 'BETA-BUILD-RECEIPT.pending.json'
        checked_write(pending, serialized, merger)
        require(not success_receipt.exists(), 'Beta receipt target unexpectedly exists')
        pending.rename(success_receipt)
        merger.verify_written(success_receipt, serialized, 'Published beta receipt')
        for path, raw in inputs.items():
            require(merger.checked_read(path)[1] == raw, 'Selected input manifest changed')
        verify_additions(additions, args.base_game, args.asset_projection)
        if image_receipt is not None:
            require(merger.checked_read(foundation / RECEIPT)[1] == image_raw, 'Source-image receipt changed')
            verify_tree(foundation, image_receipt['final_manifest'], merger)
        require(builder.read_bytes() == builder_raw and merge_path.read_bytes() == merge_raw
                and merger.checked_read(plan_path)[1] == plan_raw
                and Path(__file__).read_bytes() == orchestrator_raw,
                'Pinned producer changed during assembly')
        require(source_identity(repo) == identity, 'Source Git identity/status changed during assembly')
        # Keep the final complete payload readback and serialized receipt check
        # after potentially long source/provider checks, directly before success.
        verify_tree(payload_root, final_manifest, merger)
        merger.verify_written(success_receipt, serialized, 'Final beta receipt')
        state.update(status='PASS_SOURCE_ONLY', final_manifest_binding=receipt['final_manifest_binding'],
                     beta_receipt_sha256=digest(serialized))
        checked_write(state_path, json_bytes(state), merger, exclusive=False)
        return {'status': state['status'], 'output': str(payload_root),
                'foundation_mode': state['foundation_mode'], 'files': len(final_manifest),
                'receipt_sha256': digest(serialized), 'native_tests': 'UNRUN', 'native_activation': 'HELD_NOT_RUNNABLE'}
    except Exception as error:
        if success_receipt.exists():
            success_receipt.rename(evidence / 'FAILED-BUILD-RECEIPT.json')
        state.update(status='FAILED_PARTIAL_OUTPUT_RETAINED', error=str(error))
        checked_write(state_path, json_bytes(state), merger, exclusive=False)
        raise


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument('--repo-root', type=Path, default=Path(__file__).resolve().parents[1])
    foundation = result.add_mutually_exclusive_group(required=True)
    foundation.add_argument('--donor-backup', type=Path)
    foundation.add_argument('--source-image', type=Path)
    result.add_argument('--merge-tool', type=Path)
    result.add_argument('--selection', type=Path, required=True)
    result.add_argument('--selection-sha256', required=True)
    result.add_argument('--external-additions', type=Path)
    result.add_argument('--external-additions-sha256')
    result.add_argument('--base-game', type=Path)
    result.add_argument('--asset-projection', type=Path)
    result.add_argument('--output-new', type=Path)
    result.add_argument('--metadata-only', action='store_true')
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        report = build(args)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser().exit(2, str(error) + '\n')
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
