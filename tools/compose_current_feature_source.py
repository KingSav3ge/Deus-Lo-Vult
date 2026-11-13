"""Compose the finite BASIC650/Henry/lifecycle and required-feature source recipe.

Writes a sparse source candidate and one verified asset projection. No full
runtime tree, installation, native launch, save migration or implicit fallback.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import stat
from types import ModuleType

SCHEMA = 'dlva-current-feature-source-inputs/1'
ID = '1180-basic650-henry-required-features-source-v1'
FIELDS = {'schema', 'candidate_id', 'source_root', 'feature_recipe', 'foundation',
          'base43', 'asset_projection_222', 'merger', 'beta_builder', 'actor_consumer_review'}
PINS = {
    'merger': '8a9fcd91a55a0abcde33881f6c813a6e37d679d3cbf367e959c3245149628716',
    'beta_builder': 'ada85b5f4bc1a6781feb5d410615c9feb327acf8f00b2b2e2f421a09d2d26a31',
    'foundation': 'f68466a898a38039d4e1220da4d51bda02cf48c539fc5b8e79590c99836cb4cb',
    'base43': '43e5d4bfdebe4144a548d263720e0b979d804b6b2019394d9fe8e94925a0b636',
    'feature_recipe': 'b2a6851a780e5bcbb18ef30e51adc9fff22fc826b1a7ced6c55c08c258f76887',
}
REVIEW_PIN = {'bytes': 3361, 'sha256': 'f6433e13d6b6ec476bf9efc3969b7d73e2f3a736c1bff5cea6a98551c7d92b20'}
LONDON = 'profiles/1180-basic650-towns2-london-henry-source'
LONDON_PIN = {'bytes': 8000, 'sha256': '72999d6393693cd63566c4c9069fec2a916b269d176fc1ae4637c0de4652d2f0'}
BASIC_ASSET_PIN = {'bytes': 39923, 'sha256': 'dc4d54f46f8ad90da36c6ebddbcd14e114a03ed58244a651cffafeb341d3b8fd'}
SCENE = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
SCRIPT = 'data/world/maps/campaign/imperial_campaign/campaign_script.txt'
EDU = 'data/export_descr_unit.txt'
MODEL = 'data/unit_models/battle_models.modeldb'
EDCT = 'data/export_descr_character_traits.txt'
LOCALIZATION = ('data/text/export_units.txt', 'data/text/english/export_units.txt')
CURRENT = {SCENE, SCRIPT, EDU, MODEL, *LOCALIZATION}
FEATURE_EDCT = {'bytes': 1080909, 'sha256': '5eb688661c6d13fc5734bdf6a74c44bff1940e870a608e1e681d1bfceccfec28'}
RECEIPT = 'CURRENT-FEATURE-SOURCE-RECEIPT.json'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def packed(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def unique(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, 'Duplicate JSON key: ' + key)
        value[key] = item
    return value


def plain(path):
    path = Path(path).absolute()
    for item in (path, *path.parents):
        if item.exists() or item.is_symlink():
            info = item.lstat()
            require(not stat.S_ISLNK(info.st_mode) and not (getattr(info, 'st_file_attributes', 0) & 0x400),
                    'Symlink/reparse input is forbidden: ' + str(item))
    require(not any((parent / name).is_file() for parent in (path, *path.parents)
                    for name in ('M2EX.exe', 'medieval2.exe')),
            'Named game installation is not a source/provider root')
    return path.resolve()


class SourceIO:
    def __init__(self):
        self.inputs = {}
        self.absent = set()

    def read(self, path, expected=None):
        path = plain(path)
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode), 'Regular source input required: ' + str(path))
        raw = path.read_bytes()
        after = path.lstat()
        fields = ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_mode', 'st_nlink')
        require(all(getattr(info, key) == getattr(after, key) for key in fields), 'Source changed while reading')
        require(not raw.removeprefix(b'\xef\xbb\xbf').startswith(b'version https://git-lfs.github.com/spec/v1'),
                'LFS pointer is not source payload')
        actual = pin(raw)
        require(expected is None or (actual == expected if type(expected) is dict else actual['sha256'] == expected),
                'Source fingerprint differs: ' + str(path))
        require(path not in self.inputs or self.inputs[path] == actual, 'Conflicting source input pins')
        self.inputs[path] = actual
        return raw

    def missing(self, path):
        path = plain(path)
        require(not path.exists(), 'Required original absence differs: ' + str(path))
        self.absent.add(path)

    def verify(self):
        for path, expected in tuple(self.inputs.items()):
            self.read(path, expected)
        for path in self.absent:
            require(not plain(path).exists(), 'Originally absent source appeared: ' + str(path))


def parse_plan(raw):
    value = json.loads(raw, object_pairs_hook=unique)
    require(type(value) is dict and set(value) == FIELDS and value['schema'] == SCHEMA
            and value['candidate_id'] == ID, 'Wrong finite input plan fields/schema/identity')
    for field in FIELDS - {'schema', 'candidate_id', 'actor_consumer_review'}:
        require(type(value[field]) is str and Path(value[field]).is_absolute(), 'Explicit absolute source path required: ' + field)
    review = value['actor_consumer_review']
    require(type(review) is dict and set(review) == {'path', 'bytes', 'sha256'} and
            type(review['path']) is str and Path(review['path']).is_absolute() and
            {key: review[key] for key in ('bytes', 'sha256')} == REVIEW_PIN and type(review['bytes']) is int,
            'Exact reviewed current-feature actor audit required')
    return value


def load_module(path, expected, io):
    raw = io.read(path, expected)
    module = ModuleType('current_source_' + Path(path).stem)
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def net_target(name, before, after):
    """Linear prefix/suffix edit, with offsets in the original foundation only."""
    require(before != after, 'No-op cannot become a net component')
    limit = min(len(before), len(after))
    start = 0
    while start < limit and before[start] == after[start]:
        start += 1
    end = 0
    while end < limit - start and before[len(before) - 1 - end] == after[len(after) - 1 - end]:
        end += 1
    old = before[start:len(before) - end if end else len(before)]
    new = after[start:len(after) - end if end else len(after)]
    return {'path': name, 'before': pin(before), 'after': pin(after),
            'spans': [{'offset': start, 'old_hex': old.hex(), 'new_hex': new.hex()}]}


def absent_target(name, after):
    require(bool(after), 'New target must have bytes')
    return {'path': name, 'before': None, 'after': pin(after),
            'spans': [{'offset': 0, 'old_hex': '', 'new_hex': after.hex()}]}


def inverse_bytes(after, spans):
    restored = bytearray(after)
    for row in sorted(spans, key=lambda item: item['offset'], reverse=True):
        at, old, new = row['offset'], bytes.fromhex(row['old_hex']), bytes.fromhex(row['new_hex'])
        require(restored[at:at + len(old)] == old, 'Inverse preimage differs')
        restored[at:at + len(old)] = new
    return bytes(restored)


def rewrite_components(components, originals, foundation, desired):
    """Preserve all actual other targets; capture every removed/rebased row."""
    result, files, provenance = [], {}, []
    for component, declaration in components:
        changed = copy.deepcopy(component)
        retained, removed, rewritten = [], [], []
        for target in changed['targets']:
            name = target['path']
            if name in {SCENE, SCRIPT}:
                removed.append(target)
                continue
            if name in {EDU, MODEL}:
                replacement = net_target(name, foundation[name], desired[name])
                require(target['before'] == replacement['before'], 'Troop foundation preimage differs')
                rewritten.append({'original': target, 'successor': replacement})
                target = replacement
            retained.append(target)
        changed['targets'] = retained
        provenance.append({'component_id': component['id'], 'source_declaration': declaration,
                           'removed_targets': removed, 'rewritten_targets': rewritten,
                           'removed_empty_component': not retained})
        if retained:
            relative = declaration['path']
            raw = originals[relative] if changed == component else packed(changed)
            files[relative] = raw
            result.append((changed, {'path': relative, **pin(raw)}))
    for relative, identifier, targets in [
        ('components/current-campaign-and-lifecycle.json', 'current-basic650-henry-campaign-and-lifecycle', [SCENE, SCRIPT]),
        ('components/current-unit-localization.json', 'current-basic650-unit-localization', list(LOCALIZATION)),
    ]:
        rows = [net_target(name, foundation[name], desired[name]) if name in foundation
                else absent_target(name, desired[name]) for name in targets]
        component = {'schema': 'dlva-byte-component/1', 'id': identifier, 'targets': rows}
        require(relative not in files, 'New recipe filename collision')
        raw = packed(component); files[relative] = raw
        result.append((component, {'path': relative, **pin(raw)}))
    require(len(result) == 10, 'Current recipe must retain exactly ten components')
    return result, files, provenance


def unified_assets(old_rows, new_rows, merger):
    rows, provenance, targets = [], [], set()
    for origin, values in [('feature-original-126', old_rows), ('basic650-current-222', new_rows)]:
        for source in values:
            target = source['target'] if origin == 'feature-original-126' else source['path']
            fingerprint = source['fingerprint'] if origin == 'feature-original-126' else {k: source[k] for k in ('bytes', 'sha256')}
            merger.relative_path(target); merger.checked_fingerprint(fingerprint)
            require(target.casefold() not in targets, 'Duplicate/case-aliased asset target')
            targets.add(target.casefold())
            rows.append({'provider': 'assets_owner_projection', 'source': target,
                         'target': target, 'fingerprint': fingerprint})
            provenance.append({'origin': origin, 'original_row': source, 'successor_target': target})
    require(len(old_rows) == 126 and len(new_rows) == 222 and len(rows) == 348
            and sum(row['fingerprint']['bytes'] for row in rows) == 34252527,
            'Exact 126 plus 222 provider union differs')
    return sorted(rows, key=lambda row: row['target']), provenance


def prepare(inputs, inputs_sha256):
    io = SourceIO()
    plan_raw = io.read(inputs, inputs_sha256)
    plan = parse_plan(plan_raw)
    paths = {key: plain(plan[key]) for key in FIELDS - {'schema', 'candidate_id', 'actor_consumer_review'}}
    merger = load_module(paths['merger'], PINS['merger'], io)
    beta = load_module(paths['beta_builder'], PINS['beta_builder'], io)
    foundation = beta.validate_base_receipt(io.read(paths['foundation'] / 'BUILD-RECEIPT.json', PINS['foundation']), merger, source_image=True)
    base43 = merger.parse_json(io.read(paths['base43'] / 'BUILD-RECEIPT.json', PINS['base43']))
    require(base43['schema'] == 'dlva-beta-source-build-receipt/1', 'Wrong captured BASE43 receipt schema')
    feature_root = paths['feature_recipe']
    feature_receipt = merger.parse_json(io.read(feature_root / 'RECIPE-RECEIPT.json', PINS['feature_recipe']))
    require(len(feature_receipt['files']) == 38, 'Exactly 38 sealed Systems artifacts required')
    for name, expected in feature_receipt['files'].items():
        io.read(feature_root / merger.relative_path(name), expected)
    feature_review = merger.parse_json(io.read(feature_root / 'FEATURE-RECIPE-REVIEW.json'))
    require(len(feature_review['source_inputs']) == 58, 'Original Systems source readset differs')
    for name, expected in feature_review['source_inputs'].items():
        io.read(name, expected)
    recipe = feature_root / 'recipe'
    selection_raw = io.read(recipe / 'beta-selection.json')
    _, components, component_inputs = merger.load_components(recipe / 'beta-selection.json', pin(selection_raw)['sha256'])
    require(len(components) == 10, 'Original Systems ten-component recipe required')
    for path, raw in component_inputs.items():
        io.read(path, pin(raw))
    old_assets_raw = io.read(recipe / 'beta-external-additions.json')
    old_assets = merger.parse_json(old_assets_raw)
    merger.keys(old_assets, ('schema', 'files'), 'old additions')
    require(old_assets['schema'] == 'dlva-beta-external-additions/1', 'Wrong old asset metadata')

    source = paths['source_root']
    profile = merger.parse_json(io.read(source / LONDON / 'SOURCE-PROFILE.json', LONDON_PIN))
    parent = source / profile['parent_profile']
    for name, expected in profile['parent_source_files'].items():
        io.read(parent / merger.relative_path(name), expected)
    for name, expected in profile['files'].items():
        io.read(source / LONDON / merger.relative_path(name), expected)
    for key in ('commander_requirement_authority', 'actor_name_consumer_review'):
        row = profile[key]
        io.read(source / merger.relative_path(row['repository_path']), {k: row[k] for k in ('bytes', 'sha256')})
    parent_component = merger.parse_json(io.read(parent / 'COMPONENT.json'))
    require(len(parent_component['targets']) == 6 and {row['path'] for row in parent_component['targets']} == CURRENT,
            'Exact BASIC650 six-target parent required')
    desired = {}
    for row in parent_component['targets']:
        require(row['before'] == base43['final_manifest'].get(row['path']), 'BASIC parent is not net BASE43')
        desired[row['path']] = io.read(parent / 'payload' / row['path'], row['after'])
    desired[SCENE] = io.read(source / LONDON / 'payload' / SCENE, profile['after'])
    basic_asset_raw = io.read(parent / 'ASSET-TARGET-PINS.json', BASIC_ASSET_PIN)
    new_assets = merger.parse_json(basic_asset_raw)
    review_row = plan['actor_consumer_review']
    review = merger.parse_json(io.read(review_row['path'], REVIEW_PIN))
    require(review['schema'] == 'dlva-feature-current-actor-source-review/1'
            and review['status'] == 'ACCEPTED_BOUNDED_SOURCE_COMPOSITION_NATIVE_UNQUALIFIED'
            and review['scene'] == pin(desired[SCENE]) and review['feature_edct'] == FEATURE_EDCT,
            'Exact current-feature actor review differs')

    original_foundation = {}
    old_metadata = beta.component_metadata(components, merger)
    beta.validate_target_union(foundation['final_manifest'], old_metadata, old_assets['files'], merger)
    for name, before in old_metadata.items():
        if before is None:
            io.missing(paths['foundation'] / name)
        else:
            original_foundation[name] = io.read(paths['foundation'] / name, before)
    for name in CURRENT:
        if name in foundation['final_manifest']:
            original_foundation[name] = io.read(paths['foundation'] / name, foundation['final_manifest'][name])
        else:
            io.missing(paths['foundation'] / name)
    old_payload, old_report = merger.compose(paths['foundation'], components)
    require(len(old_payload) == 36, 'Original Systems target count differs')
    feature_outputs = feature_review['feature_outputs']
    require(len(feature_outputs) == 25 and not set(feature_outputs) & CURRENT, 'Feature/current target scopes overlap')
    for name, expected in feature_outputs.items():
        require(pin(old_payload[name]) == expected, 'Original feature output differs: ' + name)
    for name in set(old_payload) - set(feature_outputs):
        require(pin(old_payload[name]) == base43['final_manifest'][name], 'Nonfeature output differs from BASE43: ' + name)
    old_files = {row['path']: io.read(recipe / row['path']) for _, row in components}
    final_components, recipe_files, contributor_provenance = rewrite_components(components, old_files, original_foundation, desired)
    payload, composed = merger.compose(paths['foundation'], final_components)
    require(len(payload) == 38 and set(payload) == set(old_payload) | set(LOCALIZATION), 'Current 38-target union differs')
    for name, expected in feature_outputs.items():
        require(pin(payload[name]) == expected, 'Feature bytes changed: ' + name)
    for name in CURRENT:
        require(payload[name] == desired[name], 'Current control bytes differ: ' + name)
    require(pin(payload[EDCT]) == FEATURE_EDCT and pin(payload['dlva.cfg']) == beta.BETA_CFG_PIN,
            'Feature EDCT or unchanged cfg differs')
    for name, expected in review['required_unchanged_bindings'].items():
        raw = payload[name] if name in payload else io.read(paths['foundation'] / name, expected)
        require(pin(raw) == expected, 'Actor review binding differs: ' + name)
    for name, expected in profile['name_provider_source_pins'].items():
        require(foundation['final_manifest'].get(name) == expected, 'Inherited name provider projection differs')
        io.read(paths['base43'] / name, expected)
    for name, row in composed['targets'].items():
        restored = inverse_bytes(payload[name], row['inverse_spans'])
        require(restored == (original_foundation[name] if row['before'] is not None else b''),
                'Inverse does not restore original/absence: ' + name)

    asset_rows, asset_provenance = unified_assets(old_assets['files'], new_assets, merger)
    metadata = beta.component_metadata(final_components, merger)
    beta.validate_target_union(foundation['final_manifest'], metadata, asset_rows, merger)
    asset_payload = {}
    old_names = {row['target'] for row in old_assets['files']}
    for row in asset_rows:
        name = row['target']
        if name in old_names:
            require(base43['final_manifest'].get(name) == row['fingerprint'], 'Original asset BASE43 binding differs')
            path = paths['base43'] / name
        else:
            path = paths['asset_projection_222'] / name
        asset_payload[name] = io.read(path, row['fingerprint'])
    projected = dict(foundation['final_manifest'])
    projected.update({name: pin(raw) for name, raw in payload.items()})
    projected.update({row['target']: row['fingerprint'] for row in asset_rows})
    require(len(projected) == 19064, 'Projected manifest must contain exactly 19,064 files')
    retained, materialized = {}, {}
    for name, raw in payload.items():
        if name not in CURRENT and name not in feature_outputs:
            expected = base43['final_manifest'][name]
            require(pin(raw) == expected, 'Retained BASE43 target differs')
            io.read(paths['base43'] / name, expected)
            retained[name] = expected
        else:
            materialized[name] = raw
    require(len(retained) == 7 and len(materialized) == 31, 'Sparse 31 plus 7 split differs')
    for path, raw in component_inputs.items():
        require(io.read(path, pin(raw)) == raw, 'Original component changed')
    merger.verify_inputs(paths['foundation'], old_report, component_inputs)
    merger.verify_inputs(paths['foundation'], composed, {})
    io.verify()
    return {'plan': plan, 'paths': paths, 'io': io, 'merger': merger, 'beta': beta,
            'components': final_components, 'recipe_files': recipe_files,
            'asset_rows': asset_rows, 'asset_payload': asset_payload, 'materialized': materialized,
            'retained': retained, 'projected': projected, 'composed': composed,
            'provenance': {'components': contributor_provenance, 'assets': asset_provenance},
            'feature_outputs': feature_outputs, 'actor_review': REVIEW_PIN,
            'source_profile': LONDON_PIN, 'base43_manifest': base43['final_manifest']}


def write_verified(path, raw, merger):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        require(stream.write(raw) == len(raw), 'Short source output write')
    merger.verify_written(path, raw, 'Source output')


def build(inputs, inputs_sha256, output):
    state = prepare(inputs, inputs_sha256)
    io, merger, beta = state['io'], state['merger'], state['beta']
    protected = [state['paths'][key] for key in ('source_root', 'feature_recipe', 'foundation', 'base43', 'asset_projection_222')]
    protected += [Path(__file__).resolve().parent.parent, Path(inputs), Path(state['plan']['actor_consumer_review']['path'])]
    output = merger.output_guard(output, protected)
    components = state['components']
    selection = {'schema': 'dlva-byte-merge-selection/1', 'components':
                 [{'path': row['path'], 'sha256': pin(state['recipe_files'][row['path']])['sha256']} for _, row in components]}
    files = {'recipe/' + name: raw for name, raw in state['recipe_files'].items()}
    files['recipe/beta-selection.json'] = packed(selection)
    files['recipe/beta-external-additions.json'] = packed({'schema': 'dlva-beta-external-additions/1', 'files': state['asset_rows']})
    files.update({'payload/' + name: raw for name, raw in state['materialized'].items()})
    files.update({'asset-projection/' + name: raw for name, raw in state['asset_payload'].items()})
    files['PRESERVED-BASE43-TARGETS.json'] = packed({'schema': 'dlva-current-source-retained-targets/1',
        'source_receipt_sha256': PINS['base43'], 'files': state['retained'], 'actual_bodies_rechecked': True})
    files['PROJECTED-FULL-MANIFEST.json'] = packed({'schema': 'dlva-current-source-full-manifest-projection/1',
        'status': 'PROJECTION_NOT_FULL_TREE_VERIFICATION', 'manifest': state['projected'],
        'binding': beta.binding(state['projected'], merger), 'actual_full_runtime_verified': False})
    files['SOURCE-COMPOSITION-PROVENANCE.json'] = packed(state['provenance'])
    report = {'schema': 'dlva-current-feature-source-review/1', 'candidate_id': ID,
        'status': 'SOURCE_ONLY_SPARSE_CANDIDATE', 'components': 10, 'net_targets': 38,
        'materialized_payload_targets': 31, 'preserved_BASE43_target_references': 7,
        'feature_outputs_exact': state['feature_outputs'], 'current_targets': sorted(CURRENT),
        'asset_files': 348, 'asset_bytes': 34252527, 'original_assets_retained': 126, 'current_assets_retained': 222,
        'external_metadata_rebound': True, 'asset_provider': 'assets_owner_projection',
        'original_asset_provider_source_provenance_retained': True,
        'all_inverses_restore_foundation_or_absence': True,
        'foundation_receipt_sha256': PINS['foundation'], 'BASE43_receipt_sha256': PINS['base43'],
        'systems_recipe_receipt_sha256': PINS['feature_recipe'], 'London_profile': LONDON_PIN,
        'current_actor_consumer_review': REVIEW_PIN, 'source_inputs': {str(p): v for p, v in sorted(io.inputs.items(), key=lambda x: str(x[0]))},
        'original_absences_rechecked': [str(p) for p in sorted(io.absent)],
        'projected_full_manifest': beta.binding(state['projected'], merger),
        'full_foundation_or_runtime_tree_verified': False, 'native_tests': 'UNRUN', 'installed_save_or_game_access': False,
        'holds': ['Fresh 503-type campaign only; existing-save compatibility unqualified',
                  '340 Hanse/Thorn founder paths remain held; no clean mandatory-mechanics claim; education and 0.50 calendar retained',
                  'Two York/Rouen persistent commander gaps remain; village exemption retained',
                  'Henry age47 crosses unchanged generic starting-age branch; progression unrun',
                  'Native feature/TotalSiegeWeapons/audio/cache/localization/shoreline/persistence/succession unrun',
                  'Aliases are intermediate authoring compatibility, not full faction migration']}
    files['CURRENT-FEATURE-SOURCE-REVIEW.json'] = packed(report)
    io.verify()
    output.mkdir()
    for name, raw in files.items():
        write_verified(output / name, raw, merger)
    verified_rows, _ = beta.additions_metadata(
        output / 'recipe/beta-external-additions.json',
        pin(files['recipe/beta-external-additions.json'])['sha256'], None,
        merger, asset_projection=output / 'asset-projection')
    require(verified_rows == state['asset_rows'], 'Existing beta-builder asset metadata disagrees')
    beta.verify_additions(verified_rows, None, asset_projection=output / 'asset-projection')
    io.verify()
    for name, raw in files.items():
        merger.verify_written(output / name, raw, 'Candidate artifact')
    receipt = {'schema': 'dlva-current-feature-source-output/1', 'status': 'SOURCE_CANDIDATE_COMPLETE',
        'candidate_id': ID, 'files': {name: pin(raw) for name, raw in files.items()},
        'native_tests': 'UNRUN', 'native_activation': 'HELD_NOT_RUNNABLE', 'full_runtime_verified': False,
        'projected_full_manifest': beta.binding(state['projected'], merger)}
    raw = packed(receipt)
    pending, final = output / (RECEIPT + '.pending'), output / RECEIPT
    write_verified(pending, raw, merger)
    io.verify()
    for name, data in files.items():
        merger.verify_written(output / name, data, 'Prepublication artifact')
    pending.rename(final)
    try:
        merger.verify_written(final, raw, 'Published source receipt')
        io.verify()
        for name, data in files.items():
            merger.verify_written(output / name, data, 'Final candidate artifact')
    except Exception:
        final.rename(output / ('FAILED-' + RECEIPT))
        raise
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--inputs-sha256', required=True)
    parser.add_argument('--output-new', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = build(args.inputs, args.inputs_sha256, args.output_new)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'candidate_id': ID, 'components': report['components'], 'targets': report['net_targets'],
        'materialized_payload': 31, 'retained_references': 7, 'assets': 348,
        'projected_files': report['projected_full_manifest']['files'], 'native_tests': 'UNRUN', 'full_runtime_verified': False}))


if __name__ == '__main__':
    main()
