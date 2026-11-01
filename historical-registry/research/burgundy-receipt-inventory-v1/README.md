# Burgundy research receipt inventory correction

This corrects two demonstrated false-success paths in the existing research
checkers, following the complete
[coordinator handoff](https://github.com/KingSav3ge/Deus-Lo-Vult/pull/22#issuecomment-6552982774).
The owner acknowledged that handoff in
[comment 6553048120](https://github.com/KingSav3ge/Deus-Lo-Vult/pull/22#issuecomment-6553048120).
No new historical research, canonical data or native implementation is included.

The isolated successor starts at research pin
`e29fe0e0d796201679362569722ff285cd8b070c`. Only the identity and terms
`verify.py` files change among previously tracked files. Do **not** substitute
this older research branch for current Main
`4cac49448cf89e734ff06c945ae0b9a94c608cd2`. The coordinator must select this
bounded correction with the reviewed research inputs and separately qualified
authoring increment, preserving Main's d73, UTF-8 and cold-builder corrections.
Those later pool changes are not inherited by this research branch.

## Defect, fixed contracts and preserved evidence

The identity checker accepted `source-receipt.inputs=[]` as PASS 19/19, while the
terms checker accepted `source-receipt.files=[]` as PASS 20/20. Both used
receipt-directed `all(...)` without an independent inventory. The exact
in-memory reproducer was run before editing; checker and receipt hashes match
the coordinator's original ea51362/dbd334d pins. Its complete result remains in
`original-empty-inventory-false-pass.json`, explicitly named as a counterexample.
Original valid-input passes are retained as valid-input evidence.

The corrected guards independently declare these fixed sets:

| Checker | Required paths |
| --- | --- |
| Identity: three inputs | Canonical registry; original extracted starting-roster evidence; uploaded nine-campaign workbook |
| Terms: six files | Canonical registry; identity review and claims; AI builder, personalities and canonical mapping |

`expected-protected-inputs.json` preserves the eight unique original paths,
byte counts and SHA-256 claims. Both guards require an exact set/count, unique
paths, exact row fields `path`/`bytes`/`sha256`, string paths, nonnegative integer
byte counts **excluding booleans**, and 64 lowercase hexadecimal SHA-256 digits.
They validate every row before fingerprint payload reads. Only then do they read
each payload once and compare its actual byte count and hash. Missing payloads
fail the fingerprint check. Existing explicit UTF-8 reads remain unchanged.

With valid receipts, the full checkers still pass **19/19** and **20/20**.
With only the named array emptied, they now fail **18/19** and **19/20**, with
only their original fingerprint check false. The corrected result is separate
in `corrected-empty-inventory-results.json`; neither original receipts nor old
validation files were rewritten. The dependent primary-edition checker still
passes **14/14** in its own scope.

## Executed checks and reproduction

**33 tests pass:** 11 new full-verifier regression methods, the existing seven
identity and seven terms tests, and eight dependent primary-edition tests.
Synthetic receipt controls call the complete `verify(root=..., repo=...)` using
a deep-copied model, with only the relevant receipt array/row changed. They cover original and
reordered positives; empty and every deleted row; duplicate append and same-count
duplicate; unexpected append and same-count replacement using a real file with
correct bytes/hash; malformed arrays/rows/types; boolean byte counts; bad digest
formats; incorrect fingerprints; payload changes and missing files in fresh
temporary input snapshots. A read spy
also checks that a malformed last row prevents reads of earlier valid rows.
Source/quote changes are never used to make the tests pass.

Run from the repository root, in separate processes for the existing packet tests:

```sh
python -B -m unittest discover -s historical-registry/research/burgundy-receipt-inventory-v1 -p test_inventory.py -v
python -B -m unittest discover -s historical-registry/research/burgundy-identity-review-v1 -p test_review.py -v
python -B -m unittest discover -s historical-registry/research/burgundy-arras-1435-terms-v1 -p test_review.py -v
python -B -m unittest discover -s historical-registry/research/burgundy-arras-primary-edition-v1 -p test_scope.py -v
```

The standalone read-only probe can write a fresh external result:

```sh
python -B historical-registry/research/burgundy-receipt-inventory-v1/audit_receipts.py --expect fixed --output /absolute/new-output.json
```

Output files are created exclusively; existing failed/passing receipts cannot be
overwritten by that command. `--checkers-root` and `--repo` support an exact
external checker/input snapshot. Validation commands and actual outcomes are
recorded in `validation.json`. These are cloud source checks, with no new Windows,
editor, installed-engine or gameplay qualification. Combined adoption remains
pending independent coordinator review.

## Preservation and integration limits

`preservation.json` checks all **46 other existing files** in the identity,
terms and primary-edition packets against e29, byte for byte. Original quotes,
source access limits, IDs, dates, uncertainty, receipts and data remain exact.
The correction changes neither the authoring code at `d0e168ae` nor any canonical
registry, profile, label, slot, ownership, map/location or overlay file.

Main's exact d73 pool-verifier and 4fe builder Git-object hashes were read and
matched against the coordinator's reference; those files were not edited or
copied into this older branch. This is preservation evidence, not a combined-source
or current pool-pipeline rerun. The completed nine-start gap table remains at
immutable `4f02b1bd6b92c1e46e6be9003381bc7429e18b62`, on its own Main-derived
branch. All ea/dbd/e29/d0/PR22 heads remain preserved. No new source fetch,
historical text normalization, held campaign import, ZIP, merge, Main push or
native activation. Geography → locations → territorial holdings remains the order.
