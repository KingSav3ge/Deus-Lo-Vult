"""Stage selected BB native triggers and GR pure inflation functions privately.

No native loader, API registration, source/library writes or donor execution.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

from absorb_campaign_features import active_code, decode, encode, read_bundle
from audit_native_trait_closure import audit, blocks

TRAIT_BASES = {
    '58a062babf2c567ed4bf165b2366d3f7aaf32fb4a739fb11012bc6fcc69f4b15',
    '44c574867fef0627223787bece3ff0bfb9e89b1c4b87da8521b7c8265b7034c1',
}
BB_SHA = '9069fa33a39bd9a97dd523ddd7455d66fbeffb2fb59b26fe81671182596bc8e6'
GR_SHA = '978df5c41e548f7f184c6aff616f0f6d635725626c7d3764758264ba54bbce3a'
CLEANUP = {'AI_General_Command_Adopted': 'AI_General_Command',
           'AI_General_Authority_Adopted': 'AI_General_Authority'}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def donor_blocks(raw):
    """Keep duplicate donor blocks visible; only unique selected blocks may port."""
    text, _ = decode(raw)
    lines = text.splitlines(True)
    starts = []
    for index, line in enumerate(lines):
        match = re.fullmatch(r'(Trait|Trigger)\s+(\S+)', active_code(line))
        if match:
            starts.append((index, match[1], match[2]))
    groups = {'Trait': {}, 'Trigger': {}}
    for n, (index, kind, name) in enumerate(starts):
        end = starts[n+1][0] if n+1 < len(starts) else len(lines)
        groups[kind].setdefault(name, []).append(''.join(lines[index:end]))
    return groups


def add_bb_cleanup(native, donor):
    if sha(native) not in TRAIT_BASES or sha(donor) != BB_SHA:
        raise ValueError('Unexpected native or BB preimage; review instead of stacking')
    text, encoding = decode(native)
    if encode(text, encoding) != native:
        raise ValueError('Native encoding cannot round-trip')
    current, source = blocks(text), donor_blocks(donor)
    selected = []
    for name, trait in CLEANUP.items():
        if name in current['Trigger'] or trait not in current['Trait']:
            raise ValueError('Cleanup already exists or target trait missing')
        if any(re.search(r'\bAffects\s+' + re.escape(trait) + r'\s+-\d+', p['code'])
               for p in current['Trigger'].values()):
            raise ValueError('An existing negative writer requires behavior reconciliation')
        candidates = source['Trigger'].get(name, [])
        if len(candidates) != 1:
            raise ValueError('Selected BB trigger missing or duplicated')
        code = '\n'.join(filter(None, (active_code(line) for line in candidates[0].splitlines())))
        expected = (f'Trigger {name}\nWhenToTest CharacterTurnEnd\nCondition '
                    + (f'Trait {trait} > 0\nand CharacterIsLocal' if trait.endswith('Command') else
                       f'CharacterIsLocal\nand Trait {trait} > 0')
                    + f'\nAffects {trait} -1 Chance 100')
        if code != expected:
            raise ValueError('BB cleanup semantics changed')
        selected.append(candidates[0])
    result = encode(text + '\r\n; DLVA selected BB cleanup: source-pinned, no existing trigger replacement\r\n'
                    + '\r\n'.join(selected), encoding)
    parsed = blocks(decode(result)[0])
    if parsed['Trait'] != current['Trait']:
        raise ValueError('Native trait definitions changed')
    for name in current['Trigger']:
        # Appending after the last block adds only separators/comments to it.
        before = current['Trigger'][name]['code'].strip()
        after = parsed['Trigger'][name]['code'].strip()
        if before != after:
            raise ValueError('Existing trigger behavior changed: ' + name)
    if set(parsed['Trigger']) - set(current['Trigger']) != set(CLEANUP):
        raise ValueError('Unexpected added triggers')
    duplicates = {name: len(parts) for name, parts in source['Trigger'].items() if len(parts) > 1}
    return result, duplicates


def gr_calculation_fragment(raw):
    if sha(raw) != GR_SHA:
        raise ValueError('Unexpected GR inflation source')
    text, _ = decode(raw)
    fragments = []
    for name in ('bandPct', 'scaleCost'):
        # These two pinned functions contain no braces in comments/strings or
        # nested blocks. Exact expected tails avoid pretending to parse Squirrel.
        pattern = r'INF\.' + name + r' <- function\([^)]*\)\s*\{[^{}]*\};'
        matches = list(re.finditer(pattern, text))
        if len(matches) != 1:
            raise ValueError('Pinned pure-function shape changed: ' + name)
        fragments.append(matches[0].group().replace('INF.' + name, 'DLVA_GR_InflationCore.' + name, 1))
    result = ('// Inert calculation fragment; no loader, callbacks or price writes.\n'
              'local DLVA_GR_InflationCore = {};\n\n' + '\n\n'.join(fragments) + '\n').encode('utf-8')
    if any(token in result for token in (b'::game', b'events.on', b'persistent', b'require(')):
        raise ValueError('Pure calculation acquired an engine dependency')
    return result


def stage(source_root, trait_base, bundles, output):
    source_root, trait_base, bundles, output = [p.resolve() for p in (source_root, trait_base, bundles, output)]
    if output.exists() or any(output == p or p in output.parents for p in (source_root, bundles, trait_base.parent)):
        raise ValueError('Output must be new and outside input trees')
    native = trait_base.read_bytes()
    bb = read_bundle(bundles / 'character-dependencies.json')['bb436-export-descr-character-traits']
    gr = read_bundle(bundles / 'gr-script-sources.json')['gr-source-017']
    candidate, duplicates = add_bb_cleanup(native, bb)
    fragment = gr_calculation_fragment(gr)
    localization = (source_root / 'data/text/export_VnVs.txt').read_bytes()
    buildings = (source_root / 'data/export_descr_buildings.txt').read_bytes()
    closure = audit(decode(candidate)[0], decode(localization)[0], decode(buildings)[0],
                    {'triggers': list(CLEANUP), 'traits': []})
    if not closure['source_reference_closure_verified']:
        raise ValueError('BB cleanup reference closure incomplete')
    output.mkdir(parents=True)
    target = output / 'bb-native/data/export_descr_character_traits.txt'
    target.parent.mkdir(parents=True)
    target.write_bytes(candidate)
    (output / 'gr-treasury-inflation-core.native-fragment.nut.txt').write_bytes(fragment)
    result = {'trait_base_sha256': sha(native), 'native_result_sha256': sha(candidate),
              'bb_source_sha256': sha(bb), 'gr_source_sha256': sha(gr),
              'bb_added_triggers': list(CLEANUP), 'bb_selected_reference_audit': closure,
              'unselected_bb_duplicate_trigger_identities': duplicates,
              'gr_calculation_fragment_sha256': sha(fragment),
              'input_hashes': {str(trait_base): sha(native),
                  str(source_root / 'data/text/export_VnVs.txt'): sha(localization),
                  str(source_root / 'data/export_descr_buildings.txt'): sha(buildings)},
              'native_activation': False, 'native_runtime_observed': False,
              'GR_host_callbacks_price_writes_and_save_restore': 'not implemented; API qualification required',
              'donor_payload_private': True}
    (output / 'IMPLEMENTATION-RECEIPT.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-root', 'trait-base', 'bundles', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    try:
        result = stage(args.source_root, args.trait_base, args.bundles, args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({key: result[key] for key in ('native_result_sha256', 'bb_added_triggers', 'native_activation')}))
