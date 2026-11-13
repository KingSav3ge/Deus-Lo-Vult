"""Finite current-source rebases and source-receipt failure tests; no native use."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('current_feature_source', ROOT / 'tools/compose_current_feature_source.py')
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)


def admitted_plan(root):
    return {'schema': c.SCHEMA, 'candidate_id': c.ID,
            **{k: str(root / k) for k in c.FIELDS - {'schema', 'candidate_id', 'actor_consumer_review'}},
            'actor_consumer_review': {'path': str(root / 'review.json'), **c.REVIEW_PIN}}


def fixture_state(directory):
    """Small I/O state isolates publication faults, not real recipe qualification."""
    io = c.SourceIO()
    merger = c.load_module(ROOT / 'tools/merge_1180_beta_components.py', c.PINS['merger'], io)
    beta = c.load_module(ROOT / 'tools/build_1180_beta_candidate.py', c.PINS['beta_builder'], io)
    source = directory / 'inputs'; source.mkdir()
    paths = {k: source / k for k in ('source_root', 'feature_recipe', 'foundation', 'base43', 'asset_projection_222')}
    for p in paths.values(): p.mkdir()
    data, asset = b'owned source scene\n', b'owned texture bytes'
    target = c.SCENE
    component = {'schema': 'dlva-byte-component/1', 'id': 'owned-publication-fixture',
                 'targets': [c.absent_target(target, data)]}
    relative = 'components/owned.json'; raw = c.packed(component)
    row = {'provider': 'assets_owner_projection', 'source': 'data/ui/owned.tga',
           'target': 'data/ui/owned.tga', 'fingerprint': c.pin(asset)}
    io.inputs = {}; io.absent = set()
    return {'plan': {'actor_consumer_review': {'path': str(source / 'review.json')}},
            'paths': paths, 'io': io, 'merger': merger, 'beta': beta,
            'components': [(component, {'path': relative, **c.pin(raw)})],
            'recipe_files': {relative: raw}, 'asset_rows': [row],
            'asset_payload': {row['target']: asset}, 'materialized': {target: data},
            'retained': {}, 'projected': {target: c.pin(data), row['target']: c.pin(asset)},
            'composed': {}, 'provenance': {'components': [], 'assets': []},
            'feature_outputs': {}, 'actor_review': c.REVIEW_PIN, 'source_profile': c.LONDON_PIN,
            'base43_manifest': {}}


class CurrentSourceHelpers(unittest.TestCase):
    def test_plan_is_explicit_finite_and_keeps_review_pin_intrinsic(self):
        with tempfile.TemporaryDirectory() as folder:
            value = admitted_plan(Path(folder))
            self.assertEqual(c.parse_plan(c.packed(value)), value)
            for mutation in ('extra', 'identity', 'review', 'relative', 'duplicate'):
                changed = copy.deepcopy(value)
                if mutation == 'extra': changed['ignore_guard'] = True
                elif mutation == 'identity': changed['candidate_id'] = 'other'
                elif mutation == 'review': changed['actor_consumer_review']['sha256'] = '0' * 64
                elif mutation == 'relative': changed['foundation'] = '.'
                else:
                    with self.assertRaises(ValueError):
                        c.parse_plan(b'{"schema":"x","schema":"y"}')
                    continue
                with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                    c.parse_plan(c.packed(changed))

    def test_linear_replacement_handles_prefix_suffix_insertion_and_deletion(self):
        with tempfile.TemporaryDirectory() as folder:
            io = c.SourceIO()
            m = c.load_module(ROOT / 'tools/merge_1180_beta_components.py', c.PINS['merger'], io)
            for before, after in ((b'prefixOLDsuffix', b'prefixNEWsuffix'), (b'ab', b'aINSERTb'),
                                  (b'aDELETEb', b'ab'), (b'abc', b'xyz'), (b'', b'new')):
                target = c.net_target('data/test.txt', before, after)
                actual, _, inverse = m.merge_spans(before, [(m.span(target['spans'][0]), 'unit')])
                self.assertEqual(actual, after)
                self.assertEqual(c.inverse_bytes(after, inverse), before)
            with self.assertRaisesRegex(ValueError, 'No-op'):
                c.net_target('data/test.txt', b'same', b'same')

    def test_absence_is_not_serialized_as_existing_empty_file(self):
        row = c.absent_target(c.SCRIPT, b'new script')
        self.assertIsNone(row['before'])
        self.assertEqual(row['spans'], [{'offset': 0, 'old_hex': '', 'new_hex': b'new script'.hex()}])
        with self.assertRaises(ValueError): c.absent_target(c.SCRIPT, b'')

    def test_inverse_rejects_wrong_after_bytes(self):
        with self.assertRaisesRegex(ValueError, 'Inverse preimage'):
            c.inverse_bytes(b'wrong', [{'offset': 0, 'old_hex': b'correct'.hex(), 'new_hex': ''}])

    def test_input_reader_allows_empty_logs_but_rejects_drift_and_pointers(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'input'; p.write_bytes(b'')
            io = c.SourceIO(); self.assertEqual(io.read(p, c.pin(b'')), b'')
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError): io.verify()
            p.write_bytes(b'version https://git-lfs.github.com/spec/v1\n')
            with self.assertRaisesRegex(ValueError, 'LFS pointer'): c.SourceIO().read(p)

    def test_original_absence_is_rechecked(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'absent'; io = c.SourceIO(); io.missing(p)
            p.write_bytes(b'appeared')
            with self.assertRaisesRegex(ValueError, 'Originally absent'): io.verify()

    def test_source_link_and_game_marker_guards_use_only_owned_fixtures(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder); (p / 'M2EX.exe').write_bytes(b'owned marker, not executable')
            with self.assertRaisesRegex(ValueError, 'Named game'): c.plain(p / 'not-read')
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(c.stat, 'S_ISLNK', return_value=True):
            with self.assertRaisesRegex(ValueError, 'Symlink/reparse'): c.plain(folder)


class ActualFiniteInputs(unittest.TestCase):
    def test_actual_six_target_rebase_and_upstream_348_metadata(self):
        """Real source bodies for six changed targets; no full raster merge/copy."""
        path = ROOT.parent / 'LOCAL-CURRENT-INPUTS.json'
        if not path.is_file(): self.skipTest('Separately pinned private source input plan is unavailable')
        plan = c.parse_plan(path.read_bytes()); io = c.SourceIO()
        m = c.load_module(plan['merger'], c.PINS['merger'], io)
        beta = c.load_module(plan['beta_builder'], c.PINS['beta_builder'], io)
        recipe = Path(plan['feature_recipe']) / 'recipe'
        selection_raw = io.read(recipe / 'beta-selection.json')
        _, components, manifest_inputs = m.load_components(recipe / 'beta-selection.json', c.pin(selection_raw)['sha256'])
        original_files = {row['path']: io.read(recipe / row['path']) for _, row in components}
        foundation = beta.validate_base_receipt(io.read(Path(plan['foundation']) / 'BUILD-RECEIPT.json', c.PINS['foundation']), m, source_image=True)
        profile = m.parse_json(io.read(ROOT / c.LONDON / 'SOURCE-PROFILE.json', c.LONDON_PIN))
        parent = ROOT / profile['parent_profile']
        desired = {name: io.read(parent / 'payload' / name) for name in c.CURRENT}
        desired[c.SCENE] = io.read(ROOT / c.LONDON / 'payload' / c.SCENE, profile['after'])
        before = {name: io.read(Path(plan['foundation']) / name, foundation['final_manifest'][name])
                  for name in c.CURRENT if name in foundation['final_manifest']}
        new, files, provenance = c.rewrite_components(components, original_files, before, desired)
        self.assertEqual(len(new), 10)
        self.assertEqual(sum(p['removed_empty_component'] for p in provenance), 2)
        self.assertEqual(sum(len(p['removed_targets']) for p in provenance), 4)
        self.assertNotIn('components/world-resource-pilot.json', files)
        self.assertNotIn('components/required-context-loader.json', files)
        old_assets = m.parse_json(io.read(recipe / 'beta-external-additions.json'))['files']
        basic_assets = m.parse_json(io.read(parent / 'ASSET-TARGET-PINS.json', c.BASIC_ASSET_PIN))
        assets, asset_proof = c.unified_assets(old_assets, basic_assets, m)
        self.assertEqual(len(asset_proof), 348)
        self.assertEqual(sum(x['fingerprint']['bytes'] for x in assets), 34252527)
        self.assertTrue(all(x['provider'] == 'assets_owner_projection' and x['source'] == x['target'] for x in assets))
        metadata = beta.component_metadata(new, m)
        self.assertEqual(len(metadata), 38)
        beta.validate_target_union(foundation['final_manifest'], metadata, assets, m)
        subset = []
        for component, row in new:
            selected = [t for t in component['targets'] if t['path'] in c.CURRENT]
            if selected: subset.append(({**component, 'targets': selected}, row))
        payload, report = m.compose(Path(plan['foundation']), subset)
        self.assertEqual(set(payload), c.CURRENT)
        self.assertEqual(payload, desired)
        for name, row in report['targets'].items():
            self.assertEqual(c.inverse_bytes(payload[name], row['inverse_spans']), before.get(name, b''))
        duplicate = copy.deepcopy(basic_assets); duplicate[0]['path'] = old_assets[0]['target']
        with self.assertRaisesRegex(ValueError, 'Duplicate/case'): c.unified_assets(old_assets, duplicate, m)
        io.verify()


class SourcePublication(unittest.TestCase):
    def run_fixture(self, root, out, state):
        with mock.patch.object(c, 'prepare', return_value=state):
            return c.build(root / 'input.json', 'owned-test', out)

    def test_source_output_uses_real_beta_asset_validator_and_has_no_full_runtime_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); state = fixture_state(root); out = root / 'out'
            result = self.run_fixture(root, out, state)
            receipt = json.loads((out / c.RECEIPT).read_bytes())
            self.assertEqual(receipt['status'], 'SOURCE_CANDIDATE_COMPLETE')
            self.assertFalse(receipt['full_runtime_verified'])
            self.assertEqual(receipt['native_tests'], 'UNRUN')
            self.assertFalse(result['installed_save_or_game_access'])
            self.assertTrue((out / 'asset-projection/data/ui/owned.tga').is_file())

    def test_existing_output_is_never_reused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); state = fixture_state(root); out = root / 'out'; out.mkdir()
            with self.assertRaisesRegex(ValueError, 'nonexistent'):
                self.run_fixture(root, out, state)
            self.assertEqual(list(out.iterdir()), [])

    def test_failed_output_readback_never_issues_success_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); state = fixture_state(root); out = root / 'out'
            with mock.patch.object(state['merger'], 'verify_written', side_effect=ValueError('injected readback')):
                with self.assertRaisesRegex(ValueError, 'injected readback'):
                    self.run_fixture(root, out, state)
            self.assertFalse((out / c.RECEIPT).exists())

    def test_input_drift_before_publication_keeps_partial_unqualified(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); state = fixture_state(root); out = root / 'out'
            count = [0]
            def verify():
                count[0] += 1
                if count[0] == 3: raise ValueError('injected source drift')
            state['io'].verify = verify
            with self.assertRaisesRegex(ValueError, 'injected source drift'):
                self.run_fixture(root, out, state)
            self.assertFalse((out / c.RECEIPT).exists())
            self.assertTrue((out / (c.RECEIPT + '.pending')).exists())

    def test_postpublication_asset_corruption_quarantines_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); state = fixture_state(root); out = root / 'out'
            def verify():
                if (out / c.RECEIPT).exists():
                    (out / 'asset-projection/data/ui/owned.tga').write_bytes(b'corrupted')
            state['io'].verify = verify
            with self.assertRaisesRegex(ValueError, 'readback differs'):
                self.run_fixture(root, out, state)
            self.assertFalse((out / c.RECEIPT).exists())
            self.assertTrue((out / ('FAILED-' + c.RECEIPT)).exists())

    def test_postpublication_source_failure_quarantines_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); state = fixture_state(root); out = root / 'out'
            def verify():
                if (out / c.RECEIPT).exists(): raise ValueError('postpublication input drift')
            state['io'].verify = verify
            with self.assertRaisesRegex(ValueError, 'postpublication input drift'):
                self.run_fixture(root, out, state)
            self.assertFalse((out / c.RECEIPT).exists())
            self.assertTrue((out / ('FAILED-' + c.RECEIPT)).exists())


if __name__ == '__main__':
    unittest.main()
