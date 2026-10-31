# Campaign Editor load incident — current host evidence

Map Development chat `01a18ee9-1470-77e6-b8de-0b3663bd00dd` owns repository/editor
diagnosis. Existing Windows task `01a18f92-6e0e-73a3-8bc6-d536537320fd` supplies
actual local evidence and coordinates the user's pending render check. No
competing source-library, desktop-cutover, Steam BASE or other-mod work is implied.

## Current conclusion and exact next step

The current repaired **Steam copy** has verified map assets matching latest main,
but **editor rendering is not yet observed**. The latest supplied screenshot named
a **different C:\Modding copy**. Its exact region/height files were absent at the
17:05UTC host read; no pointer OID could be read there. That path was not repaired
or changed. Do not attribute an error at that path to the Steam repair's bytes.

The Windows owner has already asked Ian to open the existing
`C:\Users\ian_c\Documents\DLVA\RTW-M2TW-Campaign-Editor.exe` and select:

```text
C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus-Lo-Vult-main\data
campaign: Ascendance_Editing
```

Retain that pending question rather than asking for another upload or repeating
asset replacement. Confirm the actual chosen data path and visible map/current
error. If the intended target is instead the C:\Modding copy, first coordinate
that distinct root and its current files with the existing migration owner; do
not populate or replace migration-tree assets as a side effect of this incident.

## What the Windows task actually verified

The earlier12:51:56UTC repair was valid for its then-current 1,607-file loose copy:
99pointer assets restored, no other changes, zero pointers. Later metadata/file
state showed that copy had been reintroduced/replaced after hydration; the old
receipt did not describe the current files. Fresh reads again found133-byte region/
height pointers with TGA-interpreted type114/bpp103, plus radar pointers. There
were no campaign-specific region/height overrides.

The new repair under the exact Steam mod root counted **1,861 files and101LFS
pointers**. It restored exactly **99TGA/HGT pointers** to their exact matching
`a5b0a35176f36d73d5e73385f2a66d19546bb5a5` staging OIDs. Two ZIP pointers were
intentionally left untouched under Ian's direction. Post-check: exactly99files
changed, none added/deleted/unexpected, **zero image/height pointers**. All98TGA
files fully decode with Pillow. Signed HGT is8161×4081, finite, with observed
range approximately−3122.2561 to5706.7632. All391active native files match
CURRENT-BUILD exact sizes/hashes. Original pointers and atomic-swap backups remain.

The inspected copy's CURRENT-BUILD declares **2026.10.31.3**. The Windows owner
independently fetched latest main **`2a1a29f399e667917f46456db9054938c9b698c5`**,
Source Edition **2026.10.31.4**, and confirmed all391native entries match that
repaired copy exactly. This establishes **native asset parity**, not full checkout/
metadata parity or clearing the separate Windows staging validation failures.

| File | Current verified format | SHA-256 |
| --- | --- | --- |
| map_regions.tga | type2/24bit/4080×2040 | ec1166297a0bfce02a06cc3ee2e87040a3c9e6274e8d7a2685f025664d23ec9c |
| map_heights.tga | type2/24bit/8161×4081 | 9486277b38fcbd6165354ff7cc798658c4deea0d6c331c26d9948516dbac4c52 |
| map_heights.hgt | signedfloat32/8161×4081 | b2db66a8062c38bfe1c5b47fac7d8c20b1b6ca5e41e243d85467189ca948b732 |

No Campaign Editor process/window was running during capture. The existing EXE
is37,637,737bytes (Oct26 timestamp); no editor launch or unsaved-state modification
occurred. `C:\Users\ian_c\AppData\Local\M2EX_Campaign_Map_Builder` was found,
but its contents are not yet captured. No config hints were produced by the
process-based capture. The supported UI controller failed initialization twice,
including reset, with kernel-assets path error `os error3`; it did not render the
map. No successful GUI-control or native game outcome is claimed.

## Preserved host receipts and provenance

Evidence root:
`C:\Users\ian_c\Documents\Codex\2026-10-30\task-2\editor-repair-20261031T1623Z`.
These are **relayed Windows observations**; this Linux owner has not directly read
those host files or controlled the Windows editor.

| Relative report | SHA-256 |
| --- | --- |
| host-before/EDITOR-PATH-EVIDENCE.json | ad5513deb7a3ac24f7dc2fd949a13cd16b808527a8f69b73e414757b67202b0a |
| host-after/EDITOR-PATH-EVIDENCE.json | b3c46e1053507e91bf12e741b3bbf68a5865dcc33c3f16d366d5a3d686af90ba |
| POST-HYDRATION-VALIDATION.json | 6abf66d7e2dce367a14ddebc4d73b373ba852557a8700b0e4053834bf299420e |
| ASSET-DECODE-AND-NATIVE-VALIDATION.json | 054ec1b2c1a5c08154b028749474d50c66495b77d5d1edf75d9992f2b60ae7c2 |
| OTHER-ERROR-PATH-READONLY.json | fb98932c66bafbea4f5a3a6e8a6f446f21b8c79003696e767b35a2b84e29fce5 |

Earlier12:51receipt, still historical:
`editor-lfs-repair-20261031T123854Z/POST-REPAIR-VALIDATION.json`, SHA-256
`ef542e69b6ce42adfe7dea0dab2c8694db103602dc1203000825320a2568aea4`.
Do not discard earlier receipts or reinterpret them as observations of later files.

## Capture script correction and scope

The original script at commit `5ce60ecea1dd18ccc4a0919d4a717383648a266e`, SHA-256
`3160c3b7efef2272fe03aba5f70d4c9713822f4550b755ddaf48268cef819baf`, was parsed
and run successfully by the Windows owner before/after the latest repair. Its
hardcoded `SourceEditionUnderComparison=2026.10.30.3` label was wrong for the
later .31.3 copy and must be treated as historical annotation, not observed metadata.

Schema2 now reads the inspected root's `CURRENT-BUILD.json`, records its identity
and declared edition/checkpoint in `ObservedBuildMetadata`, and derives
`SourceEditionUnderComparison` from that declaration. Missing/invalid metadata
produces a recorded error and null edition, not an invented label. Declared
metadata is not proof of selected UI project, loaded bytes or full source parity.
This small correction has not yet been executed on Windows; the prior successful
host execution applies to the original script only. No additional capture is
needed merely to reconfirm the already relayed repair while the render question
is pending. If reused later, parse the revised script before execution.

The script remains read-only for mod/editor/cache state, with output only to a new
external evidence directory. Existing invocation and optional EditorPid remain.
No settings directory, EXE, Steam BASE, other mod, cache, source-library migration
or desktop source is modified. No new archive is created. Keep J04/held candidates
separate; no conversion, candidate substitution or cumulative stacking is a fix
for a selected path containing LFS pointer text. The114/103signature exactly matches
pointer-text bytes, but any new error still needs its actual resolved path/bytes.

Once the pending manual check returns: record the exact selected path and actual
render or current error. A visible render can close editor loading for that exact
copy only. It does not prove game/campaign/battle/end-turn/save/reload qualification.

## Stable-source coordination after PR16/17/18

The user-merged metadata/capture fix at2da8dc5 is retained, not cherry-picked twice. Main200029477 includes the completed map-review and historical campaign/unionQA deliveries. Canonical native files remain unchanged; merged H05/J04/C07/F03 source experiments remain held review and are never stacked or silently applied.

The current continuation retires ZIP delivery and prepares only hydrated source, explicit391-file native preflight and a no-arguments existing-editor launcher/manual data selection. The most recent Windows relay identifies the running editor under SteamROOT/RTW-M2TW-Campaign-Editor.exe (GUI924, launcher40368), superseding the older Documents executable location as a current observation. Ian then replied Saved and closed, and CIM confirmed none remain. No further UI binding is requested after the user interrupted getApp.

Ian reports the repaired Steam map opened: retain USER-REPORTED map-open success, not agent-observed GUI/gameplay. The later no-descr_sm_factions dialog is not missing repository data: the host and repo both have the83063-byte93-record file at data/descr_sm_factions.txt with SHA90c7e3ed2b1c8c927b55818e5294477a2c9e8707d6ca729117d51c5587b5fa91. Resolve the actual data-root/config/reader path without duplicating definitions into the campaign directory or modifying loaded files. Windows staging/preflight/switch actions remain with the single existing Windows task.
