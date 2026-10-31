"""Verify derived union design evidence; does not certify history or run native AI."""
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKET = Path('historical-registry/research/union-faction-design/personality-design-matrix')


def verify(root):
    receipt = json.loads((root / PACKET / 'receipt.json').read_text())
    rows = json.loads((root / PACKET / 'matrix.json').read_text())
    with (root / PACKET / 'matrix.csv').open(newline='') as stream:
        csv_rows = list(csv.DictReader(stream))
    errors = []

    def check(good, message):
        if not good:
            errors.append(message)

    for name, expected in receipt['input_files'].items():
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()):
            errors.append('Input outside root: ' + name)
            continue
        raw = path.read_bytes()
        check(len(raw) == expected['bytes'] and hashlib.sha256(raw).hexdigest() == expected['sha256'],
              'Changed evidence input: ' + name)
    check(len(rows) == len(csv_rows) == receipt['phase_rows'] == 16, 'Phase row count')
    check(len({r['row_id'] for r in rows}) == len(rows), 'Duplicate row IDs')
    check(len({r['proposal_key'] for r in rows}) == receipt['factions'] == 5, 'Faction count')
    registry = {r['id'] for r in json.loads((root / 'historical-registry/faction-registry.json').read_text())['records']}
    for row, exported in zip(rows, csv_rows):
        label = row['row_id']
        check(set(row) == set(exported), label + ': CSV columns')
        for key, value in row.items():
            if isinstance(value, list):
                check(json.loads(exported[key]) == value, label + ': CSV list ' + key)
            else:
                check(exported[key] == ('' if value is None else str(value)), label + ': CSV scalar ' + key)
        folder = root / row['evidence_packet']
        check(folder.resolve().is_relative_to(root.resolve()), label + ': Packet outside root')
        proposal = json.loads((folder / 'faction-proposal.json').read_text())
        claims = {c['claim_id']: c for c in json.loads((folder / 'claims.json').read_text())}
        sources = {s['source_id']: s for s in json.loads((folder / 'sources.json').read_text())}
        check(proposal['proposal_key'] == row['proposal_key'] and proposal['faction_display_name'] == row['faction_display_name'], label + ': Proposal identity')
        phases = proposal.get('dated_personality_rationale', proposal.get('dated_phases', []))
        phase = next((p for p in phases if p['phase'] == row['phase']), None)
        check(phase is not None, label + ': Missing source phase')
        if phase:
            check(row['collective_priorities'] == phase.get('priorities', phase.get('aims', [])), label + ': Changed priorities')
            check(row['phase_constraints'] == phase.get('constraints', []), label + ': Changed constraints')
            check(row['phase_qualification'] == phase.get('qualification', ''), label + ': Dropped qualification')
        check(row['historical_entity_id'] is None or row['historical_entity_id'] in registry, label + ': Historical ID')
        check(bool(row['claim_ids']) and set(row['claim_ids']) <= set(claims), label + ': Claim join')
        expected_sources = sorted({s for c in row['claim_ids'] if c in claims
                                   for s in claims[c].get('source_ids', [claims[c].get('source_id')])})
        check(expected_sources == row['source_ids'] and set(expected_sources) <= set(sources), label + ': Source join')
        check(row['source_urls'] == [sources[s]['url'] for s in expected_sources if s in sources], label + ': Source URLs')
        check(row['single_faction'] is True and row['design_status'] == 'interpretive_research_only', label + ': Design scope')
        for flag in ('automatic_ownership_assignment', 'numeric_profile_change', 'runtime_implemented'):
            check(row[flag] is False, label + ': Unsafe implementation claim ' + flag)
    return {'status': 'FAIL' if errors else 'PASS', 'factions': 5, 'phase_rows': len(rows),
            'fingerprinted_inputs': len(receipt['input_files']), 'errors': errors,
            'limits': 'Checks local evidence consistency only; no external quotation verification, historical certification or native execution.'}


if __name__ == '__main__':
    try:
        report = verify(ROOT)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        report = {'status': 'FAIL', 'errors': [str(exc)]}
    print(json.dumps(report, indent=2))
    sys.exit(report['status'] != 'PASS')
