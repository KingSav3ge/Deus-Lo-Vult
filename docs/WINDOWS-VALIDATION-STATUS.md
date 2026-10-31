# Windows source validation remains open

The recorded `.3` run at `a5b0a35176f36d73d5e73385f2a66d19546bb5a5` completed 467 tests with **5 failures and43 errors** (35 UnicodeEncodeError,5 ValueError,3 OSError). Its archive validator failed with a cp1252 registry decoding exception. The seven-part existing-log handoff is retained by its original Windows owner; its supplied identity and unrecorded environment fields are in WINDOWS-VALIDATION-STATUS.json. These observations remain failed history.

This edition corrects confirmed UTF-8 JSON and receipt path serialization defects and one platform-dependent path assertion. Two integration regressions exercise cp1252 defaults and Windows-shaped paths, including byte-identical ten-file outputs and the independent36-input/9-output contract. They do not reproduce the Windows host. **This edition has not been run on Windows.** A subsequent bounded Windows review identified the path-stat/fd-stat ctime mismatch; this candidate now contains the narrow correction documented below. Three symlink-fixture privilege errors remain uncleared; no security settings were changed.

The legacy desktop57bf checkout and12original untracked paths remain separate from the preserved `.3` staging clone. External preservation/backup and guarded cutover were not completed. Obtain a fresh scoped verification result before updating that desktop source path. No source byte identity, Linux pass or metadata label establishes editor rendering or native game readiness.

## Latest editor asset checkpoint

The Windows task reports17:04UTC exact-OID restoration of99TGA/HGT pointers in the Steam `mods\Deus-Lo-Vult-main` copy. All98TGAs decode, the8161x4081 signed-float32HGT is finite and correctly sized, and391/391native files match. Before/after1861-file inventories show only those99changes; two existingZIPpointers remain untouched. The `C:\Modding\...\Medieval II Total War EX` screenshot path is reported absent at17:05; do not treat it as the currently selected extant Steam copy or repair the migration tree.

The PR15diagnostic script was parsed/executed by the existing Windows task, but no editor process or rendered map was observed. Desktop control initialization failed twice with kernel-assets path os error3. The manual next step is selecting the repaired Steam mod’s **data** directory and **Ascendance_Editing**, protecting unsaved work. These native integrity checks neither clear the failed Python suite nor perform the legacy desktop cutover. Full current-source Windows validation remains NOT_RUN.

## Later faction-file lookup screenshot

A later user screenshot shows the editor UI and reports no descr_sm_factions.txt in the Ascendance_Editing campaign folder or its data folder. This supersedes any inference that no editor is currently open; the earlier host process observation remains time-scoped. The repository still has the exact83063-byte native file at data/descr_sm_factions.txt with93records. The Windows owner subsequently confirmed the exact global file exists; the full editor lookup/configuration issue remains unproven. No faction data is changed or copied into the campaign directory; no successful map render is established by this screenshot.

## Stable editor-source candidate update

Ian reports that the repaired older Steam Source Edition .3 map opened. This is user-reported editor success, not agent-observed rendering of this new source. He saved and closed; the Windows owner freshly confirms no editor processes. The global `data/descr_sm_factions.txt` exists with its exact manifest hash; do not duplicate it into campaign folders. The subsequent editor lookup issue remains distinct from missing repository content.

The measured Python 3.12 Windows path-stat versus fd-stat ctime discrepancy is corrected while retaining common dev/inode/size/mtime, same-API ctime pairs, conditional birthtime and all original link/hash/length/source-recheck safeguards. This does not guarantee common Windows ChangeTime across the open gap. Synthetic source checks are not Windows execution. The original failed logs remain unchanged; full current Windows qualification is pending. WinError1314 symlink fixture setup remains an explicit unsupported gate, with no privilege/security change.

Use `tools/preflight_editor_source.py` to validate all 391 native files and the required editor files, then the existing-editor launcher or manual folder selection. Publish one candidate branch for the sole Windows writer to test before main promotion. No new archive, terrain activation, source-library import, game launch or UI binding is included.
