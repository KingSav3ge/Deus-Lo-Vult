#!/usr/bin/env python3
"""Run pinned campaign QA; emit SUCCESS.json only after actual successful checks.

Offline source evidence only. Exported Git objects are content-address checked;
this does not attest remote branch authority or native compatibility.
"""
# Bootstrap before importing modules from a script-directory search path.
import sys
if __name__ == '__main__' and (not sys.flags.isolated or not sys.flags.no_site):
    import os
    os.execv(sys.executable, [sys.executable, '-I', '-S', '-B', __file__, *sys.argv[1:]])

import argparse
from datetime import datetime
import fnmatch
import hashlib
import itertools
import importlib
import importlib.abc
import importlib.machinery
import os
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import unittest
import sysconfig
import threading

FIXED = {
    'campaigns/audit/acceptance-fixtures-005.json',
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


def strict_loads(raw):
    def pairs(rows):
        out = {}
        for key, value in rows:
            if key in out:
                raise ValueError('duplicate JSON key: ' + key)
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def strict_json(path):
    return strict_loads(Path(path).read_text())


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
    caches = sorted(str(p.relative_to(root)) for folder in ['tools','tests']
                    for p in (root/folder).rglob('*') if p.is_file() and p.suffix in {'.pyc','.pyo'})
    if caches:
        raise ValueError('repository bytecode cache disallowed: ' + repr(caches))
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


def trusted_runtime():
    if os.name != 'posix':
        raise ValueError('receipt execution channel currently requires a POSIX host')
    if not sys.flags.isolated or not sys.flags.no_site or sys.flags.optimize:
        raise ValueError('isolated, no-site, non-optimized Python CLI required')
    stdlib = Path(sysconfig.get_path('stdlib')).resolve()
    origin = Path(unittest.__file__).resolve()
    if stdlib not in origin.parents:
        raise ValueError('unittest did not resolve from trusted standard library')
    return {'isolated': True, 'no_site': True, 'optimized': False,
            'unittest_origin': str(origin), 'stdlib': str(stdlib),
            'startup_sys_path': list(sys.path)}


class PinnedTestImports(importlib.abc.MetaPathFinder):
    """Reject repository helper imports outside the pinned flat test inventory.

    Explicit file imports by reviewed tests remain part of the trusted code
    contract; this is not a sandbox for arbitrary Python or native extensions.
    """
    def __init__(self, root, allowed):
        self.root, self.allowed = root, allowed

    def find_spec(self, fullname, path=None, target=None):
        spec = importlib.machinery.PathFinder.find_spec(fullname, path)
        if spec and spec.origin and spec.origin not in {'built-in', 'frozen'}:
            origin = Path(spec.origin).resolve()
            if self.root in origin.parents and origin not in self.allowed:
                raise ImportError('unpinned repository module import: ' + fullname)
        return None


def worker(root, output, event_fd):
    trusted_runtime()
    stream = os.fdopen(event_fd, 'w', buffering=1)
    sequence = 0
    def emit(event, **data):
        nonlocal sequence
        stream.write(json.dumps(dict(seq=sequence, event=event, **data), sort_keys=True) + '\n')
        stream.flush();sequence += 1
    # Capture the standard runner before importing the repository tests.
    standard = (unittest.TestCase.run, unittest.TestCase.__call__, unittest.TestCase.id,
                unittest.TextTestRunner.run, unittest.TestLoader.loadTestsFromModule)
    def unchanged():
        if standard != (unittest.TestCase.run, unittest.TestCase.__call__, unittest.TestCase.id,
                        unittest.TextTestRunner.run, unittest.TestLoader.loadTestsFromModule):
            raise ValueError('test code changed the standard unittest execution contract')
    class Result(unittest.TextTestResult):
        def startTestRun(self):
            super().startTestRun();emit('run_start')
        def stopTestRun(self):
            super().stopTestRun();emit('run_stop')
        def startTest(self, test):
            super().startTest(test);emit('start', id=test.id())
        def stopTest(self, test):
            super().stopTest(test);emit('stop', id=test.id())
        def addSuccess(self, test):
            super().addSuccess(test);emit('outcome', id=test.id(), kind='success')
        def addFailure(self, test, error):
            super().addFailure(test,error);emit('outcome', id=test.id(), kind='failure')
        def addError(self, test, error):
            super().addError(test,error);emit('outcome', id=test.id(), kind='error')
        def addSkip(self, test, reason):
            super().addSkip(test,reason);emit('outcome', id=test.id(), kind='skip')
        def addExpectedFailure(self, test, error):
            super().addExpectedFailure(test,error);emit('outcome', id=test.id(), kind='expected_failure')
        def addUnexpectedSuccess(self, test):
            super().addUnexpectedSuccess(test);emit('outcome', id=test.id(), kind='unexpected_success')
        def addSubTest(self, test, subtest, error):
            super().addSubTest(test,subtest,error)
            if error is not None:
                emit('outcome', id=test.id(), kind='failure' if issubclass(error[0], test.failureException) else 'error')
    paths = sorted((root/'tests').glob('test_campaign*.py'))
    sys.meta_path.insert(0, PinnedTestImports(root, {p.resolve() for p in paths}))
    sys.path.append(str(root/'tests'))  # Standard library resolves first.
    suites = []
    for path in paths:
        module = importlib.import_module(path.stem)
        if Path(module.__file__).resolve() != path.resolve() or hasattr(module, 'load_tests'):
            raise ValueError('nonstandard test module origin or load_tests hook')
        suites.append(unittest.TestLoader().loadTestsFromModule(module))
    unchanged()
    def flatten(suite):
        if type(suite) is not unittest.TestSuite:
            raise ValueError('custom test suite unsupported')
        for test in suite:
            if isinstance(test, unittest.TestSuite):
                yield from flatten(test)
            else:
                cls = type(test)
                if (not isinstance(test, unittest.TestCase) or cls.run is not standard[0]
                        or cls.__call__ is not standard[1] or cls.id is not standard[2]
                        or cls._callTestMethod is not unittest.TestCase._callTestMethod):
                    raise ValueError('custom test execution unsupported')
                if cls.__module__ not in {p.stem for p in paths}:
                    raise ValueError('test case outside pinned test modules')
                yield test
    cases = list(flatten(unittest.TestSuite(suites)))
    ids = [test.id() for test in cases]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate discovered test identity')
    emit('discovered', modules=[p.name for p in paths], ids=ids)
    result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(unittest.TestSuite(cases))
    unchanged()
    counts = {'run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
              'skipped': len(result.skipped), 'expected_failures': len(result.expectedFailures),
              'unexpected_successes': len(result.unexpectedSuccesses)}
    emit('complete', counts=counts)
    stream.close()
    return 0 if result.wasSuccessful() and counts['run'] > counts['skipped'] else 1


def completed_tests(raw, modules):
    """Parent validates completion and derives counts; result JSON is not input."""
    rows = [strict_loads(line) for line in raw.splitlines()]
    if not rows or any(type(r) is not dict or type(r.get('seq')) is not int or r.get('seq') != i for i,r in enumerate(rows)):
        raise ValueError('test-result.json is not authoritative: incomplete test execution protocol')
    plan = rows[0]
    if (set(plan) != {'seq','event','modules','ids'} or plan['event'] != 'discovered'
            or plan['modules'] != modules or type(plan['ids']) is not list
            or any(type(x) is not str or x.split('.')[0]+'.py' not in modules for x in plan['ids'])
            or len(plan['ids']) != len(set(plan['ids']))):
        raise ValueError('invalid discovered test inventory')
    if len(rows) < 4:
        raise ValueError('test-result.json is not authoritative: incomplete test execution protocol')
    if rows[1] != {'seq':1,'event':'run_start'}:
        raise ValueError('test execution did not start')
    counts = dict.fromkeys(['run','failures','errors','skipped','expected_failures','unexpected_successes'],0)
    names = {'success':None,'failure':'failures','error':'errors','skip':'skipped',
             'expected_failure':'expected_failures','unexpected_success':'unexpected_successes'}
    cursor, active, outcomes = 0, None, []
    for row in rows[2:-2]:
        if row.get('event') == 'start':
            if set(row) != {'seq','event','id'} or active is not None or cursor >= len(plan['ids']) or row['id'] != plan['ids'][cursor]:
                raise ValueError('unexpected test start or duplicate execution')
            active, outcomes = row['id'], []
        elif row.get('event') == 'outcome':
            if set(row) != {'seq','event','id','kind'} or active is None or row['id'] != active or row['kind'] not in names:
                raise ValueError('outcome outside active test')
            outcomes.append(row['kind'])
            if names[row['kind']]:counts[names[row['kind']]] += 1
        elif row.get('event') == 'stop':
            if set(row) != {'seq','event','id'} or active is None or row['id'] != active or not outcomes:
                raise ValueError('test did not complete with an outcome')
            if len(outcomes)>1 and any(k not in {'failure','error'} for k in outcomes):
                raise ValueError('contradictory test outcomes')
            active=None;cursor+=1;counts['run']+=1
        else:
            raise ValueError('unexpected execution event')
    if (active is not None or cursor != len(plan['ids']) or rows[-2].get('event') != 'run_stop'
            or set(rows[-2]) != {'seq','event'} or rows[-1].get('event') != 'complete'
            or set(rows[-1]) != {'seq','event','counts'} or type(rows[-1]['counts']) is not dict
            or any(type(v) is not int for v in rows[-1]['counts'].values()) or rows[-1]['counts'] != counts):
        raise ValueError('test-result.json is not authoritative: discovered tests did not complete')
    return counts, plan['ids']


def passing_counts(d):
    if d['failures'] or d['errors'] or d['unexpected_successes'] or d['run'] <= d['skipped'] + d['expected_failures']:
        raise ValueError('tests failed or no successful test cases executed')
    return dict(d, passed=d['run'] - d['skipped'] - d['expected_failures'])


def run(root, commit_path, tree_path, run_dir, timeout=300):
    runtime = trusted_runtime()
    root, run_dir = Path(root).resolve(), Path(run_dir).resolve()
    if root == run_dir or root in run_dir.parents:
        raise ValueError('run directory must be outside source')
    run_dir.mkdir(parents=True, exist_ok=False)  # Never reuse an older successful run.
    report = {'schema_version': 1, 'status': 'running', 'checks': [],
              'native_adapter_blocked': True, 'runtime_tested': False,
              'native_observations': dict.fromkeys(['editor', 'campaign_start', 'battle', 'end_turn', 'save_reload'], 'not_run'),
              'python': sys.version, 'module_resolution': runtime, 'trusted_contract': 'reviewed pinned Python tests/tools; trusted interpreter/stdlib/host; no protocol or unittest tampering', 'limitations': ['Offline process/source evidence, not native qualification or remote branch attestation']}
    def command(name, argv, pass_fds=(), allow_failure=False):
        row = {'name': name, 'argv': argv, 'exit_code': None, 'timed_out': False}
        report['checks'].append(row)
        try:
            proc = subprocess.run(argv, cwd=root, capture_output=True, timeout=timeout, pass_fds=pass_fds)
            row['exit_code'] = proc.returncode
            logs = [('stdout', proc.stdout), ('stderr', proc.stderr)]
        except subprocess.TimeoutExpired as error:
            row['timed_out'] = True
            logs = [('stdout', error.stdout or b''), ('stderr', error.stderr or b'')]
        for stream, raw in logs:
            p = run_dir/(name + '.' + stream + '.log');p.write_bytes(raw)
            row[stream] = {'path': p.name, 'sha256': hashlib.sha256(raw).hexdigest()}
        if not allow_failure and (row['exit_code'] != 0 or row['timed_out']):
            raise ValueError('process check failed: ' + name)
        return row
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
        read_fd, write_fd = os.pipe()
        channel = {}
        def drain():
            try:
                with os.fdopen(read_fd, 'rb') as stream:
                    channel['raw'] = stream.read(16*1024*1024+1)
            except Exception as error:
                channel['error'] = str(error)
        reader = threading.Thread(target=drain, daemon=True);reader.start()
        try:
            check = command('tests', [sys.executable, '-I', '-S', '-B', str(root/'tools/run_campaign_qa.py'),
                            '--_test-worker', str(root), str(run_dir/'test-result.json'), str(write_fd)],
                            pass_fds=(write_fd,), allow_failure=True)
        finally:
            os.close(write_fd)
        reader.join(timeout=5)
        if reader.is_alive() or 'error' in channel or len(channel.get('raw',b'')) > 16*1024*1024:
            raise ValueError('test execution channel incomplete or oversized')
        raw = channel.get('raw',b'');(run_dir/'test-events.jsonl').write_bytes(raw)
        report['test_execution_channel'] = {'path':'test-events.jsonl', 'sha256':hashlib.sha256(raw).hexdigest()}
        result_path = run_dir/'test-result.json'
        if result_path.exists():
            forged = result_path.read_bytes();(run_dir/'untrusted-test-result.json').write_bytes(forged)
            report['untrusted_result_file'] = {'path':'untrusted-test-result.json','sha256':hashlib.sha256(forged).hexdigest()}
            result_path.unlink()
        counts, ids = completed_tests(raw, sorted(Path(p).name for p in before if p.startswith('tests/')))
        report['measured_test_result'] = counts
        report['completed_test_ids'] = ids
        result_path.write_text(json.dumps(counts,sort_keys=True)+'\n')
        if check['exit_code'] != 0 or check['timed_out']:
            raise ValueError('process check failed: tests')
        report['tests'] = passing_counts(counts)
        if snapshot(root, entries) != before:
            raise ValueError('source changed during tests')
        for label in ['a', 'b']:
            command('build_' + label, [sys.executable, '-I', '-S', '-B', str(root/'tools/build_campaign_candidates.py'),
                                      '--root', str(root), '--output', str(run_dir/('build_' + label))])
            command('audit_' + label, [sys.executable, '-I', '-S', '-B', str(root/'tools/audit_campaign_build.py'),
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
    (run_dir/'RUN.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    if report['status'] == 'passed':
        pending = run_dir/'SUCCESS.pending'
        pending.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
        os.link(pending, run_dir/'SUCCESS.json')  # Atomic, no overwrite; final publication step.
        pending.unlink()
        return 0
    return 1


def main():
    if len(sys.argv) == 5 and sys.argv[1] == '--_test-worker':
        return worker(Path(sys.argv[2]).resolve(), Path(sys.argv[3]), int(sys.argv[4]))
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
