"""Run the exact in-memory empty-array probe without rewriting packet evidence."""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
PACKETS = (
    ('identity', 'burgundy-identity-review-v1', 'inputs', 'input_fingerprints_current',
     'ea51362ceab224f0817c75e0dd50f7f9aec75adf'),
    ('terms', 'burgundy-arras-1435-terms-v1', 'files', 'protected_inputs_keep_exact_fingerprints',
     'dbd334d250792cdf4dba6fa96ed160dd4eafc201'),
)


def load_checker(repo, folder):
    script = repo / 'historical-registry/research' / folder / 'verify.py'
    spec = importlib.util.spec_from_file_location('receipt_probe_' + folder.replace('-', '_'), script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def probe(checkers_root=REPO, repo=REPO):
    results, required = [], {}
    for label, folder, field, check, old_pin in PACKETS:
        module = load_checker(checkers_root, folder)
        root = module.ROOT
        original = module.verify(root=root, repo=repo)
        model = copy.deepcopy(module.load_model(root))
        for row in model['source-receipt'][field]:
            if row['path'] in required:
                assert required[row['path']] == row
            required[row['path']] = row
        original_count = len(model['source-receipt'][field])
        model['source-receipt'][field] = []
        with patch.object(module, 'load_model', return_value=model):
            omitted = module.verify(root=root, repo=repo)
        results.append({'packet': label, 'original_research_pin': old_pin,
            'checker_sha256': hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest(),
            'receipt_sha256': hashlib.sha256((root / 'source-receipt.json').read_bytes()).hexdigest(),
            'receipt_array': field, 'original_rows': original_count, 'original': original,
            'mutation': 'deepcopy(load_model); replace only receipt array with []',
            'empty_inventory': omitted, 'fingerprint_check': check})
    return {'checkers_root': str(checkers_root), 'protected_input_root': str(repo),
            'results': results, 'eight_unique_protected_inputs': list(required.values()),
            'source_or_receipt_files_modified': False, 'native_tested': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkers-root', type=Path, default=REPO)
    parser.add_argument('--repo', type=Path, default=REPO)
    parser.add_argument('--expect', choices=('vulnerable', 'fixed'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = probe(args.checkers_root.resolve(), args.repo.resolve())
    expected_status = 'PASS' if args.expect == 'vulnerable' else 'FAIL'
    expected_check = args.expect == 'vulnerable'
    result['expected_mode'] = args.expect
    matched = all(r['original']['status'] == 'PASS'
                  and r['empty_inventory']['status'] == expected_status
                  and r['empty_inventory']['checks'][r['fingerprint_check']] is expected_check
                  for r in result['results'])
    result['observed_expected_outcome'] = matched
    # Exclusive creation preserves original counterexamples instead of rewriting them.
    with args.output.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'expected_mode': args.expect, 'observed_expected_outcome': matched,
        'results': [{'packet': r['packet'], 'original': r['original']['status'],
                     'empty_inventory': r['empty_inventory']['status'],
                     'passed': r['empty_inventory']['checks_passed'],
                     'total': r['empty_inventory']['checks_total']} for r in result['results']]}, indent=2))
    raise SystemExit(not matched)
