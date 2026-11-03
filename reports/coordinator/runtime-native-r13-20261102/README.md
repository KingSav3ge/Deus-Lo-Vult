# R13 experimental native checkpoint — November 2, 2026

The isolated runtime reached England's 1180 strategy map. A user-driven turn
transition and the England start-turn log were observed, and the editor-control
view subsequently showed 1181. This is a scoped campaign-entry/turn observation,
not a certified playable release or a result for Main's active map.

The tested runtime manifest is
`47dbd282efcd2c62ec917c427b9d37cc37c41f339f73286c02a427efdf5db080`,
with 18,694 managed files / 5,994,305,442 bytes. The full installer readback passed;
the final audit rehashed the five changed managed files. PID 20632 ran from
23:27:11.394229 to 23:36:21.910343 UTC and exited with code zero. The cause of
closure was not established. Earlier crash records remain preserved separately.

Relative to the first crashed R13 runtime, the experimental profile contains:

- 489 creator-token corrections from exact same-region prior mappings.
- Five town-marker moves plus five land-identity transfers, together changing
  14 unique region-image pixels.
- 22 coupled HGT/height-image node corrections.
- Five existing land cells transferred from region 554 to 531; both selected
  scenario owners remain `slave`.

Scenario/actor/owner files, all 570 ports and the coast/land mask remain unchanged.
The [experimental change ledger](EXPERIMENTAL-CHANGE-LEDGER.json) records the
small reversible deltas; the [creator inverse](CREATOR-TOKEN-INVERSE.json) and
[real-input replay receipt](CREATOR-REPLAY.json) make that correction reproducible.
These are metadata and tool changes; they do not activate this map in Main.

The log still contains two unnamed duplicate-port assertions and eleven
`PLACEMENT_ON_INTERNAL_BORDER` assertions. Their engine region IDs are 277,
327, 329, 545, 560, 572, 867, 953, 1288, 1460 and 1562. Region 572 includes the
experimental Panticapaeum site. The assertions did not prevent this observed
campaign entry, but they remain defects to investigate. No all-clear is claimed.

Save/reload, controlled movement, battle, four-turn calendar operation and other
factions/bookmarks remain untested. Native time still uses the 0.50 fixture.
Roughness/3D consistency and historical ownership remain unresolved; the prior
historical review identified 1,218 placeholder assignments. The three named
existing live saves retained their hashes; no new save was found in the checked
game-root, test-mod or existing live-mod save directories.

The original source R13 manifest is
`9a14430322145af9057738a282ab4d5472d61f2a6abfee61f4469d94e3295148`.
Its source files do not yet contain all runtime-only repairs. A subsequent
user-authored Ireland key rename is preserved separately and must be reconciled
before source/editor admission. Main's current source counts and runtime flags
therefore remain unchanged. [Structured observations and evidence hashes](OBSERVATION.json)
preserve the exact scope.

Computer control is paused after Escape. At the captured observation handoff,
test-owned autosave was zero with selective recovery pending. It was subsequently
[restored to its original one](POST-RUN-CLEANUP.json) after process quiescence was
confirmed, changing only byte 1216 and preserving every other current preference
and the three named saves. No further game launch or desktop control was used.

The source publication also reconciles the naming verifier with the exact
campaign-calendar bytes already admitted by commit
`827078e6179b9f9de11e93ea5fb14155347b1ee1`. The original naming contract remains
frozen; only that one separately reviewed fingerprint is accepted alongside the
original. All 23 naming regressions pass, including rejection of an unreviewed
calendar mutation and an attempted contract refresh. No faction label is changed
by that verifier repair.

Two other inherited source-gate mismatches were reconciled without changing
native data. The unified verifier now counts the nine selected scenarios rather
than also counting seven retained superseded research files, while still requiring
all 54 official starting-state fields to remain unknown. Eight regressions cover
selection, missing/duplicate identities and rejected activation/date changes.
Four later tool/test fingerprints from admitted source commits are explicitly
recognized alongside their historical portability pins; arbitrary changes and
rewriting those historical pins still fail. Four pin regressions pass. The two
portable receipt tests and nine available faction-status tests pass; two Windows
symlink fixtures remain skipped, with no privilege changes. The lifecycle audit
was refreshed for two exact already-published helper changes;
all actors, observations, checks and CSV bytes remain unchanged, and its previous
audit is retained. The payload inventory now includes previously admitted source
files as well as this increment; no archive was created.
