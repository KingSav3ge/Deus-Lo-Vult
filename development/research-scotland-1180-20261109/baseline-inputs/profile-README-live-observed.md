# Current 1180 development build

The supported build entrypoint is `tools/build_current_1180.py`. This profile
contains the actual cropped map, corrected campaign source and runtime repairs
used by the observed England 1180 campaign. It is not another map proposal.

Hydrate Git LFS first. From the repository root, verify inputs or create one new
build directory whose parent already exists:

```powershell
python -B tools/build_current_1180.py --donor-backup D:/DLVA-Source-Unification-Backup-20261031T123413Z
python -B tools/build_current_1180.py --donor-backup D:/DLVA-Source-Unification-Backup-20261031T123413Z --output-new C:/path/to/new/Deus_Lo_Vult_Ascendance
```

The backup argument is an explicit local input, not a hardcoded dependency on
that drive letter. It must contain the exact retained original donor payloads at
the relative paths in `BUILD-INPUTS.json`. The existing physical shared library
contains transformed and conflicting variants; it is not an interchangeable
binary substitute. No original donor models, movies or executables are uploaded
by this profile. Nine CAS fixes and one model-database fix use bounded byte-edit
recipes against exact original inputs. Existing source and runtime files are
never replaced. There is no game-launch or installation operation in the builder.

The recipe reconstructs all 18,694 managed files / 5,994,305,442 bytes of the
observed profile before deriving portable controls. It uses only this checkout
and the reviewed original donor backup. It does not copy an existing runtime or
depend on an old Codex task directory. Only 30 selected source payloads are added;
367 native files and five existing native overlay files are reused. The actual
native map has 3400 x 1540 cells, 6801 x 3081 paired height nodes, and 6800 x 3080
roughness samples. This is the later user crop, not the unchanged nominal
85-percent canvas. The default game campaign is the corrected full
`imperial_campaign`: 1,677 settlements, 65 actors, 71 unit records and 27 reserve
flags, summer 1180 at the observed 0.50 calendar. `Ascendance_Editing` remains the
separate partial editor scene.

The source payloads include the replayed 489 creator corrections, five town
moves, 14 region pixels and 22 paired height-node repairs, plus the exact current
crosswalk. They are actual native source files. The historical height-pair report
inside Data is retained byte-exact as an older reference; the separate
`SOURCE-ADMISSION.json` describes the final repair proof instead of relabelling
that report.

Default controls use the folder name `Deus_Lo_Vult_Ascendance`. The builder first
verifies the exact observed payload, then replaces its three historical controls
with relative controls. Only the mod path and autosave value change in the cfg;
all other cfg bytes stay exact. Autosave is enabled. These controls are a derived
configuration, not the exact configuration of the earlier observation.
The generated launcher checks placement under `Game/mods/<name>` and the pinned
M2EX.exe. It refuses an uninstalled staging directory or a different executable.

**Host limitation:** the receiving PC blocked `Verify-DLVA.ps1 -PayloadOnly`
because Windows has scripts disabled. No policy setting was changed and no
bypass was attempted. The generated launcher also depends on that verifier, so
its local execution remains blocked. Offline Python construction and full output
hash readbacks passed independently before this blocked action. A later native
session used a normal shortcut to the existing M2EX.exe, not the blocked script.
Its scoped results are recorded below. New builds now render a finite runtime-output
policy: 47 exact filenames observed during that session plus direct named
`saves/*.sav` files may be present after use. All receipt-bound sizes and hashes
remain mandatory, and unknown assets, duplicate case aliases, reparse points and directories
in place of generated files are rejected. This accepts generated-file presence;
it does not certify cache compatibility, save validity or output provenance.
New-build exact-file checks remain strict. The policy has 13 offline source/semantic
regressions; actual PowerShell execution and relaunch remain unrun under the host
policy above. Existing test-build controls have not been replaced in place.

For audit-only byte-exact reconstruction, `--controls observed` retains the old
disabled launcher and path-bound verifier. Those controls are historical inputs,
not a supported portable launch path. Do not run them to substitute for a fresh
native test. Late build failures retain the new partial directory for inspection;
the tool will never reuse it or delete it automatically.

`--saved-user-edits` explicitly selects an experimental layer. It merges the 496
saved third-cost values by stable unit ID into the observed EDU, preserving every
other engine-adapter byte and the native `ireland` ID. It also preserves the
three saved Editing-only settings: 0.25 timescale, rebellion and night-battle
flags. The full imperial campaign remains 0.50. There were zero old-value
conflicts; no formula was used to regenerate the saved values. Original saved
files and recovery copies are untouched. This layer has source/readback checks
but is unplayed and is not enabled by default.

Main's root `data/` remains the retained 4080 x 2040 source/provider used by older
qualification contracts. Open the generated build's `data/` for the current
cropped candidate. Replacing root Data alone would leave old crosswalk, counts,
scenario and qualification declarations inconsistent. The explicit profile
resolves that dependency instead of performing a blind raster substitution.

The reconstructed baseline at source29801a3 opened in Campaign Editor and M2EX,
reached England's summer1180 map, completed one AI/player round, saved/reloaded
within the same process, moved its bodyguard and completed a separate custom
battle. See the [exact native report](../../reports/coordinator/runtime-cold-1180-20261103/README.md).
Eleven town-access and two port assertions, historical/balance completion,
campaign battle integration, full-restart persistence, wider navigation and native
four-turn calendar remain open. The seven-group required-base tooling is retained
separately; this build does not silently activate untested mechanics.

Two later repairs are explicit, independent opt-ins on the same build entrypoint:

```text
python -B tools/build_current_1180.py --donor-backup <exact-original-donor-root> --repair host5 --repair ireland-model-case
```

Omitting --output-new verifies only, including selected repair bytes in memory.
Adding a new output first reconstructs/validates observed47, then applies selected
repairs and records their final hashes separately. Host5 changes eight existing
land pixels for five town host rings and ten crosswalk counts; six marker-conflict
cases remain held. The Ireland repair normalizes four faction-key initials in
the model database, preserving all model/texture choices. Neither repair is
selected by default or included in the native report above. Their paired native
retest at source `00706f2` passed editor load, England campaign start, one AI/player
round, manual save and full application-restart reload; see the
[separate repaired-trial report](../../reports/coordinator/runtime-repaired-1180-20261103/README.md).
Six town conflicts and two port assertions remain, and wider navigation and
battle tests remain unqualified on that trial. Schema-only never opens payloads.

Ometepe/Rincón is a separate guarded component. Use
`tools/build_ometepe_rincon_component.py --source <generated-build> --profile runtime47`
to verify that optional branch, and explicitly select a new component output to
materialize it. It is not included in this played-baseline profile.
The [Etna/Eryri full-build options](../../docs/current-1180-terrain-build.md)
are explicit `--terrain etna --terrain eryri` selections on the same supported
builder. They change 107 paired height nodes and 320 roughness samples when both
are selected, preserving all 2,247 current town/port pads. Without `--output-new`,
verification writes no payloads; a new full output records the selected terrain
and all final hashes separately from the exact observed replay. Defaults select
neither terrain component. The separate [three-file component tool](components/TERRAIN-DETAILS.md)
remains available for bounded review and does not itself create a runnable mod
or update an installed receipt. Native rendering and movement remain unrun.
The Sicily region merge and other density proposals stay separate.

The [coalesced Ometepe/Rincon full-build option](../../docs/current-1180-map-components.md)
adds `--map-component ometepe-rincon` to this same builder. It composes with host5
and Etna/Eryri without stacking whole-file component outputs. All optional map
components remain off by default and require separate native qualification.
Every production plan, including a custom `--plan`, must describe the complete
18,694-target observed profile; a partial plan cannot receive exact-replay proof.

The [Pecs inert source candidate](../../docs/current-1180-pecs-inert-source.md)
adds the explicit `--site-repair pecs-east` selection. Its finite profile
references and one-tile marker correction are checked; output requires
`--controls observed` and retains the disabled historical launcher. Portable
launch output, installation and native qualification remain held. Omitting
`--output-new` checks the selected sources without emitting payloads.

## Americas region optimization

The explicit default-off Americas aggregate now uses this same complete builder.
See [inert source instructions](../../docs/current-1180-americas-optimization.md).
It preserves definition ordinals and exact finite consumer pins, requires the
reviewed repaired terrain receiver, and keeps native activation held.

