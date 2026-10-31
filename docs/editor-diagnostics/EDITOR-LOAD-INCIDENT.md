# Campaign Editor load incident — active owner handoff

Map Development chat `01a18ee9-1470-77e6-b8de-0b3663bd00dd` owns this issue,
assigned by Ian through the existing Windows coordinator at 2026-10-31 13:11 UTC.
This is editor asset/path diagnosis only. No geography, game launch, executable,
Steam BASE, other-mod, cache-deletion or source-library work is authorized here.
Desktop source cutover under `Documents\DLVA\Deus-Lo-Vult` remains separate.

## Known evidence and current uncertainty

Editor: RTW & M2TW Campaign Editor 0.35.4; campaign `Ascendance_Editing`.
User-identified loose copy:
`C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus-Lo-Vult-main`.
Reported TGA error: type114 /103bpp for `map_regions.tga` and `map_heights.tga`.
Those fields exactly match interpreting the opening Git LFS pointer text as a TGA
header: byte2 is ASCII `r`=114, byte16 is ASCII `g`=103. This signature alone does
not identify the editor's currently resolved file or prove cached state.

The Windows task reports restoring all99 pointer assets (98TGA+1HGT) in that
exact copy to original OID bytes at12:51:56UTC: zero pointers remain, exactly99 of
1607files changed, none added/deleted/otherwise changed. Original pointers and
atomic backups remain external. Repair receipt:
`C:\Users\ian_c\Documents\Codex\2026-10-30\task-2\editor-lfs-repair-20261031T123854Z\POST-REPAIR-VALIDATION.json`,
SHA256 `ef542e69b6ce42adfe7dea0dab2c8694db103602dc1203000825320a2568aea4`.
This is delegated host evidence, not a fresh inspection by this Linux executor.

Expected repaired Source Edition2026.10.30.3 assets:

| File | Header | SHA256 |
| --- | --- | --- |
| map_regions.tga | type2/24bpp/4080×2040 | ec1166297a0bfce02a06cc3ee2e87040a3c9e6274e8d7a2685f025664d23ec9c |
| map_heights.tga | type2/24bpp/8161×4081 | 9486277b38fcbd6165354ff7cc798658c4deea0d6c331c26d9948516dbac4c52 |
| map_heights.hgt | signedfloat32/8161×4081 | b2db66a8062c38bfe1c5b47fac7d8c20b1b6ca5e41e243d85467189ca948b732 |

Ian still reports failure after reload. Actual editor executable/process,
configuration and selected project/base/campaign paths and the current error's
resolved file path remain unverified. Do not declare the issue fixed or replace
anything else until that evidence is captured. Latest unified source main was
observed at `a5b0a35176f36d73d5e73385f2a66d19546bb5a5`, Edition2026.10.31.3;
this does not establish which source the editor is using.

## Access boundary and read-only host bridge

The Map Development executor is Linux `/workspace`; no Windows drive mount,
Windows shell, computer-use tool/skill, Library retrieval or cross-chat send tool
is callable here. The existing screenshot `libfile_10847da53e38819189592fd63379783f`
was not retrieved; do not ask Ian to re-upload it. The Windows coordinator's
executor can run PowerShell and should act only as a read-only host bridge for
this owner's diagnosis, not perform a competing repair.

Fetch just the diagnostic script from this diagnostic branch/commit to the
existing task's external evidence directory. Do not change either source
workspace or the repaired mod. First parse it with the existing PowerShell:

```powershell
$tokens=$null; $parseErrors=$null
[Management.Automation.Language.Parser]::ParseFile($scriptPath,[ref]$tokens,[ref]$parseErrors) | Out-Null
if($parseErrors.Count){$parseErrors | Format-List; throw 'Parse failed'}
& $scriptPath -EvidenceDirectory $newExternalEvidenceDirectory
```

`$newExternalEvidenceDirectory` must be new, under an existing task/evidence
parent, outside Steam, C:\Modding, both mod/source directories and the desktop
cutover. The script rejects protected output trees and existing evidence folders.
It reads the original mod only, hashes the repair receipt/current base maps,
finds same-name map overrides under the exact mod's map tree, records cache
metadata without deleting it, and captures bounded editor process/executable and
path-bearing configuration lines. Optional `-EditorPid` accepts a separately
identified editor process if name/window-title discovery misses it. It does not
control, restart or reload the editor. It writes only one external JSON report.

**Windows execution and PowerShell parsing have NOT been tested in this Linux
executor.** No fresh Windows paths/bytes or editor outcome are claimed from the
prepared script. Return its JSON and report hash to this owner. If it cannot run,
return the exact access/parse error; preserve all current evidence.

After the capture, the host must obtain the actual UI-selected project/base and
campaign paths and the current error's exact resolved filename from existing
state/logs or coordinated inspection. Configuration hints are not proof of UI
selection or actual file access. Read the host computer-use skill before UI work;
protect unsaved work and avoid conflicting control while Ian is active. Do not
close/discard/restart the editor merely to test a hypothesis.

## Decision boundary

- A current pointer or wrong hash in the **actually resolved** file permits a
  narrowly scoped proposed asset/path repair, with backup and source pin retained.
- If the currently resolved on-disk file is valid while the same114/103error
  persists, investigate process-held/cached bytes, alternate path/override and
  file-open evidence. Do not assume a cache problem or delete caches.
- If the error changes, retain exact new path/header/error evidence and narrow
  that fault separately. Do not reuse the old screenshot as a new observation.

No editor load or bounded repair has been observed by this owner yet. The next
required action is the read-only Windows bridge capture and actual selected-path
verification. Native campaign/gameplay remains outside this incident.

## Coordinator relay —17:04/17:05UTC

The existing Windows bridge parsed/executed the PR15script and restored99pointers in the exact Steam mod. All391native hashes match;98TGAs decode; signedHGT is finite. Before/after1861files show exactly99changes,0added/deleted/unexpected;2historicalZIPpointers were left untouched. The screenshot’s separateC:\Modding\...\Medieval II Total War EX map files are now absent. No editor process or render was observed. Desktop UI initialization failed twice with kernel-assets path os error3; a minimal manual selection of the repaired Steam data folder plus Ascendance_Editing was requested. These are delegated host facts, not cloud execution or full Windows-suite clearance. ZIP delivery is retired.
