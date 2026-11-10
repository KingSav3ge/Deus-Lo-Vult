"""Seal sparse source controls and verify/apply two-file owned native controls.

No game launch, native-pass claim, original donor access, automatic rollback or
cleanup is provided. Applying is a separate explicit command for the native owner.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import types

WRAPPER_SHA = 'ada85b5f4bc1a6781feb5d410615c9feb327acf8f00b2b2e2f421a09d2d26a31'
BASE_RECEIPT_SHA = '43e5d4bfdebe4144a548d263720e0b979d804b6b2019394d9fe8e94925a0b636'
BASE_COMMIT = '2f287d324a455876760006fe8d8129aafbcfe2c6'
BASE_BINDING = {'files': 18821, 'bytes': 6005942389,
    'sha256': '48badff92e563bb89aea0820242518cabbfdf7cdd9eea070da47dd99ea4fe902'}
SCRIPT = 'data/world/maps/campaign/imperial_campaign/campaign_script.txt'
SCENE = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
ALLOWED = {SCRIPT, SCENE}
SCRIPT_B = {'bytes': 233, 'sha256': 'e1e854e593fc86aabd5d4a5e00684d2822fc85f160959c509c82866a5a969246'}
SCRIPT_L = {'bytes': 248, 'sha256': '0cf5d28b995ddb9e62d11459e161c006074488989806919629e05d735eb0756a'}
SCENE_B = {'bytes': 333328, 'sha256': '35e52e731c31eface02a91ae8944e45247538bc415b7cb1350c4055e4959721d'}
PLAN = 'CONTROL-PLAN.json'
APPLIED_SCHEMA = 'dlva-native-control-applied-receipt/1'
RUNTIME = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180')
ASSET_MANIFEST_SHA = 'e9ca6bd9e0073a4cfcbb99cbb19b2480a746dfc8023cb3ba7b4429487675f5bf'
# Exactly the reviewed English Peasants info image plus the preserved London26.
ENGLAND_ASSET_MANIFEST_SHA = '4ed08b3dae618d7544a67c90dda334dd93ab0b9397ec170e1e45df626790e5ba'
ENGLAND_ASSET_SCHEMA = 'dlva-england-starter-finite-C-source-projection/1'
LONDON_ASSET_ROWS_SHA = '996b92f4bf3bba5c18e624b85087ad9c5cf7034897de4c57349cbb07918a4576'
PEASANTS_INFO = 'data/ui/unit_info/england/peasants_info.tga'
PEASANTS_INFO_PIN = {'bytes': 213964,
    'sha256': 'ff06c83c63b3399d0f96ab006bebe3115012c99c41da39e0d5e1025741e02a33'}
# Exactly the independently reviewed union; provider metadata is never a read route.
BROADER_ASSET_SCHEMA = 'dlva-broader-military-finite-C-source-projection/1'
BROADER_ASSET_PROFILE = {
    'sha256': '431a73436b77cf3503393d6db4bd14abdb0230b61752f744ce0de59a7d0b5095',
    'files': 130, 'bytes': 12490548,
    'suffixes': {'.mesh': 31, '.spr': 25, '.texture': 50, '.tga': 24},
    'rows_sha256': 'af1b94da8b8961c8f6a1ef6ce6dacf10959937cc4e13a00c4b4711c4794c1558',
}
ENGLAND_ASSET_ROWS_SHA = '4d2d1715b161e3fa913f344b0449f9db73db59b4eb971b94b25cf3b1bc8230ec'
ENGLAND_ASSET_TARGETS = ('data/ui/unit_info/england/peasants_info.tga', 'data/ui/unit_info/england/spear_militia_info.tga', 'data/ui/unit_info/england/town_militia_info.tga', 'data/unit_models/_units/en_lmail_hmail/town_militia_ug2_lod0.mesh', 'data/unit_models/_units/en_lmail_hmail/town_militia_ug2_lod1.mesh', 'data/unit_models/_units/en_lmail_hmail/town_militia_ug2_lod2.mesh', 'data/unit_models/_units/en_lmail_hmail/town_militia_ug2_lod3.mesh', 'data/unit_models/_units/en_peasant_padded/town_militia_lod0.mesh', 'data/unit_models/_units/en_peasant_padded/town_militia_lod1.mesh', 'data/unit_models/_units/en_peasant_padded/town_militia_lod2.mesh', 'data/unit_models/_units/en_peasant_padded/town_militia_lod3.mesh', 'data/unit_models/_units/en_peasant_padded/town_militia_ug1_lod0.mesh', 'data/unit_models/_units/en_peasant_padded/town_militia_ug1_lod1.mesh', 'data/unit_models/_units/en_peasant_padded/town_militia_ug1_lod2.mesh', 'data/unit_models/_units/en_peasant_padded/town_militia_ug1_lod3.mesh', 'data/unit_sprites/england_Dummy_EN_Spearmen_sprite.spr', 'data/unit_sprites/england_Dummy_EN_Spearmen_sprite_000.texture', 'data/unit_sprites/england_Dummy_EN_Spearmen_sprite_001.texture', 'data/unit_sprites/england_Dummy_EN_Spearmen_ug1_sprite.spr', 'data/unit_sprites/england_Dummy_EN_Spearmen_ug1_sprite_000.texture', 'data/unit_sprites/england_Dummy_EN_Spearmen_ug1_sprite_001.texture', 'data/unit_sprites/england_Dummy_EN_Spearmen_ug2_sprite.spr', 'data/unit_sprites/england_Dummy_EN_Spearmen_ug2_sprite_000.texture', 'data/unit_sprites/england_Dummy_EN_Spearmen_ug2_sprite_001.texture', 'data/unit_sprites/england_Dummy_EN_Spearmen_ug3_sprite.spr', 'data/unit_sprites/england_Dummy_EN_Spearmen_ug3_sprite_000.texture', 'data/unit_sprites/england_Dummy_EN_Spearmen_ug3_sprite_001.texture')
CORE_VALIDATOR_SHA = '8bc56101712bb1e774e495e8348bce4e922c72c59b73126b4e08125e3e4da587'
CONTROL_SETTLEMENT_COUNT = 1613


def require(ok, message):
    if not ok: raise ValueError(message)


def fp(raw): return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
def encode(value): return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def tools(repo):
    path = Path(repo).absolute() / 'tools/build_1180_beta_candidate.py'
    for item in (path, *path.parents):
        if item.exists() or item.is_symlink():
            require(not item.is_symlink() and not (getattr(item.lstat(), 'st_file_attributes', 0) & 0x400),
                    'Tool/source link or reparse point forbidden')
    raw = path.read_bytes(); require(fp(raw)['sha256'] == WRAPPER_SHA, 'Frozen source helper differs')
    w = types.ModuleType('control_source_verifier'); w.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), w.__dict__)
    m, merge_path, merge_raw = w.load_merger(Path(repo) / 'tools/merge_1180_beta_components.py')
    # The portable startup-rank guard travels with this producer, while the
    # frozen source wrapper remains rooted at the selected repository.
    core_path, core_raw = m.checked_read(Path(__file__).absolute().with_name('validate_settlement_cores.py'))
    require(fp(core_raw)['sha256'] == CORE_VALIDATOR_SHA, 'Pinned settlement core validator differs')
    core = types.ModuleType('control_settlement_core_validator'); core.__file__ = str(core_path)
    exec(compile(core_raw, str(core_path), 'exec'), core.__dict__)
    w._native_control_core_validator = core
    return w, m, {path.resolve(): raw, merge_path: merge_raw, core_path: core_raw}


def validate_desired_cores(payload, w):
    """Reject invalid desired startup cores in this exact sealed control frame.

    Construction settlement_min is deliberately not used as a startup rank.
    The guard proves source compatibility only, not native parsing/rendering.
    """
    report = w._native_control_core_validator.validate_all_cores(payload[SCENE], strict=False)
    require(report['settlements'] == CONTROL_SETTLEMENT_COUNT,
            'Desired scene must retain exactly1613 settlement records')
    require(report['compatible'], 'Desired settlement core incompatibility: ' + json.dumps(report['errors'], sort_keys=True))
    return report


def clean_identity(value):
    require(type(value) is dict and set(value) == {'head', 'status_porcelain'}
        and type(value['head']) is str and re.fullmatch('[0-9a-f]{40}', value['head'])
        and value['status_porcelain'] == '' and type(value['status_porcelain']) is str,
        'Clean typed source execution identity required')


def read_pin(path, pin, m, inputs):
    path, raw = m.checked_read(path)
    require(fp(raw) == pin, 'Pinned input differs: ' + str(path)); inputs[path] = raw
    return raw


def base_input(root, w, m, inputs):
    root = w.plain(root); w.no_game_ancestor(root)
    path, raw = m.checked_read(root / w.RECEIPT)
    require(fp(raw)['sha256'] == BASE_RECEIPT_SHA, 'Exact sealed 43e5 base receipt required')
    inputs[path] = raw; value = m.parse_json(raw)
    require(value['schema'] == 'dlva-beta-source-build-receipt/1'
        and value['source_execution'] == {'head': BASE_COMMIT, 'status_porcelain': ''}
        and value['engine'] == w.ENGINE and value['native_tests'] == 'UNRUN'
        and value['native_activation'] == 'HELD_NOT_RUNNABLE'
        and w.binding(value['final_manifest'], m) == BASE_BINDING
        and value['final_manifest_binding'] == BASE_BINDING
        and value['final_manifest']['dlva.cfg'] == w.BETA_CFG_PIN,
        'Sealed source base declaration differs')
    require(value['final_manifest'][SCRIPT] == SCRIPT_B and value['final_manifest'][SCENE] == SCENE_B,
            'Sealed native control preimages differ')
    originals = {name: read_pin(root / name, value['final_manifest'][name], m, inputs) for name in ALLOWED}
    return root, raw, value, originals


def variant_payload(variant, base, originals, component, w, m):
    require(variant in {'B', 'L', 'G', 'I'}, 'Unknown control variant')
    if variant == 'B':
        require(component is None, 'B must use exact sealed base, with no component')
        return dict(originals), None
    require(component is not None, 'A pinned owner component is required; no invented G/I initializer')
    rows = component.get('targets', [])
    require(rows and all(row.get('path') in ALLOWED for row in rows), 'Only exact script/scene targets allowed')
    changed, proof = m.compose(base, [(component, {'id': component['id'], 'source_scope': 'explicit owner component'})])
    payload = {**originals, **changed}
    if variant == 'L':
        require(fp(payload[SCRIPT]) == SCRIPT_L and payload[SCENE] == originals[SCENE],
                'L must be only the reviewed lifecycle script and unchanged base scene')
    return payload, proof


def inherited_manifest(base_manifest, posts, w, m):
    require(set(posts) == ALLOWED, 'Both complete script and scene files are required')
    result = dict(base_manifest)
    for name, pin in posts.items(): m.checked_fingerprint(pin); result[name] = pin
    require(len(result) == BASE_BINDING['files'], 'Control cannot add or remove managed files')
    require(all(result[name] == pin for name, pin in base_manifest.items() if name not in ALLOWED),
            'Control changed an inherited target outside the two-file scope')
    require(result['dlva.cfg'] == w.BETA_CFG_PIN, 'Fixed candidate cfg changed')
    return result


def broader_asset_profile():
    """Only an explicit audited constant can enable the broader projection."""
    value = BROADER_ASSET_PROFILE
    require(type(value) is dict and set(value) == {'sha256', 'files', 'bytes', 'suffixes', 'rows_sha256'},
            'Broader asset projection is disabled until its exact audited profile is bound')
    require(type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['sha256'])
            and value['sha256'] not in {ASSET_MANIFEST_SHA, ENGLAND_ASSET_MANIFEST_SHA}
            and type(value['rows_sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['rows_sha256'])
            and type(value['files']) is int and value['files'] > 27
            and type(value['bytes']) is int and value['bytes'] > 2788338
            and type(value['suffixes']) is dict and set(value['suffixes']) == {'.mesh', '.spr', '.texture', '.tga'}
            and all(type(n) is int and n > 0 for n in value['suffixes'].values())
            and sum(value['suffixes'].values()) == value['files'], 'Invalid exact broader asset profile')
    return value


def asset_rows(value, base_manifest, m):
    schema = value.get('schema')
    broader = schema == BROADER_ASSET_SCHEMA
    england = schema == ENGLAND_ASSET_SCHEMA
    profile = broader_asset_profile() if broader else None
    count, size = ((profile['files'], profile['bytes']) if broader
                   else (27, 2788338) if england else (26, 2574374))
    expected_schema = (BROADER_ASSET_SCHEMA if broader else ENGLAND_ASSET_SCHEMA if england
                       else 'dlva-london-fixture-finite-C-source-projection/1')
    require(schema == expected_schema and value.get('file_count') == count and value.get('bytes') == size
        and value.get('unresolved_required') == [] and type(value.get('files')) is list
        and len(value['files']) == count, 'Exact finite26/27 or audited broader control asset projection required')
    if broader:
        require(value.get('parent_england_manifest_sha256') == ENGLAND_ASSET_MANIFEST_SHA,
                'Broader asset projection parent pin differs')
    elif england:
        require(value.get('parent_london_manifest_sha256') == ASSET_MANIFEST_SHA,
                'England asset projection parent pin differs')
    rows = {}; suffixes = {}; prefixes = {}
    for name in base_manifest:
        parts = name.split('/')
        for end in range(1, len(parts)): prefixes['/'.join(parts[:end]).casefold()] = '/'.join(parts[:end])
    for row in value['files']:
        name = m.relative_path(row['target']); suffix = Path(name).suffix
        parts = name.split('/')
        broader_card = (broader and suffix == '.tga' and len(parts) == 5
            and parts[:3] == ['data', 'ui', 'unit_info']
            and re.fullmatch('[a-z0-9_]+', parts[3]))
        require((name.startswith('data/unit_models/') and suffix == '.mesh')
            or (name.startswith('data/unit_sprites/') and suffix in {'.spr', '.texture'})
            or (name.startswith('data/ui/unit_info/england/') and suffix == '.tga')
            or broader_card, 'Forbidden control asset target')
        require(name.casefold() not in {n.casefold() for n in rows}, 'Case-aliased control assets')
        pin = {'bytes': row['source_bytes'], 'sha256': row['source_sha256']}; m.checked_fingerprint(pin)
        match = next((n for n in base_manifest if n.casefold() == name.casefold()), None)
        require(match is None or (match == name and base_manifest[name] == pin), 'Asset would overwrite or alias base')
        for end in range(1, len(parts)):
            parent = '/'.join(parts[:end]); require(parent.casefold() not in prefixes or prefixes[parent.casefold()] == parent,
                'Asset receiving directory spelling differs from base')
            prefixes.setdefault(parent.casefold(), parent)
        rows[name] = pin; suffixes[suffix] = suffixes.get(suffix, 0) + 1
    expected_suffixes = (profile['suffixes'] if broader
                        else {'.mesh': 12, '.spr': 4, '.texture': 8, '.tga': 3 if england else 2})
    require(suffixes == expected_suffixes and sum(pin['bytes'] for pin in rows.values()) == size,
            'Control asset classes/size differ')
    if broader:
        require(all(name in rows for name in ENGLAND_ASSET_TARGETS), 'Broader projection omitted inherited England assets')
        inherited = {name: rows[name] for name in ENGLAND_ASSET_TARGETS}
        require(fp(encode(inherited))['sha256'] == ENGLAND_ASSET_ROWS_SHA,
                'Broader projection changed inherited England assets')
        require(fp(encode(rows))['sha256'] == profile['rows_sha256'], 'Broader asset target/pin map differs')
    elif england:
        require(rows.get(PEASANTS_INFO) == PEASANTS_INFO_PIN, 'Exact English Peasants info pin required')
        inherited = {name: pin for name, pin in rows.items() if name != PEASANTS_INFO}
        require(fp(encode(inherited))['sha256'] == LONDON_ASSET_ROWS_SHA,
                'England projection changed inherited London assets')
    names = {n.casefold() for n in base_manifest} | {n.casefold() for n in rows}
    require(all('/'.join(name.split('/')[:i]) not in names for name in names for i in range(1, len(name.split('/')))),
            'Asset file/directory prefix collision')
    return rows


def assets_input(variant, path, expected_sha, projection, base_manifest, w, m, inputs):
    if variant != 'I':
        require(path is None and expected_sha is None and projection is None, 'B/L/G cannot select I-only assets')
        return None, {}
    approved = {ASSET_MANIFEST_SHA: 'dlva-london-fixture-finite-C-source-projection/1'}
    if ENGLAND_ASSET_MANIFEST_SHA is not None:
        require(type(ENGLAND_ASSET_MANIFEST_SHA) is str
                and re.fullmatch('[0-9a-f]{64}', ENGLAND_ASSET_MANIFEST_SHA)
                and ENGLAND_ASSET_MANIFEST_SHA != ASSET_MANIFEST_SHA,
                'England asset manifest constant is not a distinct exact pin')
        approved[ENGLAND_ASSET_MANIFEST_SHA] = ENGLAND_ASSET_SCHEMA
    if BROADER_ASSET_PROFILE is not None:
        profile = broader_asset_profile()
        approved[profile['sha256']] = BROADER_ASSET_SCHEMA
    require(path is not None and expected_sha in approved and projection is not None,
            'I requires an exact pinned materialized control asset projection')
    path, raw = m.checked_read(path); require(fp(raw)['sha256'] == expected_sha, 'Control asset manifest differs')
    value = m.parse_json(raw)
    require(value.get('schema') == approved[expected_sha], 'Control asset manifest schema/pin differ')
    inputs[path] = raw; root = w.plain(projection); w.no_game_ancestor(root)
    require(root.anchor.casefold() == Path('C:/').anchor.casefold(), 'Only materialized C projection inputs permitted')
    rows = asset_rows(value, base_manifest, m)
    payload = {name: read_pin(root / name, pin, m, inputs) for name, pin in rows.items()}
    return {'manifest': {'path': str(path), **fp(raw)}, 'projection_root': str(root), 'files': rows,
        'new_control_owned_candidates': {n: p for n, p in rows.items() if n not in base_manifest},
        'original_provider_reads': False}, payload


def producer_proof(producer, execution, w, m, inputs):
    path = w.plain(producer['path']); pin = {key: producer[key] for key in ('bytes', 'sha256')}
    if path.is_file() and fp(path.read_bytes()) == pin:
        read_pin(path, pin, m, inputs); return
    # Preserve v1 plans when this one helper advances to the asset-aware version.
    # Only the exact recorded source commit/blob is accepted, never alternate code.
    repo = Path(w.__file__).resolve().parents[1]
    require(path == repo / 'tools/native_1180_controls.py', 'Historical producer path is outside the source helper')
    result = subprocess.run(['git', '-C', str(repo), 'show', execution['head'] + ':tools/native_1180_controls.py'],
                            capture_output=True, env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
    require(result.returncode == 0 and fp(result.stdout) == pin, 'Exact historical source producer blob unavailable')


def recheck(inputs, w, m, repo, identity):
    for path, raw in inputs.items(): require(m.checked_read(path)[1] == raw, 'Input changed: ' + str(path))
    require(w.source_identity(repo) == identity, 'Source identity/status changed')


def seal(args):
    own = Path(__file__).absolute(); own_raw = own.read_bytes()
    w, m, inputs = tools(args.repo_root); repo = w.plain(args.repo_root)
    base, base_raw, base_receipt, originals = base_input(args.sealed_base, w, m, inputs)
    require((args.component is None) == (args.component_sha256 is None), 'Component path/pin must be paired')
    component, component_spec = None, None
    if args.component is not None:
        p, raw = m.checked_read(args.component)
        require(fp(raw)['sha256'] == args.component_sha256, 'Component hash differs')
        inputs[p] = raw; component = m.parse_json(raw)
        component_spec = {'path': str(p), **fp(raw), 'id': component['id']}
    payload, proof = variant_payload(args.variant, base, originals, component, w, m)
    validate_desired_cores(payload, w)
    assets, asset_payload = assets_input(args.variant, args.assets_manifest, args.assets_manifest_sha256,
        args.asset_projection, base_receipt['final_manifest'], w, m, inputs)
    expected = inherited_manifest(base_receipt['final_manifest'], {n: fp(b) for n, b in payload.items()}, w, m)
    if assets: expected.update(assets['files'])
    identity = w.source_identity(repo); clean_identity(identity)
    inputs[own.resolve()] = own_raw
    protected = [repo, base, own.parent.parent, *(p.parent for p in inputs if p != own.resolve())]
    if assets: protected.append(Path(assets['projection_root']))
    output = m.output_guard(args.output_new, protected)
    plan = {'schema': 'dlva-native-control-plan/1', 'status': 'SEALED_SOURCE_CONTROL_EXPECTATION',
        'variant': args.variant, 'base_receipt': fp(base_raw), 'base_manifest_binding': BASE_BINDING,
        'base_source_execution': base_receipt['source_execution'], 'source_execution': identity,
        'producer': {'path': str(own.resolve()), **fp(own_raw)},
        'engine': w.ENGINE, 'cfg': w.BETA_CFG_PIN, 'component': component_spec, 'component_proof': proof,
        'assets': assets,
        'controlled_files': {n: {'before': base_receipt['final_manifest'][n], 'after': fp(raw)} for n, raw in payload.items()},
        'expected_manifest': expected, 'expected_manifest_binding': w.binding(expected, m),
        'source_scope': 'Exact base receipt/full metadata, two native payloads and explicit I-only assets; no full base reread',
        'native_tests': 'UNRUN', 'native_activation': 'HELD', 'beta_ready': False}
    serialized = encode(plan); recheck(inputs, w, m, repo, identity)
    output.mkdir()
    sparse_payload = {**payload, **asset_payload}
    for name, raw in sparse_payload.items():
        path = output / 'payload' / name; path.parent.mkdir(parents=True, exist_ok=True)
        w.checked_write(path, raw, m)
    pending = output / (PLAN + '.pending'); final = output / PLAN
    w.checked_write(pending, serialized, m)
    try:
        w.verify_tree(output / 'payload', {n: fp(b) for n, b in sparse_payload.items()}, m, receipt_present=False)
        recheck(inputs, w, m, repo, identity); pending.rename(final)
        m.verify_written(final, serialized, 'Sealed source control plan')
        w.verify_tree(output / 'payload', {n: fp(b) for n, b in sparse_payload.items()}, m, receipt_present=False)
        recheck(inputs, w, m, repo, identity)
    except Exception:
        if final.exists(): final.rename(output / ('FAILED-' + PLAN))
        raise
    return {'status': plan['status'], 'variant': args.variant, 'plan': str(final), **fp(serialized),
            'managed_files': len(expected), 'sparse_files': len(sparse_payload), 'native_tests': 'UNRUN', 'beta_ready': False}


def _load_plan_verified(path, expected_sha, base, base_raw, base_receipt, originals, w, m, inputs):
    path, raw = m.checked_read(path); require(fp(raw)['sha256'] == expected_sha, 'Control plan pin differs')
    w.no_game_ancestor(path.parent)
    inputs[path] = raw; plan = m.parse_json(raw)
    require(plan.get('schema') == 'dlva-native-control-plan/1'
        and plan.get('status') == 'SEALED_SOURCE_CONTROL_EXPECTATION'
        and plan.get('base_receipt') == fp(base_raw) and plan.get('base_manifest_binding') == BASE_BINDING
        and plan.get('base_source_execution') == base_receipt['source_execution']
        and plan.get('engine') == w.ENGINE and plan.get('cfg') == w.BETA_CFG_PIN
        and plan.get('native_tests') == 'UNRUN' and plan.get('native_activation') == 'HELD'
        and plan.get('beta_ready') is False, 'Wrong sealed control identity/scope')
    clean_identity(plan['source_execution'])
    require({p.name for p in path.parent.iterdir()} == {PLAN, 'payload'}, 'Unexpected source control output entries')
    component = None
    if plan['component'] is not None:
        spec = plan['component']; component_raw = read_pin(Path(spec['path']), {k: spec[k] for k in ('bytes', 'sha256')}, m, inputs)
        component = m.parse_json(component_raw); require(component['id'] == spec['id'], 'Component ID differs')
    payload, proof = variant_payload(plan['variant'], base, originals, component, w, m)
    declared_assets = plan.get('assets')
    assets, asset_payload = assets_input(plan['variant'],
        Path(declared_assets['manifest']['path']) if declared_assets else None,
        declared_assets['manifest']['sha256'] if declared_assets else None,
        Path(declared_assets['projection_root']) if declared_assets else None,
        base_receipt['final_manifest'], w, m, inputs)
    require(declared_assets == assets, 'Control asset metadata differs')
    posts = {n: fp(b) for n, b in payload.items()}
    expected = inherited_manifest(base_receipt['final_manifest'], posts, w, m)
    if assets: expected.update(assets['files'])
    require(plan['component_proof'] == proof and plan['controlled_files'] == {
        n: {'before': base_receipt['final_manifest'][n], 'after': posts[n]} for n in ALLOWED}
        and plan['expected_manifest'] == expected and plan['expected_manifest_binding'] == w.binding(expected, m),
        'Control manifest/postimage/proof differs from the pinned source recipe')
    sparse_posts = {**posts, **({n: fp(b) for n, b in asset_payload.items()})}
    w.verify_tree(path.parent / 'payload', sparse_posts, m, receipt_present=False)
    for name, pin in sparse_posts.items(): read_pin(path.parent / 'payload' / name, pin, m, inputs)
    # Producer is provenance, never executed through this recorded path.
    producer_proof(plan['producer'], plan['source_execution'], w, m, inputs)
    return plan, raw, {**payload, **asset_payload}


def load_plan(path, expected_sha, base, base_raw, base_receipt, originals, w, m, inputs):
    """Load a desired control only after complete proof and startup-core checks."""
    result = _load_plan_verified(path, expected_sha, base, base_raw, base_receipt, originals, w, m, inputs)
    validate_desired_cores(result[2], w)
    return result


def _load_predecessor_plan(path, expected_sha, base, base_raw, base_receipt, originals,
                           w, m, inputs, *, applied_raw, applied_sha):
    """Read an exact applied predecessor for recovery; never a desired target.

    A failed historical core may be read, but its recipe, producer, all sparse
    bytes, managed manifest and applied receipt must still match exactly.
    prepare_transition additionally verifies the actual managed tree and no
    game process before any write. There is no desired-core CLI waiver.
    """
    require(fp(applied_raw)['sha256'] == applied_sha, 'Predecessor applied receipt pin differs')
    result = _load_plan_verified(path, expected_sha, base, base_raw, base_receipt, originals, w, m, inputs)
    plan, plan_raw, _ = result
    current = m.parse_json(applied_raw)
    require(current.get('schema') == APPLIED_SCHEMA and current.get('status') == 'APPLIED_VERIFIED'
        and current.get('source_control_plan') == fp(plan_raw)
        and current.get('variant') == plan['variant'] and current.get('base_receipt') == fp(base_raw)
        and current.get('engine') == w.ENGINE and current.get('cfg') == w.BETA_CFG_PIN
        and current.get('managed_manifest') == plan['expected_manifest']
        and current.get('managed_manifest_binding') == plan['expected_manifest_binding']
        and current.get('native_tests') == 'UNRUN' and current.get('native_activation') == 'TEST_CONTROL_ONLY'
        and current.get('beta_ready') is False,
        'Predecessor receipt is not the exact known source-control state')
    return result


def no_game_processes():
    code = ("$ErrorActionPreference='Stop'; $p=@(Get-CimInstance Win32_Process | "
        "Where-Object { $_.Name -in @('M2EX.exe','medieval2.exe','kingdoms.exe') } | "
        "Select-Object Name,ProcessId); ConvertTo-Json -InputObject $p -Compress")
    result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', code],
                            capture_output=True, text=True, timeout=30)
    require(result.returncode == 0, 'Cannot establish game-process absence')
    value = json.loads(result.stdout)
    require(type(value) is list and not value, 'Game process running; no control writes permitted')
    return {'method': 'Win32_Process exact game names', 'running': []}


def owned_runtime(path, w):
    path = w.plain(path)
    require(path == RUNTIME and path.is_dir(), 'Only the explicit owned Steam beta mod is permitted')
    require(not any((path / name).exists() for name in ('M2EX.exe', 'medieval2.exe', 'kingdoms.exe')),
            'Mod target contains an engine executable')
    return path


def verify_managed(root, manifest, w):
    # Preserve unmanaged caches/saves/logs. Every declared managed byte remains mandatory.
    expected = {name.casefold(): name for name in manifest}
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            p = w.plain(Path(directory) / name); rel = p.relative_to(root).as_posix()
            if rel.casefold() in expected:
                require(rel == expected[rel.casefold()], 'Managed case alias differs: ' + rel)
    for name, pin in manifest.items():
        require(w.fingerprint_file(root / name) == pin, 'Managed runtime fingerprint differs: ' + name)


def exact_asset_path(root, name, w):
    path = w.plain(root / name); current = root
    for part in name.split('/'):
        if not current.exists(): break
        require(current.is_dir(), 'Asset parent is a file')
        matches = [p.name for p in current.iterdir() if p.name.casefold() == part.casefold()]
        require(len(matches) <= 1 and (not matches or matches == [part]), 'Asset receiving case alias differs')
        current = current / part
    return path


def asset_transition(plan, current_plan, applied, target, w):
    universe = ((current_plan or {}).get('assets') or {}).get('new_control_owned_candidates', {})
    owned = (applied or {}).get('control_owned_assets', {})
    reused = (applied or {}).get('preexisting_identical_assets', {})
    require(type(owned) is dict and type(reused) is dict and not (set(owned) & set(reused))
        and {**owned, **reused} == universe, 'Predecessor control asset ownership is not exact')
    desired = (plan.get('assets') or {}).get('new_control_owned_candidates', {})
    additions, removals, after_owned, after_reused = {}, {}, {}, {}
    for name, pin in owned.items():
        require(w.fingerprint_file(exact_asset_path(target, name, w)) == pin, 'Prior owned control asset differs')
        if name not in desired: removals[name] = pin
    for name, pin in desired.items():
        path = exact_asset_path(target, name, w)
        if path.exists():
            require(w.fingerprint_file(path) == pin, 'Different-hash receiving asset must be preserved; transition refused')
            if name in owned: after_owned[name] = pin
            else: after_reused[name] = pin
        else:
            require(name not in universe, 'Known predecessor asset is missing')
            additions[name] = pin; after_owned[name] = pin
    return additions, removals, after_owned, after_reused


def prepare_transition(args):
    own = Path(__file__).absolute(); own_raw = own.read_bytes()
    w, m, inputs = tools(args.repo_root); repo = w.plain(args.repo_root)
    base, base_raw, base_receipt, originals = base_input(args.sealed_base, w, m, inputs)
    plan, plan_raw, payload = load_plan(args.plan, args.plan_sha256, base, base_raw, base_receipt, originals, w, m, inputs)
    target = owned_runtime(args.runtime_target, w)
    require(base != target and base not in target.parents and target not in base.parents, 'Sealed base overlaps runtime')
    # Bind the single selected engine read-only; never copy or execute it.
    read_pin(target.parent.parent / w.ENGINE['path'],
             {key: w.ENGINE[key] for key in ('bytes', 'sha256')}, m, inputs)
    current_path = target / w.RECEIPT; current_raw = m.checked_read(current_path)[1]
    require(fp(current_raw)['sha256'] == args.current_receipt_sha256, 'Current runtime receipt pin differs')
    if fp(current_raw)['sha256'] == BASE_RECEIPT_SHA:
        require(current_raw == base_raw and args.current_plan is None and args.current_plan_sha256 is None,
                'Base predecessor must be exact43e5 with no control-plan substitution')
        current_manifest = base_receipt['final_manifest']; predecessor = {'variant': 'B', 'schema': base_receipt['schema']}
        current_plan, current = None, None
    else:
        require(args.current_plan is not None and args.current_plan_sha256 is not None,
                'Applied predecessor requires its exact source control plan')
        current_plan, current_plan_raw, _ = _load_predecessor_plan(args.current_plan, args.current_plan_sha256,
            base, base_raw, base_receipt, originals, w, m, inputs,
            applied_raw=current_raw, applied_sha=args.current_receipt_sha256)
        current = m.parse_json(current_raw)
        require(current.get('schema') == APPLIED_SCHEMA and current.get('status') == 'APPLIED_VERIFIED'
            and current.get('source_control_plan') == fp(current_plan_raw)
            and current.get('variant') == current_plan['variant'] and current.get('base_receipt') == fp(base_raw)
            and current.get('engine') == w.ENGINE and current.get('cfg') == w.BETA_CFG_PIN
            and current.get('managed_manifest') == current_plan['expected_manifest']
            and current.get('managed_manifest_binding') == current_plan['expected_manifest_binding']
            and current.get('native_tests') == 'UNRUN' and current.get('native_activation') == 'TEST_CONTROL_ONLY'
            and current.get('beta_ready') is False,
            'Current applied receipt is not the known source-control state')
        current_manifest = current_plan['expected_manifest']; predecessor = {'variant': current_plan['variant'], 'schema': APPLIED_SCHEMA}
    asset_additions, asset_removals, owned_assets_after, reused_assets_after = asset_transition(plan, current_plan, current, target, w)
    preserved_unmanaged_assets = {name: pin for name, pin in (current or {}).get('preexisting_identical_assets', {}).items()
        if name not in ((plan.get('assets') or {}).get('new_control_owned_candidates', {}))}
    identity = w.source_identity(repo); clean_identity(identity); inputs[own.resolve()] = own_raw
    no_game_processes(); verify_managed(target, current_manifest, w)
    require(m.checked_read(current_path)[1] == current_raw, 'Predecessor receipt changed during verification')
    changed = [n for n in sorted(ALLOWED) if current_manifest[n] != plan['expected_manifest'][n]]
    return locals()


def verify_preimages(tx, c, retired):
    w, m = c['w'], c['m']
    for name in c['changed']:
        require(w.fingerprint_file(tx / 'preimages' / name) == c['current_manifest'][name],
                'Transaction preimage backup changed')
    m.verify_written(tx / 'PREDECESSOR-BUILD-RECEIPT.json', c['current_raw'], 'Backed-up predecessor receipt')
    if retired.exists(): m.verify_written(retired, c['current_raw'], 'Retired predecessor receipt')
    for name in c.get('moved_assets', []):
        require(w.fingerprint_file(tx / 'deactivated-assets' / name) == c['asset_removals'][name],
                'Deactivated control asset recovery file changed')
        require(not (c['target'] / name).exists(), 'Deactivated control-owned asset reappeared')


def transition(args):
    c = prepare_transition(args); w, m = c['w'], c['m']
    if args.command == 'verify-only':
        recheck(c['inputs'], w, m, c['repo'], c['identity'])
        return {'status': 'VERIFIED_KNOWN_MANAGED_STATE_NO_WRITES', 'predecessor': c['predecessor'],
            'requested_variant': c['plan']['variant'], 'changed_files': c['changed'], 'writes': 0,
            'asset_additions': sorted(c.get('asset_additions', {})), 'asset_deactivations': sorted(c.get('asset_removals', {})),
            'native_tests': 'UNRUN', 'beta_ready': False}
    protected = [c['repo'], c['base'], c['target'], Path(args.plan).absolute().parent,
                 Path(__file__).resolve().parent.parent, *(path.parent for path in c['inputs'])]
    if args.current_plan is not None: protected.append(Path(args.current_plan).absolute().parent)
    for source_plan in (c['plan'], c.get('current_plan')):
        if source_plan and source_plan.get('assets'):
            protected.append(Path(source_plan['assets']['projection_root']))
    tx = m.output_guard(args.transaction_new, protected)
    require(tx.anchor.casefold() == c['target'].anchor.casefold(), 'Receipt retirement requires same-volume external transaction')
    no_game_processes(); recheck(c['inputs'], w, m, c['repo'], c['identity'])
    require(m.checked_read(c['current_path'])[1] == c['current_raw'], 'Predecessor changed before backup')
    tx.mkdir(); state_path = tx / 'TRANSACTION-STATUS.json'; success = c['current_path']; retired = tx / 'RETIRED-BUILD-RECEIPT.json'
    state = {'schema': 'dlva-native-control-transaction/1', 'status': 'BACKUP_IN_PROGRESS',
             'variant': c['plan']['variant'], 'changed_files': c['changed'], 'native_tests': 'UNRUN', 'beta_ready': False}
    state.update(asset_additions=sorted(c.get('asset_additions', {})), asset_deactivations=sorted(c.get('asset_removals', {})),
                 created_asset_paths=[], moved_asset_paths=[])
    c['moved_assets'] = state['moved_asset_paths']
    published = False; retired_old = False
    try:
        w.checked_write(state_path, encode(state), m)
        for name in c['changed']:
            before = read_pin(c['target'] / name, c['current_manifest'][name], m, {})
            backup = tx / 'preimages' / name; backup.parent.mkdir(parents=True, exist_ok=True)
            w.checked_write(backup, before, m)
            staged = tx / 'staged' / name; staged.parent.mkdir(parents=True, exist_ok=True)
            w.checked_write(staged, c['payload'][name], m)
        # Snapshot the receipt before retirement; preserve it even if retirement fails.
        w.checked_write(tx / 'PREDECESSOR-BUILD-RECEIPT.json', c['current_raw'], m)
        verify_preimages(tx, c, retired)
        no_game_processes(); recheck(c['inputs'], w, m, c['repo'], c['identity'])
        verify_managed(c['target'], c['current_manifest'], w)
        require(m.checked_read(success)[1] == c['current_raw'], 'Predecessor changed before retirement')
        verify_preimages(tx, c, retired); no_game_processes()
        success.rename(retired); retired_old = True
        m.verify_written(retired, c['current_raw'], 'Retired predecessor receipt')
        state['status'] = 'APPLYING_TWO_FILE_CONTROL'; w.checked_write(state_path, encode(state), m, exclusive=False)
        for name in c['changed']:
            no_game_processes()
            require(w.fingerprint_file(c['target'] / name) == c['current_manifest'][name], 'Managed preimage changed before switch')
            require(w.fingerprint_file(tx / 'staged' / name) == c['plan']['expected_manifest'][name], 'Staged control changed')
            (tx / 'staged' / name).replace(c['target'] / name)
            require(w.fingerprint_file(c['target'] / name) == c['plan']['expected_manifest'][name], 'Switched control readback differs')
        for name, pin in c.get('asset_removals', {}).items():
            source = exact_asset_path(c['target'], name, w)
            require(w.fingerprint_file(source) == pin, 'Prior control-owned asset changed before deactivation')
            destination = tx / 'deactivated-assets' / name; destination.parent.mkdir(parents=True, exist_ok=True)
            require(not destination.exists(), 'Recovery asset path already exists'); no_game_processes()
            source.rename(destination); c['moved_assets'].append(name)
            require(w.fingerprint_file(destination) == pin and not source.exists(), 'Control asset move readback differs')
        for name, pin in c.get('asset_additions', {}).items():
            destination = exact_asset_path(c['target'], name, w)
            require(not destination.exists(), 'Control addition appeared; refusing overwrite')
            raw = c['payload'][name]; require(fp(raw) == pin, 'Sealed control asset bytes differ')
            no_game_processes(); destination.parent.mkdir(parents=True, exist_ok=True); no_game_processes()
            # Exclusive creation prevents overwriting an unmanaged file appearing late.
            with destination.open('xb') as writer:
                state['created_asset_paths'].append(name); writer.write(raw)
            m.verify_written(destination, raw, 'Added control asset')
        verify_managed(c['target'], c['plan']['expected_manifest'], w)
        verify_preimages(tx, c, retired)
        recheck(c['inputs'], w, m, c['repo'], c['identity']); no_game_processes()
        applied = {'schema': APPLIED_SCHEMA, 'status': 'APPLIED_VERIFIED', 'variant': c['plan']['variant'],
            'meaning': 'Only complete managed byte verification; no native gameplay result',
            'source_control_plan': fp(c['plan_raw']), 'base_receipt': fp(c['base_raw']),
            'predecessor_receipt': fp(c['current_raw']), 'predecessor': c['predecessor'],
            'predecessor_manifest_binding': w.binding(c['current_manifest'], m),
            'source_execution': c['identity'], 'source_plan_execution': c['plan']['source_execution'],
            'producer': {'path': str(Path(__file__).resolve()), **fp(c['own_raw'])},
            'engine': w.ENGINE, 'cfg': w.BETA_CFG_PIN, 'applied_files': c['changed'],
            'managed_manifest': c['plan']['expected_manifest'],
            'managed_manifest_binding': c['plan']['expected_manifest_binding'],
            'transaction': str(tx), 'unmanaged_files': 'PRESERVED_NOT_COPIED_OR_ADOPTED',
            'preimage_files': {name: {'path': str(tx / 'preimages' / name), **c['current_manifest'][name]}
                              for name in c['changed']},
            'predecessor_backup': {'path': str(tx / 'PREDECESSOR-BUILD-RECEIPT.json'), **fp(c['current_raw'])},
            'retired_receipt': {'path': str(retired), **fp(c['current_raw'])},
            'control_owned_assets': c.get('owned_assets_after', {}),
            'preexisting_identical_assets': c.get('reused_assets_after', {}),
            'preserved_unmanaged_prior_asset_paths': c.get('preserved_unmanaged_assets', {}),
            'asset_deactivations': {name: {'path': str(tx / 'deactivated-assets' / name), **pin}
                                   for name, pin in c.get('asset_removals', {}).items()},
            'native_tests': 'UNRUN', 'native_activation': 'TEST_CONTROL_ONLY', 'beta_ready': False}
        serialized = encode(applied); pending = tx / 'APPLIED-RECEIPT.pending.json'
        w.checked_write(pending, serialized, m)
        require(not success.exists(), 'A receipt appeared during partial transition'); no_game_processes()
        pending.rename(success); published = True
        m.verify_written(success, serialized, 'Applied control receipt')
        verify_managed(c['target'], c['plan']['expected_manifest'], w)
        verify_preimages(tx, c, retired)
        recheck(c['inputs'], w, m, c['repo'], c['identity']); no_game_processes()
        m.verify_written(success, serialized, 'Applied receipt after final managed/source checks')
        state.update(status='APPLIED_VERIFIED', applied_receipt=fp(serialized), unmanaged_files='PRESERVED')
        w.checked_write(state_path, encode(state), m, exclusive=False)
        return {'status': 'APPLIED_VERIFIED', 'variant': c['plan']['variant'], 'receipt': fp(serialized),
                'changed_files': c['changed'], 'native_tests': 'UNRUN', 'beta_ready': False}
    except Exception as error:
        if published and success.exists(): success.rename(tx / 'FAILED-APPLIED-RECEIPT.json')
        state.update(status='FAILED_PARTIAL_CONTROL_RETAINED', error=str(error), predecessor_retired=retired_old,
                     automatic_rollback=False)
        w.checked_write(state_path, encode(state), m, exclusive=False)
        raise


def parser():
    p = argparse.ArgumentParser(description=__doc__); commands = p.add_subparsers(dest='command', required=True)
    s = commands.add_parser('seal')
    for name in ('repo-root', 'sealed-base', 'output-new'): s.add_argument('--' + name, type=Path, required=True)
    s.add_argument('--variant', choices=['B', 'L', 'G', 'I'], required=True)
    s.add_argument('--component', type=Path); s.add_argument('--component-sha256')
    s.add_argument('--assets-manifest', type=Path); s.add_argument('--assets-manifest-sha256')
    s.add_argument('--asset-projection', type=Path)
    for command in ('verify-only', 'apply'):
        q = commands.add_parser(command)
        for name in ('repo-root', 'sealed-base', 'plan', 'runtime-target'): q.add_argument('--' + name, type=Path, required=True)
        for name in ('plan-sha256', 'current-receipt-sha256'): q.add_argument('--' + name, required=True)
        q.add_argument('--current-plan', type=Path); q.add_argument('--current-plan-sha256')
        if command == 'apply': q.add_argument('--transaction-new', type=Path, required=True)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try: result = seal(args) if args.command == 'seal' else transition(args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error: parser().exit(2, str(error) + '\n')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__': main()
