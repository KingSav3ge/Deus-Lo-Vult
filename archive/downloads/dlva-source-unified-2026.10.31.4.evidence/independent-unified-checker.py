#!/usr/bin/env python3
"""Independent sealed unified-source ZIP binding and fresh safe extraction.

No project implementation is imported or executed. Git objects, materialized LFS
bytes, metadata contracts and ZIP records are read independently using stdlib.
"""
import argparse
import hashlib
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import subprocess
import tempfile
import zipfile
import zlib

BASE = '61422607177de62a4ea4b076778196146d21be43'
BASE_BUILD_SHA = '3062e41dc69fde3f2a678f6d2f97fe0a893df5eeeea59d7a14904d93e40e5ef1'
J04_SHA = '8fb4d6ffa3e9791060d283216afe5097f4bdbfaab1fba110f024f640f3d8e707'
J04_MANIFEST_SHA = 'f66b889481fa3e8492410a0414bd7f88841ff34feeece67027b378225675e299'
HISTORICAL_ARCHIVES = {
    '2026.10.30.3': 'ac37bde34ba540700b52128e9d67947203c2739e37201d97e3b96949cc1fcd9d',
    '2026.10.31.1': '53b2ac6f880b8b5b531008ccd3fe6d630d69911191a1eaa918f1e3c52fc693e1',
    '2026.10.31.2': 'd6a92208a8874109ff4e124c00158b47311c884614a294e46f45ce6d34f969c4',
    '2026.10.31.3': '8ba84e0e12841895fd4795f4d33b1f811554396c96c2e95326a5aea4ab90eb13',
}
HISTORICAL_HANDOFFS = {
    'downloads/DLVA-Morning-Handoff-2026-10-31.tar.gz': {
        'bytes': 29368268,
        'sha256': '36e274a32e74126c3864626dc861bfe85533a9a884da40c64995af7dd8b51446'},
    'downloads/DLVA-Morning-Handoff-Readiness-Addendum-2026-10-31.tar.gz': {
        'bytes': 3333,
        'sha256': '244ecc261d37a7978cd5533dd18298a6e3d3b1e95dab48124d9959fa1d68f500'},
}
EXCLUDED = {'.git', 'downloads', '__pycache__', '.venv'}
LFS_PREFIX = b'version https://git-lfs.github.com/spec/v1\n'
SHA1 = re.compile(r'[0-9a-f]{40}')
SHA256 = re.compile(r'[0-9a-f]{64}')
CHUNK = 1024 * 1024


def strict_loads(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate JSON key: ' + key)
            result[key] = value
        return result
    def finite(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError('Nonfinite JSON number')
        return number
    def constant(value):
        raise ValueError('Nonfinite JSON constant: ' + value)
    if isinstance(raw, bytes):
        raw = raw.decode('utf-8')
    return json.loads(raw, object_pairs_hook=pairs, parse_float=finite,
                      parse_constant=constant)


def strict_json(path):
    return strict_loads(Path(path).read_bytes())


def safe_path(name):
    if type(name) is not str or not name or '\\' in name or '\x00' in name:
        raise ValueError('Unsafe path spelling')
    parts = name.split('/')
    reserved = {'CON', 'PRN', 'AUX', 'NUL'} | {
        f'{stem}{n}' for stem in ('COM', 'LPT') for n in range(1, 10)}
    if any(p in ('', '.', '..') or p.endswith((' ', '.'))
           or p.split('.')[0].upper() in reserved
           or any(ord(c) < 32 or ord(c) == 127 or c in ':*?"<>|' for c in p)
           for p in parts):
        raise ValueError('Unsafe path component: ' + name)
    if PurePosixPath(name).is_absolute() or PurePosixPath(name).as_posix() != name:
        raise ValueError('Noncanonical path: ' + name)
    return parts


def selected(name):
    path = PurePosixPath(name)
    return not (set(path.parts) & EXCLUDED) and path.suffix not in {'.pyc', '.pyo'}


def inventory(document, label):
    if type(document) is not dict:
        raise ValueError(label + ': object required')
    rows = document['files'] if 'files' in document else document
    if type(rows) is not dict:
        raise ValueError(label + ': files object required')
    result = {}
    for name, row in rows.items():
        safe_path(name)
        if (type(row) is not dict or set(row) != {'bytes', 'sha256'}
                or type(row['bytes']) is not int or row['bytes'] < 0
                or type(row['sha256']) is not str
                or SHA256.fullmatch(row['sha256']) is None):
            raise ValueError(label + ': invalid file row: ' + name)
        result[name] = dict(row)
    path_collisions(result)
    return result


def frozen_inventory(document, entries, bindings):
    """The frozen manifest carries independently checked Git provenance fields."""
    if type(document) is not dict:
        raise ValueError('Frozen allowlist must be an object')
    rows = document['files'] if 'files' in document else document
    if type(rows) is not dict:
        raise ValueError('Frozen allowlist files must be an object')
    normalized = {}
    for name, row in rows.items():
        safe_path(name)
        if (type(row) is not dict or set(row) != {'bytes', 'sha256', 'git_blob', 'binding', 'git_mode'}
                or name not in entries or name not in bindings
                or type(row['git_blob']) is not str or SHA1.fullmatch(row['git_blob']) is None
                or type(row['git_mode']) is not str
                or row['git_blob'] != entries[name]['oid']
                or row['git_mode'] != entries[name]['mode']
                or row['binding'] != bindings[name]['binding']
                or row['binding'] not in {'git_blob_bytes', 'git_lfs_oid_and_size'}):
            raise ValueError('Frozen allowlist Git provenance mismatch: '+name)
        normalized[name] = {'bytes': row['bytes'], 'sha256': row['sha256']}
    return inventory(normalized, 'frozen allowlist')


def path_collisions(names):
    folded = {name.casefold() for name in names}
    if len(folded) != len(names):
        raise ValueError('Casefold path collision')
    for name in names:
        parts = safe_path(name)
        if any('/'.join(parts[:n]).casefold() in folded for n in range(1, len(parts))):
            raise ValueError('File/directory path collision')


def file_row(path, reject_pointer=False):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Expected regular materialized file: ' + str(path))
    h = hashlib.sha256(); size = 0; head = b''
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(CHUNK), b''):
            h.update(block); size += len(block)
            if len(head) < 2048:
                head += block[:2048 - len(head)]
    if reject_pointer and head.startswith(LFS_PREFIX):
        raise ValueError('Unmaterialized LFS pointer: ' + str(path))
    return {'bytes': size, 'sha256': h.hexdigest()}


def scan_payload(root):
    rows = {}
    for directory, dirs, files in os.walk(root, followlinks=False):
        directory = Path(directory)
        for name in list(dirs):
            relative = (directory/name).relative_to(root).as_posix()
            if not selected(relative):
                dirs.remove(name)
            elif (directory/name).is_symlink():
                raise ValueError('Payload directory symlink: ' + relative)
        for name in files:
            path = directory/name; relative = path.relative_to(root).as_posix()
            if selected(relative):
                safe_path(relative); rows[relative] = file_row(path, True)
    path_collisions(rows)
    return rows


def git(root, *args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0')
    return subprocess.run(['git', '--no-optional-locks', '-C', str(root), *args],
                          check=True, capture_output=True, env=env).stdout


def tree(root, ref):
    rows = {}
    for item in git(root, 'ls-tree', '-rz', ref).split(b'\0'):
        if item:
            meta, path = item.split(b'\t', 1); mode, kind, oid = meta.decode().split()
            name = path.decode('utf-8')
            if name in rows:
                raise ValueError('Duplicate Git path')
            rows[name] = {'mode': mode, 'kind': kind, 'oid': oid}
    return rows


def git_rows(root, entries, paths, bindings=None):
    rows = {}; counts = {'blob_bytes': 0, 'materialized_lfs': 0}
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0')
    proc = subprocess.Popen(['git', '--no-optional-locks', '-C', str(root), 'cat-file', '--batch'],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)
    try:
        for name in sorted(paths):
            safe_path(name); meta = entries[name]
            if meta['kind'] != 'blob' or meta['mode'] not in ('100644', '100755'):
                raise ValueError('Nonregular Git payload: ' + name)
            proc.stdin.write((meta['oid']+'\n').encode()); proc.stdin.flush()
            header = proc.stdout.readline().decode().strip().split()
            if len(header) != 3 or header[:2] != [meta['oid'], 'blob']:
                raise ValueError('Unexpected Git object response')
            size = int(header[2]); remaining = size; h = hashlib.sha256()
            object_hash = hashlib.sha1(b'blob '+str(size).encode()+b'\0'); head = b''
            while remaining:
                block = proc.stdout.read(min(CHUNK, remaining))
                if not block:
                    raise ValueError('Truncated Git object')
                remaining -= len(block); h.update(block); object_hash.update(block)
                if len(head) < 2048:
                    head += block[:2048-len(head)]
            if proc.stdout.read(1) != b'\n' or object_hash.hexdigest() != meta['oid']:
                raise ValueError('Git blob object identity mismatch')
            if head.startswith(LFS_PREFIX):
                match = re.fullmatch(rb'version https://git-lfs.github.com/spec/v1\noid sha256:([0-9a-f]{64})\nsize (0|[1-9][0-9]*)\n', head)
                if size > 2048 or not match:
                    raise ValueError('Unsupported Git LFS pointer: '+name)
                rows[name] = {'bytes': int(match[2]), 'sha256': match[1].decode()}
                counts['materialized_lfs'] += 1
                binding = 'git_lfs_oid_and_size'
            else:
                rows[name] = {'bytes': size, 'sha256': h.hexdigest()}; counts['blob_bytes'] += 1
                binding = 'git_blob_bytes'
            if bindings is not None:
                bindings[name] = {'git_blob': meta['oid'], 'git_mode': meta['mode'], 'binding': binding}
    finally:
        proc.stdin.close(); proc.stdout.close()
        if proc.wait() != 0:
            raise ValueError('Git object reader failed')
    return rows, counts


def read_exact(stream, count):
    raw = stream.read(count)
    if len(raw) != count:
        raise ValueError('Truncated ZIP structure')
    return raw


def zip_headers(archive, expected_names):
    """Exact seekable Python force_zip64 profile, with classic central/EOCD."""
    with zipfile.ZipFile(archive) as z, archive.open('rb') as raw:
        infos = z.infolist(); names = [info.orig_filename for info in infos]
        if z.comment or names != sorted(expected_names) or len(names) != len(set(names)):
            raise ValueError('ZIP member set/order/comment mismatch')
        path_collisions(names)
        raw.seek(-22, 2); end = struct.unpack('<4s4H2IH', read_exact(raw, 22))
        if not (end[0] == b'PK\x05\x06' and end[1:3] == (0, 0)
                and end[3] == end[4] == len(infos) < 65535 and end[7] == 0
                and end[6] == z.start_dir and end[5]+end[6] == archive.stat().st_size-22):
            raise ValueError('Unsupported ZIP EOCD, multi-disk, trailer or ZIP64 end record')
        cursor = end[6]; previous_end = 0; result = []
        for info in infos:
            raw.seek(cursor)
            central = struct.unpack('<4s6H3I5H2I', read_exact(raw, 46))
            (signature, made, needed, flags, method, mtime, mdate, crc, csize,
             usize, nlen, xlen, clen, disk, iattr, eattr, offset) = central
            encoded = read_exact(raw, nlen)
            encoding = 'utf-8' if flags & 0x800 else 'ascii'
            name = encoded.decode(encoding)
            if not (signature == b'PK\x01\x02' and name == info.filename == info.orig_filename
                    and made == (3 << 8 | 45) and needed == info.extract_version == 45
                    and flags in (0, 0x800) and flags == info.flag_bits
                    and method == info.compress_type == zipfile.ZIP_DEFLATED
                    and (mtime, mdate) == (0, 33) and info.date_time == (1980, 1, 1, 0, 0, 0)
                    and (crc, csize, usize) == (info.CRC, info.compress_size, info.file_size)
                    and eattr == info.external_attr == (0o100644 << 16)
                    and offset == info.header_offset and xlen == clen == disk == iattr == 0
                    and info.extra == info.comment == b'' and not info.is_dir()):
                raise ValueError('Unsupported central member metadata: '+info.filename)
            cursor += 46+nlen
            raw.seek(offset)
            local = struct.unpack('<4s5H3I2H', read_exact(raw, 30))
            lname = read_exact(raw, local[-2]); extra = read_exact(raw, local[-1])
            if not (local[0] == b'PK\x03\x04' and local[1] == 45
                    and local[2:6] == (flags, method, mtime, mdate) and local[6] == crc
                    and local[7:9] == (0xffffffff, 0xffffffff)
                    and lname == encoded and local[-1] == 20
                    and extra == struct.pack('<HHQQ', 1, 16, usize, csize)):
                raise ValueError('ZIP64 local/central mismatch: '+info.filename)
            start = offset+30+len(lname)+len(extra); stop = start+csize
            if offset != previous_end or stop > end[6]:
                raise ValueError('ZIP local gap, overlap or preamble')
            previous_end = stop
            result.append({'name': name, 'data_start': start, 'data_end': stop,
                           'bytes': usize, 'compressed_bytes': csize, 'crc': crc,
                           'local_header_offset': offset, 'local_zip64_extra_bytes': 20})
        if cursor != end[6]+end[5] or cursor != archive.stat().st_size-22 or previous_end != end[6]:
            raise ValueError('ZIP record extents differ')
    return result, {'offset': end[6], 'bytes': end[5], 'profile': 'local ZIP64 / classic central+EOCD'}


def extract_streamed(archive, records, expected, prefix, extract_parent):
    if not hasattr(os, 'O_NOFOLLOW'):
        raise ValueError('O_NOFOLLOW is required for extraction')
    extracted = Path(tempfile.mkdtemp(prefix='dlva-unified-31_4-extracted-', dir=extract_parent))
    results = {}
    with archive.open('rb') as raw:
        for record in records:
            name = record['name']; relative = name[len(prefix):]; wanted = expected[relative]
            if record['bytes'] != wanted['bytes']:
                raise ValueError('Unexpected uncompressed member size: '+name)
            dest = extracted.joinpath(*safe_path(name))
            if extracted.resolve() not in dest.resolve().parents:
                raise ValueError('Extraction path escapes fresh root')
            dest.parent.mkdir(parents=True, exist_ok=True)
            h = hashlib.sha256(); crc = 0; size = 0; head = b''; decoder = zlib.decompressobj(-15)
            raw.seek(record['data_start']); remaining = record['compressed_bytes']
            with os.fdopen(os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644), 'wb') as output:
                while remaining:
                    block = read_exact(raw, min(CHUNK, remaining)); remaining -= len(block)
                    while block:
                        data = decoder.decompress(block, min(CHUNK, wanted['bytes']-size+1))
                        block = decoder.unconsumed_tail
                        if decoder.unused_data or size+len(data) > wanted['bytes']:
                            raise ValueError('Extra compressed data or expanded-size overflow: '+name)
                        size += len(data); h.update(data); crc = zlib.crc32(data, crc); output.write(data)
                        if len(head) < 2048:
                            head += data[:2048-len(head)]
                if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
                    raise ValueError('Incomplete or surplus deflate stream: '+name)
            if head.startswith(LFS_PREFIX):
                raise ValueError('Asset pointer packaged instead of materialized bytes: '+name)
            measured = {'bytes': size, 'sha256': h.hexdigest()}
            if measured != wanted or crc & 0xffffffff != record['crc']:
                raise ValueError('Member SHA256/CRC/size mismatch: '+name)
            results[relative] = {**measured, 'crc32': f'{crc & 0xffffffff:08x}', **record}
    return extracted/prefix[:-1], results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ('source-root', 'source-commit', 'stage-root', 'allowlist', 'archive', 'receipt', 'output', 'extract-parent'):
        parser.add_argument('--'+argument, required=True)
    args = parser.parse_args()
    root = Path(args.source_root).resolve(strict=True); stage = Path(args.stage_root).resolve(strict=True)
    archive = Path(args.archive).resolve(strict=True); output = Path(args.output).resolve()
    extract_parent = Path(args.extract_parent).resolve(strict=True)
    for writable in (output, extract_parent):
        if any(writable == protected or protected in writable.parents for protected in (root, stage)):
            parser.error('Output/extraction must be external to source and stage')
    if output.exists():
        parser.error('Output already exists; use a fresh report path')
    report = {'schema': 'dlva-independent-unified-source-archive/1', 'source_commit': args.source_commit,
              'archive': str(archive), 'checks': {}, 'native_runtime_tested': False,
              'promotable_native': False, 'project_implementations_executed': False}
    def check(name, condition):
        report['checks'][name] = bool(condition)
        if not condition:
            raise ValueError(name)
    try:
        check('source_commit_full_sha', type(args.source_commit) is str and SHA1.fullmatch(args.source_commit) is not None)
        check('source_HEAD_is_exact_sealed_commit', git(root, 'rev-parse', 'HEAD').decode().strip() == args.source_commit)
        entries = tree(root, args.source_commit)
        git_bindings = {}
        expected, counts = git_rows(root, entries, [name for name in entries if selected(name)], git_bindings)
        report['git_object_binding'] = counts
        report['git_payload_bindings'] = git_bindings
        frozen_doc = strict_json(args.allowlist); frozen = frozen_inventory(frozen_doc, entries, git_bindings)
        if 'source_commit' in frozen_doc:
            check('allowlist_source_commit_matches', frozen_doc['source_commit'] == args.source_commit)
        check('frozen_allowlist_exact_independent_Git_and_LFS_inventory', frozen == expected)
        check('regional_maps_are_included', any(name.startswith('regional-maps/') for name in expected))
        check('inventory_and_current_report_included', {'PACKAGE-CONTENTS.json', 'reports/current-build-validation.json'} <= expected.keys())
        source_before = scan_payload(root)
        check('source_all_payload_bytes_materialized_exact_Git_and_LFS', source_before == expected)
        check('stage_all_payload_bytes_exact_sealed_source', scan_payload(stage) == expected)
        report['stage_root'] = str(stage)
        package_inventory = inventory(strict_json(stage/'PACKAGE-CONTENTS.json'), 'PACKAGE-CONTENTS')
        check('PACKAGE_CONTENTS_exact_noncyclic_inventory', package_inventory == {name: row for name, row in expected.items() if name not in {'PACKAGE-CONTENTS.json', 'reports/current-build-validation.json'}})
        build = strict_json(stage/'CURRENT-BUILD.json')
        baseline_raw = git(root, 'show', BASE+':CURRENT-BUILD.json'); baseline_build = strict_loads(baseline_raw)
        check('baseline614_CURRENT_BUILD_exact_SHA256', hashlib.sha256(baseline_raw).hexdigest() == BASE_BUILD_SHA)
        baseline_entries = tree(root, BASE)
        baseline_native, native_counts = git_rows(root, baseline_entries, [name for name in baseline_entries if name.startswith('data/')])
        old_native = inventory(baseline_build['native_data'], 'baseline native_data')
        check('baseline391_native_metadata_matches_actual_Git_LFS', len(old_native) == 391 and baseline_native == {'data/'+name: row for name, row in old_native.items()})
        check('all391_native_payload_files_exact614', {name: row for name, row in expected.items() if name.startswith('data/')} == baseline_native)
        check('new_CURRENT_BUILD_native_manifest_unchanged', inventory(build['native_data'], 'current native_data') == old_native)
        check('historical_native_origin_fields_unchanged', all(build[key] == baseline_build[key] for key in ('source_commit', 'source_archive_sha256', 'source_branch', 'previous_runtime_validation', 'source_native_data_modified')))
        check('new_source_metadata_runtime_unqualified', build['edition'] == '2026.10.31.4' and build['runtime_tested'] is False and type(build['runtime_tested']) is bool and build['runtime_verified_playable'] is False and type(build['runtime_verified_playable']) is bool and build['native_data_changed_from_previous_edition'] is False)
        protected = ['runtime-overlay/', 'Ascendance_AI/data/', 'Ascendance_AI/source/']
        protected_files = {'historical-registry/faction-registry.json', 'Ascendance_AI/personalities.json', 'CURRENT-REGION-CROSSWALK.json'}
        old_protected = {name: row for name, row in baseline_entries.items() if name in protected_files or any(name.startswith(part) for part in protected)}
        new_protected = {name: row for name, row in entries.items() if name in protected_files or any(name.startswith(part) for part in protected)}
        check('canonical_registry_core_profiles_crosswalk_runtime_overlay_unchanged', protected_files <= old_protected.keys() and old_protected == new_protected)
        report['baseline_native_git_binding'] = native_counts
        report['protected_object_paths'] = sorted(old_protected)
        report['CURRENT_BUILD_sha256'] = file_row(stage/'CURRENT-BUILD.json')['sha256']

        unified = strict_json(stage/'integration/coordinator/UNIFIED-SOURCE-MANIFEST.json')
        check('unified_manifest_schema', type(unified) is dict and unified.get('schema') == 'dlva-unified-source-inclusion/1')
        active = unified['active_native_choice']
        check('unified_native_choice_exact614_unapplied', type(active) is dict and active['baseline'] == BASE and type(active['native_files']) is int and active['native_files'] == 391 and type(active['map_packet_applied']) is bool and active['map_packet_applied'] is False)
        held = unified['held_guard']; safe_path(held['folder'])
        check('held_guard_reference_only', held['folder'].startswith('reference-only/held-campaign-guard/') and type(held['active_tool_or_test']) is bool and held['active_tool_or_test'] is False and type(held['independent_clearance']) is bool and held['independent_clearance'] is False)
        check('no_active_guard_implementation_or_test', not any(PurePosixPath(name).name in {'run_campaign_qa.py', 'test_campaign_qa_receipts.py'} for name in expected))
        optional = unified['optional_J04']
        check('optional_J04_manifest_contract', optional['folder'] == 'optional-review/J04' and optional['packet_sha256'] == J04_SHA and optional['manifest_sha256'] == J04_MANIFEST_SHA and optional['only_baseline'] == BASE and optional['baseline_build_sha256'] == BASE_BUILD_SHA and optional['apply_once_never_stack'] is True and type(optional['apply_once_never_stack']) is bool and all(type(optional[key]) is bool and optional[key] is False for key in ('apply_to_unified_source', 'promotable', 'native_tested')))
        folder = stage/optional['folder']; candidate_raw = (folder/'CANDIDATE.json').read_bytes(); candidate = strict_loads(candidate_raw)
        packet = folder/'DLVA-J04-conservative-old-world.zip'
        check('optional_J04_exact_packet_and_manifest', file_row(packet)['sha256'] == J04_SHA and hashlib.sha256(candidate_raw).hexdigest() == J04_MANIFEST_SHA)
        check('optional_J04_original_baseline_holds', candidate['baseline_commit'] == BASE and candidate['baseline_build_sha256'] == BASE_BUILD_SHA and candidate['native_runtime_tested'] is False and type(candidate['native_runtime_tested']) is bool and candidate['promotable'] is False and type(candidate['promotable']) is bool and 'Apply once' in candidate['packet_application'] and 'never stack' in candidate['packet_application'])
        with zipfile.ZipFile(packet) as nested:
            check('optional_J04_known_four_members_embedded_manifest', len(nested.infolist()) == 4 and set(nested.namelist()) == {'CANDIDATE.json', 'data/world/maps/base/map_heights.tga', 'data/world/maps/base/map_heights.hgt', 'data/world/maps/base/map_roughness.tga'} and nested.read('CANDIDATE.json') == candidate_raw)
        contents = strict_json(folder/'CONTENTS.json'); local_contents = inventory(contents, 'J04 CONTENTS')
        nested_expected = {name[len(optional['folder'])+1:]: row for name, row in expected.items() if name.startswith(optional['folder']+'/') and name != optional['folder']+'/CONTENTS.json'}
        check('optional_J04_CONTENTS_exact_refreshed_inventory', local_contents == nested_expected)
        check('optional_J04_CONTENTS_current_optional_attachment_schema', contents['kind'] == 'unpromoted_review_attachment_only' and contents['candidate_commit'] == optional['implementation'] and contents['intended_candidate_relative_path'] == optional['folder'] and type(contents['native_activation']) is bool and contents['native_activation'] is False)

        history = strict_json(root/'downloads/HISTORY.json'); rows = history['historical_not_required_supplements']
        if type(rows) is not list:
            raise ValueError('Historical supplements must be a list')
        history_rows = []; archives_seen = set(); handoffs_seen = set()
        handoff_git_rows, _ = git_rows(root, entries, HISTORICAL_HANDOFFS)
        for row in rows:
            if type(row) is not dict or not {'path', 'bytes', 'sha256'} <= row.keys():
                raise ValueError('Invalid historical supplement row')
            safe_path(row['path']); claimed = inventory({row['path']: {'bytes': row['bytes'], 'sha256': row['sha256']}}, 'history supplement')[row['path']]
            parts = PurePosixPath(row['path']).parts
            if set(row) == {'edition', 'path', 'bytes', 'sha256'} and type(row['edition']) is str and row['edition'] in HISTORICAL_ARCHIVES and parts[:2] == ('downloads', 'history') and row['path'].endswith('.zip'):
                path = root/row['path']
                check('original_archive_SHA_preserved:'+row['edition'], row['edition'] not in archives_seen and row['sha256'] == HISTORICAL_ARCHIVES[row['edition']]); archives_seen.add(row['edition'])
            elif set(row) == {'kind', 'path', 'bytes', 'sha256'} and row['kind'] == 'superseded handoff history' and row['path'] in HISTORICAL_HANDOFFS:
                path = root/row['path']
                check('superseded_handoff_exact_Git_and_original:'+row['path'], row['path'] not in handoffs_seen and claimed == HISTORICAL_HANDOFFS[row['path']] == handoff_git_rows[row['path']]); handoffs_seen.add(row['path'])
            else:
                raise ValueError('Unrecognized historical supplement type or path')
            check('historical_supplement_bytes:'+row['path'], path.resolve().is_relative_to((root/'downloads').resolve()) and file_row(path, True) == claimed)
            history_rows.append(row)
        check('all_recorded_original_archive_editions_preserved', archives_seen == set(HISTORICAL_ARCHIVES))
        check('exact_two_superseded_handoffs_preserved', handoffs_seen == set(HISTORICAL_HANDOFFS) and len(rows) == len(HISTORICAL_ARCHIVES) + len(HISTORICAL_HANDOFFS))
        report['historical_supplements'] = history_rows
        for edition in ('2026.10.31.1', '2026.10.31.2', '2026.10.31.3'):
            mapping_path = 'reports/coordinator/history/'+edition+'/ARCHIVE.json'
            mapping = strict_json(stage/mapping_path); copies = mapping['files']
            if edition.endswith('.1'):
                source_ref = mapping['source_commit']; origin_key, target_key = 'source_path', 'archived_path'
            else:
                source_ref = mapping['artifact_commit']; origin_key, target_key = 'original', 'preserved'
                check('historical_payload_commit_full_sha:'+edition, type(mapping['payload_commit']) is str and SHA1.fullmatch(mapping['payload_commit']) is not None and mapping['zip_sha256'] == HISTORICAL_ARCHIVES[edition])
            check('history_mapping_typed:'+edition, type(source_ref) is str and SHA1.fullmatch(source_ref) is not None and type(copies) is list and bool(copies) and len({row[target_key] for row in copies}) == len(copies))
            source_entries = tree(root, source_ref); source_names = [row[origin_key] for row in copies]
            origin_rows, _ = git_rows(root, source_entries, source_names)
            for row in copies:
                origin, target = row[origin_key], row[target_key]; safe_path(origin); safe_path(target)
                claimed = inventory({target: {'bytes': row['bytes'], 'sha256': row['sha256']}}, 'history copy')[target]
                check('historical_copy:'+target, target.startswith('reports/coordinator/history/'+edition+'/') or target.startswith('Ascendance_AI/matrix/history/'+edition+'/') or target.startswith('Ascendance_AI/audits/history/'+edition+'/'))
                check('historical_copy_exact_Git_origin:'+target, expected.get(target) == origin_rows[origin] == claimed)

        archive_row = file_row(archive, True); report['archive_fingerprint'] = archive_row
        receipt = strict_json(args.receipt)
        receipt_keys = {'status', 'archive', 'root', 'bytes', 'sha256', 'file_count', 'native_files', 'all_member_hashes_and_CRC_verified', 'files', 'reproducible_zip_metadata'}
        check('receipt_exact_schema', type(receipt) is dict and set(receipt) == receipt_keys)
        check('receipt_identity', receipt['status'] == 'PASS' and receipt['archive'] == archive.name and type(receipt['bytes']) is int and receipt['bytes'] == archive_row['bytes'] and receipt['sha256'] == archive_row['sha256'] and type(receipt['file_count']) is int and receipt['file_count'] == len(expected) and type(receipt['native_files']) is int and receipt['native_files'] == 391 and receipt['all_member_hashes_and_CRC_verified'] is True and type(receipt['all_member_hashes_and_CRC_verified']) is bool)
        check('receipt_exact_member_inventory', inventory(receipt, 'archive receipt') == expected)
        check('receipt_reproducible_metadata_contract', receipt['reproducible_zip_metadata'] == {'timestamp': '1980-01-01T00:00:00', 'mode': '100644', 'compression': 'DEFLATE/6', 'order': 'sorted relative paths'})
        download_root = build['download_root']; parts = safe_path(download_root)
        check('single_download_root', len(parts) == 1 and receipt['root'] == download_root)
        prefix = download_root+'/'
        records, central = zip_headers(archive, [prefix+name for name in expected])
        check('ZIP_exact_safe_sorted_regular_ZIP64_profile', len(records) == len(expected))
        mod, member_rows = extract_streamed(archive, records, expected, prefix, extract_parent)
        check('all_members_stream_CRC_SHA_size_exact', len(member_rows) == len(expected))
        check('fresh_extraction_exact_payload_inventory', scan_payload(mod) == expected)
        check('source_payload_unchanged_during_independent_check', scan_payload(root) == source_before)
        check('source_HEAD_unchanged', git(root, 'rev-parse', 'HEAD').decode().strip() == args.source_commit)
        report.update(status='PASS', extraction_root=str(mod), member_count=len(expected), expected_inventory=expected,
                      members=member_rows, central_directory=central,
                      limits=['No source verifier/tests/native or project implementation executed.',
                              'Nested J04 is bound to its previously reviewed exact bytes; no terrain requalification.',
                              'ZIP compression level6 is a declared recipe; headers independently establish DEFLATE, not the encoder level.',
                              'This exact profile permits local ZIP64 sizes with classic central directory/EOCD only.'])
    except Exception as error:
        report.update(status='FAIL', error=type(error).__name__+': '+str(error))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x') as stream:
        json.dump(report, stream, indent=2, allow_nan=False); stream.write('\n')
    print(json.dumps({key: value for key, value in report.items() if key not in {'checks', 'expected_inventory', 'members', 'protected_object_paths', 'git_payload_bindings'}}, indent=2))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
