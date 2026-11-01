# Scoped Windows and editor evidence

| Source | Actual evidence | Limits |
| --- | --- | --- |
| `.3` a5b0a351 |467 tests,5 failures/43 errors; archive cp1252 decode failure | Preserved failed historical evidence, never relabeled passing |
| Confirmed `.5` `e39441e0552e20cfdfa2eb29151af509b75e2e60` |24 source checks,6 editor checks;27 focused tests pass,1 WinError1314 fixture error; guarded desktop cutover; Ian: “Map and factions load” | Not full511 Windows clearance or gameplay |
| Naming `c3c65620efc9f6dae44c2a634983bab413c43160` |19 naming tests,25 source checks,5 naming checks,6 editor checks,8 map-refinement proofs,18 runtime-map checks; independent exact value-only audit | File-level qualification; not full530 Windows suite |
| Naming consumer at samec3 | Ian: “Map and English labels load correctly”; post-render preflight and clean source unchanged | User-observed, not cloud/tool-observed GUI or gameplay |
| Final `2026.10.31.6`, c8881a316448547b57436c8ca2e889a7af652ec4 | Windows25 source/6 editor/5 naming checks and19 naming tests PASS; clean canonical desktop/launcher parity completed01:30:09UTC; all391native/overlay equal confirmedc3 | Exact final-folder GUI unrun; no full Windows suite or native gameplay claim |

The old467-test evidence hash remains ed14825fdbe6810741688072190dd1d83791b3e962edb3cabc3490e1ede1ff09. Its unrecorded environment fields stay unknown. Python3.12.14 defaultcp1252/utf8mode0 applies to later scoped Windows runs, not retroactively to that failed run. The measured stat/fstat ctime correction retains same-API ctime and common identity/birthtime checks; the cross-API pre-open ChangeTime boundary remains documented.

The stable desktop cutover completed2026-11-01T00:00:11Z. Canonical root is `C:\Users\ian_c\Documents\DLVA\Deus-Lo-Vult`, clean main at e394. The entire legacy57bf checkout, .git/LFS and12untracked originals were retained by atomic Directory.Move at `C:\Users\ian_c\Documents\DLVA\_WorkspaceBackups\legacy-57bf674-20261101T000010Z\Deus-Lo-Vult`; before/after legacy Git status matched. No full59GB copy or permanent deletion was used. Naming review used a separate worktree; native assets had independent file IDs/linkcount1. The stable source was not overwritten for that check.

Windows owner supplied independent audit SHA018f1e272d60a352194ad826a7826226b4340f8f4a609c1c66b2c1479cecb577; consumer confirmation SHAa19414a581803d7da7ceb9b0d05576b493b4a09a8730c498e1008e60ea2500ab; post-render preflight SHAec3efddb524e02b7df05e9f06325b57442470b7fd3177d548a74876e39f433af. Cloud records these as attributed Windows evidence, not independent reads of Windows files.

A bounded process readback found no matching editor after the naming check. Benni must recheck immediately before successor synchronization; this document does not assert an always-idle editor or ask Ian to repeat closing when the actual process guard passes. No UI binding/authorization retry occurred. The sole Windows owner subsequently repinned the canonical checkout/launcher to c888 after fresh guards; `.5` backup remains recoverable. This offline prototype branch has not been Windows-qualified or synchronized. Native game/runtime tests, full Windows suite and the unsupported symlink-fixture gate remain open.

Final naming parity receipts are attributed to the Windows owner, not cloud filesystem reads: COMPLETED SHA256 `8681d5b4fa1fc1971abfa925019cc1091d31293623fdadd427b85865115c0290`, source `9551420c2f1e8818afcee3edc40075d783dba01c03ace9456845d2128c631cb9`, preflight `04dc05f7b66a9ad102e0919fbc7b999e6bd33310b5e93388ad6df94033bd1b97`. The authoritative final Linux530 source seal is `9cb6c6d7324727b50d8519fb08c3dd980b5e9094`. Historical failures remain preserved.
