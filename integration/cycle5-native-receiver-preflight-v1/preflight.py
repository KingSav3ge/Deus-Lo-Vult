"""Read-only local receiver checks for the pinned England selector experiment."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat

BASE = '49ab5592fd28680e5391c82275154d2b5c074fe4'
TREE = '441414e451b66f2dcba57894aff4399f6db7893c'
TARGETS = (
    'data/text/campaign_descriptions.txt',
    'data/text/english/campaign_descriptions.txt',
)
BEFORE = {'bytes': 170626, 'sha256': 'fe5b3075b65378f7fde376e917390f9b09e30a1548a315743bf8d0046d166719'}
AFTER = {'bytes': 170600, 'sha256': '05449f384b250d734ecf6aeb2eb3323e1bc9052f972e459af7dd0b306e49048a'}
ROLES = ('game', 'mod', 'cache', 'saves', 'staged', 'backup', 'protected_game', 'protected_saves')
BOUNDARY_SCOPES = {
    'launcher_and_child_processes': 'OS_ENFORCED',
    'production_game_profile_and_saves': 'WRITE_DENIED',
    'saves_cache_logs_preferences_temp_and_steam': 'TEST_ONLY_OR_DENIED',
}
STEAM_ENV = {
    'steamappid', 'steamgameid', 'steamoverlaygameid', 'steamclientlaunch',
    'steamenv', 'steampath', 'steamuser', 'steamcompatdata_path',
}
REPARSE_POINT = 0x400
MAX_BINDING_BYTES = 65536
MAX_LAUNCH_FILE_BYTES = 128 * 1024 * 1024


class Hold(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


def sha256(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def strict_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), 'DUPLICATE_JSON_KEY')
    return result


def read_binding(path, expected):
    require(sha256(expected), 'BINDING_SHA256_REQUIRED')
    with Path(path).open('rb') as stream:
        data = stream.read(MAX_BINDING_BYTES + 1)
    require(len(data) <= MAX_BINDING_BYTES and digest(data) == expected, 'BINDING_BYTES_MISMATCH')
    return json.loads(data.decode('utf-8'), object_pairs_hook=strict_object)


def local_path(value):
    require(isinstance(value, str) and re.fullmatch(r'[A-Za-z]:\\[^\\]+(?:\\[^\\]+)*', value),
            'LOCAL_ABSOLUTE_WINDOWS_PATH_REQUIRED')
    parts = value[3:].split('\\')
    for part in parts:
        require(
            re.fullmatch(r'[A-Za-z0-9 _().-]+', part) and part == part.strip(' .')
            and not re.fullmatch(r'(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])', part.split('.')[0].rstrip()),
            'NONCANONICAL_PATH_COMPONENT',
        )
    return PureWindowsPath(value)


def overlap(a, b):
    return a.is_relative_to(b) or b.is_relative_to(a)


def checked_plan(plan):
    require(isinstance(plan, dict) and plan.keys() == {'schema', 'base', 'roots', 'launch_files'},
            'PLAN_SCHEMA')
    require(plan['schema'] == 'dlva-cycle5-selector-receiver/1'
            and plan['base'] == {'commit': BASE, 'tree': TREE}, 'PLAN_BASE')
    require(isinstance(plan['roots'], dict) and set(plan['roots']) == set(ROLES), 'ROOT_ROLES')
    roots = {role: local_path(plan['roots'][role]) for role in ROLES}
    game, mod, cache, saves = (roots[role] for role in ROLES[:4])
    require(mod.parent == game / 'mods' and all(x != mod and x.is_relative_to(mod) for x in (cache, saves))
            and not overlap(cache, saves), 'RECEIVER_ROOT_TOPOLOGY')
    payloads = [game, roots['staged'], roots['backup']]
    require(all(not overlap(a, b) for i, a in enumerate(payloads) for b in payloads[i+1:])
            and all(not overlap(root, roots[role]) for root in payloads for role in ROLES[-2:]),
            'PROTECTED_OR_STAGING_ROOT_OVERLAP')
    # Derived from the pinned launch route. An arbitrary command is never accepted or executed.
    engine = game / 'M2EX.exe'
    cfg = mod / 'dlva.cfg'
    files = plan['launch_files']
    require(isinstance(files, list) and 2 <= len(files) <= 64, 'LAUNCH_FILE_LIST')
    expected = {}
    for row in files:
        require(isinstance(row, dict) and row.keys() == {'path', 'bytes', 'sha256'}, 'LAUNCH_FILE_PIN')
        path = local_path(row['path'])
        require(path not in expected and (path in (engine, cfg) or
                (path.suffix.lower() == '.dll' and path.is_relative_to(game))), 'LAUNCH_FILE_SCOPE')
        require(type(row['bytes']) is int and 0 < row['bytes'] <= MAX_LAUNCH_FILE_BYTES
                and sha256(row['sha256']), 'LAUNCH_FILE_PIN')
        expected[path] = {key: row[key] for key in ('bytes', 'sha256')}
    require(engine in expected and cfg in expected, 'ENGINE_OR_CFG_PIN_MISSING')
    return roots, expected


def directory_aliases(roots, chains):
    for role, path in roots.items():
        for other, other_path in roots.items():
            if role == other:
                continue
            # Compare end identities against every component of the other path,
            # not just its end, to reject an alias of a protected ancestor.
            require((chains[role][-1] in chains[other]) == other_path.is_relative_to(path),
                    'ROOT_IDENTITY_ALIAS')
    require(len({chains[role][-1] for role in ROLES}) == len(ROLES), 'ROOT_IDENTITY_ALIAS')


def boundary_ok(boundary, plan_pin, measured_pin):
    require(boundary is not None, 'WRITE_BOUNDARY_UNKNOWN')
    require(isinstance(boundary, dict) and boundary == {
        'schema': 'dlva-cycle5-write-boundary/1',
        'plan_sha256': plan_pin,
        'measurement_sha256': measured_pin,
        'scope': BOUNDARY_SCOPES,
    }, 'WRITE_BOUNDARY_UNVERIFIED_OR_STALE')


def inspect(plan, plan_pin, fs, environment, boundary, result):
    roots, expected = checked_plan(plan)
    chains = {role: fs.directory(roots[role]) for role in ROLES}
    directory_aliases(roots, chains)
    result['roots'] = 'DISTINCT_WITH_EXPECTED_NESTING'
    markers = (roots['game'] / 'steam_appid.txt', roots['mod'] / 'steam_appid.txt')
    require(not STEAM_ENV.intersection(name.casefold() for name in environment)
            and not any(fs.present(path) for path in markers), 'OBSERVED_STEAM_REDIRECT_SIGNAL')
    result['steam'] = 'NO_SIGNAL_IN_CHECKED_ENVIRONMENT_OR_APPID_FILES'

    for role, pin in (('mod', BEFORE), ('staged', AFTER), ('backup', BEFORE)):
        for target in TARGETS:
            path = roots[role] / target
            require(path not in expected, 'LAUNCH_FILE_SCOPE')
            expected[path] = pin
    for target in TARGETS:
        path = roots['mod'] / target
        require(not any(fs.present(p) for p in (
            path.with_suffix('.strings.bin'), path.with_suffix('.txt.strings.bin')
        )), 'LOOSE_COMPILED_SELECTOR_PRESENT')

    measured = []
    identities = set()
    for path, expected_pin in expected.items():
        identity, actual_pin = fs.file(path, expected_pin['bytes'])
        require(actual_pin == expected_pin, 'FILE_PIN_MISMATCH')
        require(identity not in identities, 'FILE_IDENTITY_ALIAS')
        identities.add(identity)
        measured.append({'path': str(path).lower(), 'identity': identity, **actual_pin})
    fs.verify_unchanged()
    result['pins'] = 'EXACT_CONTROL_POSTIMAGES_AND_ROLLBACK'
    result['measurement_sha256'] = digest(encoded({
        'roots': chains,
        'files': sorted(measured, key=lambda row: row['path']),
        'steam_observation': result['steam'],
    }))
    boundary_ok(boundary, plan_pin, result['measurement_sha256'])
    result['status'] = 'BOUNDARY_RECEIPT_MATCHES_READ_ONLY_CHECKS'


def stat_identity(info):
    require(info.st_ino != 0, 'FILE_IDENTITY_UNAVAILABLE')
    return (info.st_dev, info.st_ino)


def stable_stamp(info):
    return (stat_identity(info), info.st_size, info.st_nlink, info.st_mtime_ns)


class WindowsFiles:
    """Inspect declared components only. Read handles close before a verdict."""

    def __init__(self):
        require(os.name == 'nt', 'WINDOWS_RECEIVER_REQUIRED')
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.attrs = kernel.GetFileAttributesW
        self.attrs.argtypes, self.attrs.restype = [wintypes.LPCWSTR], wintypes.DWORD
        self.drive_type = kernel.GetDriveTypeW
        self.drive_type.argtypes, self.drive_type.restype = [wintypes.LPCWSTR], wintypes.UINT
        self.device = kernel.QueryDosDeviceW
        self.device.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
        self.device.restype = wintypes.DWORD
        self.ctypes = ctypes
        self.drives = {}
        self.checked = {}
        self.absent = set()

    def drive_binding(self, anchor):
        buffer = self.ctypes.create_unicode_buffer(32768)
        require(self.drive_type(anchor) == 3 and self.device(anchor[:2], buffer, len(buffer))
                and re.fullmatch(r'\\Device\\HarddiskVolume[0-9]+', buffer.value, re.IGNORECASE),
                'FIXED_UNALIASED_DRIVE_REQUIRED')
        return buffer.value.lower()

    def attributes(self, path, allow_missing=False):
        attributes = self.attrs(str(path))
        if attributes == 0xffffffff:
            error = self.ctypes.get_last_error()
            if allow_missing and error == 2:
                return None
            raise Hold('WINDOWS_ATTRIBUTES_UNAVAILABLE')
        require(not attributes & REPARSE_POINT, 'REPARSE_POINT_OR_JUNCTION')
        return attributes

    def chain(self, path, *, file=False):
        drive = self.drive_binding(path.anchor)
        require(self.drives.setdefault(path.anchor.lower(), drive) == drive, 'DRIVE_MAPPING_CHANGED')
        chain = []
        parts = [*reversed(path.parents), path]
        for component in parts:
            self.attributes(component)
            info = os.lstat(component)
            require(not stat.S_ISLNK(info.st_mode), 'REPARSE_POINT_OR_JUNCTION')
            is_file = file and component == path
            require(stat.S_ISREG(info.st_mode) if is_file else stat.S_ISDIR(info.st_mode),
                    'FILE_OR_DIRECTORY_TYPE')
            native = Path(component).resolve(strict=True)
            require(PureWindowsPath(native) == component, 'RESOLVED_PATH_ALIAS')
            identity = (drive, *stat_identity(info))
            chain.append(identity)
            witness = (identity, stable_stamp(info) if is_file else None)
            require(self.checked.setdefault(component, witness) == witness, 'RECEIVER_CHANGED_DURING_CHECK')
        return chain, info

    def directory(self, path):
        return self.chain(path)[0]

    def present(self, path):
        self.directory(path.parent)
        exists = self.attributes(path, allow_missing=True) is not None
        if not exists:
            self.absent.add(path)
        return exists

    def file(self, path, size):
        chain, before = self.chain(path, file=True)
        require(before.st_nlink == 1 and before.st_size == size, 'FILE_LINK_COUNT_OR_SIZE')
        hasher = hashlib.sha256()
        with Path(path).open('rb') as stream:
            stamp = stable_stamp(before)
            require(stable_stamp(os.fstat(stream.fileno())) == stamp, 'FILE_HANDLE_IDENTITY_MISMATCH')
            remaining = size
            while remaining:
                block = stream.read(min(remaining, 1024 * 1024))
                require(block, 'FILE_SIZE_CHANGED_DURING_READ')
                hasher.update(block)
                remaining -= len(block)
            require(not stream.read(1) and stable_stamp(os.fstat(stream.fileno())) == stamp,
                    'FILE_CHANGED_DURING_READ')
        chain_after, _ = self.chain(path, file=True)
        require(chain == chain_after, 'FILE_CHANGED_AFTER_CLOSE')
        return chain[-1], {'bytes': size, 'sha256': hasher.hexdigest()}

    def verify_unchanged(self):
        for path, (_, file_stamp) in list(self.checked.items()):
            self.chain(path, file=file_stamp is not None)
        for path in self.absent:
            require(self.attributes(path, allow_missing=True) is None, 'PROVIDER_APPEARED_DURING_CHECK')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True)
    parser.add_argument('--plan-sha256', required=True)
    parser.add_argument('--boundary')
    parser.add_argument('--boundary-sha256')
    args = parser.parse_args(argv)
    result = {'status': 'HOLD', 'execution_authorized': False, 'native': 'NOT_RUN'}
    try:
        fs = WindowsFiles()
        require(bool(args.boundary) == bool(args.boundary_sha256), 'BOUNDARY_PIN_PAIR_REQUIRED')
        plan = read_binding(args.plan, args.plan_sha256)
        boundary = read_binding(args.boundary, args.boundary_sha256) if args.boundary else None
        inspect(plan, args.plan_sha256, fs, os.environ, boundary, result)
    except Hold as error:
        result['reason'] = str(error)
    except (OSError, ValueError, RecursionError) as error:
        result['reason'] = type(error).__name__
    print(json.dumps(result, sort_keys=True))
    return 2 if result['status'] == 'HOLD' else 0


if __name__ == '__main__':
    raise SystemExit(main())
