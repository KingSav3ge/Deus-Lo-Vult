"""Read-only exact-base preflight; no repository code is imported or executed."""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    sys.stdout.write('{"status":"REFUSED_BASE_SOURCE_PREFLIGHT","reason":"REQUIRE_PYTHON_I_S_B","combined_admission":"HELD","native_tests":"NOT_RUN"}\n')
    raise SystemExit(2)

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess

CONTRACT_PIN = 'b7de722a0786fc0382a5aee1c5546b45ed0c0900bcc50c023d96043d1538635f'
SCHEMA = 'dlva-alpha07-receiving-base-preflight/1'
POINTER = re.compile(rb'version https://git-lfs.github.com/spec/v1\n'
                     rb'oid sha256:([0-9a-f]{64})\nsize ([0-9]+)\n')


class Refused(ValueError):
    pass


def need(ok, code):
    if not ok:
        raise Refused(code)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def unique(raw):
    def pairs(rows):
        value = {}
        for key, item in rows:
            need(key not in value, 'DUPLICATE_JSON_KEY')
            value[key] = item
        return value
    return json.loads(raw, object_pairs_hook=pairs)


def no_alias(path):
    path = Path(os.path.abspath(path))
    for part in (path, *path.parents):
        row = part.lstat()
        need(not stat.S_ISLNK(row.st_mode) and
             not getattr(row, 'st_file_attributes', 0) & 0x400, 'PATH_ALIAS_OR_REPARSE')
    return path


def source_path(root, name):
    need(type(name) is str and bool(name), 'UNSAFE_RELATIVE_PATH')
    parts = PurePosixPath(name)
    need(not parts.is_absolute() and '\\' not in name and ':' not in name and
         all(p not in ('', '.', '..') for p in name.split('/')),
         'UNSAFE_RELATIVE_PATH')
    path = root / name
    no_alias(path)
    need(path.resolve().is_relative_to(root), 'SOURCE_PATH_ESCAPE')
    return path


def read_file(path, contents=False):
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and not stat.S_ISLNK(before.st_mode) and
         not getattr(before, 'st_file_attributes', 0) & 0x400, 'NONREGULAR_SOURCE_FILE')
    digest = hashlib.sha256()
    total = 0
    prefix = b''
    chunks = []
    with path.open('rb') as stream:
        opened = os.fstat(stream.fileno())
        need((opened.st_dev, opened.st_ino) == (before.st_dev, before.st_ino), 'SOURCE_IDENTITY_CHANGED')
        while True:
            chunk = stream.read(1024 * 1024)
            if not chunk:
                break
            if len(prefix) < 200:
                prefix += chunk[:200-len(prefix)]
            if contents:
                chunks.append(chunk)
            total += len(chunk)
            digest.update(chunk)
        after = os.fstat(stream.fileno())
    closed = path.lstat()
    fields = lambda row: (row.st_dev, row.st_ino, row.st_size, row.st_mtime_ns)
    need(fields(before) == fields(after) == fields(closed), 'SOURCE_CHANGED_DURING_READ')
    return {'bytes': total, 'sha256': digest.hexdigest()}, prefix, b''.join(chunks)


def git(root, *args, allow_one=False):
    env = os.environ.copy()
    for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR',
                'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
        env.pop(key, None)
    for key in list(env):
        if key.startswith(('GIT_TRACE', 'GIT_CONFIG_')):
            env.pop(key)
    env.update(GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1',
               GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    try:
        run = subprocess.run(['git', '--literal-pathspecs', '-c', 'core.fsmonitor=false',
                              '-c', 'core.untrackedCache=false', '-C', str(root), *args], env=env,
                             capture_output=True, timeout=30)
    except subprocess.TimeoutExpired as error:
        raise Refused('READ_ONLY_GIT_TIMEOUT') from error
    need(run.returncode == 0 or (allow_one and run.returncode == 1),
         'LOCAL_GIT_OBJECT_OR_CONTEXT_UNAVAILABLE')
    return run.stdout


def history(root, historical):
    count = 0
    for commit, expected in historical.items():
        need(git(root, 'cat-file', '-t', commit).strip() == b'commit', 'HISTORY_COMMIT_TYPE')
        need(git(root, 'rev-parse', commit + '^{tree}').decode().strip() == expected['tree'],
             'HISTORICAL_TREE_DIFFERS')
        for name, row in expected['files'].items():
            # Validate a relative object name without requiring that old path in the worktree.
            need(name and not name.startswith('/') and '\\' not in name and ':' not in name and
                 all(p not in ('', '.', '..') for p in name.split('/')), 'UNSAFE_HISTORICAL_PATH')
            atom = git(root, 'ls-tree', commit, '--', name).decode().strip().split('\t')
            need(len(atom) == 2 and atom[1] == name, 'HISTORICAL_PATH_MISSING')
            mode, kind, oid = atom[0].split()
            need(mode in ('100644', '100755') and kind == 'blob' and oid == row['git_blob'],
                 'HISTORICAL_BLOB_ID_DIFFERS')
            raw = git(root, 'cat-file', 'blob', oid)
            need(pin(raw) == row['git_bytes'], 'HISTORICAL_BLOB_BODY_DIFFERS')
            pointer = POINTER.fullmatch(raw)
            if row['representation'] == 'lfs-pointer':
                need(pointer is not None and
                     {'bytes': int(pointer[2]), 'sha256': pointer[1].decode()} == row['resolved_body'],
                     'HISTORICAL_LFS_DECLARATION_DIFFERS')
            else:
                need(row['representation'] == 'ordinary-blob' and pointer is None and
                     pin(raw) == row['resolved_body'], 'HISTORICAL_REPRESENTATION_DIFFERS')
            count += 1
    return count


def observe(path, writable=True):
    need(hasattr(os, 'statvfs'), 'CAPACITY_AND_INODES_UNOBSERVED_ON_PLATFORM')
    row = os.statvfs(path)
    readonly = bool(row.f_flag & getattr(os, 'ST_RDONLY', 1))
    if writable:
        need(not readonly and os.access(path, os.W_OK | os.X_OK),
             'SCRATCH_READONLY_OR_NOT_ACCESSIBLE')
    return {'bytes': row.f_bavail * row.f_frsize, 'inodes': row.f_favail,
            'unit': row.f_frsize, 'device': path.stat().st_dev, 'read_only_flag': readonly}


def budget(files, policy, allocation_unit):
    unit = max(allocation_unit, policy['minimum_allocation_unit'])
    allocated = sum(max(1, (r['bytes'] + unit - 1) // unit) * unit for r in files.values())
    directories = {str(p) for name in files for p in PurePosixPath(name).parents}
    copies = policy['logical_view_copies']
    return {'bytes': copies * (allocated + len(directories) * unit) + policy['reserve_bytes'],
            'inodes': copies * (len(files) + len(directories)) + policy['reserve_inodes'],
            'copies': copies, 'allocation_unit': unit, 'reserve_bytes': policy['reserve_bytes']}


def candidate_context(base, candidate):
    """A separate Root-hash-pinned context; the fixed base contract is unchanged."""
    mutable = {'base', 'tree', 'controls', 'source_files', 'source_bytes', 'logical_binding'}
    need(set(candidate) == set(base) | {'parent_base', 'parent_tree'}, 'CANDIDATE_CONTRACT_FIELDS')
    need(candidate['parent_base'] == base['base'] and candidate['parent_tree'] == base['tree'],
         'CANDIDATE_PARENT_ANCHOR')
    need(all(candidate[k] == base[k] for k in set(base) - mutable), 'CANDIDATE_IMMUTABLE_CONTEXT_DIFFERS')
    need(set(candidate['controls']) == set(base['controls']), 'CANDIDATE_CONTROL_MEMBERSHIP')
    need(type(candidate['source_files']) is int and candidate['source_files'] >= base['source_files'] and
         type(candidate['source_bytes']) is int and candidate['source_bytes'] >= base['source_bytes'],
         'CANDIDATE_SOURCE_SCOPE')
    return candidate


def inspect(root, scratch, contract):
    need(contract['schema'] == SCHEMA, 'WRONG_CONTRACT_SCHEMA')
    root = no_alias(root)
    scratch = no_alias(scratch)
    need(root.is_dir() and scratch.is_dir(), 'EXISTING_SOURCE_AND_SCRATCH_DIRECTORIES_REQUIRED')
    need(root != scratch and root not in scratch.parents and scratch not in root.parents,
         'SOURCE_SCRATCH_OVERLAP')
    need(Path(git(root, 'rev-parse', '--show-toplevel').decode().strip()).resolve() == root,
         'WRONG_GIT_WORKTREE')
    need(git(root, 'remote', 'get-url', 'origin').decode().strip() == contract['origin'],
         'WRONG_CANONICAL_ORIGIN')
    partial = git(root, 'config', '--get-regexp',
                  r'^(extensions\.partialclone|remote\..*\.promisor)$', allow_one=True)
    need(not partial.strip(), 'PROMISOR_CONTEXT_NOT_SUPPORTED_OFFLINE')
    need(git(root, 'rev-parse', 'HEAD').decode().strip() == contract['base'] and
         git(root, 'rev-parse', 'HEAD^{tree}').decode().strip() == contract['tree'], 'WRONG_BASE_OR_TREE')
    if 'parent_base' in contract:
        need(git(root, 'rev-list', '--parents', '-n', '1', 'HEAD').decode().strip().split() ==
             [contract['base'], contract['parent_base']], 'CANDIDATE_NOT_DIRECT_SINGLE_PARENT')
    need(not git(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all'), 'DIRTY_SOURCE')
    flags = {}
    for row in git(root, 'ls-files', '-v', '-z').split(b'\0'):
        if row:
            flag, name = row[:1].decode(), row[2:].decode()
            need(flag.isupper(), 'ASSUME_UNCHANGED_INDEX_FLAG')
            flags[name] = flag
    historical_count = history(root, contract['historical'])
    controls = {}
    for name, expected in contract['controls'].items():
        actual, _, raw = read_file(source_path(root, name), contents=True)
        need(actual == expected, 'CONTROL_PIN_DIFFERS:' + name)
        controls[name] = raw
    manifest = unique(controls[contract['manifest']])['files']
    package = unique(controls[contract['package']])['files']
    need(len(manifest) == contract['source_files'], 'INPUT_MEMBERSHIP_COUNT')
    need(len({n.casefold() for n in manifest}) == len(manifest), 'CASEFOLD_INPUT_COLLISION')
    actual = {}
    for logical, row in manifest.items():
        physical = contract['profile'] + '/' + logical if logical.startswith('data/') else logical
        need(row['repository_path'] == physical, 'MIXED_PROFILE_ROOT_MAPPING')
        need(flags.get(physical) == 'H', 'REQUIRED_INPUT_NOT_NORMAL_INDEX_ENTRY')
        observed, prefix, _ = read_file(source_path(root, physical))
        need(not prefix.startswith(b'version https://git-lfs.github.com/spec/v1\n'),
             'UNRESOLVED_SOURCE_LFS_POINTER:' + logical)
        need(observed == {k: row[k] for k in ('bytes', 'sha256')}, 'SOURCE_PIN_DIFFERS:' + logical)
        actual[logical] = observed
    need(package == actual, 'PACKAGE_INVENTORY_DIFFERS')
    total = sum(r['bytes'] for r in actual.values())
    binding = hashlib.sha256(json.dumps(actual, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    need(total == contract['source_bytes'] and binding == contract['logical_binding'], 'LOGICAL_BINDING_DIFFERS')
    metadata = unique(controls['CURRENT-SOURCE-BASELINE.json'])
    for name in ('CURRENT-BUILD.json', 'repository-manifest.json', 'manifest-standalone.json'):
        need(unique(controls[name]) == metadata, 'METADATA_MIRRORS_DIFFER')
    native = {n for n in actual if n.startswith('data/')}
    need(len(native) == contract['native_files'] and
         {n: actual[n] for n in native} == metadata['active_authoring_data'], 'NATIVE_MAP_DIFFERS')
    need(hashlib.sha256(json.dumps(metadata['active_authoring_data'], sort_keys=True,
                                  separators=(',', ':')).encode()).hexdigest() == contract['native_binding'],
         'NATIVE_EPOCH_BINDING_DIFFERS')
    actual_native = set()
    data = source_path(root, contract['profile'] + '/data')
    for parent, directories, names in os.walk(data, followlinks=False):
        for name in directories + names:
            path = Path(parent) / name
            no_alias(path)
            need(path.is_dir() or path.is_file(), 'NONREGULAR_PROFILE_ENTRY')
        actual_native.update((Path(parent) / name).relative_to(root / contract['profile']).as_posix()
                             for name in names)
    need(actual_native == native, 'EXTRA_OR_MISSING_PROFILE_PATH')
    target_pin, _, target_raw = read_file(source_path(root, 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'), contents=True)
    need(target_pin == contract['provider_map_pin'], 'RUNTIME_PROVIDER_BINDING_DIFFERS')
    targets = unique(target_raw)['targets']
    need(len(targets) == contract['provider_routes'] and
         len({r['runtime_target_path'] for r in targets}) == len(targets), 'PROVIDER_ROUTE_MEMBERSHIP')
    for row in targets:
        name = row['runtime_target_path']
        need(name in actual and actual[name] == row['after'] and
             manifest[name]['repository_path'] == row['canonical_authoring_path'], 'PROVIDER_SOURCE_PIN_DIFFERS')
    capacity = observe(scratch)
    source_capacity = observe(root, writable=False)
    required = budget(actual, contract['scratch_policy'], capacity['unit'])
    ready = capacity['bytes'] >= required['bytes'] and capacity['inodes'] >= required['inodes']
    # Final cheap fences: this is an observation, not a concurrent-filesystem lock.
    need(git(root, 'rev-parse', 'HEAD').decode().strip() == contract['base'] and
         not git(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all'), 'SOURCE_CHANGED_DURING_PREFLIGHT')
    for name, expected in contract['controls'].items():
        need(read_file(source_path(root, name))[0] == expected, 'CONTROL_CHANGED_DURING_PREFLIGHT')
    return {'schema': 'dlva-alpha07-base-preflight-result/1',
            'status': 'PASS_BASE_SOURCE_PREFLIGHT_ONLY' if ready else 'REFUSED_SCRATCH_CAPACITY',
            'head': contract['base'], 'tree': contract['tree'], 'historical_commits': len(contract['historical']),
            'published_ref': contract['published_ref'], 'remote_contact': 'NOT_PERFORMED_OFFLINE',
            'historical_blob_rows': historical_count, 'inputs': len(actual), 'bytes': total,
            'logical_binding': binding, 'native_files': len(native), 'provider_routes': len(targets),
            'scratch_observed': capacity, 'scratch_required': required,
            'source_observed': source_capacity,
            'source_and_scratch_same_device': root.stat().st_dev == capacity['device'],
            'write_probe': 'NOT_RUN_READ_ONLY', 'tests': 'NOT_RUN_BY_PREFLIGHT',
            'combined_admission': 'HELD_FIVE_RECEIPTS_COMBINED_REVIEW_AND_ROOT_APPROVAL',
            'native_tests': 'NOT_RUN', 'publication_authorized': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--temp-root', type=Path, required=True)
    parser.add_argument('--candidate-contract', type=Path)
    parser.add_argument('--candidate-sha256')
    args = parser.parse_args()
    try:
        path = no_alias(Path(__file__).with_name('BASE-CONTRACT.json'))
        _, _, raw = read_file(path, contents=True)
        need(hashlib.sha256(raw).hexdigest() == CONTRACT_PIN, 'REVIEWED_CONTRACT_PIN_DIFFERS')
        contract = unique(raw)
        need(bool(args.candidate_contract) == bool(args.candidate_sha256), 'CANDIDATE_CONTRACT_AND_ROOT_PIN_REQUIRED')
        if args.candidate_contract:
            need(re.fullmatch('[0-9a-f]{64}', args.candidate_sha256) is not None, 'INVALID_CANDIDATE_PIN')
            _, _, candidate_raw = read_file(no_alias(args.candidate_contract), contents=True)
            need(hashlib.sha256(candidate_raw).hexdigest() == args.candidate_sha256, 'CANDIDATE_CONTRACT_PIN_DIFFERS')
            contract = candidate_context(contract, unique(candidate_raw))
        result = inspect(args.root, args.temp_root, contract)
    except (ValueError, OSError, KeyError, TypeError, UnicodeError, subprocess.SubprocessError) as error:
        print(json.dumps({'status': 'REFUSED_BASE_SOURCE_PREFLIGHT', 'reason': str(error),
                          'combined_admission': 'HELD', 'native_tests': 'NOT_RUN'}, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__':
    raise SystemExit(main())
