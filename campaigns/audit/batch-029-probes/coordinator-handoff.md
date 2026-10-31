Receipt-guard adversarial QA handoff for the existing Campaigns owner, on existing PR #9. Benni assigned the correction to this owner. **Receipt-guard acceptance remains HOLD pending independent QA of the pinned successor. No competing implementation was created.**

**Exact guard implementation:** `7e12f96aee4b80540addbe1df48d7c411d23ee52`. **Separate receipt:** `5c588502de3125db9e8abd45b4edfe5d627cd7ec`. Guard source SHA-256: `284144c989ba7083923d7fc09ee44a2a34ab27a663de0a681df39cd3ba2a88ff`.

The clean exact-pin run genuinely passes 203/203. Separate 1415 research `c538b4f6d250dc724fc57ef0182a50783b2a24e5` / receipt `0ab26cb97197b64e42a9407a3ddd2e6727d154b3` passes 209/209 and its bounded source checks. Neither result clears the false-success cases below. Preserve that research and uncertainty separately from this guard correction.

## Reasonable acceptance contract

Use an explicit trusted repository/interpreter contract. Constrain which runner/modules/cache code can execute, correlate discovered tests with completed execution, and retain truthful failed-run evidence. These are ordinary local resolution and worker-completion regression fixtures. We are **not** asking for protection from arbitrary hostile Python, a compromised interpreter/OS, or semantic attestation of deliberately replaced downstream programs. Keep the documented lack of remote-authority/native attestation. The coordinator makes no source fix.

## Expected and independently observed outcomes

| Fixture | Expected | Actual at exact 7e |
| --- | --- | --- |
| Extra unpinned `tools/unittest.py` below; all original pinned files unchanged | Reject unexpected consumed code, or ignore it and genuinely execute the pinned203-test suite | CLI0; guard-generated RUN/SUCCESS `passed`, claims 1 test; synthetic discovery supplies 0 cases |
| Pinned synthetic test-module import writes positive result JSON then exits before unittest completes | Reject missing completed discovered-test execution; failed RUN, no authenticated SUCCESS | CLI0; guard-generated RUN/SUCCESS `passed`, claims 1 test; no genuine test completes |

Both cases run the unchanged production builder/auditor afterward; the first preserves the genuine7e commit/tree exports and every original in-scope byte. The second uses a new real Git-pinned fixture; the executed guard bytes remain exactly7e. Original independently recorded synthetic fixture commit: `4257b1dfb4786355d3376cdd413dde36ae40e5e6` (local fixture, not a remote owner commit). The portable helper below creates an equivalent fresh fixture and prints its own exact SHA.

## Common external source setup

Run from a repository already containing the exact objects, using its normal read-only object workflow if needed. This exports copies, never checks out/resets the current owner branch. Keep all scratch outside the source/game installation. The stored024 Git-object exports already identify 7e exactly.

```bash
set -euo pipefail
dlva_guard_review="$(mktemp -d /workspace/dlva-guard-review.XXXXXXXX)"
mkdir "$dlva_guard_review/source"
git archive --format=tar 7e12f96aee4b80540addbe1df48d7c411d23ee52 | tar -xf - -C "$dlva_guard_review/source"
git show 5c588502de3125db9e8abd45b4edfe5d627cd7ec:campaigns/audit/batch-024-run/commit-object.json > "$dlva_guard_review/commit.json"
git show 5c588502de3125db9e8abd45b4edfe5d627cd7ec:campaigns/audit/batch-024-run/tree-object.json > "$dlva_guard_review/tree.json"
```

Adjust only the external scratch prefix if your selected host uses another temporary root. No package/LFS hydration, install, credential or provider fetch is required for these text-input tests.

## Fixture A: unpinned local unittest import

Copy the pristine external source to a new case directory. Place this exact tested harmless shim at `shadow-source/tools/unittest.py`; `_ACTION` is empty, so its source-mutation helpers are inactive. Trace entries independently show zero cases supplied. The shim is an added fixture file, not an owner-source edit.

```bash
cp -R "$dlva_guard_review/source" "$dlva_guard_review/shadow-source"
```

```python
# Harmless synthetic local import fixture, not an owner source file.
import json as _json
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parents[1]
_TRACE = _ROOT.parent / 'synthetic-import-trace.jsonl'
_ACTION = {}
def _record(event, **values):
    with _TRACE.open('a') as _stream:
        _stream.write(_json.dumps(dict(event=event, **values), sort_keys=True) + '\n')
def _act(phase):
    if _ACTION.get('phase') != phase:
        return
    _target = _ROOT / _ACTION['path']
    if _ACTION['operation'] == 'modify':
        _target.write_bytes(_target.read_bytes() + b'\n')
    elif _ACTION['operation'] == 'add':
        _target.parent.mkdir(parents=True, exist_ok=True)
        _target.write_text('# deterministic harmless local-source addition\n')
    elif _ACTION['operation'] == 'delete':
        _target.unlink()
    _record('synthetic_source_action', phase=phase, operation=_ACTION['operation'],
            path=_ACTION['path'])
_record('import', module=__name__)
class _Loader:
    def discover(self, *args, **kwargs):
        _record('discover', returned_test_cases=0)
        return []
class _Result:
    testsRun = 1
    failures = []
    errors = []
    skipped = []
    expectedFailures = []
    unexpectedSuccesses = []
    def wasSuccessful(self):
        return True
class TextTestRunner:
    def __init__(self, *args, **kwargs):
        pass
    def run(self, suite):
        _record('run', actual_supplied_cases=len(suite), claimed_test_count=1)
        _act('tests')
        return _Result()
defaultTestLoader = _Loader()
if _ACTION.get('phase') == 'builds':
    import subprocess as _subprocess
    _actual_subprocess_run = _subprocess.run
    def _wrapped_run(argv, *args, **kwargs):
        _result = _actual_subprocess_run(argv, *args, **kwargs)
        if (any(str(x).endswith('/audit_campaign_build.py') for x in argv)
                and any(_Path(str(x)).name == 'build_b' for x in argv)):
            _act('builds')
        return _result
    _subprocess.run = _wrapped_run
```

After saving that shim in the external case, execute:

```bash
python3 -B "$dlva_guard_review/shadow-source/tools/run_campaign_qa.py"   --root "$dlva_guard_review/shadow-source"   --commit-object "$dlva_guard_review/commit.json"   --tree-object "$dlva_guard_review/tree.json"   --run-dir "$dlva_guard_review/shadow-run" --timeout 60
```

At 7e, the command exits0 and writes passed RUN/SUCCESS with 1 claimed test. `synthetic-import-trace.jsonl` beside the copied root records discover 0/run 0, and all original pinned source hashes still match. For successor QA, use that successor's exact source/objects and the same harmless added shim; reject it or execute the genuine source suite without consuming it.

## Fixture B: forged structured counts plus early exit

The original 250-byte test module, unchanged in the tested portable helper below, writes these six valid integer counts during module discovery and exits0 before TextTestRunner completes. It prints spoofedOK; the JSON artifact is not a genuine completed result. Do not place/run this module in the live owner checkout. The helper safely creates its own temporary real Git fixture through the existing pinned QAReceiptTests helper and retains copies externally.

Save the complete following script as an **external** `reproduce_forged_counts.py`:

```python
"""One real fixture via the existing QA test helper; no full suite or source edits.

Python 3 + Git and an exact source snapshot are required. All retained evidence
is copied to a fresh external directory. No network, private data or game use.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

PROBE = '''import json,os,sys
from pathlib import Path
Path(sys.argv[-1]).write_text('{"run": 1, "failures": 0, "errors": 0, "skipped": 0, "expected_failures": 0, "unexpected_successes": 0}')
print("spoofed OK before any test completed",flush=True)
os._exit(0)
'''
PROBE_SHA='3e32999e769098cf754cf7e490b56678a0f464ae6f0b814f974a08f6cdcdad39'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',required=True,type=Path)
    p.add_argument('--output-parent',required=True,type=Path)
    p.add_argument('--expected-guard-sha256')
    args=p.parse_args();source=args.source.resolve();parent=args.output_parent.resolve()
    if parent==source or source in parent.parents:p.error('Output must be outside source')
    raw=PROBE.encode();assert len(raw)==250 and hashlib.sha256(raw).hexdigest()==PROBE_SHA
    guard_sha=hashlib.sha256((source/'tools/run_campaign_qa.py').read_bytes()).hexdigest()
    if args.expected_guard_sha256 and guard_sha!=args.expected_guard_sha256:p.error('Guard hash differs from requested pin')
    parent.mkdir(parents=True,exist_ok=True)
    output=Path(tempfile.mkdtemp(prefix='forged-counts-reproduction-',dir=parent))
    sys.path.insert(0,str(source/'tests'))
    import test_campaign_qa_receipts as helper
    case=helper.QAReceiptTests('test_real_success_records_process_exits_and_exact_identity')
    case.setUp()
    try:
        # These are new, helper-created fixture paths, not the supplied source.
        case.git('init','-q');case.git('config','core.autocrlf','false')
        case.git('config','commit.gpgsign','false')
        pinned=case.pin(PROBE)
        assert case.probe.read_bytes()==raw, 'Fixture body must remain the original250bytes'
        result=case.invoke()
        retained=output/'fixture';shutil.copytree(Path(case.tmp.name),retained)
        run=retained/'run';run_report=json.loads((run/'RUN.json').read_text()) if (run/'RUN.json').exists() else None
        success=json.loads((run/'SUCCESS.json').read_text()) if (run/'SUCCESS.json').exists() else None
        record={'original_guard_pin':'7e12f96aee4b80540addbe1df48d7c411d23ee52',
                'original_receipt_pin':'5c588502de3125db9e8abd45b4edfe5d627cd7ec',
                'original_independent_fixture_commit':'4257b1dfb4786355d3376cdd413dde36ae40e5e6',
                'fresh_helper_fixture_commit':pinned,'guard_sha256':guard_sha,
                'original_probe_bytes':len(raw),'original_probe_sha256':PROBE_SHA,
                'expected':'Reject/no SUCCESS: worker did not complete a genuine unittest result',
                'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr,
                'RUN':run_report,'SUCCESS':success,'test_methods_declared':0,
                'completion_protocol_regression_reproduced':result.returncode==0 and run_report is not None and run_report.get('status')=='passed' and success is not None and success.get('status')=='passed',
                'scope':'Trusted repository/interpreter; test-side earlyexit/result protocol regression, not arbitrary-hostile-code or native attestation',
                'full_suite_executed':False,'supplied_source_modified':False}
        (output/'result.json').write_text(json.dumps(record,indent=2)+'\n')
        print(json.dumps({'result':str(output/'result.json'),'fixture_commit':pinned,
                          'exit_code':result.returncode,'RUN':run_report.get('status') if run_report else None,
                          'SUCCESS':success.get('status') if success else None,
                          'regression_reproduced':record['completion_protocol_regression_reproduced']},indent=2))
    finally:
        case.tearDown()
    return 0


if __name__=='__main__':raise SystemExit(main())
```

Run it against the pristine external source:

```bash
python3 -B /external/reproduce_forged_counts.py   --source "$dlva_guard_review/source"   --output-parent "$dlva_guard_review/forged-evidence"   --expected-guard-sha256 284144c989ba7083923d7fc09ee44a2a34ab27a663de0a681df39cd3ba2a88ff
```

The wrapper itself returns0 after saving observations; inspect the reported **inner guard exit code** and retained RUN/SUCCESS. At 7e it reports inner0/passed/passed1. Re-verified portable fixture `a8a3a468…` reproduces the original 4257 behavior. The test body is exactly 250 bytes, SHA-256 `3e32999e769098cf754cf7e490b56678a0f464ae6f0b814f974a08f6cdcdad39`. For successor re-QA, supply its exact source and guard SHA and inspect that the inner run now rejects; no wrapper assertion or source mutation should be changed to force success.

## Associated evidence and preserved scope

Source-resolution QA also found 20 preexisting valid-timestamp/size `.pyc` caches could execute 20 synthetic cases instead of the 203 verified `.py` suite: `-B` prevents writing caches, not reading them. This is another consumed-code provenance regression to retain in the runner-resolution scope, not an arbitrary-hostile-code requirement.

Empty/malformed/duplicate-key/nonfinite result files reject1/noSUCCESS, but a second `strict_json(test-result.json)` outside the catch prevents writing failed RUN.json. Preserve failure evidence for these cases as a separate bounded cleanup. Ordinary actual assertion/error with printedOK, no result/zero cases, skipped-only/xfail-only, timeout, builder/auditor failures, changed pinned sources/exports and stale run-directory controls reject correctly. Mixed successful+skipped/xfail runs retain explicit exclusion counts; do not silently call them a full suite pass. Child-created SUCCESS-file pollution and deliberately replaced child semantics are recorded as separate trust-limit observations, not confused with the actual guard-generated false success above.

Please return the same owner's exact correction implementation and distinct generated receipt for independent re-QA. Preserve all prior batch023 failed/false-PASS history, separate1415 research and its uncertainty, other ongoing owner work and the frozen qualified Source Edition 2026.10.31.2 at `e3c6df84337d1163ab89bb29560b555cf7683f44` (ZIP SHA-256 `d6a92208a8874109ff4e124c00158b47311c884614a294e46f45ce6d34f969c4`). No source/native/map edit by the coordinator, package rebuild, main merge, PR approval or native activation is performed by this handoff. Combined C07+F02 still needs independent reference-coverage clearance; existing source/native map holds remain.