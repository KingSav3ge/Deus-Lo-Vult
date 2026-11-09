import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

TOOL = Path(__file__).resolve().parents[1] / 'tools/build_1180_beta_candidate.py'
spec = importlib.util.spec_from_file_location('beta_candidate', TOOL)
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
MERGER = Path(os.environ.get('DLVA_BYTE_MERGER_FIXTURE',
    str(Path(__file__).resolve().parents[1] / 'tools/merge_1180_beta_components.py')))


class OrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dlva-beta-orchestrator-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / 'repo'
        (self.repo / 'tools').mkdir(parents=True)
        self.builder = self.repo / 'tools/build_current_1180.py'
        self.builder.write_bytes(b'fixture builder, never executed\n')
        self.plan = self.repo / 'profiles/1180-observed/BUILD-INPUTS.json'
        self.plan.parent.mkdir(parents=True)
        self.plan.write_bytes(b.json_bytes({'engine': copy.deepcopy(b.ENGINE)}))
        self.image = self.root / 'admitted-source-image'; self.image.mkdir()
        self.provider = self.root / 'base-game'; (self.provider / 'data').mkdir(parents=True)
        (self.provider / 'data/new.dds').write_bytes(b'reviewed DDS fixture bytes')
        self.inputs = self.root / 'inputs'; self.inputs.mkdir()
        self.output = self.root / 'candidate'
        self.m, _, _ = b.load_merger(MERGER)
        self.files = {'data/scenario.txt': b'abc 400\n', 'Launch-DLVA.cmd': b'exit /b 3\n',
                      'Verify-DLVA.ps1': b'fixture text, never executed\n',
                      'dlva.cfg': b'auto_save=false\n', 'data/text/name_verifier.exe': b'inert declared fixture',
                      'data/models_strat/resource_tin.CAS': b'existing tin',
                      'data/ui/resource_grain.tga': b'existing grain'}
        for name, raw in self.files.items():
            path = self.image / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
        self.manifest = {name: self.m.fingerprint(raw) for name, raw in self.files.items()}
        controls = {name: self.manifest[name] for name in b.CONTROLS}
        binding = b.binding(self.manifest, self.m)
        self.receipt = {'schema': 'dlva-current-1180-build-receipt/1', 'final_manifest': self.manifest,
            'engine': copy.deepcopy(b.ENGINE),
            'source_repository_commit': b.PROVENANCE_COMMIT, 'controls': 'observed', 'derived_controls': {},
            'native_tests': 'UNRUN', 'native_activation': 'HELD', 'repairs': {'selected': ['host5', 'ireland-model-case']},
            'terrain': {'selected': ['etna', 'eryri']}, 'map_components': {'selected': ['ometepe-rincon']},
            'region_optimization': {'selected': ['americas']}, 'site_repairs': {'selected': []},
            'saved_user_edits': {'selected': False}}
        self.receipt_raw = b.json_bytes(self.receipt)
        (self.image / b.RECEIPT).write_bytes(self.receipt_raw)
        for name, value in [('BUILDER_SHA', b.digest(self.builder.read_bytes())), ('BASE_BINDING', binding),
                            ('SOURCE_IMAGE_RECEIPT_SHA', b.digest(self.receipt_raw)), ('CONTROLS', controls),
                            ('INERT_EXE_PIN', self.manifest[b.INERT_EXE])]:
            patcher = mock.patch.object(b, name, value); patcher.start(); self.addCleanup(patcher.stop)
        identity = mock.patch.object(b, 'source_identity', return_value={'head': 'a' * 40, 'status_porcelain': ''})
        identity.start(); self.addCleanup(identity.stop)
        original = self.files['data/scenario.txt']
        self.component = {'schema': self.m.COMPONENT_SCHEMA, 'id': 'population-fixture', 'targets': [{
            'path': 'data/scenario.txt', 'before': self.m.fingerprint(original),
            'after': self.m.fingerprint(b'abc 1200\n'),
            'spans': [{'offset': 4, 'old_hex': b'400'.hex(), 'new_hex': b'1200'.hex()}]}]}
        self.selection, self.selection_pin = self.write_selection(self.component)
        self.args = b.parser().parse_args(['--repo-root', str(self.repo), '--source-image', str(self.image),
            '--merge-tool', str(MERGER), '--selection', str(self.selection),
            '--selection-sha256', self.selection_pin, '--output-new', str(self.output)])

    def write_selection(self, component):
        raw = b.json_bytes(component); path = self.inputs / 'component.json'; path.write_bytes(raw)
        selection = b.json_bytes({'schema': self.m.SELECTION_SCHEMA,
            'components': [{'path': 'component.json', 'sha256': b.digest(raw)}]})
        selected = self.inputs / 'selection.json'; selected.write_bytes(selection)
        return selected, b.digest(selection)

    def reselect(self, component):
        self.args.selection, self.args.selection_sha256 = self.write_selection(component)

    def additions(self, rows=None):
        if rows is None:
            rows = [{'provider': 'base_game', 'source': 'data/new.dds', 'target': 'data/new.dds',
                     'fingerprint': b.fingerprint_file(self.provider / 'data/new.dds')}]
        raw = b.json_bytes({'schema': 'dlva-beta-external-additions/1', 'files': rows})
        path = self.inputs / 'additions.json'; path.write_bytes(raw)
        self.args.external_additions, self.args.external_additions_sha256 = path, b.digest(raw)
        self.args.base_game = self.provider
        return rows

    def owner_additions(self):
        root = self.root / 'owner-projection'
        source = root / 'native-candidate/data/models_unit/owner.CAS'
        source.parent.mkdir(parents=True)
        source.write_bytes(b'reviewed owner CAS fixture')
        row = {'provider': 'assets_owner_projection',
               'source': 'native-candidate/data/models_unit/owner.CAS',
               'target': 'data/models_unit/owner.CAS', 'fingerprint': b.fingerprint_file(source)}
        self.args.asset_projection = root
        return row

    def test_source_image_assembly_replaces_receipt_and_preserves_inputs(self):
        report = b.build(self.args)
        self.assertEqual(report['status'], 'PASS_SOURCE_ONLY')
        payload = self.output / 'payload'
        self.assertEqual((payload / 'data/scenario.txt').read_bytes(), b'abc 1200\n')
        self.assertEqual((self.image / 'data/scenario.txt').read_bytes(), b'abc 400\n')
        self.assertEqual((self.image / b.RECEIPT).read_bytes(), self.receipt_raw)
        self.assertEqual((self.output / 'evidence/BASE-BUILD-RECEIPT.json').read_bytes(), self.receipt_raw)
        self.assertEqual((self.output / 'evidence/BASE-BUILD-RECEIPT.original.json').read_bytes(), self.receipt_raw)
        final = json.loads((payload / b.RECEIPT).read_bytes())
        self.assertEqual(final['schema'], 'dlva-beta-source-build-receipt/1')
        self.assertEqual(final['native_tests'], 'UNRUN')
        self.assertEqual(final['native_activation'], 'HELD_NOT_RUNNABLE')
        self.assertFalse(final['foundation']['fresh_original_provider_replay'])
        self.assertEqual(final['source_repository_commit'], b.PROVENANCE_COMMIT)
        self.assertEqual(final['source_execution']['head'], 'a' * 40)
        self.assertEqual(final['engine'], b.ENGINE)
        self.assertFalse(final['executed_tools']['cold_builder']['executed'])
        self.assertEqual(final['final_manifest']['data/scenario.txt'], self.m.fingerprint(b'abc 1200\n'))
        for name, pin in b.CONTROLS.items():
            self.assertEqual(final['final_manifest'][name], pin)
        self.assertFalse(final['native_or_history_or_mechanics_gates_resolved_by_merge'])

    def test_optional_finite_addition_is_absent_and_read_back(self):
        self.additions()
        b.build(self.args)
        final = json.loads((self.output / 'payload' / b.RECEIPT).read_bytes())
        self.assertEqual((self.output / 'payload/data/new.dds').read_bytes(), b'reviewed DDS fixture bytes')
        self.assertIn('data/new.dds', final['final_manifest'])
        self.assertEqual(len(final['external_additions']['selected']), 1)

    def test_owner_projection_addition_retains_distinct_provider_provenance(self):
        row = self.owner_additions(); self.additions([row]); self.args.base_game = None
        b.build(self.args)
        final = json.loads((self.output / 'payload' / b.RECEIPT).read_bytes())
        self.assertEqual((self.output / 'payload' / row['target']).read_bytes(), b'reviewed owner CAS fixture')
        self.assertEqual(final['external_additions']['selected'][0]['provider'], 'assets_owner_projection')
        self.assertEqual(final['external_additions']['provider_roots'],
                         {'assets_owner_projection': str(self.args.asset_projection)})
        self.assertEqual(final['engine'], b.ENGINE)
        self.assertEqual(final['native_activation'], 'HELD_NOT_RUNNABLE')

    def test_mixed_two_providers_are_named_and_copied_without_relabelling(self):
        owner = self.owner_additions(); base = self.additions()[0]; self.additions([owner, base])
        b.build(self.args)
        final = json.loads((self.output / 'payload' / b.RECEIPT).read_bytes())
        self.assertEqual(set(final['external_additions']['provider_roots']), {'base_game', 'assets_owner_projection'})
        self.assertEqual(set(final['final_manifest']) - set(self.manifest), {owner['target'], base['target']})

    def test_owner_provider_root_is_required_and_has_no_base_fallback(self):
        row = self.owner_additions(); self.additions([row]); self.args.asset_projection = None
        with self.assertRaisesRegex(ValueError, 'Explicit --asset-projection'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_provider_root_alias_cannot_disguise_owner_assets_as_base(self):
        row = self.owner_additions(); self.additions([row]); self.args.asset_projection = self.provider
        with self.assertRaisesRegex(ValueError, 'roots must be disjoint'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_owner_projection_output_and_cross_provider_collision_rejected(self):
        owner = self.owner_additions(); base = self.additions()[0]
        self.additions([owner]); self.args.output_new = self.args.asset_projection / 'new-output'
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            b.build(self.args)
        self.assertFalse(self.args.output_new.exists())
        self.args.output_new = self.output
        owner['target'] = 'data/NEW.dds'; self.additions([owner, base])
        with self.assertRaisesRegex(ValueError, 'Duplicate/case'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_cross_provider_file_prefix_collision_is_rejected_before_output(self):
        owner = self.owner_additions(); base = self.additions()[0]
        owner['target'] = 'data/new.dds/child.dds'; self.additions([owner, base])
        with self.assertRaisesRegex(ValueError, 'prefix collision'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_owner_projection_copy_truncation_cannot_issue_success_receipt(self):
        row = self.owner_additions(); self.additions([row])
        def match(path, mode): return mode == 'xb' and path == self.output / 'payload' / row['target']
        with self._write_fault(match, lambda raw: raw[:-1]):
            with self.assertRaisesRegex(ValueError, 'Copied payload/source readback'):
                b.build(self.args)
        self.assertFalse((self.output / 'payload' / b.RECEIPT).exists())
        self.assertEqual((self.args.asset_projection / row['source']).read_bytes(), b'reviewed owner CAS fixture')

    def test_owner_projection_source_change_during_copy_is_detected(self):
        row = self.owner_additions(); self.additions([row])
        watched = self.args.asset_projection / row['source']
        original = b.fingerprint_file
        count = 0
        def changed(path):
            nonlocal count
            if Path(path) == watched:
                count += 1
                if count == 3:
                    watched.write_bytes(b'changed during test-owned copy')
            return original(path)
        with mock.patch.object(b, 'fingerprint_file', side_effect=changed):
            with self.assertRaisesRegex(ValueError, 'Copied payload/source readback'):
                b.build(self.args)
        self.assertGreaterEqual(count, 3)
        self.assertFalse((self.output / 'payload' / b.RECEIPT).exists())

    def test_wrong_source_receipt_fails_before_output(self):
        (self.image / b.RECEIPT).write_bytes(self.receipt_raw + b' ')
        with self.assertRaisesRegex(ValueError, 'Source-image receipt'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_missing_or_substituted_engine_in_foundation_receipt_rejected(self):
        for field in ('missing', 'path', 'bytes', 'sha256'):
            changed = copy.deepcopy(self.receipt)
            if field == 'missing': changed.pop('engine')
            else: changed['engine'][field] = {'path': 'other.exe', 'bytes': 1, 'sha256': '0'*64}[field]
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'engine declaration'):
                b.validate_base_receipt(b.json_bytes(changed), self.m)

    def test_engine_plan_rejection_precedes_any_output_or_cold_invocation(self):
        donor = self.root / 'donor'; donor.mkdir()
        for mode in ('image', 'cold'):
            self.args.source_image = self.image if mode == 'image' else None
            self.args.donor_backup = None if mode == 'image' else donor
            for engine in (None, dict(b.ENGINE, sha256='0'*64)):
                self.plan.write_bytes(b.json_bytes({} if engine is None else {'engine': engine}))
                with mock.patch.object(b, 'run_cold', side_effect=AssertionError('must not run')) as run:
                    with self.subTest(mode=mode, engine=engine), self.assertRaisesRegex(ValueError, 'engine declaration'):
                        b.build(self.args)
                run.assert_not_called()
                self.assertFalse(self.output.exists())

    def test_real_qa_candidate_identity_accepts_new_serialized_engine_and_cfg(self):
        checker = os.environ.get('DLVA_BETA_ACCEPTANCE_FIXTURE')
        actual = os.environ.get('DLVA_REAL_BETA_SOURCE_IMAGE')
        if not checker or not actual:
            self.skipTest('Explicit actual QA checker/real cfg input is not configured')
        cfg = (Path(actual) / 'dlva.cfg').read_bytes()
        self.assertEqual(self.m.fingerprint(cfg)['sha256'],
                         '4ae50539b1129a7de306f8760f54d8f3e91334eacc1b56699bd76ce584f65a2c')
        (self.image / 'dlva.cfg').write_bytes(cfg)
        self.manifest['dlva.cfg'] = self.m.fingerprint(cfg)
        b.CONTROLS['dlva.cfg'] = self.manifest['dlva.cfg']
        self.receipt_raw = b.json_bytes(self.receipt)
        (self.image / b.RECEIPT).write_bytes(self.receipt_raw)
        b.SOURCE_IMAGE_RECEIPT_SHA = b.digest(self.receipt_raw)
        b.BASE_BINDING = b.binding(self.manifest, self.m)
        self.reselect(self.cfg_component())
        b.build(self.args)
        checker_path = Path(checker)
        qa_spec = importlib.util.spec_from_file_location('actual_beta_acceptance', checker_path)
        qa = importlib.util.module_from_spec(qa_spec); qa_spec.loader.exec_module(qa)
        root = self.output / 'payload'; receipt_path = root / b.RECEIPT
        raw = receipt_path.read_bytes(); receipt = json.loads(raw)
        ledger = {'candidate': {'immutable': True, 'sealed_by': 'unit-integrator',
            'source_commit': 'a'*40, 'root': str(root),
            'receipt': {'path': str(receipt_path), **self.m.fingerprint(raw)},
            'expected_managed_files': len(receipt['final_manifest'])}, 'gates': {},
            'evidence_roots': [], 'protected_roots': []}
        result = qa.evaluate(ledger)
        self.assertEqual(result['gates']['candidate_identity']['status'], 'PASS')
        self.assertFalse(result['beta_ready'])
        self.assertFalse(result['native_actions_performed_by_checker'])
        self.assertTrue(all(value['status'] == 'UNRUN' for name, value in result['gates'].items()
                            if name.startswith('native_')))
        self.assertEqual(receipt['engine'], b.ENGINE)
        self.assertEqual(receipt['final_manifest']['dlva.cfg'], b.BETA_CFG_PIN)
        # Reproduce the former interop failure without weakening the checker.
        receipt.pop('engine'); missing = b.json_bytes(receipt); receipt_path.write_bytes(missing)
        ledger['candidate']['receipt'].update(self.m.fingerprint(missing))
        rejected = qa.evaluate(ledger)
        self.assertEqual(rejected['gates']['candidate_identity']['status'], 'FAILED')
        self.assertFalse(rejected['beta_ready'])

    def test_source_image_one_byte_drift_fails_before_output(self):
        (self.image / 'data/scenario.txt').write_bytes(b'abc 401\n')
        with self.assertRaisesRegex(ValueError, 'Payload fingerprint'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_partial_caller_manifest_cannot_replace_fixed_binding(self):
        changed = copy.deepcopy(self.receipt); changed['final_manifest'].pop('data/scenario.txt')
        with self.assertRaisesRegex(ValueError, 'Complete optimized foundation'):
            b.validate_base_receipt(b.json_bytes(changed), self.m)

    def test_substituted_inert_executable_fails_before_output(self):
        (self.image / b.INERT_EXE).write_bytes(b'substituted tool')
        with self.assertRaisesRegex(ValueError, 'Payload fingerprint'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_extra_executable_fails_before_output(self):
        (self.image / 'unexpected.exe').write_bytes(b'not admitted')
        with self.assertRaisesRegex(ValueError, 'Unadmitted executable'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_extra_source_cache_save_and_plain_file_fail(self):
        for name in ('map.rwm', 'data/test.cache', 'saves/fresh.sav', 'extra.txt'):
            with self.subTest(name=name):
                extra = self.image / name; extra.parent.mkdir(parents=True, exist_ok=True); extra.write_bytes(b'x')
                with self.assertRaises(ValueError):
                    b.build(self.args)
                self.assertFalse(self.output.exists())
                # Only test-owned fixture files are removed; no production API deletes.
                extra.unlink()

    def test_empty_save_directory_is_not_an_admitted_source_image(self):
        (self.image / 'saves').mkdir()
        with self.assertRaisesRegex(ValueError, 'Save directories'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_named_game_source_image_ancestry_refused(self):
        (self.image / 'M2EX.exe').write_bytes(b'test-only sentinel, never executed')
        with self.assertRaisesRegex(ValueError, 'game-installation ancestry'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_existing_source_and_game_output_refused(self):
        original = self.args.output_new
        for output in (self.image / 'new', self.repo / 'new', self.inputs / 'new'):
            self.args.output_new = output
            with self.assertRaisesRegex(ValueError, 'overlaps'):
                b.build(self.args)
            self.assertFalse(output.exists())
        game = self.root / 'game'; (game / 'mods').mkdir(parents=True)
        (game / 'medieval2.exe').write_bytes(b'never executed')
        self.args.output_new = game / 'mods/new'
        with self.assertRaisesRegex(ValueError, 'game installation'):
            b.build(self.args)
        self.args.output_new = original; self.output.mkdir()
        with self.assertRaisesRegex(ValueError, 'nonexistent'):
            b.build(self.args)

    def test_orchestrator_own_source_tree_is_protected_even_with_other_repo(self):
        self.args.output_new = TOOL.parent.parent / 'must-not-be-created-test'
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            b.build(self.args)
        self.assertFalse(self.args.output_new.exists())

    def test_incoming_controls_or_runtime_outputs_or_code_are_rejected(self):
        for name in ('dlva.cfg', 'BUILD-RECEIPT.json', 'Launch-DLVA.cmd', 'Verify-DLVA.ps1',
                     'data/new.exe', 'data/new.py', 'saves/new.sav', 'map.rwm', 'preferences/player.txt'):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'cannot amend'):
                b.protected_target(name)

    def test_component_case_alias_and_file_prefix_collisions_rejected(self):
        with self.assertRaisesRegex(ValueError, 'aliases'):
            b.validate_target_union(self.manifest, {'DATA/SCENARIO.TXT': None}, [], self.m)
        # Intervening a-b defeats an adjacent-sorted-pair-only prefix check.
        names = {'data/a': {'bytes': 0, 'sha256': '0'*64}, 'data/a-b': {'bytes': 0, 'sha256': '0'*64}}
        with self.assertRaisesRegex(ValueError, 'prefix collision'):
            b.validate_target_union(names, {'data/a/child': None}, [], self.m)

    def test_component_declared_baseline_mismatch_fails_before_copy(self):
        self.component['targets'][0]['before']['bytes'] += 1
        self.reselect(self.component)
        with mock.patch.object(b, 'copy_pinned', side_effect=AssertionError('must not copy')) as copy_call:
            with self.assertRaisesRegex(ValueError, 'baseline declaration differs'):
                b.build(self.args)
        copy_call.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_existing_tin_or_case_alias_addition_cannot_overwrite(self):
        for name in ('data/models_strat/resource_tin.CAS', 'DATA/MODELS_STRAT/RESOURCE_TIN.CAS'):
            rows = self.additions(); rows[0]['target'] = name
            with self.assertRaisesRegex(ValueError, 'must be absent'):
                b.validate_target_union(self.manifest, {}, rows, self.m)

    def test_addition_cannot_overlap_byte_component_target(self):
        rows = self.additions(); rows[0]['target'] = 'data/new.dds'
        with self.assertRaisesRegex(ValueError, 'must be absent'):
            b.validate_target_union(self.manifest, {'data/new.dds': None}, rows, self.m)

    def test_addition_schema_provider_code_and_path_rejections(self):
        good = self.additions()[0]
        variants = []
        for key, value in [('provider', 'donor'), ('target', '../escape.dds'),
                           ('target', 'data/new.exe'), ('source', 'data/new.py')]:
            row = dict(good); row[key] = value; variants.append(row)
        row = dict(good); row['unexpected'] = True; variants.append(row)
        for row in variants:
            self.additions([row])
            with self.subTest(row=row), self.assertRaises(ValueError):
                b.build(self.args)
            self.assertFalse(self.output.exists())

    def test_addition_duplicate_case_and_fingerprint_drift_fail(self):
        row = self.additions()[0]; second = dict(row); second['target'] = 'data/NEW.DDS'
        self.additions([row, second])
        with self.assertRaisesRegex(ValueError, 'Duplicate/case'):
            b.build(self.args)
        self.additions([row]); (self.provider / 'data/new.dds').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'External asset fingerprint'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_addition_pin_pair_and_base_root_are_explicit(self):
        self.additions(); self.args.external_additions_sha256 = None
        with self.assertRaisesRegex(ValueError, 'supplied together'):
            b.build(self.args)
        self.additions(); self.args.base_game = None
        with self.assertRaisesRegex(ValueError, 'Explicit --base-game'):
            b.build(self.args)

    def test_metadata_only_never_claims_payload_proof_or_writes(self):
        self.args.output_new = None; self.args.metadata_only = True
        self.additions(); (self.provider / 'data/new.dds').write_bytes(b'not yet checked')
        with mock.patch.object(b, 'verify_tree', side_effect=AssertionError('heavy read')), \
             mock.patch.object(b, 'verify_additions', side_effect=AssertionError('asset read')):
            report = b.build(self.args)
        self.assertEqual(report['status'], 'METADATA_ONLY_NOT_PAYLOAD_VERIFIED')
        self.assertFalse(report['payloads_verified']); self.assertEqual(report['writes'], 0)
        self.assertFalse(self.output.exists())

    def cfg_component(self):
        return {'schema': self.m.COMPONENT_SCHEMA, 'id': b.BETA_CFG_ID,
                'targets': [{'path': 'dlva.cfg', 'before': copy.deepcopy(b.CONTROLS['dlva.cfg']),
                    'after': copy.deepcopy(b.BETA_CFG_PIN), 'spans': copy.deepcopy(b.BETA_CFG_SPANS)}]}

    def test_unreviewed_cfg_id_is_rejected_before_copy(self):
        component = self.cfg_component(); component['id'] = 'unreviewed-cfg'
        self.reselect(component)
        with self.assertRaisesRegex(ValueError, 'exact reviewed owned-candidate cfg'):
            b.build(self.args)
        self.assertFalse(self.output.exists())

    def test_cfg_postimage_span_and_target_scope_cannot_be_weakened(self):
        for change in ('hash', 'span', 'extra-target'):
            component = self.cfg_component()
            if change == 'hash': component['targets'][0]['after']['sha256'] = '0' * 64
            elif change == 'span': component['targets'][0]['spans'][1]['new_hex'] = b'false'.hex()
            else: component['targets'].append(copy.deepcopy(self.component['targets'][0]))
            self.reselect(component)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'exact reviewed owned-candidate cfg'):
                b.build(self.args)
            self.assertFalse(self.output.exists())

    def test_exact_reviewed_cfg_is_bound_as_derived_source_not_native_control_override(self):
        actual = os.environ.get('DLVA_REAL_BETA_SOURCE_IMAGE')
        if not actual:
            self.skipTest('Explicit real cfg input is not configured')
        raw = (Path(actual) / 'dlva.cfg').read_bytes()
        self.assertEqual(self.m.fingerprint(raw), {
            'bytes': 275, 'sha256': '4ae50539b1129a7de306f8760f54d8f3e91334eacc1b56699bd76ce584f65a2c'})
        (self.image / 'dlva.cfg').write_bytes(raw)
        self.manifest['dlva.cfg'] = self.m.fingerprint(raw)
        b.CONTROLS['dlva.cfg'] = self.manifest['dlva.cfg']
        self.receipt_raw = b.json_bytes(self.receipt)
        (self.image / b.RECEIPT).write_bytes(self.receipt_raw)
        b.SOURCE_IMAGE_RECEIPT_SHA = b.digest(self.receipt_raw)
        b.BASE_BINDING = b.binding(self.manifest, self.m)
        component = self.cfg_component(); self.reselect(component)
        report = b.build(self.args)
        self.assertEqual(report['native_activation'], 'HELD_NOT_RUNNABLE')
        expected = raw.replace(b'mods/DLVA_R9_RuntimeTest', b'mods/Deus_Lo_Vult_Ascendance_Beta_1180', 1)
        expected = expected.replace(b'auto_save = false', b'auto_save = true', 1)
        self.assertEqual((self.output / 'payload/dlva.cfg').read_bytes(), expected)
        self.assertEqual((self.image / 'dlva.cfg').read_bytes(), raw)
        receipt = json.loads((self.output / 'payload' / b.RECEIPT).read_bytes())
        self.assertEqual(receipt['controls'], 'observed_inert_launcher_with_explicit_candidate_cfg')
        self.assertEqual(receipt['derived_controls']['dlva.cfg']['fields'], ['mod', 'auto_save'])
        self.assertEqual(receipt['final_manifest']['dlva.cfg'], b.BETA_CFG_PIN)
        for name in ('Launch-DLVA.cmd', 'Verify-DLVA.ps1'):
            self.assertEqual(receipt['final_manifest'][name], b.CONTROLS[name])

    def test_metadata_only_output_combination_refused(self):
        self.args.metadata_only = True
        with self.assertRaisesRegex(ValueError, '--metadata-only'):
            b.build(self.args)

    def test_pinned_builder_or_merger_mutation_refused(self):
        self.builder.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'builder hash'):
            b.build(self.args)
        with self.assertRaisesRegex(ValueError, 'merge tool hash'):
            b.load_merger(self.builder)
        self.assertFalse(self.output.exists())

    def test_byte_preimage_drift_is_not_a_whole_file_replacement(self):
        self.component['targets'][0]['spans'][0]['old_hex'] = b'500'.hex()
        self.reselect(self.component)
        with self.assertRaisesRegex(ValueError, 'Span preimage'):
            b.build(self.args)
        self.assertEqual((self.output / 'payload/data/scenario.txt').read_bytes(), b'abc 400\n')
        self.assertFalse((self.output / 'payload' / b.RECEIPT).exists())

    def test_source_image_failure_never_calls_original_donor_route(self):
        (self.image / 'data/scenario.txt').write_bytes(b'bad')
        with mock.patch.object(b, 'run_cold', side_effect=AssertionError('forbidden fallback')) as call:
            with self.assertRaisesRegex(ValueError, 'Payload fingerprint'):
                b.build(self.args)
        call.assert_not_called()

    def test_fixed_cold_command_has_no_plan_control_or_native_override(self):
        command = b.cold_command(self.repo, self.root / 'donor', self.root / 'owned/payload')
        self.assertEqual(command[command.index('--controls') + 1], 'observed')
        self.assertEqual(command.count('--repair'), 2)
        self.assertIn('americas', command)
        for flag in ('--plan', '--saved-user-edits', '--site-repair', '--skip-native', '--force'):
            self.assertNotIn(flag, command)

    def test_cold_route_uses_only_pinned_fixed_invocation(self):
        self.args.source_image = None; self.args.donor_backup = self.root / 'donor'; self.args.donor_backup.mkdir()
        commands = []
        def fake_run(command, repo, evidence):
            commands.append(command)
            shutil.copytree(self.image, Path(command[-1]))
        with mock.patch.object(b, 'run_cold', side_effect=fake_run):
            report = b.build(self.args)
        self.assertEqual(report['foundation_mode'], 'original_donor_cold')
        self.assertEqual(commands[0], b.cold_command(self.repo, self.args.donor_backup, self.output / 'payload'))
        receipt = json.loads((self.output / 'payload' / b.RECEIPT).read_bytes())
        self.assertTrue(receipt['foundation']['fresh_original_provider_replay'])
        self.assertTrue(receipt['executed_tools']['cold_builder']['executed'])

    def test_cold_failure_preserves_partial_and_never_falls_back(self):
        self.args.source_image = None; self.args.donor_backup = self.root / 'donor'; self.args.donor_backup.mkdir()
        def fail(command, repo, evidence):
            target = Path(command[-1]); target.mkdir(); (target / 'partial').write_bytes(b'keep')
            raise ValueError('cold failed, no fallback')
        with mock.patch.object(b, 'run_cold', side_effect=fail):
            with self.assertRaisesRegex(ValueError, 'no fallback'):
                b.build(self.args)
        self.assertEqual((self.output / 'payload/partial').read_bytes(), b'keep')
        self.assertEqual(json.loads((self.output / 'BETA-STATUS.json').read_bytes())['status'], 'FAILED_PARTIAL_OUTPUT_RETAINED')

    def _write_fault(self, match, transform):
        original = Path.open
        class Fault:
            def __init__(self, stream): self.stream = stream
            def __enter__(self): self.stream.__enter__(); return self
            def __exit__(self, *args): return self.stream.__exit__(*args)
            def write(self, raw): self.stream.write(transform(raw)); return len(raw)
        def patched(path, mode='r', *args, **kwargs):
            stream = original(path, mode, *args, **kwargs)
            return Fault(stream) if match(path, mode) else stream
        return mock.patch.object(Path, 'open', patched)

    def test_owned_replacement_truncation_keeps_base_receipt_only_in_evidence(self):
        def match(path, mode): return mode == 'wb' and path == self.output / 'payload/data/scenario.txt'
        with self._write_fault(match, lambda raw: raw[:-1]):
            with self.assertRaisesRegex(ValueError, 'readback'):
                b.build(self.args)
        self.assertFalse((self.output / 'payload' / b.RECEIPT).exists())
        self.assertEqual((self.output / 'evidence/BASE-BUILD-RECEIPT.json').read_bytes(), self.receipt_raw)

    def test_pending_beta_receipt_corruption_cannot_leave_success_receipt(self):
        def match(path, mode): return mode == 'xb' and path.name == 'BETA-BUILD-RECEIPT.pending.json'
        with self._write_fault(match, lambda raw: raw[:-1]):
            with self.assertRaisesRegex(ValueError, 'readback'):
                b.build(self.args)
        self.assertFalse((self.output / 'payload' / b.RECEIPT).exists())
        self.assertTrue((self.output / 'evidence/BETA-BUILD-RECEIPT.pending.json').exists())

    def test_engine_field_loss_during_receipt_write_is_rejected(self):
        def match(path, mode): return mode == 'xb' and path.name == 'BETA-BUILD-RECEIPT.pending.json'
        def remove_engine(raw):
            receipt = json.loads(raw); receipt.pop('engine'); return b.json_bytes(receipt)
        with self._write_fault(match, remove_engine):
            with self.assertRaisesRegex(ValueError, 'readback'):
                b.build(self.args)
        self.assertFalse((self.output / 'payload' / b.RECEIPT).exists())
        self.assertEqual((self.output / 'evidence/BASE-BUILD-RECEIPT.json').read_bytes(), self.receipt_raw)

    def test_final_payload_corruption_quarantines_new_receipt(self):
        original = Path.rename
        def corrupt(path, target):
            result = original(path, target)
            if path.name == 'BETA-BUILD-RECEIPT.pending.json':
                (self.output / 'payload/data/scenario.txt').write_bytes(b'corrupt')
            return result
        with mock.patch.object(Path, 'rename', corrupt):
            with self.assertRaisesRegex(ValueError, 'Payload fingerprint'):
                b.build(self.args)
        self.assertFalse((self.output / 'payload' / b.RECEIPT).exists())
        self.assertTrue((self.output / 'evidence/FAILED-BUILD-RECEIPT.json').exists())

    def test_final_receipt_corruption_quarantines_new_receipt(self):
        original = Path.rename
        def corrupt(path, target):
            result = original(path, target)
            if path.name == 'BETA-BUILD-RECEIPT.pending.json':
                Path(target).write_bytes(b'{"native_tests":"made up"}')
            return result
        with mock.patch.object(Path, 'rename', corrupt):
            with self.assertRaisesRegex(ValueError, 'Published beta receipt'):
                b.build(self.args)
        self.assertFalse((self.output / 'payload' / b.RECEIPT).exists())

    def test_source_identity_drift_cannot_issue_success(self):
        with mock.patch.object(b, 'source_identity', side_effect=[{'head': 'a'}, {'head': 'b'}]):
            with self.assertRaisesRegex(ValueError, 'Git identity/status changed'):
                b.build(self.args)
        self.assertFalse((self.output / 'payload' / b.RECEIPT).exists())

    def test_source_provider_symlink_rejected_when_privilege_available(self):
        link = self.provider / 'data/link.dds'
        try:
            link.symlink_to(self.provider / 'data/new.dds')
        except OSError as error:
            self.skipTest('Symlink fixture privilege unavailable: ' + str(error))
        rows = self.additions(); rows[0]['source'] = 'data/link.dds'; self.additions(rows)
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            b.build(self.args)


class ProductionBoundaryTests(unittest.TestCase):
    def test_cli_has_no_partial_plan_or_control_override_flags(self):
        for flag in ('--plan', '--controls', '--skip-native', '--force'):
            result = subprocess.run([sys.executable, '-I', '-S', '-B', str(TOOL), flag, 'x'],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)

    def test_cli_foundation_modes_are_mutually_exclusive(self):
        with mock.patch('sys.stderr', io.StringIO()), self.assertRaises(SystemExit):
            b.parser().parse_args(['--source-image', 'one', '--donor-backup', 'two',
                                  '--selection', 's', '--selection-sha256', '0'*64, '--metadata-only'])

    def test_real_metadata_receipt_binding_without_full_payload_read(self):
        fixture = os.environ.get('DLVA_REAL_BETA_SOURCE_IMAGE')
        if not fixture:
            self.skipTest('Explicit real source-image fixture is not configured')
        merger, _, _ = b.load_merger(MERGER)
        raw = (Path(fixture) / b.RECEIPT).read_bytes()
        receipt = b.validate_base_receipt(raw, merger, source_image=True)
        self.assertEqual(b.binding(receipt['final_manifest'], merger), b.BASE_BINDING)
        self.assertEqual(b.BASE_BINDING['files'], 18694)
        self.assertEqual(b.BASE_BINDING['bytes'], 5994291291)


if __name__ == '__main__':
    unittest.main()
