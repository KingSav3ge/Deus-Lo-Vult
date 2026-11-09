"""Bind the authored required base to named f684 source inputs; source only.

No donor/library/runtime search, fresh core build, installation or engine action.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re
import stat
import types

MERGER_SHA = '8a9fcd91a55a0abcde33881f6c813a6e37d679d3cbf367e959c3245149628716'
REBASE_SHA = '0a8c8967e9695476f2308f963cc475e8a5a0f55671c297e737206f69efae7f21'
IMAGE_RECEIPT_SHA = 'f68466a898a38039d4e1220da4d51bda02cf48c539fc5b8e79590c99836cb4cb'
IMAGE_BINDING = {'files': 18694, 'bytes': 5994291291,
                 'sha256': '208ad30962daae7bac07df967839df2028d911d4a4cb37301d7014a3f6da9d62'}
LAYER_RECEIPT_SHA = '8c483cc0f21d2a08dade29f7f8d5eada736d3648c9ddad0e8f43d3a4e9a1522f'
LOADER_EVIDENCE_SHA = 'be156da7865c488b7b619328703e6937288878533e85f8abd1383254dcef12c9'
EDCT = 'data/export_descr_character_traits.txt'
EDA = 'data/export_descr_ancillaries.txt'
EDB = 'data/export_descr_buildings.txt'
SCENE = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
SCRIPT = 'data/world/maps/campaign/imperial_campaign/campaign_script.txt'
CONTEXT = 'native-fragments/player-ai-context.native-candidate.txt'
CORE_COMPONENT_NAME = 'REQUIRED-CORE-EDCT-COMPONENT.json'
CONTEXT_COMPONENT_NAME = 'REQUIRED-CONTEXT-LOADER-COMPONENT.json'
RECEIPT_NAME = 'REQUIRED-BASE-BINDING-RECEIPT.json'
CONTEXT_LINES = [b'script', b'monitor_event PreFactionTurnStart FactionIsLocal',
    b'set_event_counter is_the_ai 0', b'end_monitor',
    b'monitor_event PreFactionTurnStart not FactionIsLocal',
    b'set_event_counter is_the_ai 1', b'end_monitor', b'end_script']
EMITTED_CONTEXT_SHA = '0cf5d28b995ddb9e62d11459e161c006074488989806919629e05d735eb0756a'
CONTEXT_WAIT = b'wait_monitors\r\n'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw): return hashlib.sha256(raw).hexdigest()


def plain(path):
    path = Path(path).absolute()
    for item in (path, *path.parents):
        if item.exists() or item.is_symlink():
            info = item.lstat()
            require(not stat.S_ISLNK(info.st_mode) and not (getattr(info, 'st_file_attributes', 0) & 0x400),
                    'Helper symlink/reparse path is not admitted')
    return path.resolve()


def load_tool(path, expected, module_name):
    path = plain(path)
    require(path.is_file() and not path.is_symlink(), 'Required source helper absent/link')
    raw = path.read_bytes(); require(sha(raw) == expected, 'Reviewed helper hash differs')
    module = types.ModuleType(module_name); module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module, path, raw


def image_metadata(raw, merger):
    require(sha(raw) == IMAGE_RECEIPT_SHA, 'Exact admitted f684 source receipt required')
    value = merger.parse_json(raw); manifest = value['final_manifest']
    binding = {'files': len(manifest), 'bytes': sum(row['bytes'] for row in manifest.values()),
        'sha256': sha(json.dumps(manifest, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8'))}
    require(binding == IMAGE_BINDING, 'Complete source declaration differs')
    return manifest


def loader_evidence(raw, merger):
    require(sha(raw) == LOADER_EVIDENCE_SHA, 'Frozen native loader evidence differs')
    rows = merger.parse_json(raw)['native_campaign_records']
    require(len(rows) == 6, 'Six frozen DLV/BB campaign variants required')
    for row in rows:
        contexts = [item['context'] for item in row['loader_references']]
        require(any('script' in context and 'campaign_script.txt' in context for context in contexts),
                'Native script/filename declaration is not evidenced')
    return [{'original': row['original'], 'sha256': row['sha256']} for row in rows]


def context_audit(raw):
    require(len(raw) == 233 and sha(raw) == 'e1e854e593fc86aabd5d4a5e00684d2822fc85f160959c509c82866a5a969246',
            'Exact authored233-byte context fragment required')
    require([line.strip() for line in raw.splitlines() if line.strip()] == CONTEXT_LINES,
            'Context must have only the two exclusive local/AI arms, wrapped once')
    return {'logical_writers': 1, 'event': 'PreFactionTurnStart', 'counter': 'is_the_ai',
            'arms': [{'condition': 'FactionIsLocal', 'value': 0},
                     {'condition': 'not FactionIsLocal', 'value': 1}],
            'native_event_order_timing_and_save_behavior': 'UNRUN'}


def emitted_context_audit(raw):
    require(len(raw) == 248 and sha(raw) == EMITTED_CONTEXT_SHA,
            'Exact normalized248-byte context script required')
    require([line.strip() for line in raw.splitlines() if line.strip()] ==
            CONTEXT_LINES[:-1] + [b'wait_monitors', b'end_script'],
            'One outer wait_monitors must follow both monitor registrations before end_script')
    return {'outer_wait_monitors': 1, 'after_both_monitor_registrations': True,
            'monitor_bodies_unchanged': True, 'native_lifecycle_after_normalization': 'UNRUN'}


def normalize_context(raw):
    context_audit(raw)  # The immutable authored layer remains the trusted233-byte input.
    offset = 221
    require(raw[offset:] == b'end_script\r\n', 'Authored end_script offset differs')
    result = raw[:offset] + CONTEXT_WAIT + raw[offset:]
    lifecycle = emitted_context_audit(result)
    require(result[:offset] + result[offset + len(CONTEXT_WAIT):] == raw,
            'Context normalization inverse differs')
    return result, {'reason': 'Native log: script terminated with2active monitors; wait_monitors required',
        'authored_fragment': {'bytes': len(raw), 'sha256': sha(raw)},
        'emitted_fragment': {'bytes': len(result), 'sha256': sha(result)},
        'forward_spans': [{'offset': offset, 'old_hex': '', 'new_hex': CONTEXT_WAIT.hex()}],
        'inverse_spans': [{'offset': offset, 'old_hex': CONTEXT_WAIT.hex(), 'new_hex': ''}],
        'inverse_restores_authored_fragment': True, 'lifecycle': lifecycle}


def line_spans(before, after):
    old_lines, new_lines = before.splitlines(keepends=True), after.splitlines(keepends=True)
    offsets = [0]
    for line in old_lines: offsets.append(offsets[-1] + len(line))
    return [{'offset': offsets[i], 'old_hex': b''.join(old_lines[i:j]).hex(),
             'new_hex': b''.join(new_lines[k:l]).hex()}
            for tag, i, j, k, l in difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=True).get_opcodes()
            if tag != 'equal']


def append_loader(scene):
    require(sha(scene) == '602170967759d3e269d06ba1bbc77b0d5b288d74cd1b82e5ddf0e477a57cabdf',
            'Exact optimized scene60217096 required')
    require(not re.search(rb'(?mi)^[ \t]*script[ \t]*(?:;[^\r\n]*)?\r?$', scene)
            and b'campaign_script.txt' not in scene, 'Existing script loader requires separate reconciliation')
    require(scene.endswith(b'\n'), 'Reviewed scene must end with its existing newline')
    nl = b'\r\n' if b'\r\n' in scene else b'\n'
    require(re.search(rb'(?mi)^[ \t]*timescale[ \t]+0\.50[ \t]*\r?$', scene),
            'The0.50 native clock must remain unchanged')
    insertion = nl + b'script' + nl + b'campaign_script.txt' + nl
    return scene + insertion, {'offset': len(scene), 'old_hex': '', 'new_hex': insertion.hex()}


def named_counter_inventory(payloads):
    inventory = {}
    pattern = rb'(?mi)^[ \t]*(set_event_counter|inc_event_counter|dec_event_counter|reset_event_counter)[ \t]+is_the_ai[ \t]+(-?[0-9]+)\b'
    for name, raw in payloads.items():
        active = b'\n'.join(line.split(b';', 1)[0] for line in raw.splitlines())
        writes = [{'command': match[1].decode('ascii'), 'value': int(match[2])}
                  for match in re.finditer(pattern, active)]
        references = len(re.findall(rb'(?i)\bevent_counter[ \t]+is_the_ai\b', active))
        inventory[name] = {'literal_writes': writes, 'literal_event_counter_references': references}
    require(inventory[SCRIPT]['literal_writes'] == [
        {'command': 'set_event_counter', 'value': 0}, {'command': 'set_event_counter', 'value': 1}],
        'Expected one logical script writer with two exclusive arms')
    require(all(not row['literal_writes'] for name, row in inventory.items() if name != SCRIPT),
            'Another literal counter writer exists in the named consumer scope')
    return inventory


def serialize(value): return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode('utf-8')


def write_checked(path, raw, merger):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream: stream.write(raw)
    merger.verify_written(path, raw, 'Required-base output')


def build(repo, image, layer, evidence_path, output, merge_tool=None, rebase_tool=None):
    repo, image, layer = Path(repo), Path(image), Path(layer)
    merger, merger_path, merger_raw = load_tool(merge_tool or repo / 'tools/merge_1180_beta_components.py', MERGER_SHA, 'base_binder_merge')
    rebase, rebase_path, rebase_raw = load_tool(rebase_tool or repo / 'tools/rebase_required_traits_1180.py', REBASE_SHA, 'base_binder_traits')
    repo, image, layer = (merger.no_links(path) for path in (repo, image, layer))
    evidence_path = merger.no_links(evidence_path)
    output = merger.output_guard(output, [repo, image, layer, evidence_path.parent,
        merger_path.parent.parent, rebase_path.parent.parent, Path(__file__).resolve().parent.parent])
    inputs = {}
    def read(path):
        path, raw = merger.checked_read(path); inputs[path] = raw; return raw
    manifest = image_metadata(read(image / 'BUILD-RECEIPT.json'), merger)
    receipt_raw = read(layer / 'BASE-MOD-SYSTEMS-RECEIPT.json')
    require(sha(receipt_raw) == LAYER_RECEIPT_SHA, 'Authored required-base receipt differs')
    receipt = rebase.read_receipt(receipt_raw)
    actual_layer = {}
    for name, pin in receipt['outputs'].items():
        raw = read(layer / name)
        require(merger.fingerprint(raw) == pin, 'Authored layer file differs: ' + name)
        actual_layer[name] = raw
    known = {}
    for name in (EDCT, EDA, EDB, 'data/text/export_ancillaries.txt', 'data/text/export_VnVs.txt', SCENE):
        raw = read(image / name)
        require(merger.fingerprint(raw) == manifest[name], 'Named source image file differs: ' + name)
        known[name] = raw
    for name, expected in receipt['required_retained_base_files'].items():
        require(name in known and sha(known[name]) == expected, 'Retained required dependency differs: ' + name)
    require(known[EDA] == actual_layer['native-candidate/' + EDA], 'Required EDA is not already retained exactly')
    require(SCRIPT not in manifest and not (image / SCRIPT).exists() and not (image / SCRIPT).is_symlink(),
            'New native script target must be absent in source image')
    references = loader_evidence(read(evidence_path), merger)
    authored_context = actual_layer[CONTEXT]; context_info = context_audit(authored_context)
    context, context_normalization = normalize_context(authored_context)
    baseline = read(repo / EDCT)
    amended, rebase_info = rebase.compose(baseline, known[EDCT], actual_layer['native-candidate/' + EDCT])
    old_programs = rebase.programs(actual_layer['native-candidate/' + EDCT]); new_programs = rebase.programs(amended)
    audited = {**receipt['selected_reference_audit']['selected_triggers'],
               **receipt['base_system_audit']['education']['selected_triggers']}
    names = set(audited)
    require(len(names) == 48 and all(name in new_programs and old_programs[name] == new_programs[name]
                and sha(new_programs[name]) == audited[name]['sha256'] for name in names),
            'All48 audited required programs must remain byte-exact')
    scene, loader_span = append_loader(known[SCENE])
    changed = {EDCT: amended, SCENE: scene, SCRIPT: context}
    targets = [
        {'path': EDCT, 'before': merger.fingerprint(known[EDCT]), 'after': merger.fingerprint(amended),
         'spans': line_spans(known[EDCT], amended)},
        {'path': SCENE, 'before': merger.fingerprint(known[SCENE]), 'after': merger.fingerprint(scene), 'spans': [loader_span]},
        {'path': SCRIPT, 'before': None, 'after': merger.fingerprint(context),
         'spans': [{'offset': 0, 'old_hex': '', 'new_hex': context.hex()}]}]
    components = {
        CORE_COMPONENT_NAME: {'schema': merger.COMPONENT_SCHEMA, 'id': 'required-base-core-edct-1180', 'targets': targets[:1]},
        CONTEXT_COMPONENT_NAME: {'schema': merger.COMPONENT_SCHEMA, 'id': 'required-base-context-loader-1180', 'targets': targets[1:]}}
    component_bytes = {name: serialize(value) for name, value in components.items()}
    replay, proof = merger.compose(image, [(value, {'id': value['id'], **merger.fingerprint(component_bytes[name])})
                                          for name, value in components.items()])
    require(replay == changed, 'Typed component replay differs')
    final_named = {EDB: known[EDB], EDCT: amended, EDA: known[EDA], SCENE: scene, SCRIPT: context}
    inventory = named_counter_inventory(final_named)
    report = {'schema': 'dlva-required-base-1180-binding/1', 'core_features': receipt['core_features'],
        'core_has_player_toggles': False,
        'components': {name: merger.fingerprint(raw) for name, raw in component_bytes.items()},
        'source_inputs': {str(path): merger.fingerprint(raw) for path, raw in inputs.items()},
        'verified_helpers': {str(merger_path): MERGER_SHA, str(rebase_path): REBASE_SHA},
        'rebase_entrypoint': 'verified compose; no original core rebuild', 'rebase_proof': rebase_info,
        'required_programs_preserved': {name: sha(new_programs[name]) for name in sorted(names)},
        'context_writer': context_info, 'context_normalization': context_normalization,
        'named_consumer_inventory': inventory,
        'loader_source_evidence': references, 'loader_source_scope': 'frozen recorded contexts; engine parsing UNRUN',
        'inverse_and_component_proof': proof, 'calendar': {'timescale': '0.50', 'scene_prefix_unchanged': True},
        'source_image_scope': 'exact f684 receipt/complete metadata and six named payloads; not full image readback',
        'retained_localization_and_EDA_are_not_replaced': True, 'physical_title_asset_verification': 'HELD_ACCESS_DENIED_NOT_RETRIED',
        'global_consumer_inventory': 'NOT_CLAIMED', 'implicit_base_loading': 'UNCLAIMED',
        'native_tests': 'UNRUN', 'native_activation': 'HELD_SOURCE_COMPONENT_ONLY',
        'held_gates': ['engine script parsing', 'counter/event timing and building effects',
            'native title geography/faction/images', 'native education and aging', 'save/reload persistence'],
        'outputs': {name: merger.fingerprint(raw) for name, raw in changed.items()}}
    for path, raw in inputs.items(): require(merger.checked_read(path)[1] == raw, 'Named input changed during binding')
    require(merger_path.read_bytes() == merger_raw and rebase_path.read_bytes() == rebase_raw, 'Helper source changed')
    output.mkdir()
    for name, raw in changed.items(): write_checked(output / 'payload' / name, raw, merger)
    for name, raw in component_bytes.items(): write_checked(output / name, raw, merger)
    serialized = serialize(report); pending = output / (RECEIPT_NAME + '.pending'); final = output / RECEIPT_NAME
    write_checked(pending, serialized, merger)
    for name, raw in changed.items(): merger.verify_written(output / 'payload' / name, raw, 'Required-base payload')
    for name, raw in component_bytes.items(): merger.verify_written(output / name, raw, 'Typed component')
    pending.rename(final)
    try:
        merger.verify_written(final, serialized, 'Required-base receipt')
        for name, raw in changed.items(): merger.verify_written(output / 'payload' / name, raw, 'Required-base payload')
        for name, raw in component_bytes.items(): merger.verify_written(output / name, raw, 'Typed component')
        for path, raw in inputs.items(): require(merger.checked_read(path)[1] == raw, 'Named source changed after publication')
    except Exception:
        final.rename(output / ('FAILED-' + RECEIPT_NAME)); raise
    return {'status': 'PASS_SOURCE_BINDING_ONLY',
            'components': {name: sha(raw) for name, raw in component_bytes.items()},
            'required_programs_preserved': len(names), 'native_tests': 'UNRUN', 'native_activation': 'HELD_SOURCE_COMPONENT_ONLY'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('repo-root', 'source-image', 'required-layer', 'loader-evidence', 'output-new'):
        parser.add_argument('--' + flag, type=Path, required=True)
    parser.add_argument('--merge-tool', type=Path); parser.add_argument('--rebase-tool', type=Path)
    args = parser.parse_args(argv)
    try:
        report = build(args.repo_root, args.source_image, args.required_layer, args.loader_evidence,
                       args.output_new, args.merge_tool, args.rebase_tool)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps(report))


if __name__ == '__main__': main()
