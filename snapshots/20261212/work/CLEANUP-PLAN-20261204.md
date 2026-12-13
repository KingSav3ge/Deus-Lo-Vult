# DLVA work folder cleanup plan (2026-12-04)

Nothing has been deleted or moved yet. This plan waits for Ian's approval.

## What I measured

- `C:\Users\ian_c\Documents\DLVA\work` holds **107.8 GB in 281,500 files**. Drive C has only **8.4 GB free**.
- **86.0 GB** sits in 1,106 folders and files last touched **before 1 December** (the old November beta, cloud and terrain experiments).
- **21.5 GB** is December work: today's installs, stages, backups and the reference folders.
- Byte-identical copies account for **53 GB** of the total. The biggest repeats are map files (`map.rwm` at 370 MB, `map_heights`, `map_fog`, `map_ground_types`, `map_climates`) and old source ZIPs that were copied into 6 to 22 folders each.
- Drive D (local, 2 TB SSD) has **74.5 GB free**. G: and T: are network shares on the ASUS PC (318 GB and 83 GB free).

Largest November folders: beta-integration-20261109 (19.9 GB), beta41-local-01 (15.6 GB), cloud-runtime-20261113-01 (8.9 GB), resume-20261109 (6.5 GB), cloud-assembly-20261113-01 (6.3 GB), terrain-playtest-20261120 (6.1 GB), github-source-clone-20261116-01 (4.8 GB), cloud-source-sync-20261113-01 (4.3 GB). Several are full game runtime copies or old git clones that `Deus-Lo-Vult/main` has replaced.

## Step 1: archive November work to drive D (frees about 86 GB on C)

- Pack the 1,106 November items listed in `CLEANUP-STEP1-NOVEMBER-LIST.txt` into 7-Zip archives in `D:\DLVA-archive\work-2026-11\`, one archive per large folder and one for the many small ones.
- Estimated archive size: **26 to 45 GB on D**, depending on how much duplication 7-Zip catches. That fits in D's 74.5 GB.
- Before anything leaves C, run `7z t` on every archive and compare its file count and sizes with the inventory. Only then remove the originals from C.
- The old Nov-21 rollback (`source70-beta-rollback-01`) is archived like the rest, not deleted.
- 52 small November folders (0.3 GB) **stay in place** because handoffs, memory or current tools point to them: cloud-migration-20261113, all `atlas-*`, iberia-registration-holdout-20261123, and the bodyguard, picker and port folders named in the handoffs.
- Rollback: `7z x` an archive back into `work\`.
- Time: roughly 1 to 2 hours of packing on the PC.

## Step 2: archive superseded December intermediates (frees about 13 GB on C)

These are earlier passes or trials that a later stage in the same folder replaced. All `backup-*` folders, the latest stage, the tools and the receipts stay.

| Folder | What goes to the archive | GB |
|---|---|---|
| claude-harmonize-20261202 | pass3, stage, trial, stage2, base2, stage3, stage4, baseline, chk2, mchk | 5.90 |
| claude-regions-20261201 | shapes, lakes (working material from the 12-01 regions pass) | 3.41 |
| claude-faction-picker-text-1bce76fa | whole folder: a 12-01 copy of the source tree; Deus-Lo-Vult/main is the authoritative copy | 2.48 |
| claude-map-dressing-20261201 | candidate and five markerfix iterations (backups and the final rivers and forest stages stay) | 0.77 |
| claude-cultures-religions-20261203 | trial-cult (replaced by stage-cultures) | 0.41 |
| claude-map-pass-20261201 | terrarium, out-v3 | 0.18 |

Total: **about 13.1 GB**. Same method as step 1: 7-Zip to `D:\DLVA-archive\work-2026-12-superseded\`, test, then remove.

Optional extra: `claude-harmonize-20261202\stage5` (1.85 GB) looks replaced by stage6. I would leave it until the map thread confirms stage6 does not build on it.

## Kept untouched

- Every `backup-*` folder and install receipt from today and this week: batch 3 placement (backup-20261204-130731), temple patch (backup-faiths-20261204-134907), the map restore (claude-harmonize-20261202\backup-20261204-141738) and the other harmonize backups, victories (claude-wincond-20261203), aging and careers, launch fixes, ruler changes (eu5-rulers-20261204), sepia landmarks (landmark-sepia-stage-20261204 including backup-original), and the roster batches and fixes.
- The latest stage, tools and receipts of every workstream (harmonize stage6, stage-cultures, stage-temples, faction placement, buildings stage4, labels, borders, reveal, economy, crash, assess, aging follow-ups, careers v2, launch fixes).
- ck3-reference, eu5-reference, vic3-reference, art-inbox, art-request-pack-20261203.
- Nothing outside `work\` is touched: not the Steam install, not other games.

## Result

After both steps, `work\` drops from about 108 GB to about 9 GB, and drive C goes from 8.4 GB free to about 107 GB free. Everything removed from C still exists as a tested archive on D.
