# Deus Lo Vult: Ascendance - completed development source

The current completed-source baseline is **`dlva-source-20261113.1`**.
See [the source baseline](docs/SOURCE-BASELINE-20261110.md) and
[`CURRENT-SOURCE-BASELINE.json`](CURRENT-SOURCE-BASELINE.json) for the beta build
tools, tested bounded garrison source, validation and remaining native gates.
The [November 13 synchronization baseline](reports/source-synchronization-20261113/BASELINE.md) admits the reproducible PR #24 research source and eight reviewed inactive feature-tool files. The shared claim ledger is [AGENT-HANDOFF.md](AGENT-HANDOFF.md). Final faction keys, full foundation assembly and native qualification remain separate gates.

This source update changes no installed game or save. The retained build and
historical native-input instructions follow.


The [England Defence20 source option](integration/playability-controls-20261110/england-defence20/README.md)
retains the exact later beta control that passed three idle rounds and a full
save/process restart/reload with all21 English holdings and20 added garrisons
intact. Its evidence, original build identity and limitations are bound together;
it is not a whole-campaign or every-settlement-commander acceptance. The
installed test mod was restored to I-03 after testing.

Use **`tools/build_current_1180.py`** for the current map and campaign source.
[Build instructions](profiles/1180-observed/README.md) cover the exact native
profile,retained donor inputs and one new-output workflow. The full cold build
reproduced the observed18,694-file campaign before deriving relative controls.
The generated launcher is currently blocked by Windows script policy; no policy
change was made. The reconstructed build has now passed the bounded
[native smoke session](reports/coordinator/runtime-cold-1180-20261103/README.md):
England campaign start, one AI/player round, in-process save/reload, a local
bodyguard move and a resolved custom battle. Remaining access, dependency,
historical and balance limits are explicit. The repository's root `data/` is retained
legacy4080x2040 input. Use the generated build's `data/` for the current3400x1540
candidate. It contains actual source map files and repaired town platforms.

The subsequent [paired town-host/model-key repair trial](reports/coordinator/runtime-repaired-1180-20261103/README.md)
also passed a full application-restart save reload. Its exact receipt and source
remain distinct from optional terrain or site candidates. New builds must be
tested under their own identities; source verification does not transfer native
results to changed maps.

## Retained source/editor baseline and provenance

Start with the [integrated 1180 development iteration](DEVELOPMENT-ITERATION.md) for the campaign authoring workflow, required base systems, held readable-name catalogue and exact native-test identity. It distinguishes Main's active source from the newer isolated R13 runtime and its remaining gates.

The [November 2 experimental R13 runtime checkpoint](reports/coordinator/runtime-native-r13-20261102/README.md) reached England's campaign map and a user-driven turn transition. Its repairs and remaining assertions are recorded separately from Main's active native map. The [portable creator candidate tool](docs/runtime-region-creators.md) now reproduces the tested 489-field correction without changing scenario ownership or installing a runtime.

The [Ometepe/Rincón cropped-map component](docs/ometepe-rincon-component.md) is now available as a guarded source builder. It preserves the tested town repairs when composed against Runtime47; it does not install over that runtime or Main's older active grid.

The retained legacy source/editor iteration contains accepted Old World source `2c455baa0cf690614ab8d91005bbd7e52983fe13` plus admitted Greenland surface `7d0e65f97b8da88dc9c293823b8e06937c83bbeb`. Its root `data/` and receipts are preserved as providers/history; use the generated build's `data/` for current1180 work. [Opening instructions](OPEN-IN-EDITOR.txt) distinguish these paths.

Ian confirmed **"Map and Factions load correctly."** on November 1, 2026 for local qualification commit `49795c6ddf2acfb3221883b526f6633bbdfb30fe`. This is user-observed editor verification; no automated screenshot or campaign-gameplay result is claimed. Twelve ordinary history-only merges retain that exact qualified tree. The [retained-history and status index](reports/coordinator/HELD-HISTORY-RETENTION.json) records every original branch tip, actual retention parent, receipt and hold.

Publication implementation `4bec3f6067672ae7ffea5726f511f9b13e4def4e` has the exact same qualified tree `f4f69c322d7ed6c1b1d74b7ba09e6fc6f3a195fe`. The [commit/tree equivalence map](reports/coordinator/PUBLICATION-COMMIT-EQUIVALENCE.json) connects14 recreated, previously unpublished session commits to their local originals. Original qualification receipts retain their actual local IDs; no rerun or prior publication of those local commits is implied. The current history-retention anchor is `d574012130ed9bd6b1224651519b3a3ac678b0fe`.

| Native comparison | Changed files | Files preserved exactly |
|---|---:|---:|
| Historical Main `b3b84e4` | 5 | 386 |
| Accepted Old World `2c455baa` | 3 | 388 |

The five changed native files are regions, features, height TGA/HGT and roughness; Greenland adds only the latter three. All 1,844 town and 625 port coordinates, 547 owners, region IDs, coast, ground and ice/access remain preserved from accepted Old World source. The 31 existing Greenland mainland town platforms follow the explicit selected-model relevel profile (262 positive nodes). Modern surface evidence supports coarse ice relief; medieval thickness and engine behavior remain unqualified.

Qualification covers 119 affected tests (15 new admission regressions), 25 default source gates with SciPy blocked, six clean-pin editor-preflight checks and the nonlaunching editor diagnostic. The frozen Greenland payload passed 86 consumer checks, three platform-profile checks, 17 regressions and a cold 86-check replay; cold-build and rollback bytes are exact, and an independent oracle reproduced all 14 delivered arrays. The historical generic no-relevel elevation audit remains FAIL; the explicit selected-model platform proof is preserved separately. Checks retain their recorded source/readset scope; a full Windows/gameplay suite is unqualified.

From a clean Main checkout, hydrate source assets and use the existing qualified Python environment:

```powershell
git lfs pull --exclude="downloads/**,**/*.zip"
python -B tools/verify_current.py --root .
$dlvaSourceCommit = git rev-parse HEAD
python -B tools/preflight_editor_source.py --root . --expected-commit $dlvaSourceCommit
```

No new ZIP is required. Political-allegiance prototype code, the revised campaign builder with unresolved CD-QA-01, and unselected earlier map experiments remain inactive. Corrected authoring/research payloads already accepted into source stay preserved; history-retention merges activate no additional code or maps.

The source-library owner reports physical consolidation complete: **145,083 files**, with parser checks completed. Whole runtime reference closure remains a separate validation scope. The [source-library provenance record](docs/SOURCE_LIBRARY_PROVENANCE.json) preserves an earlier metadata snapshot; its in-progress fields do not describe current physical completion. The live library stays under its existing owner's control, and selected runtime assemblies retain their own exact-byte and native-observation receipts.

Runtime recovery finalized 18,693 payloads, 10 readsets and 10 canonical world rasters from local qualification source49795c6. One 120-second AI-only attempt reached ProcessInit, DataBuild, world allocation and passability/defence INFO reporting before its exact-PID watchdog stopped it. Initialization remains **incomplete/unverified**: no fresh native error/fatal/crash report, completed cache, campaign start or AI turn was established. The INFO log identifies no bad region, native fault or demonstrated hang. Preferences and all10 world rasters stayed unchanged. The [inactive recovery evidence](reports/coordinator/runtime-recovery-20261101/README.md) preserves the exact scripts,26-test result and receipt hashes. The old `e47832b` Castile failure stays historical. Human Castile/control, navigation, battle, end turn and save/reload remain unrun; whole-map completion and final locations/holdings remain open.
