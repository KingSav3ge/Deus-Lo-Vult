"""Coalesce pinned byte components into a new, source-only payload overlay.

Offsets always refer to the same original target. This tool does not install,
activate, launch or certify a full build. Payloads are bytes, never decoded text.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat

COMPONENT_SCHEMA = 'dlva-byte-component/1'
SELECTION_SCHEMA = 'dlva-byte-merge-selection/1'
RECEIPT = 'COMPONENT-MERGE-RECEIPT.json'
HEX = re.compile(r'(?:[0-9a-f]{2})*\Z')
SHA = re.compile(r'[0-9a-f]{64}\Z')
ID = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
RESERVED = {'CON', 'PRN', 'AUX', 'NUL'} | {
    prefix + str(n) for prefix in ('COM', 'LPT') for n in range(1, 10)}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fingerprint(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def parse_json(raw):
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object)


def keys(value, expected, label):
    require(type(value) is dict and set(value) == set(expected),
            'Invalid fields: ' + label)


def relative_path(value):
    require(type(value) is str and value and '\\' not in value and ':' not in value,
            'Target must be a canonical relative POSIX path')
    path = PurePosixPath(value)
    require(not path.is_absolute() and str(path) == value,
            'Noncanonical relative path: ' + value)
    require(all(part.casefold() not in ('.', '..', '.git') and not part.endswith((' ', '.'))
                and not any(ord(c) < 32 or c in '<>"|?*' for c in part)
                and part.split('.')[0].upper() not in RESERVED for part in path.parts),
            'Unsafe relative path: ' + value)
    return value


def checked_fingerprint(value):
    keys(value, ('bytes', 'sha256'), 'fingerprint')
    require(type(value['bytes']) is int and value['bytes'] >= 0
            and type(value['sha256']) is str and SHA.fullmatch(value['sha256']),
            'Invalid size/SHA256 fingerprint')
    return value


def no_pointer(raw):
    require(not raw.removeprefix(b'\xef\xbb\xbf').startswith(
        b'version https://git-lfs.github.com/spec/v1'), 'LFS pointer is not payload')


def no_links(path):
    """Reject named symlink/junction/reparse ancestors; not a hostile-FS claim."""
    path = Path(path).absolute()
    for item in (path, *path.parents):
        if item.exists() or item.is_symlink():
            info = item.lstat()
            require(not stat.S_ISLNK(info.st_mode)
                    and not (getattr(info, 'st_file_attributes', 0) & 0x400),
                    'Symlink/reparse path is not admitted: ' + str(item))
    return path.resolve()


def checked_read(path):
    path = no_links(path)
    require(path.is_file(), 'Required regular file is absent: ' + str(path))
    raw = path.read_bytes()
    no_pointer(raw)
    return path, raw


def span(value):
    keys(value, ('offset', 'old_hex', 'new_hex'), 'byte span')
    require(type(value['offset']) is int and value['offset'] >= 0,
            'Span offset must be a nonnegative integer')
    require(all(type(value[k]) is str and HEX.fullmatch(value[k])
                for k in ('old_hex', 'new_hex')), 'Span hex must be canonical lowercase bytes')
    require(value['old_hex'] != value['new_hex'], 'No-op span is not a component')
    return (value['offset'], bytes.fromhex(value['old_hex']), bytes.fromhex(value['new_hex']))


def merge_spans(before, operations):
    """Return merged bytes and reversible spans with all contributing IDs."""
    merged = {}
    for operation, owner in operations:
        offset, old, new = operation
        require(offset <= len(before) and before[offset:offset + len(old)] == old,
                'Span preimage/range mismatch at offset ' + str(offset))
        merged.setdefault(operation, set()).add(owner)
    ordered = sorted(merged, key=lambda op: (op[0], op[1], op[2]))
    for previous, current in zip(ordered, ordered[1:]):
        require(current[0] != previous[0]
                and current[0] >= previous[0] + len(previous[1]),
                'Overlapping spans or ambiguous same-offset insertions')
    chunks, inverse, ledger, cursor, size = [], [], [], 0, 0
    for offset, old, new in ordered:
        untouched = before[cursor:offset]
        chunks.extend((untouched, new))
        size += len(untouched)
        inverse.append((size, new, old))
        ledger.append({'offset': offset, 'old_hex': old.hex(), 'new_hex': new.hex(),
                       'components': sorted(merged[(offset, old, new)])})
        size += len(new)
        cursor = offset + len(old)
    chunks.append(before[cursor:])
    after = b''.join(chunks)
    # Adjacent forward deletions collapse inverse insertions to one offset.
    # Coalesce all adjacent inverse edits so the exported inverse is itself a
    # valid unambiguous baseline-coordinate component, not only an ordered list.
    compact = []
    for offset, old, new in inverse:
        if compact and compact[-1][0] + len(compact[-1][1]) == offset:
            previous = compact[-1]
            compact[-1] = (previous[0], previous[1] + old, previous[2] + new)
        else:
            compact.append((offset, old, new))
    inverse = [operation for operation in compact if operation[1] != operation[2]]
    restored, cursor = [], 0
    for offset, old, new in inverse:
        require(after[offset:offset + len(old)] == old, 'Inverse preimage mismatch')
        restored.extend((after[cursor:offset], new))
        cursor = offset + len(old)
    restored.append(after[cursor:])
    require(b''.join(restored) == before, 'Full inverse did not restore baseline')
    return after, ledger, [{'offset': offset, 'old_hex': old.hex(), 'new_hex': new.hex()}
                           for offset, old, new in inverse]


def load_components(selection_path, expected_sha):
    require(type(expected_sha) is str and SHA.fullmatch(expected_sha),
            'A canonical selection SHA256 is required')
    selection_path, raw = checked_read(selection_path)
    require(fingerprint(raw)['sha256'] == expected_sha, 'Selection manifest hash differs')
    selection = parse_json(raw)
    keys(selection, ('schema', 'components'), 'selection')
    require(selection['schema'] == SELECTION_SCHEMA and type(selection['components']) is list
            and selection['components'], 'Nonempty component selection required')
    inputs = {selection_path: raw}
    components, identifiers, paths = [], set(), set()
    for item in selection['components']:
        keys(item, ('path', 'sha256'), 'selected component')
        rel = relative_path(item['path'])
        require(rel.casefold() not in paths, 'Duplicate selected component path')
        paths.add(rel.casefold())
        require(type(item['sha256']) is str and SHA.fullmatch(item['sha256']),
                'Component manifest SHA256 required')
        path, content = checked_read(selection_path.parent / rel)
        require(fingerprint(content)['sha256'] == item['sha256'], 'Component manifest hash differs')
        component = parse_json(content)
        keys(component, ('schema', 'id', 'targets'), 'component')
        identifier = component['id']
        require(component['schema'] == COMPONENT_SCHEMA and type(identifier) is str
                and ID.fullmatch(identifier) and identifier not in identifiers,
                'Noncanonical or duplicate component ID')
        identifiers.add(identifier)
        require(type(component['targets']) is list and component['targets'],
                'Nonempty component targets required')
        inputs[path] = content
        components.append((component, {'id': identifier, 'path': rel,
                                       **fingerprint(content)}))
    return selection_path, components, inputs


def compose(base_root, components):
    root = no_links(base_root)
    require(root.is_dir(), 'Base root must be an existing directory')
    require(type(components) is list and components, 'Nonempty loaded component list required')
    identifiers = set()
    for component, _ in components:
        keys(component, ('schema', 'id', 'targets'), 'component')
        identifier = component['id']
        require(component['schema'] == COMPONENT_SCHEMA and type(identifier) is str
                and ID.fullmatch(identifier) and identifier not in identifiers,
                'Noncanonical or duplicate component ID')
        require(type(component['targets']) is list and component['targets'],
                'Nonempty component targets required')
        identifiers.add(identifier)
    baselines, pins, operations, declarations, names = {}, {}, {}, {}, {}
    individual = []
    for component, manifest in sorted(components, key=lambda value: value[0]['id']):
        seen = set()
        for target in component['targets']:
            keys(target, ('path', 'before', 'after', 'spans'), 'target')
            name = relative_path(target['path'])
            require(name.casefold() not in seen, 'Duplicate target in component')
            seen.add(name.casefold())
            require(name.casefold() not in names or names[name.casefold()] == name,
                    'Case-aliased target names')
            names[name.casefold()] = name
            require(not any(name != other and (name.casefold().startswith(other.casefold() + '/')
                        or other.casefold().startswith(name.casefold() + '/')) for other in baselines),
                    'Target file/directory collision')
            before_pin = target['before']
            if before_pin is not None:
                checked_fingerprint(before_pin)
            checked_fingerprint(target['after'])
            if name not in baselines:
                path = no_links(root / name)
                if before_pin is None:
                    require(not path.exists(), 'New target already exists: ' + name)
                    require(all(not parent.exists() or parent.is_dir() for parent in path.parents
                                if parent == root or root in parent.parents),
                            'New target has an existing nondirectory baseline parent: ' + name)
                    baselines[name] = b''
                else:
                    path, baselines[name] = checked_read(path)
                    require(fingerprint(baselines[name]) == before_pin,
                            'Baseline size/hash differs: ' + name)
                pins[name] = before_pin
                operations[name] = []
                declarations[name] = []
            require(pins[name] == before_pin, 'Components do not share one baseline: ' + name)
            require(type(target['spans']) is list and target['spans'], 'Nonempty spans required')
            edits = [span(value) for value in target['spans']]
            require(len(set(edits)) == len(edits), 'Duplicate span inside component')
            after, _, _ = merge_spans(baselines[name], [(edit, component['id']) for edit in edits])
            no_pointer(after)
            require(fingerprint(after) == target['after'],
                    'Individual component postimage differs: ' + component['id'] + '/' + name)
            operations[name].extend((edit, component['id']) for edit in edits)
            declarations[name].append({'component': component['id'], 'after': target['after']})
        individual.append(manifest)
    payload, reports = {}, {}
    for name in sorted(baselines):
        after, ledger, inverse = merge_spans(baselines[name], operations[name])
        no_pointer(after)
        payload[name] = after
        reports[name] = {'before': pins[name], 'after': fingerprint(after),
                         'individual_postimages': declarations[name], 'merged_spans': ledger,
                         'inverse_spans': inverse, 'inverse_restores_baseline': True,
                         'inverse_restores_absence': pins[name] is None}
    return payload, {'components': individual, 'targets': reports}


def verify_inputs(base_root, report, manifest_inputs):
    for path, raw in manifest_inputs.items():
        require(checked_read(path)[1] == raw, 'Manifest changed during merge')
    for name, row in report['targets'].items():
        path = no_links(Path(base_root) / name)
        if row['before'] is None:
            require(not path.exists(), 'New base target appeared during merge')
        else:
            require(fingerprint(checked_read(path)[1]) == row['before'], 'Base target changed during merge')


def verify_written(path, raw, label):
    actual = checked_read(path)[1]
    require(actual == raw, label + ' readback differs; partial output retained')


def output_guard(output, protected):
    output = no_links(output)
    require(not output.exists() and output.parent.is_dir(),
            'Output must be nonexistent with an existing parent')
    for root in protected:
        root = no_links(root)
        require(output != root and root not in output.parents and output not in root.parents,
                'Output overlaps an input/provider/tool directory')
    for ancestor in output.parents:
        require(not any((ancestor / name).is_file() for name in ('M2EX.exe', 'medieval2.exe')),
                'Output inside a named game installation is forbidden')
    return output


def build(base_root, selection_path, expected_sha, output, provider_roots=()):
    selection_path, components, inputs = load_components(selection_path, expected_sha)
    root = no_links(base_root)
    protected = [root, selection_path.parent, Path(__file__).resolve().parent.parent]
    protected += [no_links(path) for path in provider_roots]
    output = output_guard(output, protected)
    payload, report = compose(root, components)
    verify_inputs(root, report, inputs)
    report.update({'schema': 'dlva-byte-component-merge-receipt/1',
                   'status': 'SOURCE_ONLY_BYTE_MERGE_PASSED',
                   'selection': fingerprint(inputs[selection_path]),
                   'scope': 'Changed payload overlay only; not a full build or installer',
                   'native_tests': 'UNRUN', 'native_activation': 'HELD_NOT_RUNNABLE',
                   'global_consumer_inventory': 'NOT_CLAIMED',
                   'prior_native_results_transfer': False,
                   'input_recheck_and_payload_receipt_readback_required': True})
    output.mkdir()
    targets = {}
    for name, raw in payload.items():
        path = output / 'payload' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        targets[path] = raw
        verify_written(path, raw, 'Payload')
    serialized = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode('utf-8')
    pending, final = output / (RECEIPT + '.pending'), output / RECEIPT
    with pending.open('xb') as stream:
        stream.write(serialized)
    verify_written(pending, serialized, 'Pending receipt')
    for path, raw in targets.items():
        verify_written(path, raw, 'Payload')
    verify_inputs(root, report, inputs)
    pending.rename(final)
    try:
        verify_written(final, serialized, 'Published receipt')
        for path, raw in targets.items():
            verify_written(path, raw, 'Payload')
        verify_inputs(root, report, inputs)
    except Exception:
        final.rename(output / ('FAILED-' + RECEIPT))
        raise
    return report


def import_resource_receipt(raw, expected_sha):
    """Convert the separately pinned five-site receipt; no payload decoding."""
    require(fingerprint(raw)['sha256'] == expected_sha, 'Resource receipt hash differs')
    receipt = parse_json(raw)
    require(receipt.get('schema') == 'dlva-resource-pilot-component/1', 'Wrong resource receipt schema')
    target = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
    require(receipt.get('native_changed_files') == [target], 'Resource target scope differs')
    before = checked_fingerprint(receipt['source_inputs'][target])
    require(before['sha256'] == receipt['before_sha256'], 'Resource before pins disagree')
    edit = {'offset': receipt['insertion_offset'], 'old_hex': '', 'new_hex': receipt['insertion_hex']}
    operation = span(edit)
    after = {'bytes': before['bytes'] + len(operation[2]), 'sha256': receipt['after_sha256']}
    checked_fingerprint(after)
    return {'schema': COMPONENT_SCHEMA, 'id': 'world-five-resource-pilot',
            'targets': [{'path': target, 'before': before, 'after': after, 'spans': [edit]}]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-root', type=Path, required=True)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--selection-sha256', required=True)
    parser.add_argument('--output-new', type=Path, required=True)
    parser.add_argument('--provider-root', type=Path, action='append', default=[])
    args = parser.parse_args(argv)
    try:
        report = build(args.base_root, args.selection, args.selection_sha256,
                       args.output_new, args.provider_root)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'status': report['status'], 'targets': len(report['targets']),
                      'native_tests': 'UNRUN', 'native_activation': 'HELD_NOT_RUNNABLE'}))


if __name__ == '__main__':
    main()
