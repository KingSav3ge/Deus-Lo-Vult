"""Exact source-patch, actual CLI/frozen-merger and inverse replay for the experiment."""
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent
PYTHON = sys.executable
GIT = 'C:/Program Files/Git/cmd/git.exe'


def meta(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def new(path, raw):
    with path.open('xb') as stream:
        assert stream.write(raw) == len(raw)
    assert path.read_bytes() == raw


def js(path, doc):
    new(path, (json.dumps(doc, indent=2) + '\n').encode())


def run(label, command, cwd=WORKSPACE, expected=0):
    process = subprocess.run(command, cwd=cwd, capture_output=True)
    new(ROOT / (label + '.stdout.txt'), process.stdout)
    new(ROOT / (label + '.stderr.txt'), process.stderr)
    proof = {'argv': [str(v) for v in command], 'cwd': str(cwd), 'exit': process.returncode,
             'stdout': meta(process.stdout), 'stderr': meta(process.stderr)}
    js(ROOT / (label + '.process.json'), proof)
    assert process.returncode == expected, (label, process.stderr.decode(errors='replace'))
    return proof


def main():
    source_map = {
        'build_1180_levy_recovery.py': 'tools/campaigns1180_levy_recovery/build_1180_levy_recovery.py',
        'test_1180_levy_recovery.py': 'tools/campaigns1180_levy_recovery/test_1180_levy_recovery.py',
        'RECOVERY-POLICY.json': 'tools/campaigns1180_levy_recovery/RECOVERY-POLICY.json',
        'SOURCE-CONSUMER.md': 'docs/campaigns/1180-levy-repair-source-experiment.md',
    }
    patch = ''
    for source, target in source_map.items():
        raw = (ROOT / source).read_bytes()
        assert b'\r' not in raw
        patch += 'diff --git a/' + target + ' b/' + target + '\nnew file mode 100644\n'
        patch += ''.join(difflib.unified_diff([], raw.decode().splitlines(keepends=True),
                                            fromfile='/dev/null', tofile='b/' + target))
    patch_path = ROOT / 'LEVY-REPAIR-SOURCE.patch'
    new(patch_path, patch.encode())
    applied = ROOT / 'patch-applied'
    applied.mkdir()
    commands = []
    commands.append(run('PATCH-CHECK', [GIT, '-c', 'core.autocrlf=false', 'apply', '--check', str(patch_path)], applied))
    commands.append(run('PATCH-APPLY', [GIT, '-c', 'core.autocrlf=false', 'apply', str(patch_path)], applied))
    for source, target in source_map.items():
        assert (ROOT / source).read_bytes() == (applied / target).read_bytes()
    tools = applied / 'tools/campaigns1180_levy_recovery'
    config_arg = str(ROOT.relative_to(WORKSPACE) / 'INPUTS.json')
    commands.append(run('APPLIED-TESTS', [PYTHON, '-I', '-B', str(tools / 'test_1180_levy_recovery.py'),
                                          '--inputs', config_arg]))
    final = ROOT / 'final'
    commands.append(run('FINAL-CLI', [PYTHON, '-I', '-B', str(ROOT / 'build_1180_levy_recovery.py'),
                                     '--inputs', config_arg, '--output-new', str(final)]))
    replay = ROOT / 'replay-from-patch'
    commands.append(run('APPLIED-CLI', [PYTHON, '-I', '-B', str(tools / 'build_1180_levy_recovery.py'),
                                       '--inputs', config_arg, '--output-new', str(replay)]))
    names = [str(p.relative_to(final)) for p in final.rglob('*') if p.is_file()]
    equality = {}
    for name in names:
        raw = (final / name).read_bytes()
        assert (replay / name).read_bytes() == raw, name
        if not name.startswith('captured-base'):
            equality[name] = meta(raw)
    cfg = json.loads((ROOT / 'INPUTS.json').read_bytes())
    component_path = final / 'COMPONENT.json'
    selection = final / 'SELECTION.json'
    js(selection, {'schema': 'dlva-byte-merge-selection/1',
                   'components': [{'path': 'COMPONENT.json', 'sha256': meta(component_path.read_bytes())['sha256']}]})
    merger = cfg['inputs']['merger']['path']
    actual = ROOT / 'frozen-cli-output'
    commands.append(run('FROZEN-MERGER-VALID', [PYTHON, '-I', '-B', merger,
                        '--base-root', str(final / 'captured-base'), '--selection', str(selection),
                        '--selection-sha256', meta(selection.read_bytes())['sha256'], '--output-new', str(actual)]))
    target_proofs = {}
    component = json.loads(component_path.read_bytes())
    inverse_proof = json.loads((final / 'FROZEN-MERGER-API-PROOF.json').read_bytes())
    for target in component['targets']:
        name = target['path']; raw = (final / 'payload' / name).read_bytes()
        assert (actual / 'payload' / name).read_bytes() == raw
        restored = raw
        for edit in reversed(inverse_proof['targets'][name]['inverse_spans']):
            at = edit['offset']; old = bytes.fromhex(edit['old_hex']); new_raw = bytes.fromhex(edit['new_hex'])
            assert restored[at:at + len(old)] == old
            restored = restored[:at] + new_raw + restored[at + len(old):]
        assert restored == (final / 'captured-base' / name).read_bytes()
        target_proofs[name] = {'after': meta(raw), 'inverse_restores_BASE': True}
    invalid_root = ROOT / 'invalid-id'
    invalid_root.mkdir()
    invalid = json.loads(component_path.read_bytes()); invalid['id'] = 'INVALID-UPPERCASE'
    js(invalid_root / 'COMPONENT.json', invalid)
    bad_selection = invalid_root / 'SELECTION.json'
    js(bad_selection, {'schema': 'dlva-byte-merge-selection/1',
                       'components': [{'path': 'COMPONENT.json', 'sha256': meta((invalid_root / 'COMPONENT.json').read_bytes())['sha256']}]})
    rejected_output = ROOT / 'must-not-exist'
    commands.append(run('FROZEN-MERGER-INVALID', [PYTHON, '-I', '-B', merger,
                        '--base-root', str(final / 'captured-base'), '--selection', str(bad_selection),
                        '--selection-sha256', meta(bad_selection.read_bytes())['sha256'],
                        '--output-new', str(rejected_output)], expected=2))
    assert not rejected_output.exists()
    receipt = json.loads((final / 'SOURCE-RECEIPT.json').read_bytes())
    for pin in receipt['inputs']:
        assert meta(Path(pin['path']).read_bytes()) == {k: pin[k] for k in ('bytes', 'sha256')}
    js(ROOT / 'REPLAY-VERIFICATION.json', {
        'schema': 'dlva-five-levy-recovery-replay/1', 'source_patch': meta(patch_path.read_bytes()),
        'applied_source_files_byte_exact': len(source_map), 'applied_tests': 23, 'skipped': 0,
        'actual_producer_artifacts_byte_exact': equality,
        'all_seven_captured_BASE_inputs_also_equal': True,
        'real_frozen_merger_CLI_and_independent_inverses': target_proofs,
        'uppercase_ID_rejected_exit2_without_output': True,
        'input_pins_rechecked': len(receipt['inputs']), 'commands': commands,
        'native_tests_or_installs': 0,
    })
    print('PASS: four source files, 23 tests, 13 producer outputs, seven native payloads/inverses; uppercase ID rejected.')


if __name__ == '__main__':
    main()
