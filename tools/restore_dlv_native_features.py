"""Restore two bounded DLV native features into a new, external review tree.

No game execution, campaign binding, shared writes, invented engine APIs or
donor publication. Native candidates require the sole integrator's admission.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re

from absorb_campaign_features import active_code, decode, encode, inspect_script
from audit_native_trait_closure import audit, blocks

TRAITS_SHA = '58a062babf2c567ed4bf165b2366d3f7aaf32fb4a739fb11012bc6fcc69f4b15'
DONOR_SHA = 'f81bb25224f0f887d2c1157b438d02d88cc058f3b8d45edac40c46ac487ed058'
BRIDGE_SELECTORS = (
    'f15be59b45b7e905587c4ca048c0cdefe8d8349d2d5449665d444ade05629c38',
    'cebb975b8605e39475debc8c5236731d78fe308ad8fe403a7dcfa3561aa1ec38',
)
NATIONS = ('Armenian Danish Egyptian English Flemish French Georgian Greek HRE Hungarian '
           'Irish Kievan Lithuanian Milanese Moorish Norwegian Polish Portuguese Russian '
           'Scottish Sicilian Spanish Turkish Venetian').split()
PAIRS = {'WifeIs' + nation: 'Wifeis' + nation for nation in NATIONS}
PAIRS['WifeIsbitch'] = 'WifeIsBitch'
TRIGGER_REFERENCES = {'Royal_Relation_' + nation + '_CharacterComesOfAge_Father':
                      'WifeIs' + nation for nation in NATIONS}
TRIGGER_REFERENCES.update({'princess_mom_was_bitch_' + str(n): 'WifeIsbitch' for n in (1, 2, 3)})
REFERENCE = re.compile(r'\b(?:Trait|FatherTrait|SpouseTrait|FactionLeaderTrait|FactionHeirTrait|I_Trait|Affects)\s+(\S+)')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def repair_references(raw, pairs, trigger_references):
    """Replace only explicit literal uses; definitions and every other byte stay."""
    text, encoding = decode(raw)
    if encode(text, encoding) != raw:
        raise ValueError('Input encoding cannot be preserved exactly')
    parsed = blocks(text)
    for old, new in pairs.items():
        if old in parsed['Trait'] or new not in parsed['Trait']:
            raise ValueError('Expected missing reference and exact declaration: ' + old)
        matches = [name for name in parsed['Trait'] if name.casefold() == old.casefold()]
        if matches != [new] or old.casefold() != new.casefold():
            raise ValueError('Case-equivalent declaration is ambiguous: ' + old)
    changes = []
    replacements = {}
    for trigger, old in trigger_references.items():
        if trigger not in parsed['Trigger'] or old not in pairs:
            raise ValueError('Missing exact trigger/reference selection: ' + trigger)
        body = parsed['Trigger'][trigger]['text']
        lines = body.splitlines(keepends=True)
        hits = 0
        for i, line in enumerate(lines):
            code = active_code(line)
            for match in REFERENCE.finditer(code):
                if match[1] == old:
                    start = line.index(code) + match.start(1)
                    lines[i] = line[:start] + pairs[old] + line[start + len(old):]
                    hits += 1
        if hits != 1:
            raise ValueError('Expected one literal use in ' + trigger)
        replacements[trigger] = ''.join(lines)
        changes.append({'trigger': trigger, 'before': old, 'after': pairs[old]})
    # Use original block boundaries, never a global rename or sequential find.
    positions = []
    for name, replacement in replacements.items():
        body = parsed['Trigger'][name]['text']
        if text.count(body) != 1:
            raise ValueError('Ambiguous trigger block: ' + name)
        start = text.index(body)
        positions.append((start, start + len(body), replacement))
    after = text
    for start, end, replacement in sorted(positions, reverse=True):
        after = after[:start] + replacement + after[end:]
    candidate = encode(after, encoding)
    result = blocks(after)
    if result['Trait'] != parsed['Trait']:
        # Block line/hash metadata can move only if lengths/line counts change;
        # these case-only repairs preserve both.
        raise ValueError('Trait definitions changed')
    changed = {name for name in parsed['Trigger']
               if parsed['Trigger'][name]['text'] != result['Trigger'][name]['text']}
    if changed != set(trigger_references):
        raise ValueError('Unexpected trigger change set')
    if len(raw) != len(candidate):
        raise ValueError('Case-only repair changed byte length')
    return candidate, changes


def ai_context_script(raw):
    if digest(raw) != DONOR_SHA:
        raise ValueError('Donor source hash differs')
    source = inspect_script(raw, 'dlv62')
    if source['errors']:
        raise ValueError('Donor monitor structure is invalid')
    selected = []
    for selector in BRIDGE_SELECTORS:
        matches = [p for p in source['programs'] if p['code_sha256'] == selector]
        if len(matches) != 1:
            raise ValueError('Bridge selector missing or ambiguous')
        selected.append(matches[0])
    for p in selected:
        if (p['references']['event_writes'] != ['is_the_ai'] or
                any(p['references'][key] for key in ('counter_reads', 'counter_writes',
                    'event_reads', 'traits', 'regions', 'factions', 'historic_events'))):
            raise ValueError('AI context bridge acquired additional dependencies')
    script = 'script\r\n\r\n' + '\r\n'.join(p['text'] for p in selected) + '\r\nend_script\r\n'
    candidate = encode(script, source['encoding'])
    replay = inspect_script(candidate, 'dlva-ai-context')
    if replay['errors'] or [p['code_sha256'] for p in replay['programs']] != list(BRIDGE_SELECTORS):
        raise ValueError('Assembled bridge differs from the two exact donor programs')
    return candidate, [{k: p[k] for k in ('first_line', 'last_line', 'code_sha256')} for p in selected]


def stage(source_root, donor, output):
    source_root, donor, output = source_root.resolve(), donor.resolve(), output.resolve()
    if output.exists() or output == source_root or source_root in output.parents or output == donor.parent or donor.parent in output.parents:
        raise ValueError('Output must be NEW and outside the native source/donor trees')
    inputs = {}
    for name in ('data/export_descr_character_traits.txt', 'data/export_descr_buildings.txt',
                 'data/text/export_VnVs.txt'):
        inputs[name] = (source_root / name).read_bytes()
    donor_raw = donor.read_bytes()
    if digest(inputs['data/export_descr_character_traits.txt']) != TRAITS_SHA:
        raise ValueError('Native trait source changed; avoid duplicate or stale repair')
    candidate, changes = repair_references(inputs['data/export_descr_character_traits.txt'], PAIRS, TRIGGER_REFERENCES)
    bridge, provenance = ai_context_script(donor_raw)
    selection = {'triggers': sorted(TRIGGER_REFERENCES), 'traits': []}
    context = [decode(inputs[name])[0] for name in ('data/text/export_VnVs.txt', 'data/export_descr_buildings.txt')]
    before = audit(decode(inputs['data/export_descr_character_traits.txt'])[0], *context, selection)
    after = audit(decode(candidate)[0], *context, selection)
    if before['missing']['traits'] != sorted(PAIRS) or not after['source_reference_closure_verified']:
        raise ValueError('Selected reference closure differs from reviewed scope')
    consumers = [line.strip() for line in context[1].splitlines()
                 if re.search(r'\brequires\s+event_counter\s+is_the_ai\s+[01]\b', active_code(line))]
    if not consumers:
        raise ValueError('No current native building consumers for the restored bridge')
    # All fallible source checks finish before creating the separate output tree.
    output.mkdir(parents=True)
    trait_target = output / 'native-candidate/data/export_descr_character_traits.txt'
    trait_target.parent.mkdir(parents=True)
    trait_target.write_bytes(candidate)
    bridge_target = output / 'native-script/campaign_script.native-candidate.txt'
    bridge_target.parent.mkdir()
    bridge_target.write_bytes(bridge)
    patch = ''.join(difflib.unified_diff(decode(inputs['data/export_descr_character_traits.txt'])[0].splitlines(True),
                  decode(candidate)[0].splitlines(True), fromfile='a/data/export_descr_character_traits.txt',
                  tofile='b/data/export_descr_character_traits.txt'))
    (output / 'NATIVE-TRAIT-REFERENCES.patch').write_bytes(patch.encode('utf-8'))
    receipt = {
        'implemented_native_candidates': ['royal-family-literal-trait-references', 'player-AI-building-context-bridge'],
        'traits_before_sha256': TRAITS_SHA, 'traits_after_sha256': digest(candidate),
        'literal_reference_changes': changes, 'changed_trigger_count': len(changes),
        'changed_raw_byte_count': sum(a != b for a, b in zip(inputs['data/export_descr_character_traits.txt'], candidate)),
        'native_trait_definitions_preserved': True, 'trait_identity_renames': False,
        'before_reference_audit': before, 'after_reference_audit': after,
        'bridge_sha256': digest(bridge), 'bridge_programs': provenance,
        'bridge_event_counter': 'is_the_ai', 'building_consumer_lines': len(consumers),
        'input_hashes': {k: digest(v) for k, v in inputs.items()}, 'donor_sha256': digest(donor_raw),
        'native_loader_binding_created': False, 'native_execution_performed': False,
        'integrator_admission': 'pending', 'detailed_source_payload_private': True,
        'limits': ['Exact-reference repair, not proof of native case sensitivity or ancestry initialization.',
                   'Native event ordering, per-faction building evaluation and save/reload need exact-stage observation.',
                   'No seasonal/calendar producer, geography, faction registry, AI personality or original five-line loyalty behavior change.'],
    }
    (output / 'IMPLEMENTATION-RECEIPT.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', required=True, type=Path)
    parser.add_argument('--donor', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        result = stage(args.source_root, args.donor, args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({key: result[key] for key in ('changed_trigger_count', 'changed_raw_byte_count',
                     'building_consumer_lines', 'traits_after_sha256', 'native_execution_performed')}))


if __name__ == '__main__':
    main()
