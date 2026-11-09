"""Tiny transition fixtures only; no installed runtime, process or native launch."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
import os

STAGE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_controls', STAGE / 'tools/native_1180_controls.py')
t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
REPO = Path(os.environ.get('DLVA_NATIVE_CONTROL_TEST_REPO', str(STAGE)))
w, m, _ = t.tools(REPO)


class SourceScopeTests(unittest.TestCase):
    def test_B_requires_no_component_and_GI_require_explicit_owner_component(self):
        originals = {t.SCRIPT: b'base script', t.SCENE: b'base scene'}
        self.assertEqual(t.variant_payload('B', None, originals, None, w, m)[0], originals)
        for variant in ['G', 'I', 'L']:
            with self.subTest(variant=variant), self.assertRaisesRegex(ValueError, 'pinned owner component'):
                t.variant_payload(variant, None, originals, None, w, m)
        with self.assertRaises(ValueError): t.variant_payload('B', None, originals, {}, w, m)

    def test_only_exact_two_native_paths_admitted(self):
        component = {'targets': [{'path': 'dlva.cfg'}]}
        with self.assertRaisesRegex(ValueError, 'Only exact script/scene'):
            t.variant_payload('I', None, {}, component, w, m)
        component['targets'][0]['path'] = '../campaign_script.txt'
        with self.assertRaises(ValueError): t.variant_payload('I', None, {}, component, w, m)

    def test_manifest_cannot_omit_or_add_control_files(self):
        for posts in [{t.SCRIPT: t.SCRIPT_B}, {t.SCRIPT: t.SCRIPT_B, t.SCENE: t.SCENE_B, 'dlva.cfg': w.BETA_CFG_PIN}]:
            with self.assertRaisesRegex(ValueError, 'Both complete'):
                t.inherited_manifest({}, posts, w, m)

    def test_owned_target_and_link_free_policy(self):
        with tempfile.TemporaryDirectory() as value:
            with self.assertRaisesRegex(ValueError, 'explicit owned Steam'):
                t.owned_runtime(Path(value), w)

    def test_process_query_fails_closed_on_live_game_unknown_or_query_failure(self):
        for stdout, code in [('[]', 1), ('null', 0), ('[{"Name":"M2EX.exe","ProcessId":123}]', 0)]:
            with self.subTest(stdout=stdout), patch.object(t.subprocess, 'run', return_value=types.SimpleNamespace(returncode=code, stdout=stdout)):
                with self.assertRaises(ValueError): t.no_game_processes()
        with patch.object(t.subprocess, 'run', return_value=types.SimpleNamespace(returncode=0, stdout='[]')):
            self.assertEqual(t.no_game_processes()['running'], [])

    def test_typed_source_identity_refuses_dirty_or_malformed(self):
        for value in [{'head': 'z' * 40, 'status_porcelain': ''}, {'head': 'a' * 40, 'status_porcelain': False},
                      {'head': 'a' * 40, 'status_porcelain': ' M tools/a'}]:
            with self.assertRaises(ValueError): t.clean_identity(value)


class TinyTransitionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.target = self.root / 'runtime'; self.repo = self.root / 'source'; self.base = self.root / 'sealed'
        self.planroot = self.root / 'plans/L'; self.txroot = self.root / 'transactions'
        for p in [self.target, self.repo, self.base, self.planroot, self.txroot]: p.mkdir(parents=True)
        self.old = {t.SCRIPT: b'B script', t.SCENE: b'fixed scene', 'data/untouched.txt': b'fixed other'}
        self.new = {**self.old, t.SCRIPT: b'L script'}
        for name, raw in self.old.items():
            p = self.target / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(raw)
        self.unmanaged = {'saves/existing.sav': b'user save', 'data/world/maps/base/map.rwm': b'static cache',
                          'logs/system.log.txt': b'existing log', 'user-preferences.cfg': b'user setting'}
        for name, raw in self.unmanaged.items():
            p = self.target / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(raw)
        self.unmanaged_before = {n: ((self.target / n).read_bytes(), (self.target / n).stat().st_mtime_ns) for n in self.unmanaged}
        current = b'unit predecessor receipt'; (self.target / w.RECEIPT).write_bytes(current)
        plan_path = self.planroot / t.PLAN; plan_path.write_bytes(b'unit source plan')
        self.identity = {'head': 'a' * 40, 'status_porcelain': ''}
        self.plan = {'variant': 'L', 'expected_manifest': {n: t.fp(b) for n, b in self.new.items()},
                     'source_execution': self.identity}
        self.plan['expected_manifest_binding'] = w.binding(self.plan['expected_manifest'], m)
        self.c = {'w': w, 'm': m, 'repo': self.repo, 'base': self.base, 'base_raw': b'unit base receipt',
            'target': self.target, 'identity': self.identity, 'plan': self.plan, 'plan_raw': b'unit source plan',
            'payload': {n: self.new[n] for n in t.ALLOWED}, 'changed': [t.SCRIPT],
            'current_path': self.target / w.RECEIPT, 'current_raw': current,
            'current_manifest': {n: t.fp(b) for n, b in self.old.items()},
            'predecessor': {'variant': 'B', 'schema': 'unit fixture'},
            'inputs': {plan_path: b'unit source plan'}, 'own_raw': Path(t.__file__).read_bytes()}
        self.args = types.SimpleNamespace(command='apply', plan=plan_path, current_plan=None,
                                         transaction_new=self.txroot / 'tx-01')
        self.processes = patch.object(t, 'no_game_processes', return_value={'running': []}); self.processes.start()
        self.git = patch.object(w, 'source_identity', return_value=self.identity); self.git.start()

    def tearDown(self):
        self.processes.stop(); self.git.stop(); self.temp.cleanup()

    def run_transition(self):
        def prepared(args):
            t.no_game_processes(); t.verify_managed(self.target, self.c['current_manifest'], w)
            if (self.target / w.RECEIPT).read_bytes() != self.c['current_raw']: raise ValueError('current receipt pin')
            return self.c
        with patch.object(t, 'prepare_transition', side_effect=prepared): return t.transition(self.args)

    def assert_unmanaged_exact(self):
        for name, (raw, mtime) in self.unmanaged_before.items():
            self.assertEqual((self.target / name).read_bytes(), raw)
            self.assertEqual((self.target / name).stat().st_mtime_ns, mtime)

    def test_valid_B_to_L_then_L_to_B_distinct_receipts_and_preserves_unmanaged(self):
        first = self.run_transition(); self.assertEqual(first['status'], 'APPLIED_VERIFIED')
        applied = json.loads((self.target / w.RECEIPT).read_bytes())
        self.assertEqual(applied['schema'], t.APPLIED_SCHEMA); self.assertEqual(applied['engine'], w.ENGINE)
        self.assertEqual(applied['cfg'], w.BETA_CFG_PIN); self.assertFalse(applied['beta_ready'])
        self.assertEqual(applied['applied_files'], [t.SCRIPT]); self.assert_unmanaged_exact()
        self.assertEqual((self.args.transaction_new / 'preimages' / t.SCRIPT).read_bytes(), b'B script')
        self.assertFalse((self.args.transaction_new / 'preimages' / t.SCENE).exists())
        self.c.update(current_raw=(self.target / w.RECEIPT).read_bytes(), current_manifest=self.plan['expected_manifest'],
                      predecessor={'variant': 'L', 'schema': t.APPLIED_SCHEMA})
        self.c['plan'] = {'variant': 'B', 'expected_manifest': {n: t.fp(b) for n, b in self.old.items()},
                         'source_execution': self.identity}
        self.c['plan']['expected_manifest_binding'] = w.binding(self.c['plan']['expected_manifest'], m)
        self.c['payload'] = {n: self.old[n] for n in t.ALLOWED}; self.args.transaction_new = self.txroot / 'tx-02'
        second = self.run_transition(); self.assertNotEqual(first['receipt'], second['receipt'])
        self.assertEqual((self.target / t.SCRIPT).read_bytes(), b'B script'); self.assert_unmanaged_exact()

    def test_wrong_preimage_unrelated_managed_or_receipt_refuses_before_backup(self):
        for path in [self.target / t.SCRIPT, self.target / 'data/untouched.txt', self.target / w.RECEIPT]:
            raw = path.read_bytes(); path.write_bytes(b'drift')
            with self.assertRaises(ValueError): self.run_transition()
            self.assertFalse(self.args.transaction_new.exists()); path.write_bytes(raw)

    def test_initial_running_game_refuses_without_transaction(self):
        with patch.object(t, 'no_game_processes', side_effect=ValueError('game running')):
            with self.assertRaises(ValueError): self.run_transition()
        self.assertFalse(self.args.transaction_new.exists())

    def test_late_game_after_backup_stops_before_retirement_no_rollback(self):
        original = w.checked_write; late = {'running': False}
        def write(path, raw, merger, exclusive=True):
            original(path, raw, merger, exclusive)
            if path.name == 'PREDECESSOR-BUILD-RECEIPT.json': late['running'] = True
        def process():
            if late['running']: raise ValueError('game appeared')
        with patch.object(w, 'checked_write', side_effect=write), patch.object(t, 'no_game_processes', side_effect=process):
            with self.assertRaises(ValueError): self.run_transition()
        self.assertEqual((self.target / w.RECEIPT).read_bytes(), self.c['current_raw'])
        self.assertEqual((self.target / t.SCRIPT).read_bytes(), b'B script'); self.assert_unmanaged_exact()

    def test_truncated_backup_prevents_retirement_and_keeps_partial(self):
        # Model stream corruption rather than changing the writer's expected bytes.
        original_open = Path.open
        class Truncate:
            def __init__(self, stream): self.stream = stream
            def __enter__(self): self.stream.__enter__(); return self
            def __exit__(self, *args): return self.stream.__exit__(*args)
            def write(self, raw): self.stream.write(raw[:-1]); return len(raw)
        def opened(path, mode='r', *a, **k):
            stream = original_open(path, mode, *a, **k)
            return Truncate(stream) if mode == 'xb' and 'preimages' in path.parts else stream
        with patch.object(Path, 'open', opened):
            with self.assertRaises(ValueError): self.run_transition()
        self.assertTrue(self.args.transaction_new.exists()); self.assertTrue((self.target / w.RECEIPT).exists())
        self.assertEqual((self.target / t.SCRIPT).read_bytes(), b'B script')

    def test_source_plan_drift_after_backup_stops_before_retirement(self):
        original = w.checked_write
        def write(path, raw, merger, exclusive=True):
            original(path, raw, merger, exclusive)
            if path.name == 'PREDECESSOR-BUILD-RECEIPT.json': self.args.plan.write_bytes(b'drift')
        with patch.object(w, 'checked_write', side_effect=write):
            with self.assertRaises(ValueError): self.run_transition()
        self.assertTrue((self.target / w.RECEIPT).exists()); self.assertEqual((self.target / t.SCRIPT).read_bytes(), b'B script')

    def test_game_appearing_during_full_preswitch_scan_blocks_receipt_retirement(self):
        original = t.verify_managed; calls = {'scans': 0, 'game': False}
        def scan(*args):
            original(*args); calls['scans'] += 1
            if calls['scans'] == 2: calls['game'] = True
        def process():
            if calls['game']: raise ValueError('game appeared during scan')
        with patch.object(t, 'verify_managed', side_effect=scan), patch.object(t, 'no_game_processes', side_effect=process):
            with self.assertRaises(ValueError): self.run_transition()
        self.assertEqual((self.target / w.RECEIPT).read_bytes(), self.c['current_raw'])
        self.assertFalse((self.args.transaction_new / 'RETIRED-BUILD-RECEIPT.json').exists())
        self.assertEqual((self.target / t.SCRIPT).read_bytes(), b'B script')

    def test_backup_corruption_during_full_preswitch_scan_blocks_retirement(self):
        original = t.verify_managed; calls = {'scans': 0}
        def scan(*args):
            original(*args); calls['scans'] += 1
            if calls['scans'] == 2: (self.args.transaction_new / 'preimages' / t.SCRIPT).write_bytes(b'bad backup')
        with patch.object(t, 'verify_managed', side_effect=scan):
            with self.assertRaises(ValueError): self.run_transition()
        self.assertEqual((self.target / w.RECEIPT).read_bytes(), self.c['current_raw'])
        self.assertFalse((self.args.transaction_new / 'RETIRED-BUILD-RECEIPT.json').exists())

    def test_final_receipt_corruption_quarantines_and_never_rolls_back_under_game(self):
        original = m.verify_written
        def verify(path, raw, label):
            if label == 'Applied control receipt': path.write_bytes(b'corrupt')
            original(path, raw, label)
        with patch.object(m, 'verify_written', side_effect=verify):
            with self.assertRaises(ValueError): self.run_transition()
        self.assertFalse((self.target / w.RECEIPT).exists())
        self.assertTrue((self.args.transaction_new / 'FAILED-APPLIED-RECEIPT.json').exists())
        self.assertEqual((self.target / t.SCRIPT).read_bytes(), b'L script')
        state = json.loads((self.args.transaction_new / 'TRANSACTION-STATUS.json').read_bytes())
        self.assertFalse(state['automatic_rollback']); self.assert_unmanaged_exact()

    def test_postpublication_managed_readback_failure_quarantines_receipt(self):
        original = m.verify_written
        def verify(path, raw, label):
            original(path, raw, label)
            if label == 'Applied control receipt': (self.target / t.SCENE).write_bytes(b'drift')
        with patch.object(m, 'verify_written', side_effect=verify):
            with self.assertRaises(ValueError): self.run_transition()
        self.assertFalse((self.target / w.RECEIPT).exists()); self.assertTrue((self.args.transaction_new / 'RETIRED-BUILD-RECEIPT.json').exists())

    def test_verify_only_never_backs_up_writes_or_labels_applied(self):
        self.args.command = 'verify-only'; result = self.run_transition()
        self.assertEqual(result['writes'], 0); self.assertNotEqual(result['status'], 'APPLIED_VERIFIED')
        self.assertFalse(self.args.transaction_new.exists()); self.assert_unmanaged_exact()

    def test_existing_transaction_refused_without_overwrite(self):
        self.args.transaction_new.mkdir(); marker = self.args.transaction_new / 'keep'; marker.write_bytes(b'keep')
        with self.assertRaises(ValueError): self.run_transition()
        self.assertEqual(marker.read_bytes(), b'keep'); self.assertEqual((self.target / t.SCRIPT).read_bytes(), b'B script')

    def test_transaction_cannot_be_inside_external_component_input_parent(self):
        parent = self.root / 'owner-input'; parent.mkdir()
        component = parent / 'component.json'; component.write_bytes(b'owner recipe')
        self.c['inputs'][component] = b'owner recipe'
        self.args.transaction_new = parent / 'transaction'
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            self.run_transition()
        self.assertFalse(self.args.transaction_new.exists())


class AssetMetadataTests(unittest.TestCase):
    def test_I_requires_pinned_projection_and_other_controls_cannot_inherit_it(self):
        for variant in ['B', 'L', 'G']:
            with self.subTest(variant=variant), self.assertRaisesRegex(ValueError, 'cannot select'):
                t.assets_input(variant, Path('manifest'), t.ASSET_MANIFEST_SHA, Path('projection'), {}, w, m, {})
        with self.assertRaisesRegex(ValueError, 'I requires'):
            t.assets_input('I', None, None, None, {}, w, m, {})

    def test_exact_materialized_owner26_asset_metadata_and_conflict_rejection(self):
        path = Path(os.environ.get('DLVA_LONDON_ASSET_MANIFEST',
            r'C:\Users\ian_c\Documents\Codex\2026-11-01\task-5\asset-assignment\london-build-recruit-20261109\proposal\development\1180-london-control-v1\ASSET-PROJECTION.json'))
        if not path.is_file(): self.skipTest('Explicit finite owner metadata fixture unavailable')
        raw = path.read_bytes(); self.assertEqual(t.fp(raw)['sha256'], t.ASSET_MANIFEST_SHA)
        value = json.loads(raw); rows = t.asset_rows(value, {}, m)
        self.assertEqual(len(rows), 26); self.assertEqual(sum(p['bytes'] for p in rows.values()), 2574374)
        first = next(iter(rows)); different = dict(rows[first], sha256='0' * 64)
        with self.assertRaisesRegex(ValueError, 'overwrite or alias'):
            t.asset_rows(value, {first: different}, m)
        changed = copy.deepcopy(value); changed['files'][0]['target'] = 'dlva.cfg'
        with self.assertRaisesRegex(ValueError, 'Forbidden'):
            t.asset_rows(changed, {}, m)

    def test_old_plan_producer_remains_bound_to_its_exact_Git_blob(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); path = root / 'tools/native_1180_controls.py'; path.parent.mkdir()
            old, new = b'original committed v1', b'current v2'; path.write_bytes(new)
            wrapper = types.SimpleNamespace(plain=w.plain, __file__=str(root / 'tools/build_1180_beta_candidate.py'))
            producer = {'path': str(path), **t.fp(old)}
            with patch.object(t.subprocess, 'run', return_value=types.SimpleNamespace(returncode=0, stdout=old)) as run:
                t.producer_proof(producer, {'head': 'a' * 40}, wrapper, m, {})
                self.assertIn('a' * 40 + ':tools/native_1180_controls.py', run.call_args.args[0])
            with patch.object(t.subprocess, 'run', return_value=types.SimpleNamespace(returncode=0, stdout=b'substituted')):
                with self.assertRaisesRegex(ValueError, 'historical source producer'):
                    t.producer_proof(producer, {'head': 'a' * 40}, wrapper, m, {})


class AssetTransitionTests(unittest.TestCase):
    setUp = TinyTransitionTests.setUp
    tearDown = TinyTransitionTests.tearDown
    assert_unmanaged_exact = TinyTransitionTests.assert_unmanaged_exact

    def setup_I(self):
        rows = {}
        for i in range(26):
            if i < 12: name = 'data/unit_models/control/militia_' + str(i) + '.mesh'
            elif i < 16: name = 'data/unit_sprites/control_' + str(i) + '.spr'
            elif i < 24: name = 'data/unit_sprites/control_' + str(i) + '.texture'
            else: name = 'data/ui/unit_info/england/control_' + str(i) + '.tga'
            raw = ('fixture art ' + str(i)).encode(); rows[name] = t.fp(raw); self.c['payload'][name] = raw
        self.c['plan']['variant'] = 'I'
        projection = self.root / 'owner-projection'; projection.mkdir()
        self.c['plan']['assets'] = {'new_control_owned_candidates': rows, 'projection_root': str(projection)}
        self.c['plan']['expected_manifest'].update(rows)
        self.c['plan']['expected_manifest_binding'] = w.binding(self.c['plan']['expected_manifest'], m)
        self.previous_plan, self.previous_applied = None, None
        return rows

    def run_assets(self):
        def prepared(args):
            t.no_game_processes(); t.verify_managed(self.target, self.c['current_manifest'], w)
            a, d, owned, reused = t.asset_transition(self.c['plan'], self.previous_plan,
                self.previous_applied, self.target, w)
            self.c.update(asset_additions=a, asset_removals=d, owned_assets_after=owned, reused_assets_after=reused)
            self.c['current_plan'] = self.previous_plan
            desired = (self.c['plan'].get('assets') or {}).get('new_control_owned_candidates', {})
            self.c['preserved_unmanaged_assets'] = {n: p for n, p in (self.previous_applied or {}).get('preexisting_identical_assets', {}).items() if n not in desired}
            return self.c
        with patch.object(t, 'prepare_transition', side_effect=prepared): return t.transition(self.args)

    def prepare_B_reset(self):
        self.previous_plan = copy.deepcopy(self.c['plan'])
        self.previous_applied = json.loads((self.target / w.RECEIPT).read_bytes())
        self.c.update(current_raw=(self.target / w.RECEIPT).read_bytes(),
            current_manifest=self.previous_plan['expected_manifest'], predecessor={'variant': 'I', 'schema': t.APPLIED_SCHEMA})
        expected = {n: t.fp(raw) for n, raw in self.old.items()}
        self.c['plan'] = {'variant': 'B', 'assets': None, 'expected_manifest': expected,
            'expected_manifest_binding': w.binding(expected, m), 'source_execution': self.identity}
        self.c['payload'] = {n: self.old[n] for n in t.ALLOWED}; self.args.transaction_new = self.txroot / 'I-to-B'

    def test_26_additions_and_I_to_B_recoverably_moves_only_owned_assets(self):
        rows = self.setup_I(); self.run_assets()
        applied = json.loads((self.target / w.RECEIPT).read_bytes())
        self.assertEqual(applied['control_owned_assets'], rows); self.assertEqual(applied['preexisting_identical_assets'], {})
        for name, pin in rows.items(): self.assertEqual(w.fingerprint_file(self.target / name), pin)
        self.prepare_B_reset(); result = self.run_assets(); self.assertEqual(result['variant'], 'B')
        for name, pin in rows.items():
            self.assertFalse((self.target / name).exists())
            self.assertEqual(w.fingerprint_file(self.args.transaction_new / 'deactivated-assets' / name), pin)
        self.assertEqual(json.loads((self.target / w.RECEIPT).read_bytes())['control_owned_assets'], {})
        self.assert_unmanaged_exact()

    def test_different_hash_asset_override_refuses_before_any_backup_or_write(self):
        rows = self.setup_I(); name = next(iter(rows)); target = self.target / name
        target.parent.mkdir(parents=True); target.write_bytes(b'user override')
        with self.assertRaisesRegex(ValueError, 'Different-hash'):
            self.run_assets()
        self.assertFalse(self.args.transaction_new.exists()); self.assertEqual(target.read_bytes(), b'user override')
        self.assertEqual((self.target / w.RECEIPT).read_bytes(), self.c['current_raw'])

    def test_preexisting_identical_unmanaged_assets_are_reused_and_never_moved(self):
        rows = self.setup_I(); preexisting = dict(list(rows.items())[:2]); mtimes = {}
        for name in preexisting:
            p = self.target / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(self.c['payload'][name]); mtimes[name] = p.stat().st_mtime_ns
        self.run_assets(); applied = json.loads((self.target / w.RECEIPT).read_bytes())
        self.assertEqual(applied['preexisting_identical_assets'], preexisting); self.assertEqual(len(applied['control_owned_assets']), 24)
        self.prepare_B_reset(); self.run_assets(); reset = json.loads((self.target / w.RECEIPT).read_bytes())
        self.assertEqual(reset['preserved_unmanaged_prior_asset_paths'], preexisting)
        for name, pin in preexisting.items():
            self.assertEqual(w.fingerprint_file(self.target / name), pin); self.assertEqual((self.target / name).stat().st_mtime_ns, mtimes[name])
            self.assertFalse((self.args.transaction_new / 'deactivated-assets' / name).exists())

    def test_late_unmanaged_addition_is_not_overwritten_or_removed(self):
        rows = self.setup_I(); name = next(iter(rows)); original = w.checked_write
        def write(path, raw, merger, exclusive=True):
            original(path, raw, merger, exclusive)
            if path.name == 'TRANSACTION-STATUS.json' and b'APPLYING_TWO_FILE_CONTROL' in raw:
                p = self.target / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b'late user file')
        with patch.object(w, 'checked_write', side_effect=write):
            with self.assertRaisesRegex(ValueError, 'addition appeared'):
                self.run_assets()
        self.assertEqual((self.target / name).read_bytes(), b'late user file')
        self.assertFalse((self.target / w.RECEIPT).exists()); self.assertTrue((self.args.transaction_new / 'RETIRED-BUILD-RECEIPT.json').exists())

    def test_asset_ownership_tamper_cannot_move_unknown_file(self):
        rows = self.setup_I(); self.run_assets(); self.prepare_B_reset()
        self.previous_applied['control_owned_assets']['logs/system.log.txt'] = t.fp(b'existing log')
        with self.assertRaisesRegex(ValueError, 'ownership is not exact'):
            self.run_assets()
        self.assertFalse(self.args.transaction_new.exists()); self.assert_unmanaged_exact()

    def test_transaction_cannot_create_sibling_inside_entire_projection_root(self):
        self.setup_I()
        projection = Path(self.c['plan']['assets']['projection_root'])
        self.args.transaction_new = projection / 'new-sibling'
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            self.run_assets()
        self.assertFalse(self.args.transaction_new.exists())

    def test_I_owned_asset_deactivation_selection_applies_to_B_L_and_G(self):
        rows = self.setup_I(); self.run_assets()
        applied = json.loads((self.target / w.RECEIPT).read_bytes())
        for variant in ['B', 'L', 'G']:
            desired = {'variant': variant, 'assets': None}
            adds, removes, owned, reused = t.asset_transition(desired, self.c['plan'], applied, self.target, w)
            self.assertEqual(adds, {}); self.assertEqual(removes, rows)
            self.assertEqual(owned, {}); self.assertEqual(reused, {})


if __name__ == '__main__': unittest.main()
