"""Derive review metadata from exact already-local Alpha06 Git objects; no imports."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

BASE = '104282c23f50d43f35bf9962264fcb2863e9383c'
TREE = '2cf638b429b7390dd2faadab6bb19cd1cb6bbaac'
F21 = 'f21dd08c6cd26425c4db1f2045b8294295611ea6'
F21_TREE = 'c8beeec52a0460f72e4936fc6be5c7717931750d'
F5 = '5f8056a797512476a7f3072f6a153f4356fb8b42'
F5_TREE = 'defbe22fb5a6b3ec57efe5a503e67054ce458f40'
S70 = '7a50fc21cf8b380b25a79ffa12e784ce2d4e4ad1'
S70_TREE = '883075fcfd153a52954a289e1615e03aa20c51ac'
PROFILE = 'authoring/current-source36/'
ORIGIN = 'https://github.com/KingSav3ge/Deus-Lo-Vult.git'
MANIFEST = 'reports/source36-sync/AUTHORING-INPUTS.json'
PACKAGE = 'PACKAGE-CONTENTS.json'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def derive(root):
    env = os.environ.copy()
    for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR',
                'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
        env.pop(key, None)
    for key in list(env):
        if key.startswith(('GIT_TRACE', 'GIT_CONFIG_')):
            env.pop(key)
    env.update(GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1',
               GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')

    def require(ok, why):
        if not ok:
            raise ValueError(why)

    def git(*args):
        return subprocess.check_output(['git', '-C', str(root), *args], env=env)

    # A promisor repository could initiate a lazy fetch: not supported here.
    partial = subprocess.run(['git', '-C', str(root), 'config', '--get-regexp',
                              r'^(extensions\.partialclone|remote\..*\.promisor)$'],
                             env=env, capture_output=True)
    require(partial.returncode in (0, 1), 'Cannot establish local Git configuration')
    require(not partial.stdout.strip(), 'Non-promisor local receiver required')
    require(git('rev-parse', BASE + '^{tree}').decode().strip() == TREE, 'Wrong exact base tree')
    require(git('remote', 'get-url', 'origin').decode().strip() == ORIGIN, 'Wrong canonical origin')

    def body(commit, name):
        return git('show', commit + ':' + name)

    def historical(commit, tree, wanted):
        require(git('rev-parse', commit + '^{tree}').decode().strip() == tree, 'Wrong historical tree')
        rows = {}
        for name, expected in sorted(wanted.items()):
            raw = body(commit, name)
            oid = git('rev-parse', commit + ':' + name).decode().strip()
            match = re.fullmatch(rb'version https://git-lfs.github.com/spec/v1\n'
                                 rb'oid sha256:([0-9a-f]{64})\nsize ([0-9]+)\n', raw)
            representation = 'lfs-pointer' if match else 'ordinary-blob'
            resolved = {'bytes': int(match[2]), 'sha256': match[1].decode()} if match else pin(raw)
            require(resolved == expected, name + ': historical expected body differs')
            rows[name] = {'git_blob': oid, 'git_bytes': pin(raw),
                          'representation': representation, 'resolved_body': expected}
        return {'tree': tree, 'files': rows}

    c = json.loads(body(BASE, 'config/1180-reserved-native-current-owner-v2.json'))
    public = json.loads(body(BASE, 'validation/current-source36/owner-context-public-v1/INPUTS.json'))
    require((c['baseline_commit'], c['baseline_tree']) == (F21, F21_TREE), 'Reserved baseline differs')
    require((public['baseline'], public['tree']) == (F5, F5_TREE), 'Public-owner baseline differs')
    old21 = dict(c['frozen_predecessor_files'])
    old21.update(c['protected_main'])
    for name, expected in c['before_source_inputs'].items():
        physical = PROFILE + name if name.startswith('data/') else name
        require(physical not in old21 or old21[physical] == expected, 'Reserved reference collision')
        old21[physical] = expected
    old5 = {}
    for role, rows in public['repository_inputs'].items():
        for logical, row in rows.items():
            expected = public['before'][logical] if role == 'after' else row['body']
            physical = row['repository_path']
            require(physical not in old5 or old5[physical] == expected, 'Public reference collision')
            old5[physical] = expected
            require(git('rev-parse', F5 + ':' + physical).decode().strip() == row['baseline_git_blob'],
                    'Public baseline Git blob differs')
    for row in public['references'].values():
        old5[row['path']] = row['pin']
    registry = {name: pin(body(S70, name)) for name in
                ('CURRENT-BUILD.json', 'tests/test_registry_import.py', 'tools/import_registry.py')}
    controls = [MANIFEST, PACKAGE, 'CURRENT-SOURCE-BASELINE.json', 'CURRENT-BUILD.json',
                'repository-manifest.json', 'manifest-standalone.json', 'CURRENT-ITERATION.json']
    m = json.loads(body(BASE, MANIFEST))
    metadata = json.loads(body(BASE, 'CURRENT-SOURCE-BASELINE.json'))
    return {
        'schema': 'dlva-alpha07-receiving-base-preflight/1',
        'base': BASE, 'tree': TREE, 'profile': PROFILE.rstrip('/'),
        'origin': ORIGIN, 'published_ref': 'refs/heads/codex/alpha06-source-sync-20261117',
        'controls': {name: pin(body(BASE, name)) for name in controls},
        'manifest': MANIFEST, 'package': PACKAGE,
        'source_files': len(m['files']), 'source_bytes': sum(r['bytes'] for r in m['files'].values()),
        'logical_binding': hashlib.sha256(json.dumps(
            {n: {k: r[k] for k in ('bytes', 'sha256')} for n, r in m['files'].items()},
            sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
        'native_files': 414, 'provider_routes': 40,
        'native_binding': hashlib.sha256(json.dumps(metadata['active_authoring_data'],
            sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
        'provider_map_pin': pin(body(BASE, 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json')),
        'historical': {F21: historical(F21, F21_TREE, old21),
                       F5: historical(F5, F5_TREE, old5),
                       S70: historical(S70, S70_TREE, registry)},
        'scratch_policy': {'logical_view_copies': 12, 'minimum_allocation_unit': 65536,
                           'reserve_bytes': 268435456, 'reserve_inodes': 4096},
        'scope': 'Exact Alpha06 receiving readiness only; not Alpha07 or native admission'
    }


if __name__ == '__main__':
    # stdout only: caller may capture this metadata outside the source checkout.
    print(json.dumps(derive(Path(sys.argv[1]).resolve()), sort_keys=True, indent=2))
