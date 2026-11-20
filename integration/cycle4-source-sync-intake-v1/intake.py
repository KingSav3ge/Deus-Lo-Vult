"""Verify an exact source-only transfer and pinned complete payload receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata

SCHEMA = 'dlva-source-only-sync-intake/1'
EXPECTED = 'dlva-source-only-payload-expected/1'
READBACK = 'dlva-source-only-payload-readback/1'
ROOTS = {'integration', 'preview', 'reports', 'validation'}
MAX_INPUT = 16 * 1024 * 1024
DOS_DEVICE = re.compile(r'(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)', re.I)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def fields(value, names, label):
    need(type(value) is dict and set(value) == set(names.split()), 'Unexpected '+label+' fields')


def hex_value(value, size=64):
    return type(value) is str and re.fullmatch(f'[a-f0-9]{{{size}}}', value) is not None


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha(raw)}


def file_pin(value):
    fields(value, 'bytes sha256', 'pin')
    need(type(value['bytes']) is int and value['bytes'] >= 0
         and hex_value(value['sha256']), 'Malformed file pin')


def read_bounded(path):
    with path.open('rb') as stream:
        data = stream.read(MAX_INPUT + 1)
    need(len(data) <= MAX_INPUT, 'Input exceeds byte limit')
    return data


def read_pinned(path, expected):
    need(hex_value(expected), 'Malformed external receipt SHA-256')
    raw = read_bounded(path)
    need(sha(raw) == expected, 'Receipt SHA-256 differs: '+path.name)
    return raw


def unique_json(raw):
    def object_pairs(pairs):
        value = {}
        for key, item in pairs:
            need(key not in value, 'Duplicate JSON key')
            value[key] = item
        return value
    return json.loads(raw.decode('utf-8'), object_pairs_hook=object_pairs)


def path_key(path):
    return unicodedata.normalize('NFC', path).casefold()


def path_parts(path):
    need(type(path) is str and not re.search(r'[\\:*?"<>|\x00-\x1f\x7f]', path), 'Unsafe path')
    parts = path.split('/')
    need(all(p and p not in ('.','..') and p.casefold() != '.git'
             and not p.endswith((' ','.')) and not DOS_DEVICE.match(p)
             for p in parts), 'Unsafe path component')
    return parts


def portable_nodes(paths):
    """Use one spelling for each file and each implicit directory."""
    chosen = {}
    for path in paths:
        parts = path_parts(path)
        for index in range(1, len(parts)+1):
            name = '/'.join(parts[:index])
            role = 'file' if index == len(parts) else 'dir'
            key = path_key(name)
            if key in chosen:
                need(chosen[key] == (name, 'dir') and role == 'dir',
                     'Path alias, duplicate, or file-directory collision: '+name)
            chosen[key] = (name, role)
    return chosen


def owned_paths(owners):
    need(type(owners) is dict and owners, 'Missing owner allowlist')
    paths = {}
    for owner, rows in owners.items():
        need(re.fullmatch(r'[a-z][a-z0-9-]*', owner) is not None
             and type(rows) is dict and rows, 'Malformed owner lane')
        for name, entry in rows.items():
            parts = path_parts(name)
            need(len(parts)>1 and parts[0] in ROOTS
                 and re.fullmatch(r'[A-Za-z0-9_.\-/]+', name) is not None, 'Outside review paths: '+name)
            need(name not in paths, 'Overlap between owners: '+name)
            fields(entry, 'bytes sha256 blob', 'owned file pin')
            file_pin({k: entry[k] for k in ('bytes','sha256')})
            need(entry['bytes'] <= MAX_INPUT and hex_value(entry['blob'],40), 'Malformed owned blob pin')
            paths[name] = entry
    portable_nodes(paths)
    return paths


def git_identity(value):
    fields(value, 'commit tree', 'Git identity')
    need(hex_value(value['commit'],40) and hex_value(value['tree'],40), 'Malformed Git identity')


def compare_payload(plan, expected_raw, observed):
    need(sha(expected_raw) == plan['expected_receipt_sha256'], 'Expected inventory receipt pin differs')
    expected = unique_json(expected_raw)
    fields(expected, 'schema operation_id receiver_sha256 payload backups', 'expected payload receipt')
    fields(observed, 'schema operation_id receiver_sha256 expected_receipt_sha256 files', 'observed payload receipt')
    need(expected['schema'] == EXPECTED and observed['schema'] == READBACK, 'Wrong receipt schema')
    need(expected['operation_id'] == observed['operation_id'] == plan['operation_id']
         and expected['receiver_sha256'] == observed['receiver_sha256'] == plan['receiver_sha256']
         and observed['expected_receipt_sha256'] == plan['expected_receipt_sha256'],
         'Different operation, receiver or expected receipt')
    payload, backups, files = expected['payload'], expected['backups'], observed['files']
    need(all(type(rows) is dict for rows in (payload,backups,files)) and payload,
         'Missing or empty inventory')
    portable_nodes([*payload,*backups])
    portable_nodes(files)
    for rows in (payload,backups,files):
        for item in rows.values():
            file_pin(item)
    missing = sorted(payload.keys() - files.keys())
    need(not missing, 'Missing live payload path: '+', '.join(missing[:5]))
    for name, earlier in payload.items():
        need(files[name] == earlier, 'Live payload drift: '+name)
    observed_extra = files.keys() - payload.keys()
    missing_backups = sorted(backups.keys() - observed_extra)
    extra_backups = sorted(observed_extra - backups.keys())
    need(not missing_backups and not extra_backups,
         f'Backup path set differs: missing={missing_backups[:5]}, unexpected={extra_backups[:5]}')
    for name, earlier in backups.items():
        need(files[name] == earlier, 'Backup body drift: '+name)
    return {'payload_files_compared':len(payload),'preexisting_backups_compared':len(backups)}


def git_environment():
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,
               GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
    return env


def git_call(env, *args, data=None):
    run = subprocess.run(['git','--no-replace-objects','-c','core.fsmonitor=false',*args],
                         env=env,input=data,capture_output=True,check=False,timeout=60)
    if run.returncode:
        reason = run.stderr.decode('utf-8',errors='replace').strip()
        raise ValueError('Git '+args[-1].splitlines()[0][:100]+' failed: '+reason[:500])
    return run.stdout


def verify_base_paths(git, base, wanted):
    """Existing unrelated historical aliases are outside the additions' scope."""
    wanted_nodes = portable_nodes(wanted)
    for row in git('ls-tree','-r','-t','-z',base).split(b'\0'):
        if not row:
            continue
        head, raw_name = row.split(b'\t',1)
        name = raw_name.decode('utf-8')
        node = wanted_nodes.get(path_key(name))
        if node is not None:
            need(node == (name,'dir') and head.split()[1] == b'tree',
                 'Added path aliases or replaces a base entry: '+name)


def verify_git(repo, scratch, intake, paths, patch, raw_commit):
    env = git_environment()
    repo, scratch = repo.resolve(), scratch.resolve()
    objects = Path(git_call(env,'-C',str(repo),'rev-parse','--path-format=absolute',
                           '--git-path','objects').decode().strip()).resolve()
    git_dir = Path(git_call(env,'-C',str(repo),'rev-parse','--absolute-git-dir').decode().strip()).resolve()
    need(objects.is_dir() and scratch.is_dir() and
         not any(scratch.is_relative_to(path) for path in (repo, objects, git_dir)),
         'Scratch must be outside the source checkout and object store')
    need('\n' not in str(objects) and '\r' not in str(objects), 'Unsafe object-store path')
    base, candidate = intake['base'], intake['candidate']
    with tempfile.TemporaryDirectory(dir=scratch, prefix='dlva-source-intake-') as temp:
        isolated = Path(temp)/'review.git'
        git_call(env,'init','--bare','--object-format=sha1','--template=',str(isolated))
        (isolated/'objects/info/alternates').write_bytes(objects.as_posix().encode('utf-8')+b'\n')

        def git(*args, data=None):
            return git_call(env,'--git-dir='+str(isolated),*args,data=data)

        base_commit = base['commit']
        target = candidate['commit']
        need(git('rev-parse',base_commit+'^{tree}').decode().strip() == base['tree'], 'Base tree differs')
        need(git('hash-object','-w','-t','commit','--stdin',data=raw_commit).decode().strip()
             == target, 'Exact candidate commit ID differs')
        need(git('cat-file','commit',target) == raw_commit, 'Candidate raw commit differs')
        headers = raw_commit.split(b'\n\n',1)[0].splitlines()
        tree_headers = [line for line in headers if line.startswith(b'tree ')]
        parent_headers = [line for line in headers if line.startswith(b'parent ')]
        need(tree_headers == [b'tree '+candidate['tree'].encode()]
             and parent_headers == [b'parent '+base_commit.encode()],
             'Candidate tree or direct parent differs')
        verify_base_paths(git,base_commit,paths)
        git('read-tree',base_commit)
        git('apply','--cached','--check','--whitespace=error-all','-',data=patch)
        git('apply','--cached','--whitespace=error-all','-',data=patch)
        tree = git('write-tree').decode().strip()
        need(tree == candidate['tree'], 'Applied tree differs')
        rows = git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','-z',base_commit,tree)
        wanted = b''.join(b'A\0'+name.encode()+b'\0' for name in sorted(paths))
        need(rows == wanted, 'Actual patch is not exactly the add-only allowlist')
        for name, entry in paths.items():
            row = git('ls-tree',tree,'--',name).decode().strip().split()
            need(row == ['100644','blob',entry['blob'],name], 'Unexpected mode or blob: '+name)
            body = git('cat-file','blob',entry['blob'])
            need(pin(body) == {k:entry[k] for k in ('bytes','sha256')}, 'Body pin differs: '+name)
            text = body.decode('utf-8')
            need(not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', text)
                 and not text.startswith('version https://git-lfs.github.com/spec/v1'),
                 'Added blob is not regular UTF-8 review text: '+name)
        git('apply','--cached','--reverse','--check','-',data=patch)
        git('apply','--cached','--reverse','-',data=patch)
        need(git('write-tree').decode().strip() == base['tree'], 'Inverse did not restore base tree')


def verify(repo, scratch, intake, patch, raw_commit, expected_raw, observed):
    fields(intake, 'schema base candidate patch commit_body owners runtime', 'intake')
    need(intake['schema'] == SCHEMA, 'Wrong intake schema')
    for role in ('base','candidate'):
        git_identity(intake[role])
    for name, body in (('patch',patch),('commit_body',raw_commit)):
        file_pin(intake[name])
        need(pin(body) == intake[name], 'Pinned '+name+' differs')
    paths = owned_paths(intake['owners'])
    plan = intake['runtime']
    fields(plan, 'operation_id receiver_sha256 expected_receipt_sha256', 'runtime binding')
    need(all(hex_value(value) for value in plan.values()), 'Malformed runtime receipt binding')
    receipt = compare_payload(plan, expected_raw, observed)
    verify_git(repo, scratch, intake, paths, patch, raw_commit)
    return {'status':'PASS_SOURCE_ONLY_INTAKE','base':intake['base'],'candidate':intake['candidate'],
            'added_text_files':len(paths),'exact_inverse':True,**receipt,
            'native':'NOT_RUN','execution_authorized':False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('repo','scratch','intake','patch','commit-body','expected','observed'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--intake-sha256',required=True)
    parser.add_argument('--observed-sha256',required=True)
    args = parser.parse_args()
    try:
        intake = unique_json(read_pinned(args.intake,args.intake_sha256))
        observed = unique_json(read_pinned(args.observed,args.observed_sha256))
        result = verify(args.repo,args.scratch,intake,read_bounded(args.patch),
                        read_bounded(args.commit_body),read_bounded(args.expected),observed)
    except (ValueError,OSError,KeyError,TypeError,RecursionError,subprocess.TimeoutExpired) as exc:
        print(json.dumps({'status':'HOLD_SOURCE_ONLY_INTAKE','reason':str(exc),
                          'native':'NOT_RUN','execution_authorized':False},sort_keys=True))
        return 2
    print(json.dumps(result,sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
