"""Current Alpha06 registry suite; frozen PR26/Source70 test stays byte-exact.

Current: unittest discover -s tests -p test_registry_import_alpha06.py -v
Historical control: python -B tests/test_registry_import_alpha06.py --source70-control
Neither command qualifies a runtime. Missing historical Git objects fail closed.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(os.environ.get('DLVA_CURRENT_ROOT', Path(__file__).resolve().parents[1])).resolve()
SOURCE70 = '7a50fc21cf8b380b25a79ffa12e784ce2d4e4ad1'
TREE70 = '883075fcfd153a52954a289e1615e03aa20c51ac'
PROFILE = 'authoring/current-source36'
HISTORICAL_TEST = 'tests/test_registry_import.py'
HISTORICAL_PIN = {'bytes': 6740, 'sha256': '34f85561b51ca6ca3125466f81d570f0d9e4538e845f55feb26839e9faa6596e'}
REFERENCE = 'references/alpha06/ALPHA05-NATIVE-PINS.json'
_authoring_spec = importlib.util.spec_from_file_location('alpha06_authoring_api', ROOT / 'tools/current_authoring.py')
authoring = importlib.util.module_from_spec(_authoring_spec)
_authoring_spec.loader.exec_module(authoring)
REFERENCE_PIN = {'bytes': 72768, 'sha256': '150da0b6eb0ce35531065031acaf504c6f8b22b7aff38bc52b934f00431d9a24'}
DISPATCH = {'baseline': SOURCE70, 'contract': 'CURRENT-ITERATION.json', 'label': 'Alpha 0.6', 'schema': 'dlva-alpha06-source-dispatch/1'}
ADDITIONS = {
    'data/text/imperial_campaign_regions_and_settlement_names.txt': {'bytes': 488750, 'sha256': '041722ba2f5180ff623d2aa45241bfaddc43f3073bfc8f414d0990356dfbae37'},
    'data/text/english/imperial_campaign_regions_and_settlement_names.txt': {'bytes': 488162, 'sha256': '337ee8d41b944c7f2d7d692107545eb3c22705db0ce3f74a467415f98e253080'}}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def checked(root, name, expected):
    path = root / name
    need(not path.is_symlink() and path.resolve().is_relative_to(root), 'Registry source path differs: ' + name)
    if name == f'{PROFILE}/{authoring.ARTWORK_DESCRIPTOR}':
        raw = authoring.historical_culture_descriptor(root)
    else:
        raw = path.read_bytes()
    need(pin(raw) == expected, 'Registry source pin differs: ' + name)
    return raw


# Import only the exact historical test; do not alter its code or expectation.
checked(ROOT, HISTORICAL_TEST, HISTORICAL_PIN)
_spec = importlib.util.spec_from_file_location('alpha06_frozen_registry_tests', ROOT / HISTORICAL_TEST)
legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(legacy)


class CurrentRegistrySafety(legacy.RegistrySafety):
    """Retain all 14 general tests and explicitly replace the epoch-specific one."""

    def test_repository_manifest_resolves_to_existing_selected_bodies(self):
        metadata = json.loads((ROOT / 'CURRENT-BUILD.json').read_bytes())
        self.assertEqual(metadata.get('iteration_label'), 'Alpha 0.6')
        self.assertEqual(metadata.get('alpha06_integration'), DISPATCH)
        before = json.loads(checked(ROOT, REFERENCE, REFERENCE_PIN))
        self.assertEqual(before['commit'], SOURCE70)
        self.assertEqual(len(before['files']), 412)
        self.assertFalse(set(before['files']) & set(ADDITIONS))
        approved = {**before['files'], **ADDITIONS}
        self.assertEqual(metadata['active_native_authoring_root'], PROFILE)
        self.assertEqual(metadata['active_authoring_data'], approved)
        data_dir, declared = legacy.protected_native_data(ROOT)
        self.assertEqual(data_dir, ROOT / PROFILE / 'data')
        self.assertEqual(len(declared), 414)
        self.assertEqual(declared, {n.removeprefix('data/'): p['sha256'] for n, p in approved.items()})
        for name, expected in ADDITIONS.items():
            self.assertEqual(pin((ROOT / PROFILE / name).read_bytes()), expected)
        for name in sorted(declared)[:5]:
            raw = checked(ROOT, f'{PROFILE}/data/{name}', approved[f'data/{name}'])
            self.assertFalse(raw.startswith(b'version https://git-lfs'))
            self.assertEqual(hashlib.sha256(raw).hexdigest(), declared[name], name)


def source70_control(root):
    """Run the unchanged historical 15 tests on eight exact Source70 inputs."""
    env = os.environ.copy()
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', PYTHONDONTWRITEBYTECODE='1')

    def git(*args):
        result = subprocess.run(['git', '-C', str(root), *args], env=env, capture_output=True)
        need(result.returncode == 0, 'Exact local Source70 Git object unavailable; no fetch fallback')
        return result.stdout

    need(git('rev-parse', SOURCE70 + '^{tree}').decode().strip() == TREE70, 'Source70 tree differs')
    historical = git('show', SOURCE70 + ':' + HISTORICAL_TEST)
    need(pin(historical) == HISTORICAL_PIN, 'Source70 test evidence differs')
    need(checked(root, HISTORICAL_TEST, HISTORICAL_PIN) == historical, 'Historical test was replaced')
    importer = git('show', SOURCE70 + ':tools/import_registry.py')
    need((root / 'tools/import_registry.py').read_bytes() == importer, 'Historical importer differs')
    metadata = git('show', SOURCE70 + ':CURRENT-BUILD.json')
    old = json.loads(metadata)
    reference = json.loads(checked(root, REFERENCE, REFERENCE_PIN))
    need(reference['commit'] == SOURCE70 and old['active_authoring_data'] == reference['files'], 'Source70 reference differs')
    need(old['active_native_authoring_root'] == PROFILE and len(reference['files']) == 412, 'Historical profile/count differs')
    files = {'CURRENT-BUILD.json': metadata, HISTORICAL_TEST: historical, 'tools/import_registry.py': importer}
    for name in sorted(reference['files'])[:5]:
        files[PROFILE + '/' + name] = checked(root, PROFILE + '/' + name, reference['files'][name])
    scratch = Path(tempfile.gettempdir()).resolve()
    need(scratch != root and root not in scratch.parents, 'Registry scratch must be outside source')
    with tempfile.TemporaryDirectory(prefix='dlva-source70-registry-control-') as directory:
        control = Path(directory).resolve()
        need(control != root and root not in control.parents and control not in root.parents, 'Disjoint registry control required')
        for name, raw in files.items():
            target = control / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as out:
                out.write(raw)
        env['DLVA_CURRENT_ROOT'] = str(control)
        result = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_registry_import.py', '-v'],
                                cwd=control, env=env, capture_output=True)
        sys.stdout.buffer.write(result.stdout)
        sys.stderr.buffer.write(result.stderr)
        for name, raw in files.items():
            need((control / name).read_bytes() == raw, 'Historical control input mutated: ' + name)
    print(json.dumps({'scope': 'EXACT_SOURCE70_REGISTRY_CONTROL', 'source': SOURCE70, 'tree': TREE70,
                      'selected_native_count': 412, 'readset_files': len(files), 'exit_code': result.returncode,
                      'native_tests': 'NOT_RUN'}))
    return result.returncode


if __name__ == '__main__':
    if sys.argv[1:] == ['--source70-control']:
        try:
            sys.exit(source70_control(ROOT))
        except (ValueError, OSError, KeyError, TypeError) as error:
            print(json.dumps({'status': 'REFUSED_SOURCE70_REGISTRY_CONTROL', 'reason': str(error)}))
            sys.exit(2)
    unittest.main()
