# Native faction-status experiment — prepared, not tested

This is the next controlled investigation of `WORLD::determine_faction_status`,
not a demonstrated correction. The Linux executor has no intended Windows/M2EX
installation, Wine or PowerShell; no game/editor was launched here. Campaign,
battle, end-turn and save/reload gates remain open.

## Source and candidate identity

Use the exact qualified DLVA Source Edition `2026.10.30.3` on `main` after
checking its qualification/publication receipt, and record that source SHA.
Assigning the candidate edition alone is not publication proof. The canonical `Ascendance_Editing` fixture retains 547 source
assignments. Keep it separate from the manifest-pinned provisional runtime
overlay, with 1,297 provisional rebel towns, 65 characters and 71 units.

The verified overlay scenario contains 93 faction blocks and 27 completely
empty non-rebel actors. `slave` is a special populated rebel faction and is not a
dormant candidate. No actors, settlements, leaders, units or selection entries
are deleted, and no historical ownership is invented.

Edition 2026.10.30.3 accepts source/research evidence only. Its native files,
canonical registry, profiles and default overlay remain byte-identical to
2026.10.30.2 (and the same native/overlay inputs in 2026.10.30.1). The lifecycle
audit's 65 leaders, zero explicit heirs and 46 existing `spawned_on_event`
removals are not a crash diagnosis or a new native change proposal. Its research
packet does not assign rulers, ownership or dormant lifecycle state. Keep those
observations separate from the unchanged, previously prepared declaration
hypothesis below.

Prepare a new external, scenario-only candidate:

```sh
python3 -B tools/prepare_faction_status_experiment.py --output /tmp/dlva-dormant-candidate
```

Use a new appropriate external path on Windows. The tool verifies all 41 overlay
files before writing, rejects unsafe/existing outputs, and writes only the
scenario override plus `EXPERIMENT.json`. It adds `dead_until_resurrected` after
`denari` for each fully empty non-rebel actor. **Confirm native syntax and placement
against the actual supplied stock campaign before installing the experiment.**
The source comparison in earlier runtime notes was inherited and cannot be
independently checked against a stock campaign in this checkout.

Check the control and external hypothesis before native use:

```sh
python3 -B tools/verify_runtime_source.py
python3 -B tools/verify_runtime_source.py --scenario-override /tmp/dlva-dormant-candidate/data/world/maps/campaign/imperial_campaign/descr_strat.txt
```

This is a bounded checker for the recorded fixture grammar and cross-file
bindings, not a universal M2EX parser. Unsupported new records need reviewed
parser support. Passing means consistent source references and preserved data;
it does not prove declaration syntax, native lifecycle behavior or campaign entry.
The actor inventory and `reports/coordinator/runtime-registry-context.json`
distinguish engine-empty actors from historical absence. January-1 research
statuses do not certify the summer fixture, and formation designs provide no
implemented resurrection adapter.

## Capture the actual installation without running it

Use Python on the Windows test machine with real paths replacing these
placeholders. The output directory must be new and outside the source checkout,
installed mod and executable directory:

```sh
python3 -B tools/capture_runtime_identity.py --source-root . --mod-root "PATH/TO/TEST/MOD/dlv_ascendance" --executable "PATH/TO/SELECTED-M2EX.exe" --output "PATH/TO/NEW/CONTROL-EVIDENCE"
```

Run again with a different new evidence directory after applying the scenario
override. The collector checks source declarations, hashes the effective native,
donor and overlay inventory, records missing/mismatched/unexpected files, and
captures executable, configuration and cache identities. It never launches an
executable or modifies the source/installation. Exit 0 indicates exact expected
file identities with a recorded executable; exit 2 means evidence was captured
with differences, including an unknown executable or extra cache/staging files;
exit 1 is a collection/input failure. Read the report, not just the exit status.
The candidate scenario is expected to differ from the unchanged default-overlay
hash. Confirm its exact experiment hash and every other difference explicitly;
do not change the default manifest to make the comparison green.

File and cache timestamps do not prove freshness, and inventory does not prove
which config/cache the engine loaded. Retain fresh native logs and operator
observations separately. All collector-native gates remain `not_run`.

| Scenario | Bytes | SHA-256 |
| --- | ---: | --- |
| Unchanged runtime control | 377599 | `5b1da5af9f007fcafea600bbc9125789194902c3b28e3c9f9fe9518e0550ac85` |
| Prepared hypothesis | 378220 | `88dadb01ffc2c619e9ec032cc8bd9a1c164b0c8cd7d5238b19fb1b7213b5f179` |

The exact 27 additions and inverse-restoration proof are recorded in
`reports/coordinator/dormant-experiment.json`. The original overlay manifest and
canonical fixture are unchanged. A declaration may change lifecycle behavior;
syntax acceptance, campaign entry and historical appropriateness remain separate
questions. Do not make this override the default overlay without native evidence.

## Intended target and inherited evidence

Target mod:
`C:\Users\ian_c\Desktop\Build M2EX DLVA\Medieval II Total War EX\mods\dlv_ascendance`.

The recorded M2EX development x64 build is `078b01a2c` (Oct 5, 2026). Its original
executable hash is `4a4e204658a80067be9af737e4357a67b9109dc284f0c8df78acc12163cd408d`.
The separately approved 64 MiB stack copy hash is
`89e6e573406ebf0e35fad3a8232ac225ff394d094ac27b1427adddb8c49278aa`.
Do not modify the original or introduce a new binary experiment.

On predecessor `e47832befd58fa5f21b938829d6bb6ac248d935d`, map compilation and
faction selection were observed, followed by Castile (`spain`) campaign-start
stack overflow `0xC00000FD`, `world.cpp:6076/6101`. The stack-reserve copy also
failed. Those observations do not qualify the refined successor map.

## Controlled Windows A/B procedure

1. Use a separate approved test installation and preserve the installed source,
   donor files, original executables, saves, logs and reversible backups. Validate
   donor inputs with `tools/prepare_runtime_overlay.py --verify-donors-only` before
   staging. Hash the full control installation, canonical map, applied overlays,
   launch configuration and executable; record selected campaign/faction and args.
2. Establish a **control for the exact selected native source**. This evidence-only
   edition changes no native file from editions 2026.10.30.2 or 2026.10.30.1.
   A cache independently compiled
   from these exact rasters may be reused with its recorded evidence. The older
   e47832b cache predates the one-pixel refinement and cannot qualify it. If no
   matching cache exists, preserve the old cache, rebuild against the successor,
   and record its hash, bytes, timestamp and compilation logs. Test faction
   selection and campaign entry with the unchanged runtime
   scenario. Record the actual outcome, even if it differs from the inherited crash.
3. With native declaration syntax confirmed, replace only the scenario in the
   separate test installation with the prepared candidate. Keep executable,
   assets, map rasters, newly compiled control cache, launch settings and selected
   `imperial_campaign`/`spain` identical. Do not rebuild the map between these two
   scenario-only cases. Capture parser results, campaign-entry behavior and fresh
   logs. Restore the control afterward.
4. A changed failure is diagnostic, not a pass. If campaign entry succeeds,
   reproduce it and check intended dormant/active actor behavior. Then qualify
   representative battle loading/resolution, movement/ports, end-turn processing
   and save/exit/reload on that exact candidate. Keep other gates explicitly unrun
   until exercised. Do not relabel the sandbox a certified historical bookmark.
5. Return the exact control/candidate source SHA and file hashes, executable and
   installation identities, cache evidence, commands/selection, timestamps,
   fresh logs, actual results and restoration confirmation. Review the experiment
   before any separate change to the default overlay or a runnable release claim.

Portable regressions prove hash/path safety, exact additive restoration and
unchanged actor/ownership data. They do not validate native lifecycle semantics.
