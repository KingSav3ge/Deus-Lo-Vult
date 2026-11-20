# Source-only sync intake verifier

Cycle 4 Integration proposal based on Alpha 1.3
`15c717beca42acafc4f2a7b1f1126d73d89587dd` /
`7b040f183e1e13959ffb4ef2cbceb5252ef4d768`. The proposal adds this run sheet,
one verifier, and its isolated fixture tests. The verifier accepts any explicitly
pinned base and direct-child candidate in the reviewed Git SHA-1 repository.

It verifies a source-only transfer and that the two receipt inventories match.
It reads Git objects and receipt files. It writes only a temporary, bare Git
repository under caller-selected scratch, outside the source checkout and object
store. It has no working-tree checkout, remote, deployment, runtime read, or
native test operation. It never returns native PASS.

## Receipts and independent pins

Obtain all inputs from the coordinator or the authorized MSI operator. Pin the
raw intake and observed receipt independently of the files themselves. An
expected receipt is a separately reviewed inventory derived from the accepted
playable payload and pre-existing backup inventory. Keep the expected baseline
independent of the live scan. A scan cannot decide which unexpected files are
old backups or exclude them after the comparison. Both receipts cover the same
canonical receiver and scope under one fresh operation ID. Record and review
actual capture time, comparable scope, and any authorized exclusions with the
operator. A matching comparison does not authenticate the operator, establish
capture freshness, or prove which files the game loaded.

Both inventories map exact receiver-relative paths to `{bytes, sha256}` pins.
The expected inventory has a nonempty `payload` object and a `backups` object
containing only the exact already-approved extra paths and bytes. The observed
receipt has one complete `files` object over that same scope, including the
extras. Do not reduce either side to counts or a subset of matching files.
Matching the payload and backups requires exact path spelling, membership,
lengths and hashes. Missing or additional paths, changed bytes and case aliases
hold intake, even when both sides have the same total file count.

| Document | Exact keys |
|---|---|
| Intake | `schema, base, candidate, patch, commit_body, owners, runtime` |
| `base` and `candidate` | `commit, tree`, full 40-character lowercase Git IDs |
| `patch` and `commit_body` | `bytes, sha256`, over the exact uncompressed Git diff and raw commit body |
| `owners` | Lowercase lane name to a nonempty map of paths to `{bytes, sha256, blob}`; paths are disjoint and limited to `integration/`, `preview/`, `reports/` or `validation/` |
| `runtime` | `operation_id, receiver_sha256, expected_receipt_sha256`, all 64-character lowercase hexadecimal |
| Expected | `schema, operation_id, receiver_sha256, payload, backups` |
| Observed | `schema, operation_id, receiver_sha256, expected_receipt_sha256, files` |

The schemas are `dlva-source-only-sync-intake/1`,
`dlva-source-only-payload-expected/1` and `dlva-source-only-payload-readback/1`.
`receiver_sha256` pins the operator's canonical receiver and capture-scope record.
`expected_receipt_sha256` pins the exact raw expected JSON. The observation repeats
that pin to bind the agreed comparison scope. Raw commit bytes include full
parents, tree, author, committer, timestamps, and message. Keep the normal
source and independent full canonical gates separate from this bounded check.

## Replay

Decode the sealed transport to its exact patch and raw commit body first. Use
the source object store and an existing disjoint scratch directory.

```sh
python3 -I -S -B integration/cycle4-source-sync-intake-v1/intake.py \
  --repo EXACT_SOURCE --scratch SCRATCH \
  --intake INTAKE.json --intake-sha256 REVIEWED_INTAKE_SHA256 \
  --patch PATCH.diff --commit-body COMMIT.raw \
  --expected EXPECTED.json --observed OBSERVED.json \
  --observed-sha256 OPERATOR_APPROVED_OBSERVED_SHA256
```

Exit 0 means the exact raw commit has the declared direct parent and tree, the
patch produces only the pinned regular UTF-8 additions, and reverse application
restores the exact base tree. It also means the supplied inventories agree. The
receipt derives comparison totals from those maps. Exit 2 holds the handoff and
reports the first differing condition. Nothing about a hold authorizes repair,
deletion, synchronization, rollback of a deployed build, or a native run.

Run the small test fixture with
`python3 -I -S -B -m unittest discover -s integration/cycle4-source-sync-intake-v1 -p test_intake.py -v`.
It uses real Git objects with synthetic payload receipts under temporary scratch.
Coverage includes clean forward/inverse replay, payload drift, missing paths,
same-count backup substitution, backup body changes, wrong operation or receipt
pins, owner/path overlaps, and rejection of scratch inside the source checkout.
The outer proposal's inverse removes only these three add-only review files.
