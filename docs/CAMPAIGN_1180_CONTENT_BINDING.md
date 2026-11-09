# Review 1180 campaign text and selection bindings

`tools/review_1180_campaign_content.py` checks the admitted writing packet against
the selected current-1180 scenario header and retained native description source.
It can stage selection-list exclusions from supplied faction-owner decisions.
It does not classify polities, assign holdings, install files or activate events.
The existing description-body renderer remains the text composition tool.

```powershell
python -B tools/review_1180_campaign_content.py --root . --baseline-commit 4775755c619785198c7e727b5dd943c3b48de4da --report-new C:/Review/1180-content.json
```

Output parents must exist, and output files must be new. Exit 2 means valid inputs
have source binding holds; exit 1 means invalid input or an I/O failure. Exit 0
means these source bindings agree. Every result still says native tests are UNRUN.
Input files are never overwritten. The selector is written first; its write count,
closed-file readback and complete scenario body are verified before its receipt
fields are created. The report is then written to a unique adjacent `.pending`
file, checked for a full write and exact readback, then published without replacing
an existing report. Windows uses a same-directory no-replace rename; POSIX uses a
same-directory hard link. There is no second byte copy or retry fallback at
publication. Python documents the [Windows no-replace rename behavior](https://docs.python.org/3/library/os.html#os.rename).

Any output-proof failure leaves no completed report or completion message. Partial
selector/staging files are retained for inspection. A `.pending` report file is
not a completion artifact by itself. Successful Windows rename consumes staging;
successful POSIX publication retains its staging link. A publication failure
preserves staging and leaves no report created by that call. No fallback copies
unverified bytes into the completed-report path. This is byte-readback verification,
not a guarantee against later external mutation or power loss.

## Current evidence

At Main `4775755c619785198c7e727b5dd943c3b48de4da`, the first writing batch is already
published: twelve descriptions, an opening, six choice drafts and three chronicles.
Do not reapply the earlier writing patches.

The selected profile has 65 playable IDs, no unlockable IDs and 28 nonplayable IDs.
These lists are not authoritative major/minor classifications. The inspected roster,
registry crosswalk and naming tables do not supply those decisions; the faction
owner has separately confirmed this dependency remains unresolved. Registry types
such as `Kingdom`, territory counts and current playability must not be substituted
for selection classes. The report consequently leaves every class null.

The twelve retained native description bodies differ from the authored packet.
This is a composition gate, not evidence that the authoring content was unpublished.
Existing writing tests intentionally preserve the native preimage and render a
separate prepared candidate. This review reads the root description source; it
does not prove an external installed profile or compiled strings cache consumes it.

The profile retains summer 1180 and `timescale 0.50`. Four turns per year remains
the requested design. The tool reports that difference without changing it or
claiming observed M2EX clock support. The selected years remain 1060/1100/1180,
1225/1280/1330 and 1380/1428/1444.

## Owner classifications

The report's `classification_request` supplies all 93 native IDs with null values.
It is a request, not an accepted faction table. Factions & Personalities supplies
`major`, `minor` or null for exactly those IDs in this envelope:

```json
{
  "schema_version": 1,
  "campaign_id": "campaign_1180",
  "source_commit": "4775755c619785198c7e727b5dd943c3b48de4da",
  "owner": "Factions & Personalities",
  "classes": {"england": null}
}
```

This abbreviated example deliberately fails complete coverage. Use the actual
report's full actor list. The integrator establishes ownership and acceptance of
the supplied artifact. Its envelope and hash are not independent historical
authority. The report labels supplied classes as a caller-supplied owner artifact,
not independently verified accepted data. A different source commit, missing or
extra ID, duplicate JSON key, incorrect type or changed expected hash is rejected.

```powershell
python -B tools/review_1180_campaign_content.py --root . --baseline-commit <full-current-commit> --classifications C:/Review/owner-classes.json --classifications-sha256 <exact-sha256> --report-new C:/Review/owner-review.json --selector-new C:/Review/descr_strat.txt
```

Unclassified selectable actors block output. With their classifications supplied,
the renderer moves only minors from `playable` and `unlockable` into `nonplayable`.
It preserves their original lines/comments, verifies the entire scenario body and
world actor set, and never promotes a nonplayable major. Null classes already in
`nonplayable` can remain unresolved; null does not mean minor. The technical `slave`
actor is forbidden from selection independently of political classification.
No selector candidate is produced from the actual unresolved source.

## Events and review dates

The review rejects packet/scenario drift, missing sources, unknown chronicle actors,
duplicate identities, nonempty effects, guessed adapters and historical context
rewritten as unconditional world-state news. French chronology retains September
1180/month precision. It executes no death, succession, regency or territorial change.
All six choice proposals remain drafts.

`--review-start 1180-07-01` optionally calculates illustrative quarterly windows.
It does not select an official start date. Without it, timing remains explicitly
`start_unresolved`. Pre-start events remain context and every `execute` stays false.

## Integration and tests

This increment adds only the review tool, its tests and this document. It leaves
the builder, published Pecs adapter, native files, manifests, calendar modules,
faction data and prior receipts intact. Compose descriptions with the existing
renderer into a new output, preserving newer titles; the integrator then handles
actual build hashes, profile composition and compiled-string/native display gates.
Do not replace a frozen observed profile with a whole-file older postimage.

```powershell
python -I -B -m unittest discover -s tests -p test_1180_campaign_content_review.py -v
```

Synthetic classes in tests exercise mechanics only. They are not proposed faction
decisions. Both actual held inputs and fully compatible synthetic inputs are
covered so status follows evidence. Neither case establishes native behavior.
Additional emitter regressions cover short writes, dishonest write counts detected
by readback, failure during the second output write, truncated report staging and
failed atomic publication. Each failure preserves available evidence and leaves
the requested completed report absent.
