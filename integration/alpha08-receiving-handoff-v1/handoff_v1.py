"""Exact code/metadata transport checks; never applies a patch or admits source."""
import sys
if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    sys.stdout.write('{"status":"REFUSED_HANDOFF","reason":"REQUIRE_PYTHON_I_S_B"}\n')
    raise SystemExit(2)

import argparse
import hashlib
import json
import lzma
import re
import stat
from pathlib import Path

BASE = '72db2b1d42fb2113d8364f89bd89389d7325e8aa'
BASE_TREE = '4a6d801637bd3961323cbef44b5e2d145d9fe51c'
SCHEMA = 'dlva-exact-source-review-handoff/1'


class Refused(ValueError):
    pass


def need(value, message):
    if not value:
        raise Refused(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def unique(raw):
    def pairs(rows):
        result = {}
        for key, value in rows:
            need(key not in result, 'DUPLICATE_JSON_KEY')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)


def relative(name):
    need(type(name) is str and re.fullmatch(r'[A-Za-z0-9_.\-/]+', name) is not None,
         'UNSAFE_PATCH_PATH')
    need(not name.startswith('/') and all(x not in ('', '.', '..') for x in name.split('/')),
         'UNSAFE_PATCH_PATH')
    return name


def patch_paths(raw):
    rows = []
    current = None
    markers = set()
    in_hunk = False
    for line in raw.splitlines():
        if line.startswith(b'diff --git '):
            if current is not None:
                need(markers == {'old', 'new'} and in_hunk, 'MISSING_UNIFIED_HEADERS_OR_HUNK')
            match = re.fullmatch(rb'diff --git a/(\S+) b/(\S+)', line)
            need(match is not None and match[1] == match[2], 'PATCH_HEADER_OR_RENAME')
            current = relative(match[1].decode('ascii'))
            rows.append(current)
            markers = set()
            in_hunk = False
        elif line.startswith(b'@@ '):
            need(current is not None and markers == {'old', 'new'}, 'MISSING_UNIFIED_HEADERS_OR_HUNK')
            in_hunk = True
        elif not in_hunk and line.startswith((b'--- ', b'+++ ')):
            role = 'old' if line.startswith(b'--- ') else 'new'
            value = line[4:].decode('ascii')
            wanted = ('a/' if role == 'old' else 'b/') + str(current)
            need(current is not None and role not in markers and
                 (value == wanted or role == 'old' and value == '/dev/null'), 'UNIFIED_PATH_DIFFERS')
            markers.add(role)
        need(not line.startswith((b'GIT binary patch', b'Binary files ', b'rename from ',
                                  b'rename to ', b'copy from ', b'copy to ', b'old mode ',
                                  b'new mode ', b'deleted file mode ')), 'OUTSIDE_CODE_METADATA_PATCH_FORM')
        if line.startswith(b'new file mode '):
            need(line == b'new file mode 100644', 'NONREGULAR_ADDED_MODE')
    need(bool(rows) and len(rows) == len(set(rows)) == len({r.casefold() for r in rows}),
         'EMPTY_DUPLICATE_OR_CASE_ALIASED_PATCH')
    need(markers == {'old', 'new'} and in_hunk, 'MISSING_UNIFIED_HEADERS_OR_HUNK')
    return sorted(rows)


def commit_identity(raw):
    need(raw.endswith(b'\n') and b'\r' not in raw and b'\0' not in raw and b'\n\n' in raw,
         'COMMIT_FRAMING')
    headers = raw.split(b'\n\n', 1)[0].splitlines()
    trees = [r[5:] for r in headers if r.startswith(b'tree ')]
    parents = [r[7:] for r in headers if r.startswith(b'parent ')]
    need(len(trees) == len(parents) == 1 and
         all(re.fullmatch(rb'[0-9a-f]{40}', r) for r in trees + parents), 'COMMIT_TREE_OR_PARENT')
    oid = hashlib.sha1(b'commit ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return oid, trees[0].decode(), parents[0].decode()


def make_context(patch, commit, allowlist, source):
    """Producer helper. The external review descriptor avoids self-pinning a tree."""
    head, tree, parent = commit_identity(commit)
    need(parent == BASE, 'WRONG_BASE_PARENT')
    need(patch_paths(patch) == sorted(allowlist), 'ALLOWLIST_DIFFERS')
    stream = lzma.compress(patch, format=lzma.FORMAT_XZ, check=lzma.CHECK_SHA256,
                           preset=9 | lzma.PRESET_EXTREME)
    return {'schema': SCHEMA, 'base': BASE, 'base_tree': BASE_TREE, 'head': head, 'tree': tree,
            'paths': sorted(allowlist), 'patch': pin(patch), 'commit': pin(commit),
            'stream': dict(format='xz-sha256-preset9e', **pin(stream)), 'source': source}, stream


def validate(context, stream, commit):
    need(set(context) == {'schema', 'base', 'base_tree', 'head', 'tree', 'paths',
                          'patch', 'commit', 'stream', 'source'}, 'HANDOFF_FIELD_MEMBERSHIP')
    need(context['schema'] == SCHEMA and context['base'] == BASE and context['base_tree'] == BASE_TREE,
         'WRONG_VERSION_OR_BASE')
    for row in (context['patch'], context['commit'], context['stream']):
        need(type(row['bytes']) is int and row['bytes'] > 0 and
             re.fullmatch('[0-9a-f]{64}', row['sha256']) is not None, 'INVALID_BODY_PIN')
    need(context['stream']['format'] == 'xz-sha256-preset9e' and
         pin(stream) == {k: context['stream'][k] for k in ('bytes', 'sha256')}, 'STREAM_PIN_DIFFERS')
    need(pin(commit) == context['commit'], 'RAW_COMMIT_PIN_DIFFERS')
    head, tree, parent = commit_identity(commit)
    need((head, tree, parent) == (context['head'], context['tree'], BASE), 'RAW_COMMIT_CONTEXT_DIFFERS')
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    patch = decoder.decompress(stream, max_length=context['patch']['bytes'] + 1)
    need(decoder.eof and not decoder.unused_data and pin(patch) == context['patch'],
         'PATCH_TRUNCATED_EXTRA_OR_PIN_DIFFERS')
    need(context['paths'] == sorted(context['paths']) and
         len(context['paths']) == len(set(context['paths'])) == len({p.casefold() for p in context['paths']}) and
         all(relative(p) == p for p in context['paths']) and patch_paths(patch) == context['paths'],
         'PATCH_ALLOWLIST_DIFFERS')
    need(set(context['source']) == {'inputs', 'bytes', 'binding', 'native_files', 'provider_routes'},
         'SOURCE_EXPECTATION_FIELDS')
    need(all(type(context['source'][k]) is int and context['source'][k] > 0
             for k in ('inputs', 'bytes', 'native_files', 'provider_routes')) and
         re.fullmatch('[0-9a-f]{64}', context['source']['binding']) is not None, 'SOURCE_EXPECTATION_PIN')
    return {'status': 'MATCH_EXACT_TRANSPORT_NOT_SOURCE_ADMISSION', 'head': head, 'tree': tree,
            'parent': parent, 'paths': len(context['paths']), 'patch': pin(patch),
            'source_expectation': context['source'], 'source_tests': 'NOT_RUN',
            'native_tests': 'NOT_RUN', 'publication_authorized': False}, patch


def read_regular(path, expected_bytes=None):
    path = Path(path).absolute()
    for part in (path, *path.parents):
        row = part.lstat()
        need(not stat.S_ISLNK(row.st_mode) and not getattr(row, 'st_file_attributes', 0) & 0x400,
             'HANDOFF_ALIAS_OR_REPARSE')
    row = path.stat()
    need(stat.S_ISREG(row.st_mode), 'HANDOFF_NONREGULAR_FILE')
    if expected_bytes is not None:
        need(row.st_size == expected_bytes, 'HANDOFF_FILE_LENGTH_DIFFERS')
    return path.read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--context', type=Path, required=True)
    parser.add_argument('--context-sha256', required=True)
    parser.add_argument('--context-bytes', type=int, required=True)
    parser.add_argument('--stream', type=Path, required=True)
    parser.add_argument('--commit', type=Path, required=True)
    args = parser.parse_args()
    try:
        need(args.context_bytes > 0 and re.fullmatch('[0-9a-f]{64}', args.context_sha256) is not None,
             'ROOT_REVIEWED_CONTEXT_PIN_REQUIRED')
        raw = read_regular(args.context, args.context_bytes)
        need(hashlib.sha256(raw).hexdigest() == args.context_sha256, 'REVIEWED_CONTEXT_PIN_DIFFERS')
        context = unique(raw)
        result, _ = validate(context, read_regular(args.stream, context['stream']['bytes']),
                             read_regular(args.commit, context['commit']['bytes']))
    except (ValueError, OSError, KeyError, TypeError, UnicodeError, lzma.LZMAError) as error:
        print(json.dumps({'status': 'REFUSED_HANDOFF', 'reason': str(error), 'publication_authorized': False}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
