# England faction-selection prose dry run

**Status: source-only, native qualification held.** Cycle 3 Integration
proposal on Alpha 1.2 `3db56112a1b73793b1227be3d54a77dff6c9a70d` /
`2c992f72a8ad748f32cfd91737cb082cb290bd42`. It selects one sentence already
staged in CW-1180-FIRST-WRITING-01, for the existing England selector key
`IMPERIAL_CAMPAIGN_ENGLAND_DESCR`.

On an effective candidate build, the final paragraph of England’s faction
description should start with “Keep your crossings secure and your resources
available for the frontier that matters most.” The prior text starts with “The
crown must keep its crossings secure”. The dated opening “In the summer of 1180,
Henry II” and every byte outside the sentence stay intact. The test of visible
prose needs only the England faction selector. No faction identity, campaign
logic, calendar, raster, audio, preferences or save-format change is proposed.

## Exact expected runtime payload

| Relative to the mod root | Before | After |
|---|---|---|
| `data/text/campaign_descriptions.txt` | 170,626 bytes, `fe5b3075b65378f7fde376e917390f9b09e30a1548a315743bf8d0046d166719` | 170,600 bytes, `05449f384b250d734ecf6aeb2eb3323e1bc9052f972e459af7dd0b306e49048a` |
| `data/text/english/campaign_descriptions.txt` | 170,626 bytes, `fe5b3075b65378f7fde376e917390f9b09e30a1548a315743bf8d0046d166719` | 170,600 bytes, `05449f384b250d734ecf6aeb2eb3323e1bc9052f972e459af7dd0b306e49048a` |

The two selected authoring bodies match the provider-map and retained Source70
projection pins. The change is a UTF-16LE byte substitution beginning at
zero-based offset 7,776 in each file, including the two-byte BOM in the offset.
It retains the BOM, original line endings, literal paragraph markers and all
other rows.

The exact historical map is `projection-B/EXPECTED-MOD-FILE-MAP71.json` from
the retained Source70 complete-mod Projection71 handoff. Its raw SHA-256 is
`a9935323a0d97396ac4bc80b52e79c79a6a8ff057af5035ad8a9e4d0cc5a60fb`.
After applying the pinned Alpha 1.0 Wasteland rows in memory, the 19,074-row
expected map totals 6,031,275,966 bytes, binding
`0095efbfb96f57ba7540403ae7117775009fb3be811a1a85e827eed58f3ab64d`.
The England-only projected map has the same row count and 6,031,275,914 bytes,
binding `c779162c0bec7ca50e681ea6e335da30b60feee8ccdd2aaf88e1406721f4d97e`.
Those are expected maps. Cycle 2 reported 19,990 comparable staged-A files
matching the installed baseline with zero differences, with mutable/cache/test
files excluded. Its aggregate receipt does not give path-specific physical
readback of these two tables or prove which strings M2EX loads.

## Evidence required before a native run

The coordinator’s Alpha 1.0 run used M2EX 1.5.3.0 in one same-build session.
It reached the main menu, started fresh England in Summer 1180, saved
`DLVA_A10_Eng_261117`, completed a turn to playable Winter 1180, and reloaded
that pre-turn save into Summer 1180. The original run card specifies keeping
the save and turn outcomes separate. It is a blank template, while the
completed outcome above is the coordinator’s report. No new raw session log
or path-by-path protection record was available to this review.
[Alpha 1.0 run card](../../validation/systems-alpha10-run-card-v1/RUN-CARD.md)

No existing isolated Windows receiver is verified. The staged MSI A copy has
the offline height-test purpose. A copy, test-local log or disabled autosave
does not establish protection from writes by M2EX and the rest of its launch
chain to production files, saves, cache or profile. The relocated Runtime
was observed as a Python resource location. The MSI is reported as Windows
Home and Microsoft lists that edition as unsupported for Windows Sandbox.
The practical dependency is a pre-existing owner-controlled Windows
receiver with the supported M2EX cfg layout, exact engine and dependencies
and an effective test-only write boundary. A prepared isolated guest is one
way to meet that dependency. No guest provisioning or settings change is in
scope. [Windows Sandbox support](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/)

For a later authorized test, bind a fresh receiver receipt to the canonical
mod/game roots, engine and DLLs, cfg, arguments, effective identity, and
routes for saves, cache, preferences, temporary files, logs and Steam state.
Record the exact loose and any compiled/fallback campaign description
providers. The supported cfg launch route selects a mod from the Medieval II
root and does not isolate it. Hold if a generated or inherited string table
could mask the text and its selection cannot be established. Keep all live
caches untouched. [M2EX mod launch](https://pannoniae.github.io/rex/gettingstarted/running-mods/)

## Later test and rollback sequence

1. In the approved isolated receiver, use the exact prior build as the control.
   With no gameplay or save action, capture the England selection description.
   Close normally. Verify the operator has durable exact backups of the two
   default streams, with both preimage hashes, and complete protection and
   capacity receipts. Require a method reviewed for two replacement streams
   and actual Windows filesystem behavior. The held Alpha 1.0 updater is an
   append-only proposal with real modes locked.
2. Once separately released, qualify just the two postimages in that same
   receiver. Read closed-file hashes, exact target identities, named streams
   and protected state. Observe the new sentence and unchanged opening on the
   same England selector. Compare no other gameplay in that first check. Old,
   missing or ambiguous prose is inconclusive. Stop on identity or route drift
   rather than deleting a live cache or adjusting settings.
3. For a new playable qualification, use the same candidate build for the five
   earlier capabilities. Reach the interactive menu, start fresh England in
   Summer 1180, create one uniquely named new test-local pre-turn save, end
   one turn and observe playable Winter 1180, then restart the same build and
   reload that exact save to the recorded Summer state. Capture process and
   build identity at both starts and verify normal closure. Keep the previous
   Alpha 1.0 save untouched. If no contained test save route is verified, hold
   the full playable qualification. The old run does not qualify this candidate.
4. Under separate rollback approval and with all game writers closed, recheck
   the complete pair. For exact AFTER/AFTER restore only the two durable
   BEFORE default streams, verify both original sizes and SHA-256s and reconcile
   the protected state after closure. Exact BEFORE/BEFORE needs no writes.
   Mixed or drifted pairs require operator review, never an automatic whole-pair
   retry or inverse. Leave all saves as they were, including any separate test
   save. Source rollback is non-selection or the exact reverse of the three
   add-only review files.

## Offline replay

The tool only reads accepted Git bodies and the optional expected-map receipt.
It builds the postimages and inverse in memory and emits JSON to stdout. No
physical modifier, game file or installer is part of this proposal.

```sh
python3 -I -S -B integration/cycle3-england-selector-v1/preview.py \
  --source-root EXACT_SOURCE --expected-map EXPECTED-MOD-FILE-MAP71.json
DLVA_SOURCE_ROOT=EXACT_SOURCE python3 -I -S -B -m unittest discover \
  -s integration/cycle3-england-selector-v1 -p test_preview.py -v
```

A source-only pass proves both transforms and, with the optional map, the
complete projected scope and inverse. Fresh MSI target, compiled provider and
Windows containment receipts are still required. No game was launched or
changed in this task.
