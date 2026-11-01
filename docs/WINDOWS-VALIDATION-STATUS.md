# Scoped Windows and editor evidence

| Source | Actual evidence | Limits |
| --- | --- | --- |
| `.3` a5b0a351 |467 tests,5 failures/43 errors; archive cp1252 decode failure | Preserved failed historical evidence, never relabeled passing |
| Confirmed `.5` `e39441e0552e20cfdfa2eb29151af509b75e2e60` |24 source checks,6 editor checks;27 focused tests pass,1 WinError1314 fixture error; guarded desktop cutover; Ian: “Map and factions load” | Not full511 Windows clearance or gameplay |
| Naming `c3c65620efc9f6dae44c2a634983bab413c43160` |19 naming tests,25 source checks,5 naming checks,6 editor checks,8 map-refinement proofs,18 runtime-map checks; independent exact value-only audit | File-level qualification; not full530 Windows suite |
| Naming consumer at samec3 | Ian: “Map and English labels load correctly”; post-render preflight and clean source unchanged | User-observed, not cloud/tool-observed GUI or gameplay |
| Final `2026.10.31.6` bookkeeping successor | Native/editor/AI behavior payload byte-equivalent to c3; actual final Linux/source checks recorded separately | Exact final-source Windows verification and desktop/launcher synchronization pending; do not infer either completed |

The old467-test evidence hash remains ed14825fdbe6810741688072190dd1d83791b3e962edb3cabc3490e1ede1ff09. Its unrecorded environment fields stay unknown. Python3.12.14 defaultcp1252/utf8mode0 applies to later scoped Windows runs, not retroactively to that failed run. The measured stat/fstat ctime correction retains same-API ctime and common identity/birthtime checks; the cross-API pre-open ChangeTime boundary remains documented.

The stable desktop cutover completed2026-11-01T00:00:11Z. Canonical root is `C:\Users\ian_c\Documents\DLVA\Deus-Lo-Vult`, clean main at e394. The entire legacy57bf checkout, .git/LFS and12untracked originals were retained by atomic Directory.Move at `C:\Users\ian_c\Documents\DLVA\_WorkspaceBackups\legacy-57bf674-20261101T000010Z\Deus-Lo-Vult`; before/after legacy Git status matched. No full59GB copy or permanent deletion was used. Naming review used a separate worktree; native assets had independent file IDs/linkcount1. The stable source was not overwritten for that check.

Windows owner supplied independent audit SHA018f1e272d60a352194ad826a7826226b4340f8f4a609c1c66b2c1479cecb577; consumer confirmation SHAa19414a581803d7da7ceb9b0d05576b493b4a09a8730c498e1008e60ea2500ab; post-render preflight SHAec3efddb524e02b7df05e9f06325b57442470b7fd3177d548a74876e39f433af. Cloud records these as attributed Windows evidence, not independent reads of Windows files.

A bounded process readback found no matching editor after the naming check. Benni must recheck immediately before successor synchronization; this document does not assert an always-idle editor or ask Ian to repeat closing when the actual process guard passes. No UI binding/authorization retry occurred. Existing canonical launcher stays e394 until safely repinned. Native game/runtime tests, full Windows suite and the unsupported symlink-fixture gate remain open.
