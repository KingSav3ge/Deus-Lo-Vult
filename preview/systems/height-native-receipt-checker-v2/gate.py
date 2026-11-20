"""Run offline Stuttgart receipt checks under the current native qualification hold."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from types import ModuleType


V1_PATH = Path(__file__).resolve().parent.parent / 'height-native-receipt-checker-v1/checker.py'
V1_SHA256 = '4a04105f8f0f6b0c25f6adc6fb7094230a00f53db68701f32de07c75074479da'
RUN_EVIDENCE = ('process_sha256', 'active_vm_sha256', 'trace_sha256', 'closed_receipt_sha256')


class Hold(ValueError):
    pass


def load_checker():
    with V1_PATH.open('rb') as stream:
        body = stream.read(128 * 1024 + 1)
    if sha256(body).hexdigest() != V1_SHA256:
        raise Hold('CHECKER_V1_BYTES_MISMATCH')
    checker = ModuleType('height_receipt_checker_v1')
    checker.__file__ = str(V1_PATH)
    exec(compile(body, checker.__file__, 'exec'), checker.__dict__)
    return checker


def unique_phase_evidence(runs):
    phases = {}
    for run in runs:
        phase = run['phase']
        # Immutable context/input hashes and cache contents may agree across runs.
        digests = [run[field] for field in RUN_EVIDENCE]
        digests.append(run['cache']['route_receipt_sha256'])
        for digest in digests:
            prior = phases.setdefault(digest, phase)
            if prior != phase:
                raise Hold('CROSS_PHASE_EVIDENCE_REUSED')


def assess(checker, refs, plan, map_pin, capture, capture_pin, review, synthetic=False):
    if not synthetic:
        raise Hold('NATIVE_MEASUREMENT_METHOD_UNQUALIFIED')
    result = checker.assess(refs, plan, map_pin, capture, capture_pin, review, synthetic=True)
    unique_phase_evidence(capture['runs'])
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('map-sites', 'map-sha256', 'capture', 'capture-sha256', 'review', 'review-sha256'):
        parser.add_argument('--' + name)
    parser.add_argument('--synthetic', action='store_true')
    args = parser.parse_args(argv)
    try:
        if not args.synthetic:
            raise Hold('NATIVE_MEASUREMENT_METHOD_UNQUALIFIED')
        checker = load_checker()
        refs = checker.load_references()
        plan, capture, review = [
            checker.document(checker.pinned_bytes(path, pin), refs[0]) for path, pin in (
                (args.map_sites, args.map_sha256), (args.capture, args.capture_sha256),
                (args.review, args.review_sha256),
            )
        ]
        outcome = assess(checker, refs, plan, args.map_sha256, capture,
                         args.capture_sha256, review, synthetic=True)
    except (ValueError, OSError, RecursionError) as exc:
        outcome = {'status': 'HOLD', 'native': 'NOT_RUN', 'execution_authorized': False,
                   'reason': str(exc) if isinstance(exc, ValueError) else type(exc).__name__}
    print(json.dumps(outcome, sort_keys=True))
    return 2 if outcome['status'] == 'HOLD' else 0


if __name__ == '__main__':
    raise SystemExit(main())
