"""Build and verify the current isolated native systems integration candidate."""
import argparse
import json
import shutil
from pathlib import Path
from integrate_reconciliation import build
from integrate_religions import register
from normalize_religion_shares import apply
from verify_systems_candidate import run


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ['baseline', 'donor', 'tengrism-reference', 'output']:
        parser.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    assets = Path(__file__).resolve().parents[1] / 'integration/reconciliation-v2/religion-art'
    build(args.baseline, args.donor, args.output)
    register(args.output, assets, args.tengrism_reference, args.donor)
    apply(args.output)
    shutil.copyfile(Path(__file__).with_name('verify_systems_candidate.py'), args.output / 'verify_candidate.py')
    result = run(args.output)
    (args.output / 'reports/native-candidate-validation.json').write_text(json.dumps(result, indent=2) + '\n')
    if result['status'] != 'PASS':
        raise SystemExit('Candidate verification failed')
