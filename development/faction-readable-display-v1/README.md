# Readable faction names: held successor

The 23:53 UTC user clarification replaces the earlier internal-key interpretation. The desired presentation is **readable basic English name - full English name**, for example `England - Kingdom of England`, `Castile - Kingdom of Castile`, `Georgia - Kingdom of Georgia`, and `Ireland - Irish Kingdoms`. Where a complete name already serves both roles, retain it once. Unknown titles remain unresolved.

This is a label-only proposal. Its ID remains `ireland`; it must never become `kingdom_of_ireland` to affect a dropdown. The proposed Irish title is an editorial description of the existing multi-authority Gaelic gameplay aggregate, not an assertion of one sovereign all-island Kingdom of Ireland in 1180.

The proposed catalogue preserves every original source record. It covers 93 editor slots, 526 pool records, 364 campaign references and 17 dated alternatives, with 1000 before/after rows. The 34 identity/date holds remain. No dated evidence is retimed, no pool row acquires a native allocation, and no identical text merges historical entities. Current selected years are 1060, 1100, 1180 / 1225, 1280, 1330 / 1380, 1428, 1444. The map campaign under development is summer 1180; source metadata from older research stays attributed to its original dates.

`NAMES.json` stores readable labels alongside unchanged original records. `EDITOR-DISPLAY-BINDINGS.json` supplies 93 pairs of immutable selected value and readable label. It is a presentation contract, **not** a configuration file claimed to be supported by the external editor. `ROSTER-1180.md` presents all 93 current commands and reserved slots; `ROSTER-1180.json` preserves the exact original AI/personality, actor, settlement and source fields, changing only the three presentation fields where needed.

## Ireland preservation and diagnosis

The integrator preserved the complete editor transaction and pre-edit backup before this review. The source is the exact named `ireland-user-edit-preservation-20261102T235600Z` handoff. This task used those copies, leaving the live candidate and both open editors alone. `IRELAND-RENAME-EVIDENCE.json` records an independent comparison: 15 native files contain 323 case-preserving key substitutions only; reversing those substitutions reproduces every preimage byte-exact. All original entries in seven localization files remain, alongside 131 new aliases. The current crosswalk still uses `ireland`, so the rename causes a binding mismatch. No unit, building or ownership deletion was found in the native transaction files. Unsaved detail state is not certified by this comparison.

Root owns the separate rollback. Do not apply this label proposal as a rollback or replace whole faction objects. Recovery must compare exact transaction postimages, restore only the verified rename transaction and check against the preimages while preserving unrelated user changes. New blank strength/unit/weakness aliases are not evidence that the original values disappeared. No rollback, symbol removal or source write was performed by this task.

## Exact label-only contract

`LABEL-ONLY-OPERATIONS.json` provides exact per-field old/new values, allowed fields and pre/post hashes for seven nominated Main consumers and the two R13 localization preimages. Store the full name in the primary localization value, the readable basic name in its `ST_` short-name value, and a composed readable label in catalogue/roster display columns. IDs and all other fields stay byte-exact. The staged Main and R13 postimages are isolated local QA outputs outside this additive patch; the R13 variants use the preserved R13 preimages, not an older Main geographic file.

These operations are **HELD, NOT APPLIED**. They target exact known bytes; a receiving preimage mismatch requires a fresh scoped comparison. Root's new schedule admission in `tools/verify_faction_display_names.py` is separate and must be retained. This patch does not replace that helper, any legacy naming contract, or any calendar configuration. The captured helper is only a reproducible source of encoding-preserving label replacement functions; receiving versions are checked separately.

## External editor limitation

Actual preserved editor 0.35.4 evidence shows `england - Kingdom of England` while the primary stored value is `Kingdom of England` and the short-name field is `England`. The editor supplies a raw key prefix. The newest parent-inspected image shows the renamed `kingdom_of_ireland - Ireland`; this does not make the rename a valid formatting method.

No supported readable-prefix override was identified in the reviewed official README, First steps or FAQ. Those currently document 0.35.5, whereas the observed installed version is 0.35.4. No executable disassembly, replacement, live UI interaction or unsupported API was attempted. Therefore **localization changes alone do not meet the requested dropdown presentation**. A supported display-layer hook must render the readable label while keeping the selection value equal to the stable ID. This remains an explicit external-editor integration hold, not a claim of impossibility. `EDITOR-LIMITATION.json` records the evidence, documentation URLs and bounds of the investigation.

When root resumes editor work, verify the supported hook in an isolated clone: desired label visible, selected canonical ID unchanged, label-only preview and exact preservation of units, buildings, owners, AI, portraits, symbols and bindings. Never derive identifiers from visible labels. Physical UI stop remains respected.

## Validation and supersession

The 26 scoped checks in `VALIDATION.json` passed: complete catalogue coverage, source records and holds, stable IDs, roster/personality preservation, exact Ireland reversal, preservation of original localization rows, nine exact label-only inverse checks and no active/UI writes. They do not certify runtime behavior or historical truth. The additive patch is separately applied in a fresh directory and checked against receiving Main without modifying it. The external editor adapter and post-change UI/runtime tests are unrun.

The old `FACTION-KEY-FORMAL-FORMAT.patch`, SHA256 `bda2d77222c7d9fd7a6bca661f319e090e5e68af161f462f7a46e7f849851553`, is superseded and must not be admitted or activated. It remains preserved unchanged for provenance; its local handoff and manifest are marked superseded. Use artifact `fp-faction-readable-basic-formal-display-v1` only as this held successor.
