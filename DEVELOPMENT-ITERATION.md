# Integrated 1180 development iteration

This is the single source/workflow entrypoint for iteration
`1180-development-20261103-03` on `main`. Use Git HEAD as its source identity.
[The machine-readable checkpoint](CURRENT-DEVELOPMENT-ITERATION.json) joins the
accepted campaign contracts, optional feature builder, readable-name proposal and
the separately observed native runtime.

The isolated R13 runtime reached England's campaign map and a user-driven turn
transition to the displayed year 1181. Its 18,694-file manifest is
`47dbd282efcd2c62ec917c427b9d37cc37c41f339f73286c02a427efdf5db080`.
[Evidence and reversible repairs](reports/coordinator/runtime-native-r13-20261102/README.md)
record the creator/town-host fixes and remaining 13 assertions. Save/reload,
controlled movement, battle and native four-turn calendar remain untested.

The current local experimental build is under the existing Steam game's
`mods/DLVA_R9_RuntimeTest`. Its historical technical folder name does not identify
the actual R13 content. The 3400 x 1540 map includes the later user crop; it is
not the unchanged nominal 85-percent canvas. The recorded executable/config
hashes and manifest identify the tested bytes. Its old `Launch-DLVA.cmd` remains
a deliberately disabled static stub. The actual test used the reviewed monitored
harness and save/output protection; this checkpoint does not activate a new
launcher or resume desktop control.

Main's active `data/` tree remains the separately declared source/editor baseline
in `CURRENT-BUILD.json`. The experimental runtime repairs are published as
reproducible small deltas and evidence, not silently substituted into that tree.
Rebuilding the complete local runtime still requires its exact trusted external
source payloads; a bare source download is not a six-gigabyte runnable install.
The later Ireland editor rename is preserved and its inverse is prepared, while
the open editor sessions remain untouched.

The nine selected authoring starts are **1060, 1100, 1180, 1225, 1280, 1330,
1380, 1428 and 1444**. Summer 1180 is under development. The official scenario
fields remain unknown until reviewed; retained earlier research is not silently
retimed. The authoring quarterly calendar does not activate M2EX dispatch or
change the runtime's 0.50 fixture.

The required mod-feature source pipeline is now
`tools/build_base_mod_systems.py` with `config/dlva-mod-features.json`. It composes
seven mandatory Vanilla++ groups, including DLV titles and education, and rejects
player enable/disable switches for core systems. The old four-false profile is a
developer fixture only. [Required base workflow](docs/REQUIRED-BASE-SYSTEMS.md)
distinguishes actual composed source payloads from the still-held native loader,
map/title, aging and save gates. No core feature has been silently activated in
the proven runtime.

The first 1180 campaign writing is implemented in the authoring source: an
opening, twelve faction-description bodies, three historical chronicles and six
choice drafts. The event catalogue now has 25 entries while the original 22 are
retained. `tools/render_campaign_description_bodies.py` generates a new UTF-16
candidate by key, preserving existing titles and unrelated bytes. Active native
descriptions, event execution and major/minor selector enforcement remain held;
the source builder is not a claim that those native hooks run.

[Owner-delivery admissions](integration/OWNER-DELIVERIES-20261103.json) identify
actual code/data implementations versus reference proposals. Map/environment,
asset and genealogy research is not relabelled as installed terrain, units or
characters merely because its own audit passed.

[Readable faction-name metadata](development/faction-readable-display-v1/README.md)
uses basic English names followed by full English names, preserving all technical
IDs. The integrator replayed nine exact label-only inverses and checked all 93
selection values. This is an admitted catalogue and held recipe, not a claim that
the external editor's raw-key prefix has been replaced. No supported override
has been identified in the inspected settings or documentation.

For the source checkout, hydrate required LFS assets, then run:

```powershell
python -B tools/verify_current.py --root .
$dlvaIterationCommit = git rev-parse HEAD
python -B tools/preflight_editor_source.py --root . --expected-commit $dlvaIterationCommit
```

These check the current source declaration and clean checkout, not R13 game
playability. Runtime and source profiles retain separate identities until their
remaining admission gates pass. No archive or executable replacement is part of
this iteration. Autosave was selectively restored to its original one after the
game exited and a fresh no-game-process probe passed. All other preferences and
three named saves remain preserved; [the cleanup receipt](reports/coordinator/runtime-native-r13-20261102/POST-RUN-CLEANUP.json)
records the single-byte inverse. Desktop control remains paused.

The next map increment is the [Ometepe/Rincón source component](docs/ometepe-rincon-component.md).
Its guarded consumer composes six bounded native ledgers and one crosswalk field
for the exact cropped R13 or tested Runtime47 receiver. Main's active older grid
and count preconditions deliberately reject it. No tested runtime is overwritten
and no desktop test was performed. The Guanacaste optimization and dated island
affiliation remain separate holds. This is executable component source, not a
claim that Main's visible map or the proven game has received it.
