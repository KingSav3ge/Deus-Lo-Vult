"""Read-only evidence preflight for a future isolated Windows Steam height test."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from types import ModuleType

BASE = {
    'commit': '4845aff358e05e7d456397c6a21cee333c931885',
    'tree': 'd49938667b24734c3162c7c99826a349f1d3ea23',
}
PLAN_SCHEMA = 'dlva-cycle8-height-receiver-plan/1'
BOUNDARY_SCHEMA = 'dlva-cycle8-height-receiver-boundary/1'
ENGINE_SHA256 = '891b2436bd3b593c4f46fbb1eaa73b4f8d2130a198c550cb31172232dfc615c0'
ENGINE_VERSION = '1.5.3.0'
FILES_HELPER = 'cycle5-native-receiver-preflight-v1/preflight.py'
FILES_HELPER_PIN = (13061, 'b6990827fb065ef2cc5d03f462ab8f82cebd32db4b3b5178d32e48abe1e8fdb8')
ROLES = {'steam', 'library', 'game', 'mod', 'profile', 'userdata', 'saves', 'logs', 'temp'}
CONTEXT = {'receiver_sha256', 'boot_snapshot_sha256', 'windows_launch_identity_sha256'}
SCOPES = {
    'receiver_mounts_and_hosts': 'NO_PRODUCTION_SHARES_OR_DISKS',
    'launcher_steam_and_children': 'OS_ENFORCED_TEST_ONLY',
    'live_game_saves_profiles_and_registry': 'UNREACHABLE_OR_WRITE_DENIED',
    'production_steam_and_cloud': 'WRITE_ROUTE_DENIED',
    'licensed_steam_offline_and_dx11': 'EXISTING_COMPATIBLE_RECEIVER',
    'launch_stack_and_effective_config': 'EXACT_LOCAL_FULL_STACK_AND_CONFIG',
    'save_cache_log_profile_temp_and_userdata': 'ALL_EFFECTIVE_AND_FALLBACK_ROUTES_TEST_ONLY_OR_DENIED',
    'processes_and_cold_cache': 'GAME_CLOSED_NO_INHERITED_CACHE_OR_SAVES',
    'shadow_and_redirect_routes': 'NO_JUNCTION_LINK_OR_LIVE_REDIRECTION',
}
PLAN_HEADER = {'schema', 'base', 'availability'}
ABSENT = {'OWNER_ACTION_REQUIRED', 'AVAILABLE_NOT_ISOLATED'}
MAP_CACHE = ('data', 'world', 'maps', 'base', 'map.rwm')


class Hold(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def fields(value, expected):
    return isinstance(value, dict) and value.keys() == expected


def sha(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None


def digest(data):
    return hashlib.sha256(data).hexdigest()


def strict_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), 'DUPLICATE_JSON_KEY')
    return result


def read_pinned(path, expected):
    require(sha(expected), 'INDEPENDENT_DOCUMENT_SHA256_REQUIRED')
    with Path(path).open('rb') as stream:
        data = stream.read(65537)
    require(len(data) <= 65536 and digest(data) == expected, 'DOCUMENT_PIN_MISMATCH')
    return json.loads(data.decode('utf-8'), object_pairs_hook=strict_object)


def files_helper():
    path = Path(__file__).resolve().parent.parent / FILES_HELPER
    with path.open('rb') as stream:
        data = stream.read(FILES_HELPER_PIN[0] + 1)
    require((len(data), digest(data)) == FILES_HELPER_PIN, 'RETAINED_WINDOWS_PROBE_PIN_MISMATCH')
    helper = ModuleType('retained_windows_probe')
    exec(compile(data, str(path), 'exec'), helper.__dict__)
    helper.Hold = Hold
    return helper


def check_availability(plan):
    extra = {'receiver_kind', 'context', 'roots', 'files', 'm2ex_version'}
    require(fields(plan, PLAN_HEADER) or fields(plan, PLAN_HEADER | extra), 'PLAN_FIELDS')
    require(plan['schema'] == PLAN_SCHEMA and plan['base'] == BASE, 'WRONG_PLAN_BASE')
    availability = plan['availability']
    require(isinstance(availability, str), 'UNKNOWN_RECEIVER_AVAILABILITY')
    if availability in ABSENT:
        require(fields(plan, PLAN_HEADER), 'UNBOUND_RECEIVER_MUST_NOT_SUPPLY_PATHS')
        raise Hold(availability)
    require(availability == 'EXISTING_SPARE' and fields(plan, PLAN_HEADER | extra),
            'UNKNOWN_RECEIVER_AVAILABILITY')
    require(plan['receiver_kind'] in ('EXISTING_WINDOWS_VM', 'EXISTING_DEDICATED_WINDOWS_HOST'),
            'UNSUPPORTED_RECEIVER_KIND')
    require(fields(plan['context'], CONTEXT) and all(sha(value) for value in plan['context'].values()),
            'EXACT_RECEIVER_CONTEXT_REQUIRED')
    require(plan['m2ex_version'] == ENGINE_VERSION, 'M2EX_VERSION_MISMATCH')


def timestamp(value):
    require(isinstance(value, str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', value),
            'UTC_REVIEW_WINDOW_REQUIRED')
    return datetime.fromisoformat(value[:-1] + '+00:00')


def check_boundary(plan, plan_sha, boundary, now):
    require(fields(boundary, {'schema', 'plan_sha256', 'context', 'observed_at', 'valid_until',
                             'scopes', 'local_measurement_sha256'}), 'BOUNDARY_REVIEW_REQUIRED')
    require(boundary['schema'] == BOUNDARY_SCHEMA and boundary['plan_sha256'] == plan_sha
            and boundary['context'] == plan['context'] and sha(boundary['local_measurement_sha256']),
            'BOUNDARY_CONTEXT_MISMATCH')
    require(timestamp(boundary['observed_at']) <= now < timestamp(boundary['valid_until']),
            'BOUNDARY_REVIEW_STALE_OR_FUTURE')
    require(fields(boundary['scopes'], SCOPES.keys()), 'BOUNDARY_SCOPE_INCOMPLETE')
    for role, expected in SCOPES.items():
        row = boundary['scopes'][role]
        require(fields(row, {'result', 'evidence_sha256'}) and row['result'] == expected
                and sha(row['evidence_sha256']), 'UNPROVEN_' + role.upper())


def check_paths(plan, helper):
    require(fields(plan['roots'], ROLES), 'RECEIVER_ROOT_ROLES')
    roots = {role: helper.local_path(value) for role, value in plan['roots'].items()}
    steam, library, game, mod = (roots[role] for role in ('steam', 'library', 'game', 'mod'))
    profile, userdata, saves, logs, temp = (roots[role] for role in ('profile', 'userdata', 'saves', 'logs', 'temp'))
    require(game.parent == library / 'steamapps' / 'common' and mod.parent == game / 'mods'
            and userdata == steam / 'userdata', 'RECEIVER_LAYOUT')
    require((steam == library or not helper.overlap(steam, library))
            and all(not helper.overlap(root, profile) for root in (steam, library))
            and not helper.overlap(game, userdata), 'RECEIVER_ROOT_OVERLAP')
    for route in (saves, logs, temp):
        require(any(route != parent and route.is_relative_to(parent) for parent in (mod, profile)),
                'OUTPUT_ROUTE_OUTSIDE_TEST_MOD_OR_PROFILE')
    outputs = (saves, logs, temp)
    require(all(not helper.overlap(a, b) for i, a in enumerate(outputs) for b in outputs[i+1:]),
            'OUTPUT_ROUTE_OVERLAP')
    for route in outputs:
        require(not any(helper.overlap(route, roots[role].joinpath(*MAP_CACHE).parent)
                        for role in ('game', 'mod')), 'OUTPUT_ROUTE_OVERLAPS_MAP_CACHE')
    require(len(set(roots.values())) == len(roots) - (steam == library), 'RECEIVER_ROOT_ALIAS')
    engine, cfg, client = game / 'M2EX.exe', mod / 'dlva.cfg', steam / 'steam.exe'
    launch = {engine, cfg, client}
    require(isinstance(plan['files'], list) and 4 <= len(plan['files']) <= 64, 'LAUNCH_STACK_REQUIRED')
    files = {}
    for row in plan['files']:
        require(fields(row, {'path', 'bytes', 'sha256'}), 'LAUNCH_FILE_PIN_REQUIRED')
        path = helper.local_path(row['path'])
        require(path not in files and (path in launch or (path.suffix.lower() == '.dll'
                and path.is_relative_to(game))), 'LAUNCH_FILE_OUTSIDE_REVIEW_SCOPE')
        require(type(row['bytes']) is int and 0 < row['bytes'] <= helper.MAX_LAUNCH_FILE_BYTES
                and sha(row['sha256']), 'LAUNCH_FILE_PIN_REQUIRED')
        files[path] = {key: row[key] for key in ('bytes', 'sha256')}
    require(launch <= files.keys() and files[engine]['sha256'] == ENGINE_SHA256,
            'M2EX_ENGINE_CONFIG_OR_STEAM_PIN_MISMATCH')
    return roots, files


def measure(roots, files, helper, fs, environment):
    # Steam and its primary library may intentionally be the same path.
    directories = {str(path).lower(): path for path in roots.values()}
    chains = {name: fs.directory(path) for name, path in directories.items()}
    for name, path in directories.items():
        for other, other_path in directories.items():
            require((chains[name][-1] in chains[other]) == other_path.is_relative_to(path),
                    'ROOT_IDENTITY_ALIAS')
    require(not helper.STEAM_ENV.intersection(name.casefold() for name in environment),
            'AMBIENT_STEAM_CONTEXT')
    checked_absent = [roots[role].joinpath(*MAP_CACHE) for role in ('game', 'mod')]
    checked_absent += [roots[role] / 'steam_appid.txt' for role in ('game', 'mod')]
    require(not any(fs.present(path) for path in checked_absent), 'WARM_CACHE_OR_STEAM_OVERRIDE')
    pinned = {}
    identities = set()
    for path, expected in files.items():
        identity, actual = fs.file(path, expected['bytes'])
        require(actual == expected, 'LOCAL_LAUNCH_FILE_PIN_MISMATCH')
        require(identity not in identities, 'LOCAL_LAUNCH_FILE_ALIAS')
        identities.add(identity)
        pinned[str(path).lower()] = {'identity': identity, **actual}
    fs.verify_unchanged()
    data = {'directories': chains, 'absent': sorted(str(path).lower() for path in checked_absent),
            'files': pinned}
    return digest(json.dumps(data, sort_keys=True, separators=(',', ':')).encode('ascii'))


def inspect(plan, plan_sha, boundary, now, helper_factory, fs_factory, environment):
    check_availability(plan)
    check_boundary(plan, plan_sha, boundary, now)
    helper = helper_factory()
    roots, files = check_paths(plan, helper)
    measurement = measure(roots, files, helper, fs_factory(helper), environment)
    require(measurement == boundary['local_measurement_sha256'], 'REVIEWED_LOCAL_IDENTITIES_CHANGED')
    return measurement


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('plan', 'plan-sha256', 'boundary', 'boundary-sha256'):
        parser.add_argument('--' + name)
    args = parser.parse_args(argv)
    result = {'status': 'HOLD', 'execution_authorized': False, 'native': 'NOT_RUN'}
    try:
        require(bool(args.plan) == bool(args.plan_sha256)
                and bool(args.boundary) == bool(args.boundary_sha256), 'DOCUMENT_PIN_PAIR_REQUIRED')
        require(args.plan, 'OWNER_ACTION_REQUIRED')
        plan = read_pinned(args.plan, args.plan_sha256)
        check_availability(plan)
        require(os.name == 'nt', 'WINDOWS_RECEIVER_REQUIRED')
        boundary = read_pinned(args.boundary, args.boundary_sha256) if args.boundary else None
        result['measurement_sha256'] = inspect(plan, args.plan_sha256, boundary, datetime.now(timezone.utc),
                                                files_helper, lambda helper: helper.WindowsFiles(), os.environ)
        result['status'] = 'REVIEWED_SPARE_PREFLIGHT_MATCH'
    except Hold as error:
        result['reason'] = str(error)
    except (OSError, ValueError, RecursionError) as error:
        result['reason'] = type(error).__name__
    print(json.dumps(result, sort_keys=True))
    return 2 if result['status'] == 'HOLD' else 0


if __name__ == '__main__':
    raise SystemExit(main())
