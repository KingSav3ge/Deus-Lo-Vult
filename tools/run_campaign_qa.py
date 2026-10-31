#!/usr/bin/env python3
"""Run pinned campaign QA; emit SUCCESS.json only after actual successful checks.

Offline source evidence only. Exported Git objects are content-address checked;
this does not attest remote branch authority or native compatibility.
"""
import argparse
from datetime import datetime
import fnmatch
import hashlib
import itertools
import os
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import unittest

FIXED = {
    'config/campaign-bookmarks.json', 'CURRENT-REGION-CROSSWALK.json',
    'historical-registry/faction-registry.json',
    'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt',
    'runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_strat.txt',
    'runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_events.txt',
    'tools/build_campaign_candidates.py', 'tools/audit_campaign_build.py',
    'tools/run_campaign_qa.py',
}
GROUPS = {'campaigns/scenarios', 'campaigns/events', 'campaigns/research'}
HEX = re.compile(r'[0-9a-f]{40}')


def strict_json(path):
    def pairs(rows):
        out = {}
        for key, value in rows:
            if key in out:
                raise ValueError('duplicate JSON key: ' + key)
            out[key] = value
        return out
    return json.loads(Path(path).read_text(), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def object_hash(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def sha(value):
    if type(value) is not str or not HEX.fullmatch(value):
        raise ValueError('invalid Git SHA1')
    return value


def safe_relative(value):
    if type(value) is not str or not value or '\\' in value:
        raise ValueError('invalid source path')
    p = PurePosixPath(value)
    if p.is_absolute() or '..' in p.parts or str(p) != value:
        raise ValueError('noncanonical source path')
    return value


def verify_git_objects(commit, tree):
    """Reconstruct all exported tree objects and an unsigned commit object.

    Git REST dates omit original timezone offsets. Try shared offsets, then
    quarter-hour offset pairs; accept only an exact commit-object hash match.
    Signed/extra-header/unsupported serializations fail closed.
    """
    if tree.get('truncated') is not False:
        raise ValueError('complete recursive Git tree required')
    target = sha(commit['sha'])
    root_sha = sha(commit['tree']['sha'])
    if sha(tree['sha']) != root_sha:
        raise ValueError('commit/tree identity mismatch; fetch tree by tree SHA')
    entries = {}
    for row in tree['tree']:
        path = safe_relative(row['path'])
        if path in entries:
            raise ValueError('duplicate Git path')
        sha(row['sha'])
        mode, kind = row['mode'], row['type']
        if (mode, kind) not in {('040000', 'tree'), ('100644', 'blob'),
                               ('100755', 'blob'), ('120000', 'blob'), ('160000', 'commit')}:
            raise ValueError('unsupported Git entry')
        entries[path] = row
    directories = {p for p, r in entries.items() if r['type'] == 'tree'} | {''}
    children = {p: [] for p in directories}
    for p, row in entries.items():
        parent = str(PurePosixPath(p).parent)
        parent = '' if parent == '.' else parent
        if parent not in directories:
            raise ValueError('missing parent Git tree')
        children[parent].append((PurePosixPath(p).name, row))
    for directory in sorted(directories, key=lambda p: (p.count('/'), len(p)), reverse=True):
        rows = sorted(children[directory], key=lambda pair:
                      (pair[0] + ('/' if pair[1]['type'] == 'tree' else '')).encode())
        raw = b''.join((('40000' if r['mode'] == '040000' else r['mode']) + ' ' + name).encode()
                       + b'\0' + bytes.fromhex(r['sha']) for name, r in rows)
        expected = root_sha if directory == '' else entries[directory]['sha']
        if object_hash('tree', raw) != expected:
            raise ValueError('Git tree object hash mismatch: ' + (directory or '/'))
    if commit.get('verification', {}).get('signature'):
        raise ValueError('signed commit serialization unsupported')
    headers = ['tree ' + root_sha] + ['parent ' + sha(p['sha']) for p in commit['parents']]
    identities = {}
    for key in ['author', 'committer']:
        person = commit[key]
        if any(c in person['name'] + person['email'] for c in '\n\r<>'):
            raise ValueError('unsupported Git identity')
        stamp = int(datetime.fromisoformat(person['date'].replace('Z', '+00:00')).timestamp())
        identities[key] = f"{key} {person['name']} <{person['email']}> {stamp} "
    offsets = ['+0000'] + [f'{"+" if n >= 0 else "-"}{abs(n)//60:02d}{abs(n)%60:02d}'
                           for n in range(-720, 841, 15) if n]
    candidates = itertools.chain(((o, o) for o in offsets), itertools.product(offsets, offsets))
    for author_zone, committer_zone in candidates:
        prefix = '\n'.join(headers + [identities['author'] + author_zone,
                                      identities['committer'] + committer_zone]) + '\n\n'
        for suffix in ['', '\n']:
            raw = (prefix + commit['message'] + suffix).encode()
            if object_hash('commit', raw) == target:
                return entries, {'commit': target, 'tree': root_sha,
                                 'author_timezone': author_zone, 'committer_timezone': committer_zone,
                                 'commit_object_hash_verified': True, 'recursive_tree_hashes_verified': True,
                                 'remote_authority_attested': False}
    raise ValueError('commit object hash mismatch or unsupported serialization')


def in_scope(path):
    p = PurePosixPath(path)
    return (path in FIXED or (str(p.parent) in GROUPS and p.suffix == '.json') or
            (str(p.parent) == 'tests' and fnmatch.fnmatchcase(p.name, 'test_campaign*.py')))


def snapshot(root, entries):
    expected = {p for p, row in entries.items() if row['type'] != 'tree' and in_scope(p)}
    actual = set(FIXED)
    for group in GROUPS:
        actual.update(p.relative_to(root).as_posix() for p in (root/group).glob('*.json'))
    actual.update(p.relative_to(root).as_posix() for p in (root/'tests').glob('test_campaign*.py'))
    if not FIXED <= expected or actual != expected:
        raise ValueError('source scope inventory differs from pinned Git tree')
    if not any(p.startswith('tests/') for p in expected):
        raise ValueError('no pinned campaign tests')
    fingerprints = {}
    for path in sorted(expected):
        row = entries[path]
        p = root/path
        if row['mode'] not in ['100644', '100755'] or not p.is_file() or p.is_symlink() or root not in p.resolve().parents:
            raise ValueError('missing or unsafe pinned source: ' + path)
        raw = p.read_bytes()
        if object_hash('blob', raw) != row['sha']:
            raise ValueError('source byte mismatch: ' + path)
        fingerprints[path] = {'git_blob': row['sha'], 'sha256': hashlib.sha256(raw).hexdigest()}
    return fingerprints


def worker(root, output):
    """Counts come from the actual unittest result, not a log's words 'OK'."""
    sys.path.insert(0, str(root/'tests'))
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.discover(str(root/'tests'), pattern='test_campaign*.py'))
    counts = {'run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
              'skipped': len(result.skipped), 'expected_failures': len(result.expectedFailures),
              'unexpected_successes': len(result.unexpectedSuccesses)}
    Path(output).write_text(json.dumps(counts, sort_keys=True) + '\n')
    return 0 if result.wasSuccessful() and counts['run'] > counts['skipped'] else 1


def test_counts(path):
    d = strict_json(path)
    keys = {'run', 'failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes'}
    if set(d) != keys or any(type(x) is not int or x < 0 for x in d.values()):
        raise ValueError('invalid measured unittest counts')
    if d['failures'] or d['errors'] or d['unexpected_successes'] or d['run'] <= d['skipped'] + d['expected_failures']:
        raise ValueError('tests failed or no successful test cases executed')
    d['passed'] = d['run'] - d['skipped'] - d['expected_failures']
    return d


def run(root, commit_path, tree_path, run_dir, timeout=300):
    root, run_dir = Path(root).resolve(), Path(run_dir).resolve()
    if root == run_dir or root in run_dir.parents:
        raise ValueError('run directory must be outside source')
    run_dir.mkdir(parents=True, exist_ok=False)  # Never reuse an older successful run.
    report = {'schema_version': 1, 'status': 'running', 'checks': [],
              'native_adapter_blocked': True, 'runtime_tested': False,
              'native_observations': dict.fromkeys(['editor', 'campaign_start', 'battle', 'end_turn', 'save_reload'], 'not_run'),
              'python': sys.version, 'limitations': ['Offline process/source evidence, not native qualification or remote branch attestation']}
    def command(name, argv):
        row = {'name': name, 'argv': argv, 'exit_code': None, 'timed_out': False}
        report['checks'].append(row)
        try:
            proc = subprocess.run(argv, cwd=root, capture_output=True, timeout=timeout)
            row['exit_code'] = proc.returncode
            logs = [('stdout', proc.stdout), ('stderr', proc.stderr)]
        except subprocess.TimeoutExpired as error:
            row['timed_out'] = True
            logs = [('stdout', error.stdout or b''), ('stderr', error.stderr or b'')]
        for stream, raw in logs:
            p = run_dir/(name + '.' + stream + '.log');p.write_bytes(raw)
            row[stream] = {'path': p.name, 'sha256': hashlib.sha256(raw).hexdigest()}
        if row['exit_code'] != 0 or row['timed_out']:
            raise ValueError('process check failed: ' + name)
    try:
        commit, tree = strict_json(commit_path), strict_json(tree_path)
        entries, identity = verify_git_objects(commit, tree)
        report['tested_commit'] = identity['commit'];report['source_identity'] = identity
        report['git_object_exports'] = {
            'commit_json_sha256': hashlib.sha256(Path(commit_path).read_bytes()).hexdigest(),
            'recursive_tree_json_sha256': hashlib.sha256(Path(tree_path).read_bytes()).hexdigest(),
            'commit_object': commit,
        }
        before = snapshot(root, entries)
        # Pin the runner actually executing, not just another copy in the source root.
        if Path(__file__).resolve() != root/'tools/run_campaign_qa.py':
            raise ValueError('runner is not the pinned source-root file')
        report['source_files'] = before
        command('tests', [sys.executable, '-B', str(root/'tools/run_campaign_qa.py'),
                          '--_test-worker', str(root), str(run_dir/'test-result.json')])
        report['tests'] = test_counts(run_dir/'test-result.json')
        if snapshot(root, entries) != before:
            raise ValueError('source changed during tests')
        for label in ['a', 'b']:
            command('build_' + label, [sys.executable, '-B', str(root/'tools/build_campaign_candidates.py'),
                                      '--root', str(root), '--output', str(run_dir/('build_' + label))])
            command('audit_' + label, [sys.executable, '-B', str(root/'tools/audit_campaign_build.py'),
                                      '--root', str(root), '--output', str(run_dir/('build_' + label))])
        first, second = (run_dir/'build_a/BUILD.json').read_bytes(), (run_dir/'build_b/BUILD.json').read_bytes()
        if first != second:
            raise ValueError('fresh build receipts differ')
        build = strict_json(run_dir/'build_a/BUILD.json')
        if build.get('native_files_generated') != 0 or build.get('runtime_tested') is not False:
            raise ValueError('unexpected native generation/runtime claim')
        if snapshot(root, entries) != before:
            raise ValueError('source changed during builds/audits')
        # No supplied status/count can bypass the process checks or source comparisons.
        report.update(status='passed', build_receipt=build, source_unchanged=True,
                      deterministic_build_pair=True, build_receipt_sha256=hashlib.sha256(first).hexdigest())
    except Exception as error:
        report.update(status='failed', error=str(error))
    if (run_dir/'test-result.json').is_file():
        report['measured_test_result'] = strict_json(run_dir/'test-result.json')
    (run_dir/'RUN.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    if report['status'] == 'passed':
        pending = run_dir/'SUCCESS.pending'
        pending.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
        os.link(pending, run_dir/'SUCCESS.json')  # Atomic, no overwrite; final publication step.
        pending.unlink()
        return 0
    return 1


def main():
    if len(sys.argv) == 4 and sys.argv[1] == '--_test-worker':
        return worker(Path(sys.argv[2]).resolve(), Path(sys.argv[3]))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--commit-object', type=Path, required=True, help='Git REST commit object JSON')
    p.add_argument('--tree-object', type=Path, required=True, help='Complete recursive Git tree fetched by tree SHA')
    p.add_argument('--run-dir', type=Path, required=True, help='Fresh output directory outside source')
    p.add_argument('--timeout', type=int, default=300)
    args = p.parse_args()
    if args.timeout <= 0:
        p.error('timeout must be positive')
    try:
        result = run(args.root, args.commit_object, args.tree_object, args.run_dir, args.timeout)
    except (OSError, ValueError) as error:
        p.exit(1, str(error) + '\n')
    print(json.dumps({'exit_code': result, 'run_report': str(args.run_dir/'RUN.json'),
                      'success_receipt': str(args.run_dir/'SUCCESS.json') if result == 0 else None}))
    return result


if __name__ == '__main__':
    sys.exit(main())
