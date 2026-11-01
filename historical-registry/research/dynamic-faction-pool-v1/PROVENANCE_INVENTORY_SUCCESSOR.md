# Source-receipt inventory correction

Baseline: `4fe59667004194c03f04617363f3df5001ed26f0`.
The valid-input Windows cold-generation pass at that pin remains true. The new
hold concerns incomplete or misclassified receipt metadata that could also pass.
No historical claim, quote, source snapshot, serializer or generated artifact
is changed by this correction.

The full verifier previously hashed only the receipt rows supplied to it.
An empty list made `all(...)` true; omitted, duplicate and unexpected rows also
escaped a fixed inventory check. The Windows owner's four in-memory probes
therefore incorrectly returned 33/33 despite unchanged physical inputs.

The expected inventory is now an independent constant in the verifier:

- `repository-manifest.json`
- `config/campaign-bookmarks.json`
- `historical-registry/faction-registry.json`
- `historical-registry/tables/sources.csv`

Before reading any declared payload, the check requires a four-row list, exactly
these unique paths and exactly the existing row fields: `path`, `bytes`, `sha256`
and `git_blob_sha`. Byte counts must be nonnegative integers, excluding booleans;
digests must have their existing lowercase hexadecimal formats. Actual byte
counts, SHA-256 and Git-blob SHA-1 must then agree. Row order is immaterial.
The uploaded workbook retains its separate original SHA-256 pin and cannot be
added to the downloaded-Git inventory, even with mathematically valid hashes.

The existing provenance check reports failure when the inventory or payload
claims fail. Its name and the 33-check total are retained. Missing physical
files retain strict failure behavior. This is the bounded source-inventory and
payload-consistency contract requested for this packet.

## Evidence and tests

Relayed independent failure evidence is preserved by its Windows owner at
`C:\Users\ian_c\Documents\Codex\2026-10-30\task-2\registry-pool-cold-qa-4fe5966\PROVENANCE-INVENTORY-DEFECT.json`,
reported SHA-256 `2d3056c7a95611113ba4b9317984f1fc0f7f1f6d9891c972c4a4a53e77dc9601`.
This cloud session has not independently read or hashed that Windows file.
The original four false-success paths were separately reproduced against the
baseline full verifier, with in-memory receipt substitutions only.

`test_pool_provenance_inventory.py` exercises the corrected full verifier with
missing, empty, duplicate and unexpected-workbook rows. Additional cases retain
four rows while replacing a required path, test bad row shapes/types before any
payload read, and reject incorrect byte counts or digests. The same four reported
mutations are rejected after a genuinely cold generation under simulated
cp1252/CRLF defaults. No pre-generated table/workbook is copied into that setup.
The valid workbook pin still passes independently in each receipt-negative case.

```sh
python -B -m unittest discover -s . -p 'test_pool*.py' -v
```

The correction has six new regression methods alongside the seventeen existing
semantic/UTF-8/cold-generation tests. Actual executed results and preservation
hashes are recorded in `provenance-validation.json`. No actual Windows run of
this new pin is claimed here. The earlier genuine Windows passes, original
failed decoder/cold runs and new provenance failures remain separate evidence.

PR20, decoder pins and the authoring/Burgundy research pins are unchanged. No
source refetch, mod ZIP, native file, profile, alias, slot, ownership, localization,
runtime overlay, held campaign import, Main push or promotion is included.
The sole coordinator owns combined-source qualification and Main promotion.
