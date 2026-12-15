# Validation of everything Codex added to DLVA (2026-12-07)

This is a read-only review. The only thing I wrote was this folder; nothing in the install changed. The per-file table is `FILES.csv` (7,838 rows) and the per-group totals are in `GROUPS.json`. Tools are in `tools/`.

## How each file was judged

- **Used.** DLVA references the file. That means an explicit path or name in EDU, modeldb, EDB, the descr_* files, sd.xml, lnt or the scripts. It also counts the implicit name rules: a unit card or sprite matches an EDU dictionary and the owning faction, a building icon matches an EDB level, and a symbol matches a faction.
- **Redundant.** The file is byte-identical to the same path in the game's own `data` folder. M2EX reads the mod first and then that folder, so the copy changes nothing in game. These files come from the vanilla folder, not Kingdoms.
- **Harmful.** The file overwrites a DLVA file without a receipt, has a broken format, would fail to parse, or breaks one of Ian's rules.

## Summary

| Group | Files | Size | Verdict |
|---|---|---|---|
| Base-game copies from the Codex dependency closure (unit models, unit sprites, strat models and textures, siege engines, animations, cursors, banners, pips, resources) | 6,688 | 590 MB | **Redundant.** All are byte-identical to `<game>\data`. 2,211 of the 4,054 sprites are for faction and unit pairs DLVA doesn't even have. The menu launches showed the same 20 missing-file warnings before and after the copy, so it fixed nothing. |
| Base-game models and sprites from the world-garrison asset stage (12-07 00:31Z) | 147 | 17.6 MB | **Redundant.** All byte-identical to the base game. |
| Non-base donor assets: ROCSS (52), Kingdoms Americas (4), Crusades (2), Uncompromised (2) | 60 | 11 MB | **Keep.** They aren't in M2EX's fallback path. 27 are used. 33 ROCSS sprites belong to Mongol and Cuman unit-and-faction pairs DLVA doesn't have; they're unused but harmless. |
| Art pass: 664 building icons and illustrations from the art chat | 664 | 82.5 MB | **Used, correct.** They replace older DLVA icons, and Codex's receipt has every before-hash (rollback in `codex-art-text-install-20261206\rollback-art-*`). A sample shows sepia engravings in the DLVA style; a few are full colour. 143 items are on hold for a cutout. |
| Signature unit cards (`#dlva_sig_*` in ui/units and ui/unit_info, about 40 factions) | 86 | 9.7 MB | **Used.** Each matches an EDU dictionary that its faction owns. |
| The 9 community factions: symbols (72), loading-screen crests (9), unit cards (54) and data entries | 124 + data | 7 MB | **Used**, and the files are correct. The art is placeholder: Aztalan uses Aztec cards, and the logos repeat the same few emblems (three red mountains, three red stars). The **Factions** thread should replace them with proper BB-style logos and local unit art. |
| Codex data passes: descr_strat, EDB, EDU, the AI database and campaign text | ~25 | 9 MB | **Used, receipted.** The earlier audit checked structure, references and encoding (`codex-audit-20261207\REPORT.md`). |

Totals: 7,838 changed files, 776 MB, of which **6,835 files (608.5 MB) are redundant**. Every image (TGA) in the changed set opens with a valid header.

I found nothing harmful in what Codex added:
- No Codex file overwrote a DLVA file without a receipt. All 6,835 redundant copies were new paths.
- No "Deus lo Vult" wording without "Ascendance" appears in Codex's text.
- descr_caps_ex still has `sprite_format xml` and `enable_file_toggles true`.

Known problems already handled:
- The reserve pilot's forbidden `delete`: fixed and installed at 21:43Z.
- The stacked faction-picker slots: fixed at 21:43Z. That one wasn't Codex's.
- The 4 EDB "target building level not allowed" warnings for Mowachaht, Haida and Guayabo: still open, owned by **Builds and Units**.

### Not Codex's work

Several Claude threads installed into the mod today, and they are not counted above:
- the writing pass: 13 text files at 20:41Z and 21:38Z
- menu textures and `_m2_border.tga`: 21:38Z to 21:49Z
- `campaign_script.txt`: 22:07Z
- `export_descr_ancillaries.txt` and `export_vnvs.txt`: 22:11Z

The Campaign Editor wrote `descr_campaign_db.xml`, `CampaignEditor_upkeep.json`, `ui/strategy.sd` and `unlocked.txt`.

## Redundant files: handled by the Launcher thread

Ian approved removing the redundant copies in the Launcher thread. Launcher is archiving the 6,446 files in `codex-audit-20261207\redundant-assets.txt`. That list is entirely inside my 6,835.

I withdrew my own archive script so the two can't overlap (it's renamed `*.SUPERSEDED-by-launcher`).

**389 byte-identical Codex copies are not on Launcher's list.** They're in `base-identical-NOT-in-launcher-list.txt`:
- 242 `models_strat/textures/*.tga.dds` from Codex's second ("compressed companions") batch at 00:54Z
- 147 unit models and sprites from Codex's world-garrison asset stage

All 389 match `<game>\data` byte for byte, so they're redundant too. Launcher can add them in a second pass.

## Earlier staging (withdrawn, kept for the record)

The script is `archive-redundant\archive_redundant.py`, with `MANIFEST.json` listing 6,835 files, 608.5 MB, each with its sha256.

- It **moves** the files to `D:\DLVA-archive\codex-redundant-20261207\` and keeps their paths. It never deletes. D: has 62 GB free.
- Before moving each file it checks three hashes: the live file, the manifest and the base-game copy must all match. It refuses to run while M2EX is open.
- It writes a receipt every time it runs.
- The dry run passed with 6,835 ok and 0 problems.

Commands, run in that folder with the game closed:
```
py -3.13 archive_redundant.py dry-run
py -3.13 archive_redundant.py apply
py -3.13 archive_redundant.py rollback
```

After the archive runs, test one custom battle with base-game units: Aztec spearmen, a camel or elephant unit, and a ballista or ram. That confirms the base-game files load in battle as expected. Rollback puts back every file with a hash check.

There are no harmful files, so no file fixes are staged.
