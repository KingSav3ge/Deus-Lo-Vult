"""Stage the exact Stuttgart height probe or its inverse in a fresh test run."""

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct


BASE_COMMIT = '2cf38d1af78cb5a83d06d66503b9d136df51a71a'
BASE_TREE = 'dcbb23f308f1da0cdbd2286f4d548a2b0673a68c'
WITNESS_SHA256 = '9c216afe31b3f4e7b542c8211f034418803d2a5a271bfa820d8c93303b95060a'
WORKSPACE = 'DLVA-Stuttgart-Test-Workspace'
A_NAME = 'map_heights.hgt'
STAGED_NAME = 'map_heights.staged.hgt'
ARCHIVE_SUFFIXES = ('.zip', '.7z', '.rar', '.tar', '.tgz', '.gz', '.bz2', '.xz',
                    '.zst', '.cab', '.iso', '.wim', '.pack', '.pak')
RESERVED_RUN = re.compile(r'[a-z0-9][a-z0-9_-]{0,47}', re.ASCII)
DEVICE = re.compile(r'(?i)(?:con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(?:\..*)?')


@dataclass(frozen=True)
class Probe:
    width: int
    height: int
    offset: int
    a_sha256: str
    staged_sha256: str
    before: bytes
    after: bytes

    @property
    def size(self):
        return 8 + 4 * self.width * self.height

    @property
    def header(self):
        return struct.pack('<II', self.width, self.height)


STUTTGART = Probe(
    6801, 3081, 8 + 4 * (2171 * 6801 + 5001),
    '511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8',
    '013945ceb089b45707cf80af71cda1ff78efdd9141384ef789ecdb302fda9782',
    bytes.fromhex('008c0244'), bytes.fromhex('b671f243'),
)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def is_link(info):
    return (stat.S_ISLNK(info.st_mode)
            or bool(getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def path_snapshot(path, *, directory):
    """Accept an absolute local path with ordinary physical components only."""
    require(path.is_absolute() and not path.drive.startswith(('\\\\', '//'))
            and not str(path).startswith('//'), 'expected an absolute local path')
    component_path = Path(path.anchor)
    info = component_path.lstat()
    require(stat.S_ISDIR(info.st_mode) and not is_link(info), 'unsafe directory root')
    for index, component in enumerate(path.parts[1:], 1):
        label = component.casefold()
        require(component != '..' and ':' not in component
                and not component.endswith(('.', ' ')) and not DEVICE.fullmatch(component),
                'unsafe path component')
        require(not label.endswith(ARCHIVE_SUFFIXES)
                and label not in {'archive', 'archives', 'archived'}
                and not label.startswith(('archive-', 'archive_')), 'archive path refused')
        component_path /= component
        info = component_path.lstat()
        require(not is_link(info), 'links and reparse points are refused')
        if index < len(path.parts) - 1 or directory:
            require(stat.S_ISDIR(info.st_mode), 'expected a directory component')
        else:
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                    'expected a regular single-link file')
    require(directory or len(path.parts) > 1, 'expected a file')
    return info


def identity(info):
    return info.st_dev, info.st_ino


def cross_view_state(info):
    return (identity(info), info.st_size, info.st_mtime_ns, info.st_nlink,
            getattr(info, 'st_birthtime_ns', None))


def file_state(info):
    return cross_view_state(info), info.st_ctime_ns


def read_verified(path, probe, word, sha256):
    snapshot = path_snapshot(path, directory=False)
    require(snapshot.st_size == probe.size, 'unexpected HGT size')
    with path.open('rb') as stream:
        handle_snapshot = os.fstat(stream.fileno())
        # Windows can report different ctime semantics through lstat and fstat.
        require(cross_view_state(handle_snapshot) == cross_view_state(snapshot),
                'input identity changed')
        data = stream.read(probe.size + 1)
        require(file_state(os.fstat(stream.fileno())) == file_state(handle_snapshot),
                'file changed while reading')
    require(file_state(path_snapshot(path, directory=False)) == file_state(snapshot),
            'file identity changed')
    require(len(data) == probe.size and data[:8] == probe.header, 'unexpected HGT header or size')
    require(data[probe.offset:probe.offset + 4] == word, 'unexpected word at the Stuttgart offset')
    require(hashlib.sha256(data).hexdigest() == sha256, 'unexpected HGT SHA-256')
    return data, snapshot


def stage(workspace, source, run_id, *, mode='stage', probe=STUTTGART):
    """Copy one pinned HGT stream. The CLI exposes only the production probe."""
    require(mode in ('stage', 'inverse'), 'unknown mode')
    require(workspace.name == WORKSPACE, f'expected the named workspace {WORKSPACE}')
    require(RESERVED_RUN.fullmatch(run_id) and not DEVICE.fullmatch(run_id), 'invalid run id')
    workspace_info = path_snapshot(workspace, directory=True)
    require(workspace.resolve(strict=True) == workspace, 'workspace is not a canonical local path')
    # A named workspace must be separate from obvious game or save subtrees.
    require(not {'steamapps', 'mods', 'data', 'saves', 'cache'} &
            {component.casefold() for component in workspace.parts},
            'workspace under a game, save or cache path')
    scratch = workspace / 'scratch'
    scratch_info = path_snapshot(scratch, directory=True)
    run = scratch / run_id
    output = run / STAGED_NAME
    require(source != output, 'same input and output path')
    require(not os.path.lexists(run), 'run directory already exists')
    require(source.name == (A_NAME if mode == 'stage' else STAGED_NAME),
            'unexpected input filename')

    before, after = probe.before, probe.after
    input_sha, output_sha = probe.a_sha256, probe.staged_sha256
    if mode == 'inverse':
        before, after = after, before
        input_sha, output_sha = output_sha, input_sha
    original, source_state = read_verified(source, probe, before, input_sha)
    candidate = bytearray(original)
    candidate[probe.offset:probe.offset + 4] = after
    require(hashlib.sha256(candidate).hexdigest() == output_sha, 'projected HGT SHA-256 differs')
    candidate[probe.offset:probe.offset + 4] = before
    require(candidate == original, 'inverse does not restore the input bytes')
    candidate[probe.offset:probe.offset + 4] = after
    del original

    require(identity(path_snapshot(workspace, directory=True)) == identity(workspace_info)
            and identity(path_snapshot(scratch, directory=True)) == identity(scratch_info),
            'scratch parent changed')
    require(file_state(path_snapshot(source, directory=False)) == file_state(source_state),
            'input changed before staging')
    run.mkdir(exist_ok=False)
    run_info = path_snapshot(run, directory=True)
    output_id = None
    try:
        with output.open('xb') as stream:
            output_id = identity(os.fstat(stream.fileno()))
            stream.write(candidate)
            stream.flush()
            os.fsync(stream.fileno())
        del candidate
        _, output_state = read_verified(output, probe, after, output_sha)
        require(identity(output_state) == output_id, 'staged file identity changed')
        require(file_state(path_snapshot(source, directory=False)) == file_state(source_state),
                'input changed during staging')
    except (OSError, ValueError):
        # Remove only the file this attempt created, in its own still-matching run.
        try:
            if (output_id is not None
                    and identity(path_snapshot(run, directory=True)) == identity(run_info)
                    and identity(path_snapshot(output, directory=False)) == output_id):
                output.unlink()
        except (OSError, ValueError):
            # Preserve the original HOLD reason if the output cannot be cleaned safely.
            pass
        raise

    return {
        'status': 'STAGED_COPY_VERIFIED',
        'mode': mode,
        'base_commit': BASE_COMMIT,
        'base_tree': BASE_TREE,
        'witness_sha256': WITNESS_SHA256,
        'output': str(output),
        'bytes': probe.size,
        'offset': probe.offset,
        'before_hex': before.hex(),
        'after_hex': after.hex(),
        'input_sha256': input_sha,
        'output_sha256': output_sha,
        'inverse_sha256': input_sha,
        'native_qualified': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('stage', 'inverse'))
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--run-id', required=True)
    args = parser.parse_args()
    try:
        receipt = stage(args.workspace, args.input, args.run_id, mode=args.mode)
    except (OSError, ValueError) as exc:
        print(json.dumps({'status': 'HOLD', 'reason': str(exc)}, sort_keys=True))
        return 2
    print(json.dumps(receipt, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
