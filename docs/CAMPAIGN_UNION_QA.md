# Campaign/union compatibility QA

This independent Systems/QA gate reviews pinned text deliveries without changing
owner data, selecting a native scenario or approving a PR. Canonical source is
`61422607177de62a4ea4b076778196146d21be43` (DLVA Source Edition 2026.10.30.3).
Campaign input is `cba29c6f63b8e8eddd956c07df88347192738463`; union research input
is `bfe6f5490a958ead87038bbe7fe03e2ff8ea3415`. Moving branch names do not replace
these identities. Input fingerprints describe inspected bytes; they are not a
remote-HEAD, historical-truth or native-runtime attestation.

## Run on isolated text inputs

From the selected canonical checkout, export only the required owner text files
into new external directories. This is a partial source snapshot, not a checkout
or native installation. Do not copy unrelated/private library packages.

```sh
set -euo pipefail
dlva_qa_snapshot="$(mktemp -d /tmp/dlva-campaign-union.XXXXXX)"
mkdir "$dlva_qa_snapshot/campaign" "$dlva_qa_snapshot/research"
git archive --format=tar cba29c6f63b8e8eddd956c07df88347192738463 \
  config/campaign-bookmarks.json campaigns/workstream-state.json \
  | tar -xf - -C "$dlva_qa_snapshot/campaign"
git archive --format=tar bfe6f5490a958ead87038bbe7fe03e2ff8ea3415 \
  historical-registry/research/union-faction-design \
  | tar -xf - -C "$dlva_qa_snapshot/research"
python3 -B tools/verify_campaign_union_compatibility.py --root . \
  --campaign-root "$dlva_qa_snapshot/campaign" \
  --research-root "$dlva_qa_snapshot/research" > "$dlva_qa_snapshot/compatibility.json"
```

This Bash recipe preserves command/pipeline failures and writes only a fresh
external text snapshot and report. Required immutable objects must already be
available; it does not fetch, switch a branch or edit the owners' files. The new
QA branch ships its own tool/tests/guide and QA run reports, not copied owner packets. Preserve the
snapshot/report identity separately when handing off the result.

The verifier reads only, needs no Git/network at runtime, and emits JSON with a
structural `PASS`/`FAIL` and exit 0/1. Rooted JSON fields are type-checked; a boolean
is not a year or baseline SHA. The source/ledger baseline and input hashes remain
reviewable evidence rather than inferred live status. Actual executed test counts
and qualification outcomes belong to the run report, not this guide.

## Interpret the result

Nine selected bookmark/ledger identities and three era groups must agree. The old
`candidates` event aliases are a separate reference list: the unselected 1453
Constantinople reference is not a tenth campaign. Pending exact dates are valid
pending data; do not replace them with January 1. The existing
`Ascendance_Editing` summer-1180 fixture, research-only snapshots and 1780/1800
support policy stay separate from the new selected years.

Eight union proposals across nine selected years yield **72 descriptive relations**,
not playable placements. Null boundaries do not mean present or valid forever:

- Swiss `DLVA-0052` before its recorded 1291 milestone is not a historically present confederation; any earlier umbrella needs an explicit gameplay-abstraction decision. Preserve the charter's date precision.
- The Hanseatic proposal has no canonical registry ID or single formation year. Its last convention `1669-07` is not a formal dissolution date or automatic engine event.
- Lombard League's null `end_year` does not override the reviewed 1320/1548 `ended_or_transformed` snapshots; retain conflicting/incomplete chronology instead of declaring open-ended validity.

The canonical 33 formation designs have null runtime adapters. Research aliases,
year selection and a structurally consistent ledger cannot supply those adapters.
Expected honest readiness is `IMPLEMENTATION_PENDING`, native readiness `BLOCKED`
and certification false even when structural checks pass.

## Ownership and limits

Campaign owners retain exact-date research, candidate builders, event semantics
and scenario files. Registry owners retain dated union identities, sources,
membership/uncertainty and canonical-ID proposals. Systems/QA owns this cross-input
compatibility check and corruption regressions; it does not duplicate those
owners' implementations. Preserve maps, native source, registry master, profiles,
default overlay and all owner work. No PR approval/promotion, main publication,
environment/Forge publication, game launch or native-success claim follows from
the report. The actual Windows control remains a separate required handoff.

## Recorded delivery

`reports/qa/campaign-union-compatibility.json` binds the run to the exact three
input commits and independently checked file hashes. The run passed 29 structural
checks and 169 unit tests, including 29 new mutation cases. All 72 proposal/year
contexts remain implementation-pending and native-blocked.

This task branch adds QA files without changing or repackaging the published
2026.10.30.3 distribution. It is not a combined-release qualification. Use the
normal coordinator source/package/extraction process before any main publication;
no owner proposal, native scenario or donor payload is merged by this delivery.

## Freshness note after user PR18 merge

This preserved receipt and checker concern the exact older commits named above. They are not current campaign research qualification. The unified source keeps newer accepted research and its independent receipts separately; do not relabel the 29-check historical result as covering them. The checker can still be run against its explicit pinned text snapshots.
