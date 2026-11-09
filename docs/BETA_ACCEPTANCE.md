# DLVA beta acceptance on one assembled candidate

The acceptance tool reads sealed receipts and evidence. It never launches a game,
installs a build, changes configuration, scans a global consumer inventory or
repairs a candidate. A passing assessment permits integrator review; it does not
publish or certify a release. Recorded evidence remains an attributed attestation,
even after its bytes have been verified.

Start with `config/beta-acceptance.pending.json`. Its candidate is deliberately
null. Do not substitute an old installed receipt or infer a new build from a source
commit. The 2026-11-09 source baseline is
`7f7dc875c4df86cda4ca98503b1c45b46491d011`; integration may produce a successor.
Record that successor's exact source and assembled receipt before testing.

## Candidate boundary

The integration owner freezes one snapshot, then supplies this candidate object:

```json
{
  "root": "C:\\DLVA-beta\\sealed-candidate",
  "source_commit": "REPLACE_WITH_EXACT_40_HEX_RELEASE_COMMIT",
  "immutable": true,
  "sealed_by": "integration owner and UTC sealing reference",
  "expected_managed_files": 18694,
  "receipt": {
    "path": "C:\\DLVA-beta\\sealed-candidate\\BUILD-RECEIPT.json",
    "bytes": 0,
    "sha256": "REPLACE_WITH_FULL_SHA256"
  },
  "beta_roster": ["REPLACE_WITH_ALL_SUPPORTED_FACTION_IDS"],
  "native_recruitment_cases": ["REPLACE_WITH_REVIEWED_TEST_FACTION_IDS"],
  "calendar": {
    "mode": "half_year",
    "turns_per_year": 2,
    "release_scope_ref": "REPLACE_WITH_RELEASE_SCOPE_DECISION"
  }
}
```

These are examples, not approved defaults. Derive the managed-file count from the
new assembly; optional additions can change it. Choose and document `half_year/2`
or `quarterly/4` from the actual release decision. The source authoring calendar
does not establish native activation. Freeze the beta roster from the roster
owner's actual faction IDs, not from an assumed major/minor classification.
Offline troop and recruitment coverage must cover the entire declared roster.
Native recruitment defaults to the entire roster unless an explicit reviewed
case list is supplied; record why its cases cover each distinct recruitment path.
The Aragon/Sweden component adds six troop grants and 40 pools but leaves 39
selectable factions without ordinary troops in its source projection (down from
41). Preserve that limitation in `release_limitations`; the checker echoes it
and the declared roster in its report. A two-faction component cannot satisfy
troop/recruitment coverage for a larger frozen beta roster. A scoped roster pass
does not mean all 93 native slots or all selectable factions are qualified.
Actual recruitment/combat/projectile/art evidence remains separately required.

The receipt must contain a nonempty `final_manifest`, `dlva.cfg.sha256` inside
that manifest, and `engine.sha256`. `source_commit` identifies the assembled
release composition; a receipt's historical donor provenance is not a substitute.
Supply `native_root` only if the integrator later activates a verified identical
snapshot at another path. Activation, exact payload equivalence and runtime-output
exceptions require separately pinned `source_integrity` evidence.

The current protected A/B root remains in `protected_roots`. Do not remove this
boundary until its controller explicitly ends the test and hands over that root.
While protected, even reading its receipt through this tool is refused. Native
logs must be closed, copied and sealed by their controller in an allowed evidence
directory. Do not tail or copy changing logs for an acceptance pass.

## Evidence protocol

Each gate is explicitly `PASS`, `FAILED`, `UNRUN` or `HELD`. `FAILED` means a test
ran and failed; `UNRUN` means no result exists; `HELD` means a prerequisite or
access boundary prevents it. Never convert a held native check into a pass using
fixture tests, an earlier receipt, partial combat or a same-process reload.

A PASS entry has an `evidence` pin with absolute `path`, integer `bytes` and full
`sha256`. The pinned UTF-8 JSON envelope contains:

- `schema: dlva-beta-evidence/1`, exact `gate`, `kind`, `status: PASS`;
- the exact `candidate_receipt_sha256` and `source_commit`;
- `performed_by`, timezone-qualified `recorded_at`, `run_complete: true`,
  `snapshot_sealed: true`, and `is_fixture: false` for actual/native evidence;
- `assertions`, containing the required facts in `tools/beta_acceptance.py:GATES`
  and its quantitative/coverage fields;
- at least one `attachments` entry, pinned by absolute path, size and SHA-256.

Native/restoration evidence additionally requires `observed: true`, `run_id`,
and `native_context` containing exact `engine_sha256`, `cfg_sha256`, `mod_root`.
Attach the controller's observations, closed log segments and necessary images or
state tables. Mark logs `type: native_log_segment`. All attachments must live
under explicit `evidence_roots`, outside the candidate/protected roots.

`native_diagnostics` scans only these named segments. Error levels, assertions,
Thorn failures and crash markers block its pass; each warning still needs human
review. The small scanner is not an exhaustive engine-log parser. Fix genuine
errors, record benign messages transparently, and do not suppress diagnostics to
obtain green output. Diagnostic evidence must span the entire qualifying run,
including fresh start, turns, restart/reload and both battle paths.

`source_regressions` is a fixture-regression gate, not native proof. Supply integer
`tests_run`, `failures`, `errors`, `skipped`, `required_tests_run`, `required_skips`.
Required skips must be zero; attach all skip reasons and review optional skips.
`mechanics_composition` requires all seven `CORE_GROUPS` and
`core_has_player_toggles: false`; native mechanics requires the same seven IDs in
`groups_exercised`. `native_multiturn` and `native_calendar` require
at least four consecutive completed turns plus their initial state in
`turn_sequence`. `native_save_restart` requires distinct positive
`save_process_id`/`reload_process_id` and every restart/control assertion.

Both mechanics gates also require `assertions.mandatory_behavior_coverage`:

```json
{
  "review_complete": true,
  "held_behavior_paths": 0,
  "required_behavior_complete": true,
  "limitations": []
}
```

This is a reviewed evidence contract, not a default declaration. Populate it from
the actual composed source and completed same-candidate native cases. Any positive
held-path count, incomplete behavior or declared limitation leaves the mechanics
gate HELD. Missing/malformed coverage cannot pass. Clean logs, all seven group
names, intact ancillary definitions, 48 preserved trait programs or 15 preserved
education programs do not establish complete acquisition/state behavior.

`mechanics_limitations` in the ledger preserves explicit issues with `id`,
`state` (`UNRESOLVED` or `RESOLVED`) and `description`. Any unresolved issue blocks
both mechanics gates even if another envelope claims zero holds. It remains in
the output when no candidate is designated. A RESOLVED label alone is insufficient:
the two mechanics gates still require pinned, matching source/native coverage.
`complete_mandatory_mechanics_qualified` additionally requires candidate identity
and source-integrity passes; it is false after readset drift.

### Thorn beta limitation

The reviewed Features source report has 349 held behavior paths: 340 Hanse-founder
rules, two Hanse-admiral routes, three title-grant routes, one Grus relic route
and three trait rules. Hanse founding retains 15 of 35 original four-town
combinations for each of 17 factions (255/595 total); admirals retain 14/16
acquisition paths. Education's 15 audited programs remain intact. The integrator
has subsequently described a narrower 348-path proposal retaining capital
cleanup; pin its actual successor before assigning a count to that candidate.
Neither count supports a complete mandatory-mechanics pass.

If that source-safe startup hold is used in beta, state the limitation explicitly.
This checker continues to hold complete mechanics acceptance; a limited-playability
review and full required-feature qualification are separate conclusions. Native
start/load evidence alone does not prove either complete mechanics or safe save
migration. Existing Seat_of_Power state and cleanup need explicit restart/save
cases on the final composition.

Campaigns owns any alternative implementation. No safe equivalent is established
by these QA findings. Restoration needs a reviewed real native identity and seven
distinct Hanse ownership nodes; assigning Thorn to one of the existing six changes
four-town predicates into three-town predicates in some cases. The old text maps
Thorn to MARIENBURG and does not itself admit a modern alias. Keep the inferred
Arhus/Aarhus proposal separate from established map binding. Rebase a reviewed
repair after Features emits and before final managed hashes; do not reinstall an
old whole-file overlay or treat exact byte restoration of unbound text as repair.

The checker verifies exact inputs again before returning a result. Changed,
missing or malformed evidence cannot produce readiness. It reads only nominated
files, refuses symlink/reparse paths and writes a new report without replacing an
existing artifact. Keep the ledger itself in a trusted isolated QA directory.

## Prioritized native matrix

Only the designated native controller executes this matrix after the protected
A/B ends, offline blockers are resolved and the new candidate is pinned. Use
fresh named test saves and the normal launcher. Preserve user work and use normal
process exit. A hang/crash stops that sequence for diagnosis; do not dismiss
assertions, force a pass or repeatedly relaunch an unexplained failure.

| Order | Gates | Required observation and evidence |
|---|---|---|
| P0 / before launch | source, map/town, troops/recruitment, mechanics/calendar, terrain/resources, packaging | Exact composition/preimages and payload readback; stable IDs/dimensions; all beta-faction unit/recruit paths; explicit calendar/core scope; protected water/markers and intended distribution. Six known town conflicts and two port assertions require actual-candidate dispositions. |
| P0 / fresh start | native_new_campaign, native_diagnostics, native_ui | New 1180 campaign from menu on a declared beta faction; expected summer/date/control; inspect full fresh log and readable campaign controls. An existing save cannot substitute. |
| P0 / map interaction | native_movement_ports | Move land army, enter/leave settlement, use a port and sea route; exercise corrected conflict sites by stable ID/current coordinates. Record each route and result. |
| P0 / progression | native_multiturn, native_calendar, native_recruitment, native_mechanics | Record initial date/season/year/turn, then at least four consecutive end turns with AI completion/control; cover a full declared season cycle and year boundary. Complete recruitment and use the unit; exercise every required base group with reachable, reproducible cases. |
| P0 / persistence | native_save_restart | Save this run, exit normally, verify process end, restart normally, reload the same save, verify state and perform another action. Record both PIDs, save identity, date/turn, army/recruitment state and closed logs. |
| P0 / campaign battle | native_campaign_battle | Fight to a real conclusion, view results, return to strategy and verify the surviving army/state persists. A loaded battle or partial combat fails this gate. |
| P0 / custom battle | native_custom_battle | Enter custom battle, issue orders, finish it, view results and return to menu. Exercise beta faction assets and capture any missing model/UI/error evidence. |
| P1 / declared breadth | native_ui, native_recruitment, native_mechanics | Repeat roster cases for distinct faction/unit/recruit/mechanic paths; record supported video modes and widescreen result through the controller's existing A/B evidence if it matches this exact candidate/context. Check terrain/resources visually and their gameplay behavior. |
| P0 / closeout | native_diagnostics, safe_restoration | Review all closed run logs; no unexplained assertions/Thorn errors. Exit owned processes normally. Compare named protected before/after files; preserve user saves/settings and document intentionally retained preferences. Only declared test outputs may differ. |

Known baseline risks are tasks to resolve or explicitly scope before release,
not freshly reproduced defects of a future candidate: Pecs, Zagreb,
Panticapaeum, Tunis, Thapsus, Northern Yucatan town conflicts; two port assertions;
widespread unrest/balance; incomplete activation of the seven required base
groups; and authoring/native calendar divergence. Current ownership stays with
the campaign/mechanics/map owners. Do not apply old coordinates to changing maps.

## Commands

Use the supported Python interpreter with `-B`; no game directory is required for
the protocol tests. From the staged/repository root:

```powershell
& $qaPython -B -m unittest discover -s tests -p test_beta_acceptance.py -v
& $qaPython -B tools/beta_acceptance.py --ledger C:\QA\candidate-ledger.json --report-new C:\QA\assessment-unique.json
```

Exit 0 means all evidence gates meet the recorded protocol and are ready for
integrator review. Exit 2 means not beta-ready; examine FAILED/UNRUN/HELD separately.
Exit 1 means invalid input or inability to safely publish a report. No exit code
authorizes installation or native control. Requalify affected gates after any
candidate/config/engine change; never carry forward old native passes implicitly.
