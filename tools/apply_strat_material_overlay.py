"""Check, or explicitly apply, nine pinned DLVA development CAS adapters.

This is not a general CAS editor. Known whole-file hashes bind the prior raw-format
review; no donor binaries, third-party parser or executable are distributed here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import uuid

SCHEMA = 'dlva-strat-cas-development-overlay/1'
PLAN_SHA256 = 'dfed2c7e555f10e637c8d2d62c2649f4af70cd5fede54dd022a0d9d8e41c33a1'
PLAN_PATH = Path(__file__).resolve().parents[1] / 'config/strat-material-development-plan.json'
NAMES = ('andronicus', 'highland_noble', 'huscarl', 'imperial_knight',
         'pronoia_infantry', 'ritterbruder', 'sultan_nur_eldin',
         'teutonic_knight', 'venice_heavy_inf')
ALLOWED_PATHS = {f'data/DLV_ext/models_strat/{name}.cas' for name in NAMES}


class OverlayError(RuntimeError):
    """A precondition or transaction failed; no unknown file is overwritten."""


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def validate_plan(plan: dict) -> None:
    if not isinstance(plan, dict) or plan.get('schema') != SCHEMA or not isinstance(plan.get('files'), list):
        raise OverlayError('Unsupported plan schema')
    if any(not isinstance(r, dict) or not isinstance(r.get('path'), str) for r in plan['files']):
        raise OverlayError('Invalid file record')
    paths = [r.get('path') for r in plan['files']]
    if len(paths) != 9 or set(paths) != ALLOWED_PATHS:
        raise OverlayError('Plan must contain each of the nine fixed relative paths once')
    for r in plan['files']:
        size = r.get('bytes')
        if type(size) is not int or size < 12:
            raise OverlayError('Invalid file length')
        for key in ('before_sha256', 'after_sha256'):
            if not isinstance(r.get(key), str) or not re.fullmatch('[0-9a-f]{64}', r[key]):
                raise OverlayError('Invalid whole-file hash')
        if r['before_sha256'] == r['after_sha256']:
            raise OverlayError('An adapter must declare distinct input and output hashes')
        m = r.get('material_chunk', {})
        if (not isinstance(m, dict) or type(m.get('offset')) is not int or type(m.get('bytes')) is not int or
                m['offset'] < 0 or m['bytes'] < 12 or m['offset'] + m['bytes'] > size or
                type(m.get('count')) is not int or m['count'] != 1 or
                not isinstance(m.get('sha256'), str) or not re.fullmatch('[0-9a-f]{64}', m['sha256'])):
            raise OverlayError('Invalid single-material chunk contract')
        fields = r.get('fields', [])
        expected = 2 if Path(r['path']).stem in ('ritterbruder', 'andronicus') else 1
        if not isinstance(fields, list) or len(fields) != expected or any(not isinstance(f, dict) for f in fields):
            raise OverlayError('Unexpected field count')
        occupied = set()
        for f in fields:
            at, old, new = f.get('offset'), f.get('before'), f.get('after')
            if (any(type(v) is not int for v in (at, old, new)) or at < 0 or at + 4 > size or
                    not 0 <= old < 0xffffffff or not 0 <= new < 0xffffffff or old == new):
                raise OverlayError('Invalid uint32 field')
            span = set(range(at, at + 4))
            if occupied & span or any(m['offset'] <= i < m['offset'] + m['bytes'] for i in span):
                raise OverlayError('Overlapping fields or material-table mutation')
            occupied |= span
            if f.get('purpose') == 'material_index':
                if old < 1 or new != 0:
                    raise OverlayError('Only an invalid reference to the sole legal slot0 is supported')
            elif f.get('purpose') == 'chunk_length':
                if Path(r['path']).stem != 'andronicus' or new < 8 or at + new > m['offset']:
                    raise OverlayError('Unsupported chunk-length adjustment')
            else:
                raise OverlayError('Unsupported field purpose')
        purposes = [f['purpose'] for f in fields]
        if purposes.count('chunk_length') != (1 if Path(r['path']).stem == 'andronicus' else 0):
            raise OverlayError('Unexpected chunk-length scope')


def load_plan() -> dict:
    raw = PLAN_PATH.read_bytes()
    if digest(raw) != PLAN_SHA256:
        raise OverlayError('Pinned plan file changed; review a new source revision')
    plan = json.loads(raw)
    validate_plan(plan)
    return plan


def _absolute(path: Path) -> Path:
    return Path(os.path.abspath(path))


def _no_links(path: Path, *, missing_leaf=False) -> Path:
    path = _absolute(path)
    for p in reversed((path, *path.parents)):
        try:
            info = p.lstat()
        except FileNotFoundError:
            if missing_leaf and p == path:
                continue
            raise OverlayError(f'Missing path component: {p}')
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise OverlayError(f'Links and Windows reparse points are refused: {p}')
    return path


def _read_regular(path: Path) -> tuple[bytes, tuple]:
    path = _no_links(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise OverlayError(f'Expected a regular, single-link file: {path}')
    with path.open('rb') as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read()
        ended = os.fstat(stream.fileno())
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
    if identity(info) != identity(opened) or identity(opened) != identity(ended):
        raise OverlayError(f'File changed during read: {path}')
    return raw, identity(info)


def _known_state(raw: bytes, r: dict) -> str:
    sha = digest(raw)
    if len(raw) != r['bytes'] or sha not in (r['before_sha256'], r['after_sha256']):
        raise OverlayError(f'Unknown source bytes: {r["path"]}')
    m = r['material_chunk']
    chunk = raw[m['offset']:m['offset'] + m['bytes']]
    if (struct.unpack_from('<III', chunk) != (m['bytes'], 5, 1) or digest(chunk) != m['sha256']):
        raise OverlayError(f'Single-material contract failed: {r["path"]}')
    state = 'before' if sha == r['before_sha256'] else 'after'
    for f in r['fields']:
        if struct.unpack_from('<I', raw, f['offset'])[0] != f[state]:
            raise OverlayError(f'Field binding failed: {r["path"]}')
    return state


def _candidate(raw: bytes, r: dict) -> bytes:
    value = bytearray(raw)
    for f in r['fields']:
        struct.pack_into('<I', value, f['offset'], f['after'])
    result = bytes(value)
    if digest(result) != r['after_sha256']:
        raise OverlayError(f'Output hash differs from independently reviewed candidate: {r["path"]}')
    _known_state(result, r)
    allowed = {i for f in r['fields'] for i in range(f['offset'], f['offset'] + 4)}
    if any(a != b and i not in allowed for i, (a, b) in enumerate(zip(raw, result))):
        raise OverlayError('Unexpected byte outside planned fields')
    return result


def _exclusive_json(path: Path, value: dict) -> None:
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())


def _replace_known(path: Path, newbytes: bytes, expected_sha: str, journal) -> None:
    current, identity = _read_regular(path)
    if digest(current) != expected_sha:
        raise OverlayError(f'Target changed before replacement: {path}')
    temporary = path.with_name(f'.{path.name}.dlva-{uuid.uuid4().hex[:12]}.tmp')
    created_identity = None
    try:
        with temporary.open('xb') as stream:
            stream.write(newbytes)
            stream.flush()
            os.fsync(stream.fileno())
            created_identity = (os.fstat(stream.fileno()).st_dev, os.fstat(stream.fileno()).st_ino)
        now, now_identity = _read_regular(path)
        if now_identity != identity or digest(now) != expected_sha:
            raise OverlayError(f'Target changed while staging: {path}')
        journal({'phase': 'REPLACE_BEGIN', 'path': str(path), 'expected_sha256': expected_sha,
                 'output_sha256': digest(newbytes)})
        now, now_identity = _read_regular(path)
        if now_identity != identity or digest(now) != expected_sha:
            raise OverlayError(f'Target changed after replacement journaling: {path}')
        os.replace(temporary, path)
        if _read_regular(path)[0] != newbytes:
            raise OverlayError(f'Replacement readback failed: {path}')
        journal({'phase': 'REPLACE_VERIFIED', 'path': str(path), 'sha256': digest(newbytes)})
    finally:
        # Only remove this call's unused, exact generated staging copy; never an asset.
        if temporary.exists() and created_identity is not None:
            data, ident = _read_regular(temporary)
            if ident[:2] == created_identity and data == newbytes:
                temporary.unlink()


def execute(root: Path, plan: dict, *, apply=False, backup_dir: Path | None = None) -> dict:
    validate_plan(plan)
    root = _no_links(Path(root))
    if not root.is_dir():
        raise OverlayError('Root must be an existing real directory')
    rows = []
    for r in plan['files']:
        path = root / r['path']
        raw, identity = _read_regular(path)
        state = _known_state(raw, r)
        rows.append({'entry': r, 'path': path, 'raw': raw, 'identity': identity, 'state': state,
                     'output': _candidate(raw, r)})
    needed = [row for row in rows if row['state'] == 'before']
    readset = [{'path': row['entry']['path'], 'bytes': len(row['raw']),
                'input_sha256': digest(row['raw']), 'input_state': row['state'],
                'output_sha256': row['entry']['after_sha256']} for row in rows]
    result = {'status': 'ALREADY_APPLIED' if not needed else ('KNOWN_ORIGINALS' if len(needed) == 9 else 'MIXED_KNOWN_STATE'),
              'changes_needed': len(needed), 'changed_files': 0, 'readset': readset,
              'source_identity': plan.get('source_identity', {}), 'gameplay_claimed': False,
              'appearance_qualified': False, 'plan_file_sha256': PLAN_SHA256,
              'tool_sha256': digest(Path(__file__).read_bytes())}
    if not apply:
        return result
    if backup_dir is None:
        raise OverlayError('--apply requires an external --backup-dir')
    backup = _no_links(Path(backup_dir), missing_leaf=True)
    if backup == root or backup.is_relative_to(root) or root.is_relative_to(backup):
        raise OverlayError('Backup must be external and must not contain the target root')
    if not needed:
        result['backup_dir'] = None
        return result
    if backup.exists():
        raise OverlayError('Backup directory must be new; existing content is never overwritten')
    backup.mkdir()
    result['backup_dir'] = str(backup)
    journal_path = backup / 'JOURNAL.ndjson'
    with journal_path.open('x', encoding='utf-8'):
        pass
    def journal(event):
        with journal_path.open('a', encoding='utf-8', newline='\n') as stream:
            stream.write(json.dumps(event, separators=(',', ':')) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
    attempted = []
    try:
        for row in rows:
            preimage = backup / 'preimages' / row['entry']['path']
            preimage.parent.mkdir(parents=True, exist_ok=True)
            with preimage.open('xb') as stream:
                stream.write(row['raw'])
                stream.flush()
                os.fsync(stream.fileno())
            if _read_regular(preimage)[0] != row['raw']:
                raise OverlayError('Backup readback differs')
        _exclusive_json(backup / 'PREPARED.json', result)
        for row in rows:
            current, identity = _read_regular(row['path'])
            if current != row['raw'] or identity != row['identity']:
                raise OverlayError('A target changed after preflight; no further replacement is allowed')
        journal({'phase': 'ALL_PREIMAGES_VERIFIED', 'files': 9})
        for row in needed:
            attempted.append(row)  # Covers an exception after a replacement but before readback.
            _replace_known(row['path'], row['output'], digest(row['raw']), journal)
        if any(_read_regular(row['path'])[0] != row['output'] for row in rows):
            raise OverlayError('Final target readset differs')
        result.update(status='APPLIED', changed_files=len(needed), changes_needed=0)
        journal({'phase': 'APPLIED', 'changed_files': len(needed)})
        _exclusive_json(backup / 'RESULT.json', result)
        return result
    except Exception as exc:
        unresolved = []
        for row in reversed(attempted):
            try:
                current, _ = _read_regular(row['path'])
                if current == row['raw']:
                    continue
                if current != row['output']:
                    raise OverlayError('Unknown concurrent bytes preserved')
                _replace_known(row['path'], row['raw'], row['entry']['after_sha256'], journal)
            except Exception as rollback_error:
                unresolved.append({'path': row['entry']['path'], 'error': str(rollback_error)})
        # Report concurrent unknown content even when it was not one of our attempted writes.
        recorded = {r['path'] for r in unresolved}
        for row in rows:
            if row['entry']['path'] in recorded:
                continue
            try:
                current, _ = _read_regular(row['path'])
                if current not in (row['raw'], row['output']):
                    raise OverlayError('Unknown concurrent bytes preserved')
            except Exception as read_error:
                unresolved.append({'path': row['entry']['path'], 'error': str(read_error)})
        status = 'PARTIAL_FAILURE_HOLD' if unresolved else ('ROLLED_BACK' if attempted else 'ABORTED_BEFORE_WRITE')
        result.update(status=status,
                      changed_files=0 if not unresolved else None,
                      changes_needed=len(needed) if not unresolved else None,
                      error=str(exc), unresolved=unresolved)
        if not (backup / 'RESULT.json').exists():
            _exclusive_json(backup / 'RESULT.json', result)
        error = OverlayError(f'{result["status"]}: {exc}; preimages retained at {backup}')
        error.receipt = result
        raise error from exc


def main(argv=None) -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', required=True, type=Path, help='Existing built mod root; no default installation is selected')
    cli.add_argument('--apply', action='store_true', help='Explicitly apply the pinned development adapter')
    cli.add_argument('--backup-dir', type=Path, help='New external directory for actual target preimages')
    args = cli.parse_args(argv)
    try:
        result = execute(args.root, load_plan(), apply=args.apply, backup_dir=args.backup_dir)
    except (OverlayError, OSError, ValueError, KeyError, struct.error) as exc:
        print(json.dumps({'status': 'REFUSED', 'error': str(exc), 'receipt': getattr(exc, 'receipt', None)}, indent=2))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
