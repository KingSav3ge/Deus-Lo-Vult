# Campaign QA receipt workflow

Batch023's initial f0537aa2236b14391ee4cacf2272c2cdebd2ca65 /receipt
5ceded06c9ce2c8edce7086301366baf85021262 falsely claimed189passed while the
actual result was188passed/1failed. Those commits and the exact error remain in
batch-023-initial-result.json. Corrected research33f3f87c18fc5e2c2813fdbf5ed68245da4fed89
/receiptba1d6adbcb642e618d97fb75c8b8929611143fee remains separate.

For new owner success receipts, use the repository runner below. Do not fill in
pass counts or a success status manually. A preflight run before committing is
useful, but the delivery receipt must measure the exact committed source.

1. Verify/preserve the current branch and pass appropriate preflight checks.
2. Commit the implementation on the existing campaign branch. Keep evidence
   receipts as a later commit; do not rewrite either history.
3. Obtain the exact Git REST commit object and complete recursive tree object.
   Fetch the tree by the commit object's tree SHA, not by a commit alias. Keep
   these JSON exports outside the source root. A local Git export is also usable
   when its object identities/entries match the real commit and tree.
4. Run in a new external output directory:

```sh
python -B tools/run_campaign_qa.py --root . \
  --commit-object /tmp/campaign-commit.json \
  --tree-object /tmp/campaign-tree.json \
  --run-dir /tmp/campaign-qa-new-run
```

The runner has no --status or --tests-passed argument. It verifies the unsigned
commit-object hash and every recursive tree hash, then compares local consumed
inputs, the runner/auditor/builder and every campaign test against the pin. Both
pinned and local inventories must match. Missing entries cannot shrink the
expected set. Source fingerprints must still match after tests and builds.
Git REST dates omit timezone offsets; ordinary unsigned commit serializations
are checked against shared offsets and quarter-hour offset pairs. Signed or
extra-header/otherwise unsupported serialization fails closed rather than
accepting an unchecked SHA label. Exported objects prove content identity, not
remote branch/repository authority; obtain them from the independently verified
source. No credentials or network calls are made by this runner.

It launches unittest discovery itself, measures TestResult counts and checks the
process exit. A failed/error/zero-test/skipped-only run cannot pass; neither can
an apparent zero exit without structured results. Then both builder processes
and both byte-auditor processes must exit0. Two fresh BUILD manifests must match.
Any failed process, timeout, source mismatch or comparison prevents publication.
Logs retain exact stdout/stderr bytes, hashes, command arguments and process
results. Failures produce RUN.json with failed status and no SUCCESS.json.
Existing run directories are rejected, preserving prior evidence rather than
reusing an old green receipt. SUCCESS.json is published only after every gate.

5. Copy SUCCESS.json byte-for-byte to the batch validation path. Retain RUN.json,
   process logs and Git-object exports beside the evidence. Derive ledger counts
   and tested_commit from that JSON; add human scope/access notes separately.
   Never promote a failed RUN.json into a success receipt. A standalone negative
   probe may intentionally return nonzero; preserve its failed report as such.
6. Commit evidence/ledger separately and read back both commit pins. Update the
   existing PR9/Forge item with actual outcomes. Research and correction receipts
   remain distinguishable. No native qualification follows from this workflow.

The public CLI regression suite creates small real Git-pinned source fixtures
and actually executes passing/failing test processes, build/audit processes,
timeouts and source corruption. These are offline receipt-gate tests, not game
execution. Current canonical fixtures, research payloads, builder and auditor
are unchanged by024. Editor/campaign/battle/end-turn/save-reload remain not_run.

## Correction028 supersedes the result-file acceptance mechanism

Use `python -I -S -B` and read QA_RECEIPT_CONTRACT_028.md. The parent now measures
completed discovered-test execution through a dedicated pipe; it never accepts
a test-written positive result file as evidence. Retain test-events.jsonl and any
untrusted-test-result.json alongside logs. Guard024's independent clearance is
pending after the reported false-success findings; historical receipts stay
preserved. This change does not requalify prior research receipts retroactively.
