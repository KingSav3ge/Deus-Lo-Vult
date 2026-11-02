"""Prepare an external, untested dormant-faction scenario experiment.

Only the verified provisional runtime scenario is copied. The canonical editor
fixture, recorded runtime overlay, assets and executables are never changed.
The declaration is placed after ai_label and before denari, matching stock faction
data. Its effect in the intended native M2EX build remains a hypothesis.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

from prepare_runtime_overlay import safe_relative


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
DECLARATION = b'dead_until_resurrected'
LFS_PREFIX = b'version https://git-lfs.github.com/spec/v1'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def plain_path(value):
    """Reject symlink traversal, including dangling links, before resolving."""
    path = Path(value).expanduser()
    if '..' in path.parts:
        raise ValueError('Parent traversal is not permitted: ' + str(path))
    if not path.is_absolute():
        path = Path.cwd() / path
    for part in [*reversed(path.parents), path]:
        if part.is_symlink():
            raise ValueError('Symlink traversal is not permitted: ' + str(part))
    return path.resolve()


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('Duplicate manifest key: ' + key)
        result[key] = value
    return result


def validated_overlay(root):
    manifest_path = plain_path(root / 'runtime-overlay/OVERLAY.json')
    if not manifest_path.is_file():
        raise ValueError('The original runtime overlay manifest is missing')
    raw_manifest = manifest_path.read_bytes()
    manifest = json.loads(raw_manifest, object_pairs_hook=unique_object)
    files = manifest.get('files')
    if not isinstance(files, dict) or SCENARIO not in files:
        raise ValueError('The scenario must be present in the original overlay manifest')
    source = None
    for relative, expected in files.items():
        if not isinstance(relative, str):
            raise ValueError('Overlay paths must be strings')
        rel = safe_relative(relative)
        if rel.as_posix() != relative:
            raise ValueError('Noncanonical overlay path: ' + relative)
        if (not isinstance(expected, dict)
                or type(expected.get('bytes')) is not int
                or expected['bytes'] < 0
                or not isinstance(expected.get('sha256'), str)
                or not re.fullmatch(r'[0-9a-f]{64}', expected['sha256'])):
            raise ValueError('Malformed overlay hash entry: ' + relative)
        path = plain_path(root / 'runtime-overlay/files' / rel)
        if not path.is_file():
            raise ValueError('Missing overlay file: ' + relative)
        raw = path.read_bytes()
        if raw.startswith(LFS_PREFIX):
            raise ValueError('Unhydrated Git LFS pointer: ' + relative)
        if len(raw) != expected['bytes'] or digest(raw) != expected['sha256']:
            raise ValueError('Original overlay hash mismatch: ' + relative)
        if relative == SCENARIO:
            source = raw
    return raw_manifest, source


def code(line):
    return line.split(b';', 1)[0].strip()


def prepare_scenario(raw):
    """Return additive bytes and a receipt; reject an ambiguous source layout."""
    lines = raw.splitlines(keepends=True)
    headers = []
    for index, line in enumerate(lines):
        active = code(line)
        if active.startswith(b'faction') and re.match(rb'faction(?:\s|$)', active):
            match = re.fullmatch(rb'faction[ \t]+([A-Za-z0-9_]+),[ \t]+[a-z_]+[ \t]+[a-z_]+', active)
            if not match or line[:1] in b' \t':
                raise ValueError('Malformed or unsupported faction header at line ' + str(index + 1))
            headers.append((index, match[1].decode('ascii')))
    if not headers or len({name for _, name in headers}) != len(headers):
        raise ValueError('Missing or duplicate faction blocks')
    preamble = [code(line) for line in lines[:headers[0][0]]]
    if preamble.count(b'campaign imperial_campaign') != 1:
        raise ValueError('Expected the provisional imperial_campaign source')
    if any(b'{' in line or b'}' in line for line in preamble):
        raise ValueError('Unexpected braces before faction blocks')

    additions = {}
    changes = []
    for number, (start, name) in enumerate(headers):
        end = headers[number + 1][0] if number + 1 < len(headers) else len(lines)
        body = [(i, code(lines[i])) for i in range(start + 1, end) if code(lines[i])]
        if len(body) < 2:
            raise ValueError('Incomplete faction options: ' + name)
        if (not re.fullmatch(rb'ai_label[ \t]+[A-Za-z0-9_]+', body[0][1])
                or not re.fullmatch(rb'denari[ \t]+[0-9]+', body[1][1])):
            raise ValueError('Expected ai_label followed by denari: ' + name)
        tokens = [line.split(None, 1)[0] for _, line in body]
        if tokens.count(b'ai_label') != 1 or tokens.count(b'denari') != 1:
            raise ValueError('Duplicate faction options: ' + name)
        if DECLARATION in tokens:
            raise ValueError('Source already has a dormant declaration: ' + name)
        stack = []
        pending = None
        for _, line in body[2:]:
            # This bounded source has standalone, unquoted brace delimiters and
            # settlement/building records. Refuse structural damage even when a
            # faction is live and therefore would not receive an addition.
            if b'{' in line or b'}' in line:
                if line not in (b'{', b'}'):
                    raise ValueError('Unsupported brace syntax in faction: ' + name)
                if line == b'{':
                    if pending is None:
                        raise ValueError('Unexpected opening brace in faction: ' + name)
                    stack.append(pending)
                    pending = None
                elif pending is not None or not stack:
                    raise ValueError('Unmatched faction braces: ' + name)
                else:
                    stack.pop()
                continue
            if pending is not None:
                raise ValueError('Missing opening brace in faction: ' + name)
            token = line.split(None, 1)[0]
            if token in (b'settlement', b'building'):
                if (line != token or (token == b'settlement' and stack)
                        or (token == b'building' and stack != [b'settlement'])):
                    raise ValueError('Malformed settlement/building record: ' + name)
                pending = token
            elif stack:
                if token in (b'character', b'army', b'unit'):
                    raise ValueError('Character or unit inside settlement: ' + name)
            elif token not in (b'character', b'army', b'unit'):
                raise ValueError('Unsupported top-level faction record: ' + name)
        if stack or pending is not None:
            raise ValueError('Unmatched faction braces: ' + name)
        live = any(token in (b'settlement', b'character', b'unit') for token in tokens)
        if live or name == 'slave':
            continue
        if len(body) != 2:
            raise ValueError('Unexpected content in otherwise empty faction: ' + name)
        insertion = body[0][0]
        option = lines[insertion]
        newline = b'\r\n' if option.endswith(b'\r\n') else b'\n' if option.endswith(b'\n') else b''
        if not newline:
            raise ValueError('Faction option lacks a supported line ending: ' + name)
        additions[insertion] = DECLARATION + newline
        changes.append({'faction': name, 'after_source_line': insertion + 1,
                        'inserted_line': (DECLARATION + newline).decode('ascii')})
    if not changes:
        raise ValueError('No fully empty non-rebel factions are available for this experiment')
    candidate = b''.join(line + additions.get(i, b'') for i, line in enumerate(lines))
    # Construction and inverse proof also preserve mixed line endings and names.
    restored = b''.join(line for line in candidate.splitlines(keepends=True)
                        if code(line) != DECLARATION)
    if restored != raw:
        raise ValueError('The candidate failed exact inverse restoration')
    return candidate, changes, [name for _, name in headers]


def prepare(root, output):
    root = plain_path(root)
    output = plain_path(output)
    if not root.is_dir():
        raise ValueError('Source root is not a directory')
    if output == root or output.is_relative_to(root) or root.is_relative_to(output):
        raise ValueError('Output overlaps the source checkout')
    if output.exists():
        raise ValueError('Output already exists; no overwrite is performed')
    if not output.parent.is_dir():
        raise ValueError('The output parent must be an existing directory')
    raw_manifest, source = validated_overlay(root)
    candidate, changes, factions = prepare_scenario(source)
    receipt = {
        'schema_version': 1,
        'experiment': 'dormant-faction-status',
        'status': 'PREPARED_UNTESTED_NATIVE_HYPOTHESIS',
        'native_tested': False,
        'campaign_start_verified': False,
        'hypothesis': 'Explicit dormant lifecycle state may affect faction-status recursion; this is not a verified fix.',
        'placement': 'After each empty faction ai_label option and before denari, matching observed stock faction-option order; native effect remains untested.',
        'source_overlay_manifest_sha256': digest(raw_manifest),
        'source_scenario': {'path': SCENARIO, 'bytes': len(source), 'sha256': digest(source)},
        'candidate_scenario': {'path': SCENARIO, 'bytes': len(candidate), 'sha256': digest(candidate)},
        'changes': changes,
        'declarations_added': len(changes),
        'faction_ids_preserved': factions,
        'exact_inverse_restoration_verified': True,
        'source_or_installed_files_modified': False,
        'requires': 'Controlled native A/B testing against the same executable, installed asset hashes, launch configuration, selected faction and map cache.',
    }
    # All validation precedes the first write. Exclusive creation preserves any
    # existing destination, including one created between validation and mkdir.
    output.mkdir()
    incomplete = output / 'PREPARATION-INCOMPLETE.txt'
    with incomplete.open('xb') as stream:
        stream.write(b'Incomplete experiment. Do not install or test without EXPERIMENT.json and successful preparer exit.\n')
    scenario = output / SCENARIO
    scenario.parent.mkdir(parents=True)
    with scenario.open('xb') as stream:
        stream.write(candidate)
    with (output / 'EXPERIMENT.json').open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(receipt, indent=2) + '\n')
    incomplete.unlink()
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True,
                        help='New directory outside the checkout, with an existing parent')
    args = parser.parse_args()
    try:
        receipt = prepare(args.root, args.output)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, 'Experiment preparation failed: ' + str(error) + '\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
