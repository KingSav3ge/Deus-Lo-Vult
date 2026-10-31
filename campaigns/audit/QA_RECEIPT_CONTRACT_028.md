# Receipt correction 028: supported execution contract

Independent QA reported two false-success paths in guard024: an unpinned
`tools/unittest.py` could replace unittest, and a synthetic pinned test could
write positive result JSON then exit before running the tests. Independent
clearance remains pending; earlier receipts and research pins remain history,
not retroactively requalified by this correction.

The owner reproduced both paths with equivalent local Git fixtures before
editing: both exited0 and emitted SUCCESS.json claiming one passing test. Exact
coordinator snippets were absent from the available eight PR comments/merged
timeline; cross-thread Personal Context returned unavailable. The owner requested
them in PR9 comment6540185153. These probes are labelled owner-equivalent rather
than exact coordinator replay. Their source, pins, actual reports and outcomes
are retained separately as known false successes.

## Entry and module resolution

Use a trusted POSIX host and Python3 interpreter/standard library:

```sh
python -I -S -B tools/run_campaign_qa.py --root . \
  --commit-object /tmp/commit.json --tree-object /tmp/tree.json \
  --run-dir /tmp/new-campaign-qa-run
```

`-I` omits the current/script directory and ignores PYTHON* path settings;
`-S` disables site initialization. Legacy script invocation reexecutes with those
flags before importing ordinary runner dependencies, but cannot undo a hostile
startup hook that ran before the script. The canonical invocation above avoids
that exposure. No optimized execution is accepted. The current pipe transport
supports POSIX only and fails closed elsewhere; Windows execution is not claimed.

All worker/build/audit processes use the isolated flags. The actual runner must
be the pinned root file, and source inventory/hash checks still run before and
after execution. unittest must originate in the interpreter's standard library.
Test imports append the flat pinned test directory after the standard library;
a finder rejects normal repository imports outside the pinned campaign-test
inventory. Explicit file imports of the already pinned builder/auditor used by
reviewed tests remain supported. No source or tools directory is added ahead of
the standard library. The receipt records runtime flags and module origins.

## Completion, not a positive result file

The parent creates a dedicated inherited pipe. Its worker reports the discovered
module/test-ID inventory, run start, each test start/outcome/stop, run stop and
completion. The parent requires unique IDs, exactly the pinned module inventory,
ordered execution of every discovered case, noncontradictory terminal outcomes,
complete closure and counts agreeing with the parent-derived event totals.
Subtest failures/errors are counted. A zero exit or a positive result file cannot
replace this sequence. Failed/error/skipped-only/empty runs still cannot pass.

Only after validating completed execution does the parent write measured
`test-result.json`. A file written by a test is retained as
`untrusted-test-result.json`, hashed and ignored for counts. Import-time or
in-test early exit leaves an incomplete channel and noSUCCESS.json. Raw channel
bytes/hash, actual process exits and stdout/stderr remain reviewable. Both fresh
builds, both audits, source stability and deterministic output checks are still
required before success publication. Existing run directories cannot be reused.

The supported suite consists of ordinary flat unittest.TestCase classes and the
standard runner/suite. Custom load_tests hooks, run/call/ID implementations or
custom suite execution fail closed. Current tests use standard setup/teardown
and subTest, which remain supported. This restriction prevents a custom suite
from reporting success while bypassing its test methods.

## Trust boundary and limits

This is offline QA evidence for a reviewed, pinned repository using a trusted
interpreter, stdlib, OS and operator-selected source identity. It covers stray
module shadowing, result-file forgery, early exit, ordinary test failures,
missing/duplicate execution and the declared unsupported custom runner cases.

It is not a security sandbox or independently signed attestation. Deliberately
hostile Python could inspect/forge the event descriptor, monkeypatch deeper
unittest/import internals, load native code, tamper with the parent or race source
reads. Those actions are outside this contract and require stronger process/OS
isolation and external attestation. The event pipe is a completion channel, not
an authenticated channel against code in the worker process. Host libraries and
interpreter are trusted, not Git-pinned by this tool. Explicit arbitrary file
imports and concurrent hostile mutations are not qualified. Git content checks
still do not attest remote branch authority. No engine/native results follow.

Sources for runtime semantics: Python3.12 command-line documentation
https://docs.python.org/3.12/using/cmdline.html and unittest documentation
https://docs.python.org/3.12/library/unittest.html .

Follow-up029:the exact coordinator fixtures became available after this initial
handoff. Their bytecode-cache finding extends the supported source-resolution
contract:repository .pyc/.pyo files now reject before/after checks. See
QA_RECEIPT_CONTRACT_029.md;028'scache false-success probe remains preserved.
