"""Retain the observed 1180 trait removals when admitting mandatory base traits.

This is an offline, one-file amendment to the required base layer. It neither
installs a mod nor activates context, seasonal scripts, calendar or persistence.
Only the three reviewed byte identities are supported; new inputs need review.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

REVIEW_MAIN = '4775755c619785198c7e727b5dd943c3b48de4da'
BASE_SHA = '58a062babf2c567ed4bf165b2366d3f7aaf32fb4a739fb11012bc6fcc69f4b15'
PROFILE_SHA = '3ded527b79edd2f0a27914ec9c2176fb6a022a35fba0e57b8eeb53b37c99aeaf'
CORE_SHA = '6fba07776e5e5bc511999849a3d41ebba7fd85467dfd1646b128ac970146dcc7'
RESULT_SHA = '30d975e429f7c1d2c60b47df05b9b66bf54dc514a5617984641eaf3b7a774bb5'
TRAITS = 'native-candidate/data/export_descr_character_traits.txt'
REQUIRED = ('dlv_royal_references', 'dlv_player_ai_context', 'bb_player_bonus_cleanup',
            'ku_diplomat_language_practice', 'roc_fortification_loyalty',
            'dlv_title_ancillaries', 'dlv_education')
EDUCATION = ('Graduation_Day', 'Become_Student', 'Student_Trigger_m', 'Student_Trigger_g',
             'Student_Trigger1', 'Student_Trigger2', 'No_Education_1', 'No_Education_2',
             'No_Education_2a', 'No_Education_3', 'No_Education_3a', 'No_Education_Penalties_1',
             'No_Education_Penalties_2', 'No_Education_Penalties_3', 'No_Education_Penalties_4')
REMOVED = ('ItsWinterNow', 'ItsSummerNow', 'heretic_egypt1')
# Baseline ranges, not donor program bodies. Both must reconstruct the exact
# published observed-profile source before they may amend the required core.
REMOVALS = ((409893, 857, 'b58ea13fc259c8d54f10121e08f4c5472961afaebd274ce4da6a8f2de9d0c4e2'),
            (1078875, 333, '765e1a695ebd6a04bc2e2d3dd0ab0771b47c31e54980af61505cd89a21704627'))
OUTPUTS = {
    TRAITS: (1080873, CORE_SHA),
    'native-candidate/data/export_descr_ancillaries.txt':
        (938257, '20669b5898383ca3fa78c6da8669311a93898c111e9f90e967c60dc849a6179d'),
    'native-fragments/player-ai-context.native-candidate.txt':
        (233, 'e1e854e593fc86aabd5d4a5e00684d2822fc85f160959c509c82866a5a969246')}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def read_receipt(raw):
    value = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_object)
    require(type(value) is dict, 'Base receipt must be an object')
    require(value.get('schema') == 'dlva-base-mod-systems/1', 'Required base-layer receipt is missing')
    require(value.get('core_features') == list(REQUIRED), 'All seven base groups are mandatory')
    require(value.get('core_has_player_toggles') is False, 'Core player toggles are forbidden')
    optional = value.get('optional_features')
    require(type(optional) is dict and not set(optional).intersection(REQUIRED),
            'Required systems cannot appear as optional features')
    require(value.get('native_activation') is False, 'Source-only base receipt required')
    require(value.get('native_loader_binding_created') is False, 'Loader activation is outside this amendment')
    outputs = value.get('outputs')
    require(type(outputs) is dict and set(outputs) == set(OUTPUTS), 'Complete required base output declaration is missing')
    for name, (size, expected) in OUTPUTS.items():
        require(outputs[name] == {'bytes': size, 'sha256': expected}, 'Changed base payload declaration: ' + name)
    return value


def programs(raw):
    headers = list(re.finditer(rb'(?m)^[ \t]*(Trait|Trigger)[ \t]+([^ \t\r\n;]+)[ \t]*(?:;[^\r\n]*)?\r?$', raw))
    result = {}
    for index, match in enumerate(headers):
        if match[1] != b'Trigger':
            continue
        name = match[2].decode('ascii')
        require(name not in result, 'Duplicate trait trigger: ' + name)
        end = headers[index + 1].start() if index + 1 < len(headers) else len(raw)
        result[name] = raw[match.start():end]
    return result


def compose(baseline, observed, required):
    for name, raw, expected in [('baseline', baseline, BASE_SHA), ('observed profile', observed, PROFILE_SHA),
                                ('required core', required, CORE_SHA)]:
        require(sha(raw) == expected, 'Changed ' + name + '; review and re-pin instead of overwriting')
    reconstructed = baseline
    snippets = []
    for offset, length, expected in REMOVALS:
        raw = baseline[offset:offset + length]
        require(sha(raw) == expected, 'Baseline removal preimage differs')
        require(reconstructed.count(raw) == 1, 'Ambiguous baseline removal')
        reconstructed = reconstructed.replace(raw, b'', 1)
        snippets.append(raw)
    require(reconstructed == observed, 'Removals do not reproduce the selected observed profile')
    result = required
    for raw in snippets:
        require(result.count(raw) == 1, 'Mandatory core conflicts with an observed removal')
        result = result.replace(raw, b'', 1)
    before, after = programs(required), programs(result)
    require(set(before) - set(after) == set(REMOVED) and not set(after) - set(before),
            'Unexpected trigger identity change')
    require(all(name in after and before[name] == after[name] for name in EDUCATION),
            'Required education programs changed')
    require(sha(result) == RESULT_SHA, 'Compatibility postimage differs')
    return result, {'removed_trigger_ids': list(REMOVED), 'removal_ranges': len(REMOVALS),
                    'removed_bytes': len(required) - len(result),
                    'education_programs_byte_exact': list(EDUCATION),
                    'trait_trigger_identities_before': len(before),
                    'trait_trigger_identities_after': len(after)}


def verify_written(path, expected, label):
    actual = path.read_bytes()
    require(len(actual) == len(expected) and sha(actual) == sha(expected),
            label + ' readback size/hash mismatch; partial output retained')
    return actual


def build(baseline_path, observed_path, required_path, receipt_path, output):
    inputs = [Path(p).resolve(strict=True) for p in
              [baseline_path, observed_path, required_path, receipt_path]]
    output = Path(output).resolve()
    protected = [p.parent for p in inputs] + [inputs[0].parent.parent, Path(__file__).resolve().parent]
    require(not output.exists() and not any(output == p or p in output.parents for p in protected),
            'Output must be new and outside the input/tool directories')
    initial = {p: p.read_bytes() for p in inputs}
    read_receipt(initial[inputs[3]])
    result, evidence = compose(*(initial[p] for p in inputs[:3]))
    require(all(p.read_bytes() == raw for p, raw in initial.items()), 'Input changed during composition')
    report = {'schema': 'dlva-required-traits-1180-compatibility/1', 'review_main': REVIEW_MAIN,
              'scope': 'one-file amendment; not a complete required base layer or runtime build',
              'source_inputs': {str(p): {'bytes': len(raw), 'sha256': sha(raw)} for p, raw in initial.items()},
              'core_features': list(REQUIRED), 'core_has_player_toggles': False,
              'retained_observed_removals': evidence,
              'outputs': {TRAITS: {'bytes': len(result), 'sha256': sha(result)}},
              'other_required_base_payloads_must_be_retained': [name for name in OUTPUTS if name != TRAITS],
              'native_activation': False, 'native_runtime_tests': 'not_run',
              'held_gates': ['actual writer/consumer and context binding', 'final title geography/faction/images',
                             'native education and aging', 'calendar activation', 'save/reload'],
              'prior_native_observations_transfer': False}
    output.mkdir(parents=True)
    target = output / TRAITS
    target.parent.mkdir(parents=True)
    target.write_bytes(result)
    emitted = verify_written(target, result, 'Trait payload')
    report['outputs'][TRAITS] = {'bytes': len(emitted), 'sha256': sha(emitted)}
    report['payload_readback_verified'] = True
    report['receipt_readback_required'] = True
    serialized = (json.dumps(report, indent=2) + '\n').encode('utf-8')
    pending = output / 'TRAIT-COMPATIBILITY-RECEIPT.pending.json'
    receipt = output / 'TRAIT-COMPATIBILITY-RECEIPT.json'
    pending.write_bytes(serialized)
    verify_written(pending, serialized, 'Pending receipt')
    # Recheck the payload after receipt I/O, then publish the checked receipt.
    verify_written(target, result, 'Trait payload')
    pending.rename(receipt)
    try:
        verify_written(receipt, serialized, 'Final receipt')
        verify_written(target, result, 'Trait payload')
    except (OSError, ValueError):
        # Keep evidence, but do not leave the success-receipt filename behind.
        if receipt.exists():
            receipt.rename(output / 'FAILED-TRAIT-COMPATIBILITY-RECEIPT.json')
        raise
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['baseline', 'observed', 'required', 'base-receipt', 'output']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        result = build(args.baseline, args.observed, args.required, args.base_receipt, args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'output_sha256': result['outputs'][TRAITS]['sha256'],
                      'removed_triggers': list(REMOVED), 'native_activation': False}))


if __name__ == '__main__':
    main()
