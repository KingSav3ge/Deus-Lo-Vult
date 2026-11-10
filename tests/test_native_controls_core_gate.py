"""V3 core-gate tests. Native/process/runtime effects are always mocked.

Only the four named retained plan/scene inputs and staged helper/validator are
read. The tests never change those plans, a source checkout, or a runtime.
"""
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import types
import unittest
from unittest.mock import patch

STAGE = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get('DLVA_NATIVE_CONTROL_RETAINED_ROOT', r'C:\Users\ian_c\Documents\DLVA\work\beta-integration-20261109'))

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value

t = module('native_controls_v3_under_test', STAGE / 'tools/native_1180_controls.py')
core = module('native_controls_core_validator_under_test', STAGE / 'tools/validate_settlement_cores.py')
W = types.SimpleNamespace(_native_control_core_validator=core)

@unittest.skipUnless(all((ROOT/'control-plans-20261109'/key/'CONTROL-PLAN.json').is_file() and (ROOT/'control-plans-20261109'/key/'payload'/t.SCENE).is_file() for key in ('I-01','I-02','I-03','T-01')), 'Four explicit retained plan/scene fixtures unavailable; mock predecessor guards remain runnable')
class NamedCoreGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans, cls.plan_raw, cls.payloads = {}, {}, {}
        for key in ('I-01', 'I-02', 'I-03', 'T-01'):
            folder = ROOT / 'control-plans-20261109' / key
            raw = (folder / 'CONTROL-PLAN.json').read_bytes()
            plan = json.loads(raw)
            scene = (folder / 'payload' / t.SCENE).read_bytes()
            if t.fp(scene) != plan['expected_manifest'][t.SCENE]:
                raise AssertionError('Named retained plan/scene pin differs: ' + key)
            cls.plans[key], cls.plan_raw[key] = plan, raw
            cls.payloads[key] = {t.SCENE: scene, t.SCRIPT: b'not evaluated by scene gate'}

    def test_pinned_sibling_validator(self):
        self.assertEqual(t.fp((STAGE / 'tools/validate_settlement_cores.py').read_bytes())['sha256'], t.CORE_VALIDATOR_SHA)

    def test_I01_I03_T01_desired_accept_all_1613(self):
        for key in ('I-01', 'I-03', 'T-01'):
            with self.subTest(plan=key):
                report = t.validate_desired_cores(self.payloads[key], W)
                self.assertEqual(report['settlements'], 1613)
                self.assertTrue(report['compatible'])
                self.assertEqual(report['errors'], [])

    def test_old_I02_desired_rejects_exact_two_regions(self):
        report = core.validate_all_cores(self.payloads['I-02'][t.SCENE], strict=False)
        self.assertEqual(report['settlements'], 1613)
        self.assertEqual({r['region'] for r in report['errors']}, {'Yorkshire_Province', 'Normandy_Province'})
        self.assertEqual(len(report['errors']), 2)
        with self.assertRaises(ValueError) as caught:
            t.validate_desired_cores(self.payloads['I-02'], W)
        for name in ('Yorkshire_Province', 'Normandy_Province'):
            self.assertIn(name, str(caught.exception))

    def test_valid_small_scene_cannot_satisfy_fixed_world_gate(self):
        raw = (b'faction england, balanced smith\nsettlement\n{\nlevel village\n'
               b'region Test_Province\npopulation 400\n}\n')
        self.assertTrue(core.validate_all_cores(raw)['compatible'])
        with self.assertRaisesRegex(ValueError, '1613'):
            t.validate_desired_cores({t.SCENE: raw}, W)

    def test_desired_loader_runs_full_verification_before_gate(self):
        result = (self.plans['I-03'], self.plan_raw['I-03'], self.payloads['I-03'])
        args = (Path('desired'), 'a'*64, Path('base'), b'base', {}, {}, W, object(), {})
        order = []
        def verified(*actual):
            self.assertEqual(actual, args)
            order.append('full_verified')
            return result
        original = t.validate_desired_cores
        def gate(payload, wrapper):
            order.append('core_gate')
            return original(payload, wrapper)
        with patch.object(t, '_load_plan_verified', side_effect=verified), patch.object(t, 'validate_desired_cores', side_effect=gate):
            self.assertIs(t.load_plan(*args), result)
        self.assertEqual(order, ['full_verified', 'core_gate'])

    def test_desired_loader_cannot_accept_old_I02(self):
        result = (self.plans['I-02'], self.plan_raw['I-02'], self.payloads['I-02'])
        with patch.object(t, '_load_plan_verified', return_value=result) as verified:
            with self.assertRaisesRegex(ValueError, 'core incompatibility'):
                t.load_plan(Path('plan'), 'a'*64, Path('base'), b'base', {}, {}, W, object(), {})
        self.assertEqual(verified.call_count, 1)

    def test_wrong_full_plan_proof_does_not_reach_core_gate(self):
        with patch.object(t, '_load_plan_verified', side_effect=ValueError('wrong full plan proof')) as verified, patch.object(t, 'validate_desired_cores') as gate:
            with self.assertRaisesRegex(ValueError, 'wrong full plan proof'):
                t.load_plan(Path('plan'), 'a'*64, Path('base'), b'base', {}, {}, W, object(), {})
        gate.assert_not_called()
        self.assertEqual(verified.call_count, 1)

    def test_no_public_loader_or_CLI_waiver(self):
        with self.assertRaises(TypeError):
            t.load_plan(Path('plan'), 'a'*64, Path('base'), b'base', {}, {}, W, object(), {}, allow_bad_cores=True)
        argv = ['verify-only', '--repo-root', 'repo', '--sealed-base', 'base', '--plan', 'plan', '--plan-sha256', 'a'*64,
                '--runtime-target', 'runtime', '--current-receipt-sha256', 'b'*64, '--skip-core-check']
        with patch('sys.stderr', new=io.StringIO()), self.assertRaises(SystemExit) as caught:
            t.parser().parse_args(argv)
        self.assertEqual(caught.exception.code, 2)

    def test_seal_rejects_bad_desired_before_assets_output_or_writes(self):
        wrapper = types.SimpleNamespace(plain=lambda p: Path(p).absolute(), _native_control_core_validator=core,
                                        checked_write=unittest.mock.Mock(), source_identity=unittest.mock.Mock())
        merger = types.SimpleNamespace(output_guard=unittest.mock.Mock())
        args = types.SimpleNamespace(repo_root=STAGE, sealed_base=Path('fictional-base'), variant='I',
            component=None, component_sha256=None, assets_manifest=None, assets_manifest_sha256=None,
            asset_projection=None, output_new=STAGE/'must-not-be-created-by-bad-seal')
        with patch.object(t, 'tools', return_value=(wrapper, merger, {})), \
             patch.object(t, 'base_input', return_value=(Path('fictional-base'), b'base', {}, {})), \
             patch.object(t, 'variant_payload', return_value=(self.payloads['I-02'], {})), \
             patch.object(t, 'assets_input') as assets, \
             patch.object(Path, 'mkdir', side_effect=AssertionError('Bad desired scene must not create output')):
            with self.assertRaisesRegex(ValueError, 'core incompatibility'):
                t.seal(args)
        assets.assert_not_called()
        merger.output_guard.assert_not_called()
        wrapper.checked_write.assert_not_called()
        wrapper.source_identity.assert_not_called()
        self.assertFalse(args.output_new.exists())

    def test_tools_reject_changed_validator_pin_before_executing_it(self):
        fake_wrapper_raw = b'pass\n'
        fake_core_raw = b'raise AssertionError("unverified validator executed")\n'
        wrapper = types.ModuleType('private_fake_wrapper')
        merger = types.SimpleNamespace(checked_read=unittest.mock.Mock(return_value=(STAGE/'tools/validate_settlement_cores.py', fake_core_raw)))
        wrapper.load_merger = lambda path: (merger, STAGE/'fictional-merger.py', b'merger fixture')
        with patch.object(t, 'WRAPPER_SHA', t.fp(fake_wrapper_raw)['sha256']), \
             patch.object(Path, 'read_bytes', return_value=fake_wrapper_raw), \
             patch.object(t.types, 'ModuleType', return_value=wrapper) as modules:
            with self.assertRaisesRegex(ValueError, 'Pinned settlement core validator differs'):
                t.tools(STAGE/'fictional-source-for-pin-test')
        self.assertEqual(modules.call_count, 1)
        merger.checked_read.assert_called_once_with(Path(t.__file__).absolute().with_name('validate_settlement_cores.py'))

class PredecessorBindingTests(unittest.TestCase):
    def setUp(self):
        self.w = types.SimpleNamespace(ENGINE={'path': 'engine.exe', 'bytes': 1, 'sha256': 'e'*64},
            BETA_CFG_PIN={'bytes': 3, 'sha256': 'c'*64}, RECEIPT='BUILD-RECEIPT.json',
            plain=lambda p: Path(p).absolute(), _native_control_core_validator=core)
        self.m = types.SimpleNamespace(parse_json=lambda raw: json.loads(raw))
        self.plan_raw = b'fully verified exact predecessor source plan'
        self.base_raw = b'exact sealed base receipt'
        self.old = {t.SCENE: t.fp(b'old bad-core source'), t.SCRIPT: t.fp(b'old script'), 'data/untouched.txt': t.fp(b'untouched')}
        self.plan = {'variant': 'I', 'expected_manifest': self.old, 'expected_manifest_binding': {'fixture': 'old-binding'}}
        self.result = (self.plan, self.plan_raw, {t.SCENE: b'old bad-core source', t.SCRIPT: b'old script'})
        self.applied = {'schema': t.APPLIED_SCHEMA, 'status': 'APPLIED_VERIFIED', 'source_control_plan': t.fp(self.plan_raw),
            'variant': 'I', 'base_receipt': t.fp(self.base_raw), 'engine': self.w.ENGINE, 'cfg': self.w.BETA_CFG_PIN,
            'managed_manifest': self.old, 'managed_manifest_binding': self.plan['expected_manifest_binding'],
            'native_tests': 'UNRUN', 'native_activation': 'TEST_CONTROL_ONLY', 'beta_ready': False}
        self.args = (Path('predecessor'), 'a'*64, Path('base'), self.base_raw, {}, {}, self.w, self.m, {})

    def encoded(self, value=None):
        return json.dumps(self.applied if value is None else value, sort_keys=True).encode()

    def load(self, raw=None, digest=None):
        raw = self.encoded() if raw is None else raw
        return t._load_predecessor_plan(*self.args, applied_raw=raw, applied_sha=digest or t.fp(raw)['sha256'])

    def test_exact_predecessor_uses_full_loader_without_desired_waiver(self):
        with patch.object(t, '_load_plan_verified', return_value=self.result) as verified, patch.object(t, 'validate_desired_cores', side_effect=AssertionError('predecessor is not a desired target')):
            self.assertIs(self.load(), self.result)
        verified.assert_called_once_with(*self.args)

    def test_wrong_applied_receipt_pin_rejected_before_plan_read(self):
        with patch.object(t, '_load_plan_verified') as verified:
            with self.assertRaisesRegex(ValueError, 'receipt pin'):
                self.load(digest='0'*64)
        verified.assert_not_called()

    def test_full_plan_pin_failure_is_not_waived(self):
        with patch.object(t, '_load_plan_verified', side_effect=ValueError('Control plan pin differs')) as verified:
            with self.assertRaisesRegex(ValueError, 'plan pin'):
                self.load()
        verified.assert_called_once_with(*self.args)

    def test_rebound_applied_receipt_cannot_waive_source_plan_identity(self):
        changed = copy.deepcopy(self.applied)
        changed['source_control_plan'] = t.fp(b'a different plan')
        with patch.object(t, '_load_plan_verified', return_value=self.result):
            with self.assertRaisesRegex(ValueError, 'exact known'):
                self.load(self.encoded(changed))

    def test_every_applied_scope_binding_remains_mandatory(self):
        mutations = {'schema': 'wrong', 'status': 'FAILED', 'variant': 'G', 'base_receipt': t.fp(b'wrong'),
            'engine': {}, 'cfg': {}, 'managed_manifest': {}, 'managed_manifest_binding': {},
            'native_tests': 'PASS', 'native_activation': 'BETA', 'beta_ready': True}
        for field, value in mutations.items():
            with self.subTest(field=field):
                changed = copy.deepcopy(self.applied); changed[field] = value
                with patch.object(t, '_load_plan_verified', return_value=self.result):
                    with self.assertRaisesRegex(ValueError, 'exact known'):
                        self.load(self.encoded(changed))

    def prepared_context(self, process_effect=None, managed_effect=None, drift=False):
        target = STAGE / 'fictional-runtime/mods/control'
        base = STAGE / 'fictional-sealed-base'
        desired_manifest = {**self.old, t.SCENE: t.fp(b'valid corrected scene')}
        desired = {'variant': 'I', 'expected_manifest': desired_manifest, 'expected_manifest_binding': {'fixture': 'new-binding'}, 'assets': None}
        desired_raw = b'verified corrected desired plan'
        identity = {'head': 'a'*40, 'status_porcelain': ''}
        self.w.source_identity = lambda repo: identity
        raw = self.encoded()
        calls = {'reads': 0}
        def checked_read(path):
            calls['reads'] += 1
            return Path(path), raw if not drift or calls['reads'] == 1 else b'late receipt drift'
        self.m.checked_read = checked_read
        args = types.SimpleNamespace(repo_root=STAGE, sealed_base=base, plan=Path('desired'), plan_sha256='a'*64,
            runtime_target=target, current_receipt_sha256=t.fp(raw)['sha256'], current_plan=Path('old'), current_plan_sha256='b'*64)
        patches = [patch.object(t, 'tools', return_value=(self.w, self.m, {})),
            patch.object(t, 'base_input', return_value=(base, self.base_raw, {}, {})),
            patch.object(t, 'load_plan', return_value=(desired, desired_raw, {t.SCENE: b'valid corrected scene', t.SCRIPT: b'old script'})),
            patch.object(t, 'owned_runtime', return_value=target), patch.object(t, 'read_pin', return_value=b'engine identity only; not executed'),
            patch.object(t, '_load_plan_verified', return_value=self.result),
            patch.object(t, 'asset_transition', return_value=({}, {}, {}, {})),
            patch.object(t, 'no_game_processes', side_effect=process_effect, return_value={'running': []}),
            patch.object(t, 'verify_managed', side_effect=managed_effect)]
        return args, patches, self.old

    def run_prepared(self, **kwargs):
        from contextlib import ExitStack
        args, patches, expected = self.prepared_context(**kwargs)
        with ExitStack() as stack:
            mocks = [stack.enter_context(p) for p in patches]
            result = t.prepare_transition(args)
        return result, mocks, expected

    def test_recovery_still_verifies_processes_and_full_predecessor_manifest(self):
        result, mocks, expected = self.run_prepared()
        mocks[-2].assert_called_once_with()
        mocks[-1].assert_called_once_with(result['target'], expected, self.w)
        self.assertIn('data/untouched.txt', result['current_manifest'])
        self.assertEqual(result['predecessor']['variant'], 'I')

    def test_recovery_cannot_waive_live_process_guard(self):
        with self.assertRaisesRegex(ValueError, 'game running'):
            self.run_prepared(process_effect=ValueError('game running'))

    def test_recovery_cannot_waive_full_managed_drift(self):
        with self.assertRaisesRegex(ValueError, 'full managed drift'):
            self.run_prepared(managed_effect=ValueError('full managed drift'))

    def test_recovery_cannot_waive_late_receipt_drift(self):
        with self.assertRaisesRegex(ValueError, 'receipt changed'):
            self.run_prepared(drift=True)

    def test_historical_producer_still_requires_exact_git_blob(self):
        producer_raw = b'exact historical producer'
        repo = STAGE / 'fictional-repo'
        wrapper = types.SimpleNamespace(plain=lambda p: Path(p), __file__=str(repo/'tools/build_1180_beta_candidate.py'))
        producer = {'path': str(repo/'tools/native_1180_controls.py'), **t.fp(producer_raw)}
        with patch.object(Path, 'is_file', return_value=False), patch.object(t.subprocess, 'run', return_value=types.SimpleNamespace(returncode=0, stdout=producer_raw)) as run:
            t.producer_proof(producer, {'head': 'a'*40}, wrapper, self.m, {})
        self.assertIn('a'*40+':tools/native_1180_controls.py', run.call_args.args[0])
        with patch.object(Path, 'is_file', return_value=False), patch.object(t.subprocess, 'run', return_value=types.SimpleNamespace(returncode=0, stdout=b'changed blob')):
            with self.assertRaisesRegex(ValueError, 'historical source producer'):
                t.producer_proof(producer, {'head': 'a'*40}, wrapper, self.m, {})


# Finite 27-file projection tests. All transition targets are synthetic temps.
import tempfile
LONDON_FIXTURE = ROOT / 'inputs/london-controls-01/ASSET-PROJECTION.original.json'
ENGLAND_FIXTURE = ROOT / 'inputs/england-defence-assets-27/ASSET-PROJECTION-27.json'
ENGLAND_PROJECTION = ROOT / 'inputs/england-defence-assets-27/asset-projection'


@unittest.skipUnless(LONDON_FIXTURE.is_file() and ENGLAND_FIXTURE.is_file()
    and ENGLAND_PROJECTION.is_dir(), 'Exact admitted C-source 26/27 fixtures unavailable')
class Finite27AssetMetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_raw = LONDON_FIXTURE.read_bytes(); cls.raw = ENGLAND_FIXTURE.read_bytes()
        cls.old, cls.value = json.loads(cls.old_raw), json.loads(cls.raw)
        if t.fp(cls.old_raw)['sha256'] != t.ASSET_MANIFEST_SHA: raise AssertionError('London fixture drift')
        if t.fp(cls.raw)['sha256'] != t.ENGLAND_ASSET_MANIFEST_SHA: raise AssertionError('England fixture drift')
        cls.w, cls.m, _ = t.tools(STAGE)

    def rows(self, value=None, base=None):
        return t.asset_rows(self.value if value is None else value, {} if base is None else base, self.m)

    def test_old26_and_exact_new27_subset(self):
        old, new = self.rows(self.old), self.rows()
        self.assertEqual(len(old), 26); self.assertEqual(len(new), 27)
        self.assertEqual({n:p for n,p in new.items() if n != t.PEASANTS_INFO}, old)
        self.assertEqual(t.fp(t.encode(old))['sha256'], t.LONDON_ASSET_ROWS_SHA)
        self.assertEqual(new[t.PEASANTS_INFO], t.PEASANTS_INFO_PIN)
        self.assertEqual(sum(p['bytes'] for p in new.values()), 2788338)

    def test_parent_pin_rejected(self):
        v=copy.deepcopy(self.value); v['parent_london_manifest_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'parent pin'): self.rows(v)

    def test_new_info_pin_or_name_cannot_be_substituted(self):
        for field,new in [('source_sha256','0'*64),('target','data/ui/unit_info/england/other.tga')]:
            v=copy.deepcopy(self.value); next(x for x in v['files'] if x['target']==t.PEASANTS_INFO)[field]=new
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,'Peasants info pin'): self.rows(v)

    def test_old26_cannot_be_changed_under_parent_metadata(self):
        v=copy.deepcopy(self.value); v['files'][0]['source_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'inherited London'): self.rows(v)

    def test_extra_executable_and_case_alias_rejected(self):
        for change in ['exe','alias','count']:
            v=copy.deepcopy(self.value)
            if change=='exe': v['files'][-1]['target']='data/run.exe'
            elif change=='alias': v['files'][-1]['target']=v['files'][0]['target'].upper()
            else: v['files'].append(copy.deepcopy(v['files'][-1]))
            with self.subTest(change=change), self.assertRaises(ValueError): self.rows(v)

    def test_different_base_and_parent_case_rejected(self):
        with self.assertRaisesRegex(ValueError,'overwrite or alias'):
            self.rows(base={t.PEASANTS_INFO:dict(t.PEASANTS_INFO_PIN,sha256='0'*64)})
        with self.assertRaisesRegex(ValueError,'directory spelling'):
            self.rows(base={'data/ui/unit_info/England/existing.tga':{'bytes':1,'sha256':'0'*64}})

    def test_identical_base_preserved(self):
        self.assertEqual(self.rows(base={t.PEASANTS_INFO:t.PEASANTS_INFO_PIN})[t.PEASANTS_INFO],t.PEASANTS_INFO_PIN)

    def test_materialized_projection_is_only_asset_source(self):
        with patch.object(self.m,'checked_read',wraps=self.m.checked_read) as read:
            spec,payload=t.assets_input('I',ENGLAND_FIXTURE,t.ENGLAND_ASSET_MANIFEST_SHA,ENGLAND_PROJECTION,{},self.w,self.m,{})
        self.assertEqual(len(payload),27); self.assertFalse(spec['original_provider_reads'])
        expected={ENGLAND_FIXTURE.resolve(),*((ENGLAND_PROJECTION/n).resolve() for n in payload)}
        self.assertEqual({Path(c.args[0]).resolve() for c in read.call_args_list},expected)

    def test_disabled_new_pin_fails_before_read(self):
        with patch.object(t,'ENGLAND_ASSET_MANIFEST_SHA',None), patch.object(self.m,'checked_read',side_effect=AssertionError('read')):
            with self.assertRaisesRegex(ValueError,'I requires'):
                t.assets_input('I',ENGLAND_FIXTURE,'4ed08b3dae618d7544a67c90dda334dd93ab0b9397ec170e1e45df626790e5ba',ENGLAND_PROJECTION,{},self.w,self.m,{})

    def test_other_controls_cannot_select_new_assets(self):
        for variant in ['B','L','G']:
            with self.subTest(variant=variant),self.assertRaisesRegex(ValueError,'cannot select'):
                t.assets_input(variant,ENGLAND_FIXTURE,t.ENGLAND_ASSET_MANIFEST_SHA,ENGLAND_PROJECTION,{},self.w,self.m,{})

    def test_raw_sha_and_profile_schema_are_both_required(self):
        with self.assertRaisesRegex(ValueError,'manifest differs'):
            t.assets_input('I',ENGLAND_FIXTURE,t.ASSET_MANIFEST_SHA,ENGLAND_PROJECTION,{},self.w,self.m,{})
        v=copy.deepcopy(self.value);v['schema']=self.old['schema']; raw=t.encode(v)
        with patch.object(t,'ENGLAND_ASSET_MANIFEST_SHA',t.fp(raw)['sha256']),patch.object(self.m,'checked_read',return_value=(ENGLAND_FIXTURE.resolve(),raw)):
            with self.assertRaisesRegex(ValueError,'schema/pin'):
                t.assets_input('I',ENGLAND_FIXTURE,t.fp(raw)['sha256'],ENGLAND_PROJECTION,{},self.w,self.m,{})


fixture_tests=module('finite27_transition_fixtures',STAGE/'tests/test_native_1180_controls.py')


class Finite27OwnershipTransitionTests(unittest.TestCase):
    setUp=fixture_tests.AssetTransitionTests.setUp
    tearDown=fixture_tests.AssetTransitionTests.tearDown
    setup_I=fixture_tests.AssetTransitionTests.setup_I
    run_assets=fixture_tests.AssetTransitionTests.run_assets
    assert_unmanaged_exact=fixture_tests.AssetTransitionTests.assert_unmanaged_exact

    def setup_27(self,preexisting=False):
        rows=self.setup_I(); self.extra=fixture_tests.t.PEASANTS_INFO
        self.extra_raw=b'synthetic 27th info file'; self.extra_pin=fixture_tests.t.fp(self.extra_raw)
        rows[self.extra]=self.extra_pin; self.c['payload'][self.extra]=self.extra_raw
        self.c['plan']['expected_manifest'][self.extra]=self.extra_pin
        self.c['plan']['expected_manifest_binding']=fixture_tests.w.binding(self.c['plan']['expected_manifest'],fixture_tests.m)
        if preexisting:
            p=self.target/self.extra;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(self.extra_raw)
        return rows

    def prepare_26(self):
        self.previous_plan=copy.deepcopy(self.c['plan']);raw=(self.target/fixture_tests.w.RECEIPT).read_bytes()
        self.previous_applied=json.loads(raw)
        self.c.update(current_raw=raw,current_manifest=self.previous_plan['expected_manifest'],predecessor={'variant':'I','schema':fixture_tests.t.APPLIED_SCHEMA})
        self.c['plan']=copy.deepcopy(self.previous_plan)
        self.c['plan']['assets']['new_control_owned_candidates'].pop(self.extra)
        self.c['plan']['expected_manifest'].pop(self.extra)
        self.c['plan']['expected_manifest_binding']=fixture_tests.w.binding(self.c['plan']['expected_manifest'],fixture_tests.m)
        self.c['payload'].pop(self.extra);self.args.transaction_new=self.txroot/'I27-to-I26'

    def test_owned_27th_is_recovered_and_only_it_is_removed(self):
        rows=self.setup_27();self.run_assets();self.prepare_26();self.run_assets()
        self.assertFalse((self.target/self.extra).exists())
        recovery=self.args.transaction_new/'deactivated-assets'
        self.assertEqual((recovery/self.extra).read_bytes(),self.extra_raw)
        self.assertEqual([p.relative_to(recovery).as_posix() for p in recovery.rglob('*') if p.is_file()],[self.extra])
        for n,pin in rows.items():
            if n!=self.extra:self.assertEqual(fixture_tests.w.fingerprint_file(self.target/n),pin)
        self.assert_unmanaged_exact()

    def test_preexisting_identical_27th_is_not_removed(self):
        self.setup_27(preexisting=True);self.run_assets();self.prepare_26();self.run_assets()
        self.assertEqual((self.target/self.extra).read_bytes(),self.extra_raw)
        self.assertFalse((self.args.transaction_new/'deactivated-assets'/self.extra).exists())
        self.assert_unmanaged_exact()

    def test_corrupted_owned_27th_refuses_before_transaction(self):
        self.setup_27();self.run_assets();self.prepare_26();(self.target/self.extra).write_bytes(b'user edit')
        with self.assertRaises(ValueError):self.run_assets()
        self.assertFalse(self.args.transaction_new.exists())
        self.assertEqual((self.target/fixture_tests.w.RECEIPT).read_bytes(),self.c['current_raw'])

    def test_missing_owned_27th_refuses_before_transaction(self):
        self.setup_27();self.run_assets();self.prepare_26();(self.target/self.extra).unlink()
        with self.assertRaises(ValueError):self.run_assets()
        self.assertFalse(self.args.transaction_new.exists())
        self.assertEqual((self.target/fixture_tests.w.RECEIPT).read_bytes(),self.c['current_raw'])

    def test_different_unmanaged_27th_is_never_overwritten(self):
        self.setup_27();p=self.target/self.extra;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'user art')
        with self.assertRaisesRegex(ValueError,'Different-hash'):self.run_assets()
        self.assertFalse(self.args.transaction_new.exists());self.assertEqual(p.read_bytes(),b'user art')


if __name__ == '__main__':
    unittest.main(verbosity=2)
