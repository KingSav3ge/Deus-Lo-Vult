"""Capture installed DLVA file identities without launching or changing the game.

The source native manifest, declared donor hashes and verified runtime overlay
define expected installed bytes in that order. Capture is diagnostic: even a
matching inventory and a recognized executable do not qualify any native gate.
Git, donor source folders and files outside the selected roots are not needed.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat


LFS_PREFIX = b'version https://git-lfs.github.com/spec/v1'
DECLARATIONS = ('CURRENT-BUILD.json', 'runtime-overlay/ASSET-DEPENDENCIES.json',
                'runtime-overlay/OVERLAY.json', 'config/runtime-target.json')
GATES = ('native_map_compilation', 'faction_selection', 'campaign_start',
         'movement', 'battle', 'end_turn', 'save_reload')


def is_link(path):
    # Windows directory junctions are traversal too, even where they are not
    # reported as ordinary symbolic links. Older Python has no is_junction.
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)()


def plain_path(value):
    path = Path(value).expanduser()
    if '..' in path.parts:
        raise ValueError('Parent traversal is not permitted')
    if not path.is_absolute():
        path = Path.cwd() / path
    for part in [*reversed(path.parents), path]:
        if is_link(part):
            raise ValueError('Symlink traversal is not permitted')
    return path.resolve()


def relative_path(value):
    if (not isinstance(value, str) or not value or '\\' in value
            or ':' in value or any(ord(c) < 32 for c in value)):
        raise ValueError('Unsafe manifest path')
    path = PurePosixPath(value)
    if (path.is_absolute() or '..' in path.parts or not path.parts
            or path.as_posix() != value):
        raise ValueError('Unsafe or noncanonical manifest path: ' + value)
    return Path(*path.parts)


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('Duplicate JSON key: ' + key)
        result[key] = value
    return result


def _file_states_unchanged(before, opened, after, current):
    """Compare stable identities without equating Windows stat/fstat ctime.

    Python 3.12 on Windows can expose birthtime from path stat and change time
    from descriptor stat. Keep ctime race checks within each API family there.
    This does not claim a common Windows change-time check across the open gap.
    """
    states = (before, opened, after, current)
    common = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
    if not all(common(s) == common(before) for s in states):
        return False
    if os.name != 'nt':
        return all(s.st_ctime_ns == before.st_ctime_ns for s in states)
    if (before.st_ctime_ns != current.st_ctime_ns
            or opened.st_ctime_ns != after.st_ctime_ns):
        return False
    present = [hasattr(s, 'st_birthtime_ns') for s in states]
    if any(present):
        if not all(present):
            return False
        if not all(s.st_birthtime_ns == before.st_birthtime_ns for s in states):
            return False
    return True


def file_identity(path, reject_pointer=False):
    """Hash in bounded chunks and reject links, special files and moving inputs."""
    path = plain_path(path)
    before = path.stat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError('Expected a regular selected file')
    descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)
                         | getattr(os, 'O_BINARY', 0))
    sha = hashlib.sha256()
    size = 0
    with os.fdopen(descriptor, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        first = stream.read(1024 * 1024)
        if reject_pointer and first.startswith(LFS_PREFIX):
            raise ValueError('Unhydrated Git LFS pointer in source')
        block = first
        while block:
            sha.update(block)
            size += len(block)
            block = stream.read(1024 * 1024)
        after = os.fstat(stream.fileno())
    current = path.stat()
    if not _file_states_unchanged(before, opened, after, current) or size != before.st_size:
        raise ValueError('A selected file changed during capture; retry when idle')
    return {'bytes': size, 'sha256': sha.hexdigest(), 'mtime_ns': before.st_mtime_ns}


def hash_tree(root, reject_pointer=False):
    """Walk only this selected tree, never following filesystem links."""
    result, seen = {}, {}
    pending = [root]
    while pending:
        directory = pending.pop()
        plain_path(directory)
        with os.scandir(directory) as entries:
            children = sorted(entries, key=lambda item: item.name)
        for entry in children:
            path = Path(entry.path)
            rel = path.relative_to(root).as_posix()
            relative_path(rel)
            folded = rel.casefold()
            if folded in seen:
                raise ValueError('Case-colliding selected paths: ' + rel)
            seen[folded] = rel
            if is_link(path):
                raise ValueError('Symlink inside selected tree: ' + rel)
            if entry.is_dir(follow_symlinks=False):
                pending.append(path)
            elif entry.is_file(follow_symlinks=False):
                result[rel] = file_identity(path, reject_pointer)
            else:
                raise ValueError('Special file inside selected tree: ' + rel)
    return dict(sorted(result.items()))


def metadata_map(value, label):
    if not isinstance(value, dict) or not value:
        raise ValueError('Missing or empty declared file map: ' + label)
    result, folded = {}, set()
    for name, metadata in value.items():
        relative_path(name)
        if name.casefold() in folded:
            raise ValueError('Case-colliding manifest paths: ' + label)
        folded.add(name.casefold())
        if (not isinstance(metadata, dict) or type(metadata.get('bytes')) is not int
                or metadata['bytes'] < 0 or not isinstance(metadata.get('sha256'), str)
                or not re.fullmatch('[0-9a-f]{64}', metadata['sha256'])):
            raise ValueError('Malformed file declaration: ' + label + '/' + name)
        result[name] = {'bytes': metadata['bytes'], 'sha256': metadata['sha256']}
    return result


def bytes_equal(actual, expected):
    return all(actual.get(key) == expected[key] for key in ('bytes', 'sha256'))


def inventory_digest(inventory):
    stable = {name: {key: row[key] for key in ('bytes', 'sha256')}
              for name, row in sorted(inventory.items())}
    return hashlib.sha256(json.dumps(stable, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def validated_source(root):
    documents, fingerprints = {}, {}
    for name in DECLARATIONS:
        path = root / relative_path(name)
        identity = file_identity(path, reject_pointer=True)
        # JSON documents are the only files read as text; no credentials or
        # environment/remote configuration is inspected.
        documents[name] = json.loads(path.read_text(encoding='utf-8-sig'),
                                    object_pairs_hook=unique_object)
        if not bytes_equal(file_identity(path), identity):
            raise ValueError('A source declaration changed during capture')
        fingerprints[name] = {key: identity[key] for key in ('bytes', 'sha256')}
    build, donors, overlay, target = (documents[name] for name in DECLARATIONS)
    native = metadata_map(build.get('native_data'), 'native_data')
    assets = metadata_map(donors.get('files'), 'donor assets')
    overrides = metadata_map(overlay.get('files'), 'runtime overlay')
    if build.get('runtime_overlay', 'runtime-overlay/OVERLAY.json') != 'runtime-overlay/OVERLAY.json':
        raise ValueError('Unsupported runtime overlay declaration')
    for name, metadata in donors['files'].items():
        if metadata.get('donor') not in ('DLV', 'KU'):
            raise ValueError('Unsupported donor identity: ' + name)
        relative_path(metadata.get('source_relative'))
    source_owned = {}
    for folder, expected in [('data', native), ('runtime-overlay/files', overrides)]:
        actual = hash_tree(root / folder, reject_pointer=True)
        if set(actual) != set(expected):
            raise ValueError('Source file inventory differs from declaration: ' + folder)
        for name, wanted in expected.items():
            if not bytes_equal(actual[name], wanted):
                raise ValueError('Source hash mismatch: ' + folder + '/' + name)
            source_owned[folder + '/' + name] = wanted
    expected, case_names, layers = {}, {}, (
        ('canonical_native', {'data/' + name: row for name, row in native.items()}),
        ('donor_asset', assets), ('runtime_overlay', overrides))
    for layer, files in layers:
        for name, row in files.items():
            prior = case_names.get(name.casefold())
            if prior is not None and prior != name:
                raise ValueError('Case-colliding installed declarations: ' + name)
            case_names[name.casefold()] = name
            expected[name] = dict(row, source_layer=layer)
    executable_hashes = {}
    for field, identity in [('original_executable_sha256', 'recorded_original'),
                            ('tested_64_MiB_stack_copy_sha256', 'recorded_64_MiB_stack_copy')]:
        sha = target.get(field)
        if not isinstance(sha, str) or not re.fullmatch('[0-9a-f]{64}', sha):
            raise ValueError('Missing or malformed recorded executable hash: ' + field)
        executable_hashes[identity] = sha
    return {
        'edition': build.get('edition'), 'checkpoint': build.get('checkpoint'),
        'qualification': build.get('qualification'),
        'declared_map_source_commit': build.get('source_commit'),
        'combined_source': build.get('combined_source'),
        'declarations': fingerprints, 'source_owned_files': source_owned,
        'source_inventory_sha256': inventory_digest(source_owned),
        'identity_method': 'verified_manifest_bytes; Git is not required or queried',
    }, dict(sorted(expected.items())), executable_hashes


def overlap(left, right):
    return left == right or left.is_relative_to(right) or right.is_relative_to(left)


def capture(source_root, mod_root, executable, output):
    source_root, mod_root, executable, output = map(
        plain_path, (source_root, mod_root, executable, output))
    if not source_root.is_dir() or not mod_root.is_dir():
        raise ValueError('Source and mod roots must be existing directories')
    if not executable.is_file():
        raise ValueError('The selected executable must be an existing regular file')
    if output.exists():
        raise ValueError('Output already exists; no overwrite is performed')
    if not output.parent.is_dir():
        raise ValueError('The output parent must already exist')
    if any(overlap(output, protected) for protected in
           (source_root, mod_root, executable.parent)):
        raise ValueError('Output overlaps source, mod or executable directory')
    source, expected, recorded_hashes = validated_source(source_root)
    installed = hash_tree(mod_root)
    exe = file_identity(executable)
    recognized = [name for name, sha in recorded_hashes.items() if sha == exe['sha256']]
    executable_record = dict(exe, filename=executable.name,
                             identity=recognized or ['unknown'],
                             recognized=bool(recognized),
                             recorded_sha256=recorded_hashes,
                             native_executed=False, runtime_qualified=False)
    missing = sorted(set(expected) - set(installed))
    mismatched = {name: {'expected': expected[name], 'actual': installed[name]}
                  for name in expected.keys() & installed.keys()
                  if not bytes_equal(installed[name], expected[name])}
    unexpected = {name: installed[name] for name in sorted(set(installed) - set(expected))}
    matching = not (missing or mismatched or unexpected)
    result = {
        'schema_version': 1,
        'status': 'CAPTURED_MATCHING_DECLARED_FILES' if matching and recognized
                  else 'CAPTURED_WITH_DIFFERENCES',
        'captured_at_utc': datetime.now(timezone.utc).isoformat(),
        'source': source, 'effective_expected_files': expected,
        'expected_layer_order': ['canonical_native', 'donor_asset', 'runtime_overlay'],
        'installed': {'inventory': installed, 'file_count': len(installed),
                      'inventory_sha256': inventory_digest(installed)},
        'comparison': {'status': 'MATCH' if matching else 'DIFFERENCES',
                       'expected_files_match': not (missing or mismatched),
                       'missing': missing, 'mismatched': dict(sorted(mismatched.items())),
                       'unexpected': unexpected},
        'executable': executable_record,
        'caches': {name: row for name, row in installed.items()
                   if Path(name).suffix.lower() == '.rwm'},
        'configuration_files': {name: row for name, row in installed.items()
                                if Path(name).suffix.lower() in ('.cfg', '.ini', '.config')},
        'cache_freshness_and_loading': 'not_established; hashes and timestamps are observations only',
        'native_executed': False, 'runtime_qualified': False,
        'native_gates': dict.fromkeys(GATES, 'not_run'),
        'notice': 'No game or executable was launched. Source and installed files were read only. '
                  'A matching capture does not establish launch configuration, parser acceptance, '
                  'cache freshness, loaded source or gameplay success.',
    }
    # Recheck source-owned bytes and declarations before recording identities.
    # This catches a changing control source, not only moving individual files.
    current_source, current_expected, _ = validated_source(source_root)
    if current_source != source or current_expected != expected:
        raise ValueError('The selected source changed during capture')
    # All input inspection precedes the first write; exclusive directory/file
    # creation preserves existing evidence. A failed write is left for diagnosis.
    output.mkdir()
    report = output / 'runtime-identity.json'
    with report.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')
    return result, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--mod-root', type=Path, required=True)
    parser.add_argument('--executable', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True,
                        help='New external evidence directory with an existing parent')
    args = parser.parse_args()
    try:
        result, report = capture(args.source_root, args.mod_root,
                                 args.executable, args.output)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, 'Runtime identity capture failed: ' + str(error) + '\n')
    print(json.dumps({'status': result['status'], 'evidence': str(report),
                      'installed_files': result['installed']['file_count'],
                      'missing': len(result['comparison']['missing']),
                      'mismatched': len(result['comparison']['mismatched']),
                      'unexpected': len(result['comparison']['unexpected']),
                      'executable_recognized': result['executable']['recognized'],
                      'native_executed': False, 'runtime_qualified': False}, indent=2))
    return 0 if result['status'] == 'CAPTURED_MATCHING_DECLARED_FILES' else 2


if __name__ == '__main__':
    raise SystemExit(main())
