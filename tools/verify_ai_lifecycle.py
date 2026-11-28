"""Verify current AI lifecycle evidence against fresh read-only source observations.

Git and native execution are not needed. The caller-selected baseline remains a
collection label; exact source and parser fingerprints establish what was read.
The original owner's historical audit is deliberately outside this active gate.
"""
import argparse
import csv
import io
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'Ascendance_AI'))
from audit_lifecycle import DEPENDENCIES, audit
from prepare_faction_status_experiment import plain_path

EVIDENCE = Path('Ascendance_AI/audits/lifecycle-current')


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('Duplicate evidence key: ' + key)
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError('Non-finite JSON evidence value: ' + value)


def canonical_json(value):
    # Preserve scalar types: Python equality alone equates True with 1 and 1.0.
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      allow_nan=False, separators=(',', ':'))


def serialized_actors(actors):
    """Recreate the owner's exact typed cells, field order and CSV dialect."""
    if not isinstance(actors, list) or not actors:
        raise ValueError('Current lifecycle evidence must contain actor records')
    if not all(isinstance(actor, dict) for actor in actors):
        raise ValueError('Every lifecycle actor must be an object')
    fields = list(actors[0])
    if not fields or any(set(actor) != set(fields) for actor in actors):
        raise ValueError('Lifecycle actor fields are missing or inconsistent')
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    for actor in actors:
        writer.writerow({key: json.dumps(value, ensure_ascii=False)
                         if isinstance(value, (dict, list)) else value
                         for key, value in actor.items()})
    return stream.getvalue().encode('utf-8')


def verify(root=ROOT, *, evidence_input_root=None):
    checks, details = {}, {}

    def check(name, good, detail=None):
        checks[name] = bool(good)
        if detail is not None:
            details[name] = detail

    try:
        root = plain_path(root)
        saved = json.loads(plain_path(root / EVIDENCE / 'audit.json').read_bytes(),
                           object_pairs_hook=unique_object, parse_constant=reject_constant)
        if not isinstance(saved, dict):
            raise ValueError('Current lifecycle audit must be an object')
        baseline = saved.get('baseline_commit')
        valid_baseline = isinstance(baseline, str) and re.fullmatch('[0-9a-f]{40}', baseline) is not None
        check('baseline_is_full_lowercase_commit_sha', valid_baseline)
        check('saved_native_limits_remain_explicit',
              all(saved.get(key) is False for key in
                  ('native_cause_inferred', 'native_tested', 'runtime_verified'))
              and saved.get('hypotheses') == [])
        if valid_baseline:
            audit_root = root
            if evidence_input_root is not None:
                audit_root = plain_path(evidence_input_root)
                for name in DEPENDENCIES:
                    if (plain_path(ROOT / name).read_bytes()
                            != plain_path(audit_root / name).read_bytes()):
                        raise ValueError('Replay parser does not match the input cohort: ' + name)
            fresh = audit(audit_root, baseline)
            check('fresh_source_audit_passes', fresh.get('status') == 'PASS',
                  {key: fresh.get('details', {}).get(key)
                   for key, value in fresh.get('checks', {}).items() if not value})
            check('saved_report_matches_fresh_source_audit', canonical_json(saved) == canonical_json(fresh))
            check('fresh_native_limits_remain_explicit',
                  all(fresh.get(key) is False for key in
                      ('native_cause_inferred', 'native_tested', 'runtime_verified'))
                  and fresh.get('hypotheses') == [])
        else:
            check('fresh_source_audit_passes', False, 'A valid saved collection SHA is required before auditing')
            check('saved_report_matches_fresh_source_audit', False)
        expected = serialized_actors(saved.get('actors'))
        received = plain_path(root / EVIDENCE / 'actors.csv').read_bytes()
        check('actor_csv_matches_saved_typed_records_and_field_order', received == expected)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, csv.Error) as error:
        check('current_lifecycle_evidence_is_readable', False, str(error))
    return {'status': 'PASS' if checks and all(checks.values()) else 'FAIL',
            'checks': checks, 'details': details,
            'native_tested': False, 'runtime_verified': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--evidence-input-root', type=Path,
                        help='root containing the exact collection inputs and parser files for the saved report')
    args = parser.parse_args()
    result = verify(args.root, evidence_input_root=args.evidence_input_root)
    print(json.dumps(result, indent=2))
    raise SystemExit(result['status'] != 'PASS')
