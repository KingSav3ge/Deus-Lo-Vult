"""Reproduce the previously reviewed BB lifecycle delta; never install it.

Requires the existing DLVA absorb_campaign_features.py source inspector. This
utility pins exact donor bytes, stages an inert patch and receipt, and provides
no campaign loader or runtime activation. The result is an existing proposal
reproduced against readable local sources, not a new gameplay implementation.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re

from absorb_campaign_features import (
    PortError, decode, encode, inspect_script, repair_duplicate_declarations,
)

SOURCE_SHA256 = '7f0a8d7ae6e818b1a4c7e8dded37b2433835801f438678ef6c36f42874a5eac8'
RESULT_SHA256 = 'fe0c8489865bcb9cc6375ec31049493cd28e2c051f377e99d1f51b42b79f4f8a'
TARGET = 'campaign_script.txt'
GUARD = re.compile(r'(I_CompareCounter\s+\w+)hheir(\s+==\s+0)')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def correct_heir_guards(data):
    before = inspect_script(data, 'bb436')
    if before['errors']:
        raise PortError('Malformed monitor structure')
    wrong = [name for name in before['references']['counter_reads'] if name.endswith('hheir')]
    if len(wrong) != 27:
        raise PortError('Expected the 27 original heir guards')
    changed = []
    text, encoding = decode(data)
    for program in before['programs']:
        refs = set(program['references']['counter_reads']) & set(wrong)
        if not refs:
            continue
        if len(refs) != 1 or not re.match(r'monitor_event BecomesFactionheir\b', program['header']):
            raise PortError('Unexpected guard scope')
        old = refs.pop()
        new = old.replace('hheir', 'heir')
        if old in before['references']['counter_writes']:
            raise PortError('Do not rewrite a counter with a source-local producer')
        if new not in program['references']['counter_writes'] or new not in before['declarations']:
            raise PortError('Replacement must be declared and written by this same monitor')
        rewritten, count = GUARD.subn(r'\1heir\2', program['text'])
        if count != 1 or text.count(program['text']) != 1:
            raise PortError('Guard must select exactly one original program')
        text = text.replace(program['text'], rewritten, 1)
        changed.append({'line': program['first_line'], 'before': old, 'after': new,
                        'event': program['header']})
    if len(changed) != 27:
        raise PortError('Expected exactly 27 changed monitors')
    return encode(text, encoding), changed


def build(data):
    if sha(data) != SOURCE_SHA256:
        raise PortError('Donor hash mismatch; source is stale, changed, or already repaired')
    before = inspect_script(data, 'bb436')
    declared_first, declarations = repair_duplicate_declarations(data, 'bb436')
    result, guards = correct_heir_guards(declared_first)
    heir_first, _ = correct_heir_guards(data)
    other_order, _ = repair_duplicate_declarations(heir_first, 'bb436')
    if result != other_order or sha(result) != RESULT_SHA256:
        raise PortError('Composition differs from the existing reviewed proposal')
    after = inspect_script(result, 'bb436')
    if len(before['programs']) != 604 or len(after['programs']) != 604:
        raise PortError('Monitor count changed')
    if len(declarations['removed_declaration_lines']) != 188:
        raise PortError('Unexpected declaration delta')
    if set(before['declarations']) != set(after['declarations']):
        raise PortError('Declared identities changed')
    unchanged = sum(a['code_sha256'] == b['code_sha256'] for a, b in zip(before['programs'], after['programs']))
    if unchanged != 577:
        raise PortError('Unexpected program delta')
    for key in before['references']:
        if key != 'counter_reads' and before['references'][key] != after['references'][key]:
            raise PortError(f'Unexpected reference change: {key}')
    expected_reads = {n.replace('hheir', 'heir') if n.endswith('hheir') else n
                      for n in before['references']['counter_reads']}
    if expected_reads != set(after['references']['counter_reads']):
        raise PortError('Unexpected counter reads')
    receipt = {
        'qualification': 'existing_donor_reference_proposal_reproduced',
        'source_sha256': SOURCE_SHA256, 'result_sha256': RESULT_SHA256,
        'removed_redundant_declarations': 188, 'corrected_heir_guards': guards,
        'monitor_count': 604, 'unchanged_monitor_contents': unchanged,
        'both_composition_orders_identical': True,
        'declared_identities_preserved': True, 'other_reference_sets_preserved': True,
        'native_activation_allowed': False, 'runtime_tested': False,
        'integration_gates': [
            'Do not apply to canonical DLVA: it is a different source and has no selected BB campaign script.',
            'Requires dated faction/campaign adapter, one calendar owner and dependency review.',
            'No proof of callback ordering, persistent counter semantics or campaign playability.',
        ],
    }
    return result, receipt


def stage(source, output):
    source, output = source.resolve(), output.resolve()
    if output.exists() or source == output or source.is_relative_to(output):
        raise PortError('Output must be a new directory separate from the source')
    data = source.read_bytes()
    result, receipt = build(data)
    old_text, _ = decode(data)
    new_text, _ = decode(result)
    # Patch text is normalized for review. Byte replay is performed by build(),
    # which preserves the original unusual CRCRLF line endings and encoding.
    patch = ''.join(difflib.unified_diff(old_text.splitlines(True), new_text.splitlines(True),
                    fromfile='a/'+TARGET, tofile='b/'+TARGET)).encode('utf-8')
    output.mkdir(parents=True)
    (output/'bb-lifecycle-review.patch').write_bytes(patch)
    (output/'bb-lifecycle.reference-candidate.txt').write_bytes(result)
    receipt['review_patch_sha256'] = sha(patch)
    receipt['patch_role'] = 'human review; authoritative byte reproduction is pinned build()'
    receipt['candidate_role'] = 'inert exact-byte donor reference, outside native data and loaders'
    (output/'SOURCE-RECEIPT.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = stage(args.source, args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, f'Review rejected: {error}\n')
    print(json.dumps({k: result[k] for k in ['qualification','result_sha256','monitor_count','native_activation_allowed']}))


if __name__ == '__main__':
    main()
